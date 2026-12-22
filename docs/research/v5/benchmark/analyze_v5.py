"""Additional analyses for the KXZD v5 benchmark.

This script consumes the frozen v4 predictions and labels.  It does not train a
new model and it never uses test labels to select a checkpoint.  The outputs
make explicit which numbers are logical-grid results, physical-box results,
and page-level distribution diagnostics.
"""
from __future__ import annotations

import csv
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import binomtest, spearmanr, wilcoxon

from common import ROOT, R, dump, groups, label, load, reference, rows, table


def write_csv(path: Path, records: list[dict]) -> None:
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def candidate_breakdown() -> dict:
    # Keep this definition in sync with common.GRID and prepare.py.
    from common import GRID

    counts = Counter()
    by_column = Counter()
    for x, y, right, bottom in GRID:
        width = right - x
        if width == 2:
            kind = "full_width_large"
        elif width == 1 and float(x).is_integer():
            kind = "half_width_aligned_small"
        elif width == 1:
            kind = "half_width_centered_small"
        else:
            kind = "other"
        counts[kind] += 1
        by_column[int((16 - right) // 2)] += 1
    result = {
        "total": len(GRID),
        "by_type": dict(counts),
        "by_logical_column": dict(sorted(by_column.items())),
        "rules": {
            "columns": 8,
            "small_rows": 24,
            "small_columns_per_band": 2,
            "large_height_in_small_rows": 2,
        },
    }
    dump("candidate-breakdown.json", result)
    return result


def train_frequency() -> set[str]:
    # prepare.py freezes the 1,024 most frequent training strings as vocab.json.
    # Reusing that frozen artifact avoids rereading thousands of label files and
    # makes the rarity feature exactly reproducible from the benchmark package.
    vocab = load(R / "vocab.json")
    return set(vocab)


def page_features(row: dict, freq: Counter) -> dict:
    d = label(row)
    glyphs = d["glyphs"]
    body = "".join(g["text"] for g in glyphs)
    small = sum(1 for g in glyphs if g["size_class"] == "small")
    scalar_count = len(body)
    rare = sum(1 for ch in body if ch not in freq)
    frame = d["frame_annotation"]["bbox_xyxy"]
    area = max(1, (frame[2] - frame[0]) * (frame[3] - frame[1]))
    gs = groups(d)
    group_lengths = [len(g) for g in gs]
    return {
        "page": row["page"],
        "collection": row["collection"],
        "scalar_count": scalar_count,
        "glyph_count": len(glyphs),
        "scalar_density_per_mpx": scalar_count / area * 1_000_000,
        "small_ratio": small / max(1, len(glyphs)),
        "rare_scalar_ratio": rare / max(1, scalar_count),
        "frame_group_count": len(gs),
        "frame_group_complexity": sum(group_lengths) / max(1, len(gs)),
        "multi_scalar_cell_ratio": sum(len(g["text"]) > 1 for g in glyphs) / max(1, len(glyphs)),
    }


def distribution_analysis() -> dict:
    freq = train_frequency()
    split = {r["page"]: r for r in rows("split.csv")}
    metric_tables = {seed: {r["page"]: r for r in rows(f"pages{seed}.csv")} for seed in (17, 29)}
    records = []
    for page in sorted(metric_tables[17], key=lambda x: int(x)):
        feature = page_features(split[page], freq)
        for seed in (17, 29):
            m = metric_tables[seed][page]
            f1 = 2 * float(m["joint_tp"]) / max(1, float(m["joint_ref"]) + float(m["joint_pred"]))
            cer = float(m["edits"]) / max(1, float(m["length"]))
            records.append({**feature, "seed": seed, "joint_f1": f1, "cer": cer})
    write_csv(R / "distribution.csv", records)

    correlations = {}
    for seed in (17, 29):
        subset = [r for r in records if r["seed"] == seed]
        correlations[str(seed)] = {}
        for feature in ("scalar_density_per_mpx", "small_ratio", "rare_scalar_ratio", "frame_group_complexity", "multi_scalar_cell_ratio"):
            x = [r[feature] for r in subset]
            for metric in ("cer", "joint_f1"):
                y = [r[metric] for r in subset]
                rho, p = spearmanr(x, y)
                correlations[str(seed)][f"{feature}_vs_{metric}"] = {"rho": float(rho), "p": float(p), "n": len(x)}
    summary = {
        "definition": {
            "rare_scalar_ratio": "share of body scalars outside the frozen top-1,024 training vocabulary",
            "scalar_density_per_mpx": "body scalars per million pixels inside the annotated frame",
            "frame_group_complexity": "mean target glyphs per visible frame group",
            "metrics": "page CER and joint text plus logical-slot F1 from the existing two independent runs",
        },
        "correlations": correlations,
        "pages": len(metric_tables[17]),
    }
    dump("distribution.json", summary)
    return summary


def bootstrap_page_mean(values: list[float], iterations: int = 5000) -> list[float]:
    rng = np.random.default_rng(1729)
    x = np.asarray(values, dtype=float)
    samples = rng.integers(0, len(x), size=(iterations, len(x)))
    means = x[samples].mean(axis=1)
    return [float(np.quantile(means, .025)), float(np.quantile(means, .975))]


def font_statistics() -> dict:
    records = []
    with (R / "fonts.csv").open() as f:
        for row in csv.DictReader(f):
            row["base"] = float(row["base"])
            row["edition"] = float(row["edition"])
            row["delta"] = row["edition"] - row["base"]
            records.append(row)
    base = [r["base"] for r in records]
    edition = [r["edition"] for r in records]
    delta = [r["delta"] for r in records]
    pages = defaultdict(list)
    for r in records:
        pages[r["page"]].append(r["delta"])
    page_delta = [statistics.mean(v) for v in pages.values()]
    try:
        w = wilcoxon(edition, base, alternative="greater", zero_method="wilcox")
        wilcoxon_result = {"statistic": float(w.statistic), "p": float(w.pvalue)}
    except ValueError:
        wilcoxon_result = {"statistic": None, "p": None}
    positives = sum(v > 0 for v in delta)
    sign = binomtest(positives, len(delta), .5, alternative="greater")
    result = {
        "pairs": len(records),
        "pages": len(pages),
        "base_mean": statistics.mean(base),
        "edition_mean": statistics.mean(edition),
        "paired_delta_mean": statistics.mean(delta),
        "paired_delta_median": statistics.median(delta),
        "paired_delta_page_mean": statistics.mean(page_delta),
        "paired_delta_page_bootstrap95": bootstrap_page_mean(page_delta),
        "delta_min": min(delta),
        "delta_max": max(delta),
        "positive_pairs": positives,
        "wilcoxon_greater": wilcoxon_result,
        "sign_test_greater": {"successes": positives, "n": len(delta), "p": float(sign.pvalue)},
        "interpretation": "foreground-shape similarity after shared crop and resize, not font quality",
        "sampling": "unframed single-scalar small cells from 143 test pages",
    }
    dump("font-stats.json", result)
    return result


if __name__ == "__main__":
    cb = candidate_breakdown()
    dist = distribution_analysis()
    fonts = font_statistics()
    print(json.dumps({"candidate_breakdown": cb, "distribution": dist, "font_stats": fonts}, ensure_ascii=False, indent=2))
