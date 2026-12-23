"""Page and character cluster bootstrap for the foreground-shape sample."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

FROZEN_RESULTS = Path(__file__).resolve().parents[1] / "results"
OUT = Path(__file__).resolve().parents[1] / "results"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    with (FROZEN_RESULTS / "fonts.csv").open() as f:
        rows = list(csv.DictReader(f))
    page = np.asarray([r["page"] for r in rows])
    char = np.asarray([r["text"] for r in rows])
    delta = np.asarray([float(r["edition"]) - float(r["base"]) for r in rows])
    pages = sorted(set(page))
    chars = sorted(set(char))
    assert all(0x4E00 <= ord(c) <= 0x9FFF for c in chars)
    page_mean = np.asarray([delta[page == p].mean() for p in pages])
    char_mean = np.asarray([delta[char == c].mean() for c in chars])

    rng = np.random.default_rng(20261223)
    iterations = 10000
    page_only = rng.integers(len(pages), size=(iterations, len(pages)))
    page_ci_samples = page_mean[page_only].mean(axis=1)
    char_only = rng.integers(len(chars), size=(iterations, len(chars)))
    char_ci_samples = char_mean[char_only].mean(axis=1)

    page_index = {p: i for i, p in enumerate(pages)}
    char_index = {c: i for i, c in enumerate(chars)}
    pidx = np.asarray([page_index[p] for p in page])
    cidx = np.asarray([char_index[c] for c in char])
    twoway = np.empty(iterations, dtype=float)
    # Two-way pigeonhole bootstrap. Each pair receives the product of its page
    # and character multiplicities in an independently resampled panel.
    for i in range(iterations):
        pc = np.bincount(rng.integers(len(pages), size=len(pages)), minlength=len(pages))
        cc = np.bincount(rng.integers(len(chars), size=len(chars)), minlength=len(chars))
        weight = pc[pidx] * cc[cidx]
        twoway[i] = np.dot(weight, delta) / weight.sum() if weight.sum() else np.mean(delta)

    result = {
        "pairs": len(rows),
        "pages": len(pages),
        "distinct_characters": len(chars),
        "distinct_character_range": [f"U+{min(map(ord, chars)):04X}", f"U+{max(map(ord, chars)):04X}"],
        "mean_paired_delta": float(delta.mean()),
        "median_paired_delta": float(np.median(delta)),
        "positive_pairs": int((delta > 0).sum()),
        "page_cluster_bootstrap_95": [float(x) for x in np.quantile(page_ci_samples, [.025, .975])],
        "character_cluster_bootstrap_95": [float(x) for x in np.quantile(char_ci_samples, [.025, .975])],
        "two_way_page_character_bootstrap_95": [float(x) for x in np.quantile(twoway, [.025, .975])],
        "bootstrap_replicates": iterations,
        "method": "independent resampling of page and character clusters with multiplicative pair weights",
        "interpretation": "foreground-shape similarity under the fixed scan crop, Otsu threshold, foreground crop and 64x64 resize pipeline",
        "scope": "sample is limited to unframed single-scalar small cells in the basic CJK block",
    }
    (OUT / "font-cluster-stats.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
