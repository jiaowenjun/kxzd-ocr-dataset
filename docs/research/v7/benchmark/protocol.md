# Reproducing the v7 tables and case files

KXZD v0.0.3 is identified by the annotated GitHub tag at commit `e8de1cb7f4e1ee7eb3da59bfca0b11f091d21f77`. The benchmark retains the v0.0.2 image panel and two saved model runs. This v7 directory contains the analysis scripts, inputs, checkpoints, logs, predictions and derived audit files. It has not been pushed to the public repository, so its local SHA-256 manifests identify the files used here but do not provide an existing public revision. No new model training was performed for this draft.

The Hugging Face snapshot observed on 23 December 2026 was public and ungated at revision `4dae32bd25b31b48358d4e02d79c4555c501f14a`, listing 7,658 JPG, 6,837 JSON and seven TTF files. Public access does not establish reuse rights. GitHub tag v0.0.3 does not contain scan JPG bytes. ModelScope is listed by the project, but its file-level availability was not checked for this draft.

## Inputs and commands

Run from `docs/research/v7` in the complete data repository. The scripts use the adjacent dataset files. The frozen panel, predictions, training logs and checkpoints needed for the reported analysis are included under `results/`. The optional UCD directory must contain Unicode 18.0.0 `PropList.txt` and `Blocks.txt`, whose hashes are compared with `results/ucd-metadata.json`. Set `GUJI` only if the pinned source-text check should also run.

Use the mounted work disk for every temporary file and cache. The local environment used Python 3.13.11, NumPy 2.5.5, SciPy 1.18.1 and OpenCV 5.1.0. A compatible Python environment can be selected through `Q`.

```sh
set -eu
WORK=/Volumes/GujiOCR-Work/kxzd-dataset
df -h "$WORK"
test -d "$WORK/tmp"
export TMPDIR="$(mktemp -d "$WORK/tmp/kxzd-v7.XXXXXXXX")"
export TMP="$TMPDIR" TEMP="$TMPDIR" XDG_CACHE_HOME="$TMPDIR/cache"
mkdir -p "$TMPDIR/cache"
export PYTHONDONTWRITEBYTECODE=1
Q=${Q:-/Volumes/GujiOCR-Work/var/venvs/scan-grid/bin/python}
UCD=${UCD:-/Volumes/GujiOCR-Work/kxzd-dataset/tmp/paper-v3.l4GcVh0P/ucd18}
shasum -a 256 -c benchmark/inputs.sha256
"$Q" benchmark/release_audit.py "$UCD"
"$Q" benchmark/review_audit.py
"$Q" benchmark/font_cluster.py
"$Q" benchmark/build_case_bundle.py
"$Q" benchmark/plan_blind_sample.py
```

If the local UCD cache or `guji-ocr` checkout is unavailable, set `UCD` to an equivalent Unicode 18.0.0 directory and unset `GUJI`. The optional source check verifies the pinned source blob for page 362. Do not disable Python assertions. Derived outputs are written to `results/`. The commands do not create human audit labels or estimate residual annotation error.

## Mapping from analyses to files

| Manuscript content | Frozen inputs | Output or evidence |
| --- | --- | --- |
| Tables 1 and 3, coverage and character status | Dataset catalog, manifests, coverage JSON, page annotations, Unicode data | [Release audit](../results/release-audit.json) and [UCD metadata](../results/ucd-metadata.json) |
| Table 2, frame error quantiles | [frames.csv](../results/frames.csv) with panel and verified-page records | `frame_error_quantiles` in [review-audit.json](../results/review-audit.json) |
| Tables 4–7, CNN and structure | [split](../results/split.csv), frames, vocabulary, predictions, per-seed page records and annotations | [Page counts](../results/review-audit-pages.csv), [audit summary](../results/review-audit.json), and frozen model files |
| Section 7, font comparison | [fonts.csv](../results/fonts.csv) | [Clustered estimates](../results/font-cluster-stats.json) |
| Section 9, page cases | Page annotations, three source images, PUA register and optional GUJI checkout | [Page 312](../results/case-312.json), [page 349](../results/case-349-pua.json), [page 362](../results/case-362.json), [minimal example](../results/minimal-page-362.json) |
| Planned independent audit | Split, review status and frozen page IDs | [Sampling design](../results/audit-design.csv) and [image-only list](../results/audit-images.csv). Neither is an audit outcome. |

## Split and target definitions

The split SHA-256 is `93d7f0f62f111ba4f273afe074e9a802b372f114b3bcac60d3d39f49fba09fd3`. The local [split generator](split.py) sorts each collection by SHA-256 of the UTF-8 string `kx4-` followed by the unpadded page number. It keeps 40 pages from each collection Zi through You, 48 from Xu and 80 each from Hai and the Supplement. Each test page has 760 candidates, six role probabilities and one predicted string class per candidate. [Preparation](prepare.py) counts strings only from the 400-page training panel. [Training](train.py) selects checkpoints using validation data. [Decoding](evaluate.py) suppresses overlapping candidates and restores reading order. Two runs do not establish seed stability.

- **Slots.** Compare occupied page-local grid rectangles by exact equality. The fixed predictor uses positions occupied on more than 200 of the 400 training pages. Pool true positives, reference counts and prediction counts over pages before computing F1. The per-page exact diagnostic compares occupied sets only.
- **Frame and boxes.** Compute frame IoU and mean absolute left, top, right and bottom error per page. The 411 pages with verified edge sets and 160 panel pages are disjoint. Free spatial matching sorts all box pairs at IoU at least 0.50 by decreasing IoU, then accepts unused pairs. The primary page-link score requires identical logical addresses and the same threshold. Joint recall also requires exact text. All reference boxes are exported cell rectangles. Replacing the predicted frame with the test rectangle or mapping grid corners through the test quadrilateral is a diagnostic that uses privileged reference geometry.
- **Structure.** Group targets share a source overlay ID and are sorted in reading order. Score the entire ordered tuple, its start and end addresses with endpoint roles, and adjacent cross-column pairs. False negatives and positives are counted separately, including pages with zero errors. A split group may produce both types of error. Quantiles use linear interpolation. Page-level density is body scalars per million pixels of the stored frame rectangle. Spearman correlation with page CER is computed by collection and pooled.
- **Text.** Use exact occurrence strings without simplification, variant folding or PUA substitution. Decode unknown as one U+25A1. Concatenate nonblank strings in reading order and sum scalar Levenshtein distances over pages, divided by the summed reference length. Multi-scalar cells count once in occurrence metrics and contribute all scalars to CER. For each size and vocabulary stratum, report matched slots divided by references, exact text at matched slots divided by matched slots, and exact text at matched slots divided by references. The [retrospective cache](../results/summary.json) retains 53 rejected pages as empty outputs and has uncertain exposure. It is reported as a historical diagnostic, not as a held-out comparison with the CNN.
- **Fonts.** The mean paired change is edition Dice minus base Dice. The two-way interval independently resamples page and character clusters and weights each observed pair by the product of both multiplicities, using 10,000 draws. The sample excludes extension blocks and PUA. It cannot eliminate overlap with scans used for font production.

The [independent audit plan](quality-audit-protocol.md) describes the remaining human work. No output from these commands estimates residual human annotation error.
