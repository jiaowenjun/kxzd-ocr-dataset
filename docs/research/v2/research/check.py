"""Recalculate the paper's headline values without any private data."""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

a = json.loads(Path("audit.json").read_text())
v = json.loads(Path("probe.json").read_text())
with Path("pages.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len({r["page"] for r in rows}) == 6772
for k, n in a["totals"].items():
    assert sum(int(r[k]) for r in rows) == n, k
bearing = [r for r in rows if int(r["titles"])]
assert len(bearing) == 6663
for k, correct, f1 in [
    ("membership", 838, 86.20),
    ("pieces", 460, 87.65),
    ("edges", 6663, 100),
]:
    tp, pred, gold, exact = [
        sum(int(r[field]) for r in bearing)
        for field in [k + "_tp", k + "_pred", "titles", k + "_exact"]
    ]
    assert gold == 219032 and exact == correct
    assert round(200 * tp / (pred + gold), 2) == f1
    print(k, f1, f"{100 * exact / len(bearing):.2f}% exact")
assert a["unicode17"]["Total"] == [48653, 101996]
assert a["details"]["order_mixed"] == {
    "pages": 6419,
    "exact": 0,
    "hits": 1986832,
    "pairs": 2148679,
}
splits = defaultdict(Counter)
for r in rows:
    splits[r["split"]].update(
        {k: int(r[k]) for k in ["small", "titles", "register", "joint"]}
    )
    splits[r["split"]]["pages"] += 1
assert sum(x["joint"] for x in splits.values()) == 1146
print("Table 5", dict(splits))
counts = defaultdict(Counter)
seen = set()
with Path("predictions.csv").open() as f:
    for r in csv.DictReader(f):
        key = (r["split"], r["model"])
        assert (*key, r["page"]) not in seen
        seen.add((*key, r["page"]))
        counts[key].update({x: int(r[x]) for x in ["tp", "fp", "fn"]})
for part in ["dev", "test"]:
    assert v[part]["size"] == splits[part]["small"]
    for method, results in v[part]["models"].items():
        tp, fp, fn = [counts[part, method][f] for f in ["tp", "fp", "fn"]]
        assert [tp, fp, fn] == results["counts"]
        assert tp + fn == v[part]["positive"]
        assert [tp / (tp + fp), tp / (tp + fn), 2 * tp / (2 * tp + fp + fn)] == results[
            "PRF"
        ]
        print(part, method, round(100 * results["PRF"][2], 2))
m = v["test"]["models"]
assert round(100 * (m["context_image"]["PRF"][2] - m["context"]["PRF"][2]), 2) == 1.41
assert [round(n * 100, 2) for n in m["context_image"]["delta_percentiles"]] == [
    1.18,
    1.65,
]
assert json.loads(Path("release.json").read_text())["matching_pairs"] == len(rows)
print("All checks passed.")
