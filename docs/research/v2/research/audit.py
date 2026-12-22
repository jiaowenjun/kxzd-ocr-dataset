"""Audit the released labels and compare representations with oracle text."""

import csv
import gzip
import hashlib
import itertools
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

root, ucd = map(Path, sys.argv[1:3])
for name in ["PropList", "Blocks"]:
    assert f"{name}-17.0.0.txt" in (ucd / (name + ".txt")).read_text().splitlines()[0]
manifest = json.loads((root / "manifest.json").read_bytes())
assert manifest["version"] == "0.0.1" and len(manifest["pages"]) == 6772


def save(name, data):
    Path(name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def intervals(name):
    for line in (ucd / name).read_text().splitlines():
        s = line.split("#")[0].strip()
        if not s:
            continue
        span, prop = map(str.strip, s.split(";"))
        bounds = span.split("..")
        yield set(range(int(bounds[0], 16), int(bounds[-1], 16) + 1)), prop


def metrics(tp, pred, gold):
    return {
        "tp": tp,
        "pred": pred,
        "gold": gold,
        "P": tp / pred,
        "R": tp / gold,
        "F1": 2 * tp / (pred + gold),
    }


def collapse(intervals):
    out = []
    for a, b in sorted(intervals):
        if out and out[-1][1] == a:
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return out


numbers = Counter()
freq = Counter()
agg = defaultdict(Counter)
cases = {}
types = defaultdict(Counter)
rows = []
scan_sizes = []
widths = defaultdict(list)
for e in manifest["pages"]:
    n = e["page"]
    d = json.loads(gzip.decompress((root / e["annotation"]).read_bytes()))
    assert d["source"]["source_page"] == n and d["image"]["sha256"] == e["sha256"]
    scan_sizes.append((e["width"], e["height"]))
    group = int(d["source"]["source_image_path"].split(".")[0])
    part = (
        "train"
        if group < 11
        else "dev"
        if group == 11
        else "test"
        if group == 12
        else "other"
    )
    cc = {c["id"]: c for c in d["cells"]}
    gg = {g["id"]: g for g in d["glyphs"]}
    seq = [gg[k] for k in d["reading_order"]]
    assert len(gg) == len(seq) == len(set(d["reading_order"])) == len(d["glyphs"])
    assert seq == d["glyphs"]
    boxes = [cc[g["cell_id"]]["bbox_xyxy"] for g in seq]
    grid = [cc[g["cell_id"]]["grid_bbox"] for g in seq]
    pos = 0
    for i, g in enumerate(seq):
        j = pos + len(g["text"])
        assert (
            g["reading_order"] == i
            and g["text_span_cp"] == [pos, j]
            and d["text"][pos:j] == g["text"]
        )
        c = cc[g["cell_id"]]
        assert c["glyph_id"] == g["id"] and not c["empty"] and c["grid_bbox"]
        assert g["ink_bbox_xyxy"] is None
        widths[g["size_class"]].append(boxes[i][2] - boxes[i][0])
        types["size"][g["text"], g["size_class"]] += 1
        if g["size_class"] == "large":
            types["circle"][g["text"], g["circled"]] += 1
        pos = j
    assert pos == len(d["text"])
    assert sum(not c["empty"] for c in cc.values()) == len(seq)
    for key in ["columns", "regions", "cells", "marks"]:
        for z in d[key]:
            if not z["bbox_xyxy"]:
                agg["null_boxes"][z.get("class", key)] += 1
    assert len(d["frame_annotation"]["bbox_xyxy"]) == 4
    (tail,) = [x for x in d["columns"] if x["class"] == "fish-tail-column"]
    register = d["layout_detection"]["fish_tail_column"]["source_register"]
    if register:
        assert register.strip("{} ").strip()
        agg["register_side"][tail["side"]] += 1
        agg["register_words"][len(register.strip("{}").split())] += 1
    for k, v in d["annotation_status"].items():
        agg[k][v] += 1
    freq.update(d["text"])
    frag = set()
    edges = {}
    groups = defaultdict(list)
    cols = defaultdict(set)
    titles = [None] * len(seq)
    circled = []
    for m in d["marks"]:
        ids = [gg[k]["reading_order"] for k in m["target_glyph_ids"]]
        if m["class"] == "circle":
            circled.extend(ids)
            if not m["bbox_xyxy"]:
                agg["circle_null_pages"][n] += 1
            agg["circle_size"].update(seq[i]["size_class"] for i in ids)
            continue
        assert m["class"] == "book-title-box"
        agg["title_size"].update(seq[i]["size_class"] for i in ids)
        key = m["source_overlay_id"]
        assert ids == list(range(min(ids), max(ids) + 1))
        for i in ids:
            assert titles[i] is None
            titles[i] = key
        frag.add((ids[0], ids[-1] + 1))
        edges[(ids[0], ids[-1] + 1)] = m["open_edges"]
        groups[key].append((ids[0], ids[-1] + 1))
        cols[key].add(m["column_id"])
    assert sorted(circled) == [i for i, g in enumerate(seq) if g["circled"]]
    spans = set()
    for k, parts in groups.items():
        (span,) = collapse(parts)
        spans.add(span)
    assert len(spans) == len(groups)
    for i, g in enumerate(seq):
        if g["size_class"] == "small":
            types["title"][g["text"], titles[i] is not None] += 1
        if not i or titles[i] is None or titles[i - 1] is None:
            continue
        a, b = seq[i - 1], g
        same = titles[i - 1] == titles[i]
        lane = grid[i - 1][0] == grid[i][0] and grid[i - 1][3] == grid[i][1]
        agg["adjacency"][str((same, lane))] += 1
        if lane and a["size_class"] == b["size_class"] == "small":
            pair = (a["text"], b["text"])
            types["boundary"][pair, not same] += 1
    large = sum(g["size_class"] == "large" for g in seq)
    # Read entire vertical lanes in descending horizontal center order.
    keys = [(g["column_id"], -(box[0] + box[2]), box[1]) for g, box in zip(seq, grid)]
    assert len(set(keys)) == len(seq)
    order = sorted(range(len(seq)), key=keys.__getitem__)
    exact = int(order == list(range(len(seq))))
    hits = sum(b == a + 1 for a, b in itertools.pairwise(order))
    agg["order_mixed" if 0 < large < len(seq) else "order_single"].update(
        {"pages": 1, "exact": exact, "hits": hits, "pairs": len(seq) - 1}
    )
    row = {
        "page": n,
        "group": group,
        "split": part,
        "tail": int(bool(tail["bbox_xyxy"])),
        "register": int(bool(register)),
        "large": large,
        "small": len(seq) - large,
        "columns": sum(c["class"] == "body-column" for c in d["columns"]),
        "runs": sum(r["class"] == "small-text-run" for r in d["regions"]),
        "large_regions": sum(r["class"] == "large-glyph-region" for r in d["regions"]),
        "blank": len(cc) - len(seq),
        "multi": sum(len(g["text"]) > 1 for g in seq),
        "circles": len(circled),
        "titles": len(groups),
        "pieces": len(frag),
        "split_titles": sum(len(x) > 1 for x in groups.values()),
        "cross": sum(len(x) > 1 for x in cols.values()),
        "mixed": int(0 < large < len(seq)),
        "joint": int(
            bool(large and large < len(seq) and circled and groups and register)
        ),
    }
    decoded = []
    prev = []
    for a, b in sorted(frag):
        if (
            decoded
            and decoded[-1][1] == a
            and "bottom" in prev
            and "top" in edges[a, b]
        ):
            decoded[-1] = (decoded[-1][0], b)
        else:
            decoded.append((a, b))
        prev = edges[a, b]
    row.update(order_exact=exact, order_hits=hits, pairs=len(seq) - 1)
    for mode, pred in [
        ("edges", set(decoded)),
        ("membership", set(collapse(frag))),
        ("pieces", frag),
        ("linked", spans),
    ]:
        row[mode + "_pred"] = len(pred)
        row[mode + "_tp"] = len(pred & spans)
        row[mode + "_exact"] = int(pred == spans)
    rows.append(row)
    if n in [312, 349, 362, 540]:
        hits = {
            "312": ["史記儒林傳", "唐韻韻會"],
            "349": ["\ue701", "增"],
            "362": ["書大禹謨三事正德利用後生"],
            "540": ["二十一"],
        }[str(n)]
        cases[n] = {"register": register, "source": d["source"]["source_image_path"]}
        for term in hits:
            start = d["text"].index(term)
            cases[n][term] = [
                {
                    "index": i,
                    "text": g["text"],
                    "box": boxes[i],
                    "column": g["column_id"],
                    "mark": titles[i],
                    "circle": g["circled"],
                }
                for i, g in enumerate(seq)
                if start <= g["text_span_cp"][0] < start + len(term)
            ]
for key in list(rows[0])[3:]:
    numbers[key] = sum(r[key] for r in rows)
    agg["pages"][key] = sum(bool(r[key]) for r in rows)
for mode in ["edges", "membership", "pieces", "linked"]:
    agg[mode] = metrics(
        numbers[mode + "_tp"], numbers[mode + "_pred"], numbers["titles"]
    )
    agg[mode]["exact_on_pages_with_titles"] = numbers[mode + "_exact"] - (
        len(rows) - agg["pages"]["titles"]
    )
for key, counts in types.items():
    keys = {k for k, c in counts}
    a, b = ("large", "small") if key == "size" else (True, False)
    both = [k for k in keys if counts[k, a] and counts[k, b]]
    agg[key + "_overlap"] = {
        "keys": len(keys),
        "both": len(both),
        "ambiguous_instances": sum(counts[k, a] + counts[k, b] for k in both),
        "majority_errors": sum(min(counts[k, a], counts[k, b]) for k in both),
        "instances": sum(counts.values()),
        "examples": sorted(
            [(counts[k, a], counts[k, b], k) for k in both], reverse=True
        )[:5],
    }


def csvfile(name, headers, data):
    with open(name, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(headers)
        w.writerows(data)


csvfile("pages.csv", rows[0].keys(), [r.values() for r in rows])
save("examples.json", cases)
unified = set().union(
    *(s for s, p in intervals("PropList.txt") if p == "Unified_Ideograph")
)
obs = set(map(ord, freq))
u = {}
for s, p in list(intervals("Blocks.txt")) + [(unified, "Total")]:
    if s & unified:
        u[p] = [len(obs & s & unified), len(s & unified)]
private = {
    n
    for n in obs
    if 0xE000 <= n <= 0xF8FF or 0xF0000 <= n <= 0xFFFFD or 0x100000 <= n <= 0x10FFFD
}
save(
    "audit.json",
    {
        "manifest_sha256": hashlib.sha256(
            (root / "manifest.json").read_bytes()
        ).hexdigest(),
        "pages": len(rows),
        "totals": numbers,
        "details": agg,
        "types": len(freq),
        "scalars": sum(freq.values()),
        "supplementary": len({n for n in obs if n > 65535}),
        "private": len(private),
        "private_uses": sum(freq[chr(n)] for n in private),
        "unicode17": u,
        "medians": {k: st.median(v) for k, v in widths.items()}
        | dict(zip(["width", "height"], map(st.median, zip(*scan_sizes)))),
    },
)
