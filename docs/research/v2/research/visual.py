"""Probe title membership on released original JPEGs, conditioned on supplied small cells."""

import csv
import gzip
import hashlib
import io
import json
import os
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import minimize
from scipy.special import expit

root, original, tmp = map(Path, sys.argv[1:4])
tmp.mkdir(exist_ok=True, parents=True)
manifest = json.loads((root / "manifest.json").read_bytes())
assert manifest["version"] == "0.0.1"


def extract(e):
    n = e["page"]
    out = tmp / f"{n}.npz"
    if out.exists():
        return
    d = json.loads(gzip.decompress((root / e["annotation"]).read_bytes()))
    part = int(d["source"]["source_image_path"].split(".")[0])
    if part > 12:
        return
    raw = original / d["source"]["source_image_path"]
    if not raw.is_file():
        raw = original / d["image"]["path"]
    if not raw.is_file():
        raw = original / (d["page_id"] + ".jpg")
    data = raw.read_bytes()
    assert hashlib.sha256(data).hexdigest() == e["sha256"]
    gs = [g for g in d["glyphs"] if g["size_class"] == "small"]
    if not gs:
        np.savez(
            out,
            group=part,
            text=np.array([], dtype="U1"),
            label=np.empty(0, bool),
            feat=np.empty((0, 0)),
        )
        return
    im = Image.open(io.BytesIO(data))
    im.draft("L", (e["width"] // 2, e["height"] // 2))
    plane = np.asarray(im.convert("L"))
    mark = {
        k
        for m in d["marks"]
        if m["class"] == "book-title-box"
        for k in m["target_glyph_ids"]
    }
    cc = {c["id"]: c["bbox_xyxy"] for c in d["cells"]}
    x, y, X, Y = np.array([cc[g["cell_id"]] for g in gs]).T

    # Vertical darkness profiles in two bands and across the middle of the cell.
    def locate(a, b, q, s, w):
        return np.clip(
            np.floor((a[:, None] + (b - a)[:, None] * q) * s / w).astype(int), 0, s - 1
        )

    cols = locate(x, X, np.linspace(-0.18, 1.18, 69), im.width, e["width"])
    rows = locate(y, Y, np.linspace(0.08, 0.92, 41), im.height, e["height"])
    pix = plane[rows[:, :, None], cols[:, None, :]]
    prof = 1 - pix.mean(axis=1) / 255.0
    edge = np.stack([prof[:, :21], prof[:, -21:][:, ::-1]], axis=1)
    peaks = edge.max(axis=2)
    comb = np.maximum(prof[:, 0:19] + prof[:, 50:69], prof[:, 1:20] + prof[:, 49:68])
    feat = np.column_stack(
        [prof, peaks, peaks.min(axis=1), peaks.max(axis=1), comb.max(axis=1)]
    )
    np.savez(
        out,
        group=part,
        text=np.array([g["text"] for g in gs]),
        label=np.array([g["id"] in mark for g in gs]),
        feat=feat.astype("f"),
    )


with ThreadPoolExecutor(int(os.getenv("WORKERS", "4"))) as pool:
    for i, _ in enumerate(pool.map(extract, manifest["pages"])):
        if i % 500 == 0:
            print(i, flush=True)
data = {k: [] for k in ["train", "dev", "test"]}
hashed = {k: set() for k in data}
counts = Counter()
for e in manifest["pages"]:
    n = e["page"]
    p = tmp / f"{n}.npz"
    if not p.exists():
        continue
    with np.load(p) as f:
        part = int(f["group"])
        k = "train" if part <= 10 else "dev" if part == 11 else "test"
        hashed[k].add(e["sha256"])
        counts[k] += 1
        y = f["label"]
        if not len(y):
            continue
        take = (
            np.random.default_rng(1729 + n).choice(
                len(y), min(len(y), 64), replace=False
            )
            if k == "train"
            else slice(None)
        )
        text = f["text"].tolist()
        # Context among consecutive small glyph records on this half-leaf.
        context = np.array(list(zip(["^"] + text[:-1], text, text[1:] + ["$"])))
        data[k].append(
            (np.full(len(y[take]), n), context[take], y[take], f["feat"][take])
        )
assert list(counts.values()) == [5370, 602, 473] and sum(
    map(len, hashed.values())
) == len(set.union(*hashed.values()))


def pack(seq):
    return [np.concatenate(v) for v in zip(*seq)]


train_ids, train_context, y, X = pack(data["train"])
chars = train_context[:, 1]
freq = Counter(chars)
pos = Counter(chars[y])


def lexical(chars):
    return np.array(
        [
            np.log((pos[t] + 0.5) / (freq[t] - pos[t] + 0.5))
            if t in freq
            else np.log(y.mean() / (1 - y.mean()))
            for t in chars
        ]
    )


def tokens(context):
    return [(b, a + b, b + c, a + b + c) for a, b, c in context.tolist()]


keys = tokens(train_context)


def estimates(mask):
    keep = [k for k, t in zip(keys, mask) if t]
    positives = [k for k, t in zip(keys, mask & y) if t]
    return [(Counter(a), Counter(b)) for a, b in zip(zip(*keep), zip(*positives))]


def logodds(tables, context):
    def score(c, p, t):
        return np.log((p[t] + 0.5) / (c[t] - p[t] + 0.5))

    return np.array(
        [[score(c, p, t) for (c, p), t in zip(tables, row)] for row in tokens(context)]
    )


# Cross-fit counts to avoid supplying a training label as its own context feature.
context_train = np.empty((len(y), 4))
for fold in range(5):
    held = train_ids % 5 == fold
    context_train[held] = logodds(estimates(~held), train_context[held])
tables = estimates(np.ones(len(y), bool))
mu = X.astype(float).mean(0)
sd = X.astype(float).std(0)


def design(X):
    return np.column_stack([np.ones(len(X)), (X - mu) / sd])


Z = design(X)


def fit(offset, Z=Z):
    def loss(w):
        logits = Z @ w + offset
        return np.logaddexp(0, logits).sum() - logits[y].sum() + 0.5 * (
            w[1:] @ w[1:]
        ), Z.T @ (expit(logits) - y) + np.r_[0, w[1:]]

    opt = minimize(
        loss,
        np.zeros(Z.shape[1]),
        jac=True,
        method="L-BFGS-B",
        options={"maxiter": 500, "ftol": 1e-11},
    )
    assert opt.success
    return opt.x


w = fit(0)
v = fit(0, np.column_stack([np.ones(len(y)), context_train]))
joint = fit(0, np.column_stack([Z, context_train]))
u = fit(lexical(chars))


def rates(m):
    a, b, c = m.T
    return np.array([a / (a + b), a / (a + c), 2 * a / (2 * a + b + c)]).T


report = {
    "pages": counts,
    "train": len(y),
    "train_positive": int(y.sum()),
    "features": X.shape[1],
}
with open("predictions.csv", "w", newline="") as output:
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["split", "page", "model", "tp", "fp", "fn"])
    for k in ["dev", "test"]:
        ns, context, target, X = pack(data[k])
        chars = context[:, 1]
        C = logodds(tables, context)
        L = lexical(chars)
        metrics = {}
        report[k] = {
            "size": len(target),
            "positive": int(target.sum()),
            "nonempty": len(set(ns.tolist())),
            "models": metrics,
        }
        for name, score in [
            ("text", L),
            ("image", design(X) @ w),
            ("both", L + design(X) @ u),
            ("context", np.column_stack([np.ones(len(C)), C]) @ v),
            ("context_image", np.column_stack([design(X), C]) @ joint),
        ]:
            pred = score > 0
            values = np.array(
                [
                    [a.sum(), b.sum(), c.sum()]
                    for n in np.unique(ns)
                    for idx in [ns == n]
                    for a, b, c in [
                        (
                            idx & target & pred,
                            idx & ~target & pred,
                            idx & target & ~pred,
                        )
                    ]
                ]
            )
            for n, line in zip(np.unique(ns), values):
                writer.writerow([k, n, name, *line])
            if name in ["text", "context"]:
                base = values
                rng = np.random.default_rng(2026)
                draws = rng.integers(0, len(base), size=(2000, len(base)))
            diff = rates(values[draws].sum(1))[:, 2] - rates(base[draws].sum(1))[:, 2]
            metrics[name] = {
                "counts": values.sum(0).tolist(),
                "PRF": rates(values.sum(0)).tolist(),
                "delta_percentiles": np.percentile(diff, [2.5, 97.5]).tolist(),
            }
Path("probe.json").write_text(json.dumps(report, indent=2) + "\n")
print(report)
