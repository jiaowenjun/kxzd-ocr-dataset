# Reproducing the v6 tables

The resource tag is [v0.0.3](https://github.com/jiaowenjun/kxzd-ocr-dataset/tree/v0.0.3) at e8de1cb7f4e1ee7eb3da59bfca0b11f091d21f77. Use the checkout containing v6 for the research scripts. The older tag alone predates this analysis. Under data/ the changes since v0.0.2 affect the collection manifests and label coverage files. The scans and individual annotation JSON are unchanged. The scores below rescore saved runs without any training or checkpoint changes.

## Inputs and commands

Run from docs/research/v6 in the complete repository. Keep the adjacent v3 and v5 directories. Use a mounted work volume for scratch files. The example UCD path is a local cache, not a required project file. The checks below used Python 3.13.11, NumPy 2.5.5, SciPy 1.18.1 and OpenCV 5.1.0. No GPU is required for rescoring. The [Unicode 18.0.0 UCD](https://www.unicode.org/Public/18.0.0/ucd/) directory must contain PropList.txt and Blocks.txt. The script checks their digests against the [frozen UCD metadata](../../v3/research/summary.json). GUJI is optional and enables checking the original source file with Git.

```sh
set -eu
df -h /Volumes/GujiOCR-Work
test -f /Volumes/GujiOCR-Work/.guji-ocr-work-volume
export TMPDIR="$(mktemp -d /Volumes/GujiOCR-Work/tmp/kxzd-v6.XXXXXXXX)"
export TMP="$TMPDIR" TEMP="$TMPDIR" XDG_CACHE_HOME="$TMPDIR/cache"
export PYTHONDONTWRITEBYTECODE=1
Q=/Volumes/GujiOCR-Work/var/venvs/scan-grid/bin/python
export GUJI=/Users/jwj/workspace/kxzd/guji-ocr
UCD=/Volumes/GujiOCR-Work/kxzd-ocr-dataset/tmp/paper-v3.l4GcVh0P/ucd18
shasum -a 256 -c benchmark/inputs.sha256
"$Q" benchmark/release_audit.py "$UCD"
"$Q" benchmark/review_audit.py
"$Q" benchmark/font_cluster.py
"$Q" benchmark/build_case_bundle.py
"$Q" benchmark/plan_blind_sample.py
"$Q" ../v5/benchmark/verify.py
```

On another machine set Q, UCD and the scratch volume to equivalent paths, and unset GUJI if the source checkout is unavailable. The example paths reproduce the authors' local setup. Do not disable Python assertions. Outputs go to [results](../results). The source of the online reading is cited separately in [case-362.json](../results/case-362.json). The script reproduces the index from that cited reading and the scan annotation, without depending on live internet content.

| Manuscript | Inputs | Output |
| --- | --- | --- |
| Tables 1 and 3, review status | Catalog, manifests, coverage, annotations, image paths and Unicode files | [release-audit.json](../results/release-audit.json) |
| Table 2 | [frames.csv](../../v5/results/frames.csv), one row per panel or verified page | [review-audit.json](../results/review-audit.json) under frame_error_quantiles |
| Tables 4–7 | [split.csv](../../v5/results/split.csv), frames.csv, vocab.json, out17.npz, out29.npz, pages17.csv, pages29.csv and annotations | [Detailed counts](../results/review-audit-pages.csv), [strata and controls](../results/review-audit.json), [original per-collection scores](../../v5/results/reconstruction.json) |
| Section 7 | [fonts.csv](../../v5/results/fonts.csv) | [Clustered estimates](../results/font-cluster-stats.json) |
| Section 9 | Page JSON, three images checked by SHA-256, [private register](../../v5/results/pua.json), optional guji-ocr checkout | [Groups](../results/case-312.json), [PUA](../results/case-349-pua.json), [retrieval](../results/case-362.json), [excerpt](../results/minimal-page-362.json) |
| Future audit | Review status, frozen pages | [Design weights](../results/audit-design.csv), [image list](../results/audit-images.csv). Neither contains new human labels. |

## Split and target definitions

The split SHA-256 is `93d7f0f62f111ba4f273afe074e9a802b372f114b3bcac60d3d39f49fba09fd3`. The [split generator](../../v5/benchmark/split.py) sorts each collection by SHA-256 of the UTF-8 string kx4- followed by the unpadded page number. Keep 40 pages from each of Zi through You, 48 from Xu and 80 each from Hai and the Supplement. The split file order determines how to reshape the two outputs. Each test page has 760 candidates, with six role probabilities and a predicted string class per candidate. [Preparation](../../v5/benchmark/prepare.py) counts training-panel occurrence strings only. [Training](../../v5/benchmark/train.py) uses validation for selection. [Decoding](../../v5/benchmark/evaluate.py) suppresses overlaps and restores reading order. Two runs cannot establish seed stability.

- **Slots.** Compare occupied page-local grid rectangles by exact equality. A fixed predictor uses positions occupied on more than 200 of the 400 training pages. Pool TP, reference and prediction counts across pages before computing F1. The per-page exact diagnostic requires equality of occupied sets only.
- **Frame and boxes.** Compute frame IoU and mean absolute left, top, right and bottom error per page. The 411 verified edge sets and 160 panel pages are disjoint. Free matching sorts candidate pairs at IoU at least 0.50 by descending (IoU, reference index, prediction index) within page, then accepts unused pairs. The primary page-link score compares only identical logical addresses at that threshold. The stricter recall adds exact text. All reference boxes are exported cell rectangles. Replacing the predicted frame with the test rectangle or bilinearly mapping the four grid corners through the test quadrilateral is a diagnostic using privileged coordinates.
- **Structure.** Group targets share a source overlay ID and are sorted in reading order. Score the entire tuple, its first and last addresses tagged by role, or the ordered adjacent pairs crossing a large-column boundary. Column index is floor((16 − right)/2). False negatives and positives are counted separately, including zero-error pages. Quantiles use linear interpolation. A split group may generate both error types. Page-level density is the number of body scalars per million pixels of the stored frame rectangle. Compute Spearman correlation with page CER within each collection and pooled.
- **Text.** Use exact occurrence strings, without simplification, variant folding or PUA substitution. Decode unknown as one U+25A1. Concatenate nonblank strings in reading order and sum scalar Levenshtein distances over pages, dividing by summed reference length. Multi-scalar cells enter once in occurrence metrics and with all scalars in CER. Within each size and vocabulary stratum, report matched slots / references, exact text at those slots / matched slots, and exact text at those slots / references. The [retrospective cache](../../v5/results/summary.json) retains rejected pages as empty outputs and has uncertain exposure.
- **Fonts.** Mean paired change is edition Dice minus base Dice. The two-way interval resamples page and character clusters independently, weights each observed pair by the product of multiplicities and takes percentiles over 10,000 replicates (seed 20261223). Auxiliary single-axis intervals average the corresponding cluster means. The sample excludes extension blocks and PUA. The comparison cannot eliminate overlap with the scans used for font construction.

The [independent audit plan](quality-audit-protocol.md) describes the remaining human work. No output from these commands estimates residual human annotation error.
