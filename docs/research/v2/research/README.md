# Reproducing KXZD paper v2

Run `python check.py` from this directory. The standard library suffices to reconstruct the headline numbers from the included per-page counts. The numbers measure agreement with the public records. The score of 100% is a check of stored open ends against stored groups. It does not evaluate a learned detector.

## Inputs for a fresh run

Use Python 3.13 and install the pinned packages with `python -m pip install -r requirements.txt`. Run from a copy of this folder because the scripts replace the derived CSV and JSON files. Keep Python assertions enabled.

- Unpack the web and annotations archives from the [GitHub release](https://github.com/jiaowenjun/kxzd-dataset/releases/tag/v0.0.1) together. Set SITE to the folder containing manifest.json, annotations and fonts.
- The [fixed Hugging Face revision](https://huggingface.co/datasets/jiaowenjun/kxzd/tree/f83e183c8ee1360be79618ed5f54e80218adfb8c) contains 75 archives. Set ARCHIVES to their directory. Unpack them into HD, which should then contain images/original/003/kwyd-00312.jpg. Local master images at source.source_image_path under HD are also supported. The full image experiment uses the originals. The scan collection is distributed separately.
- Set UCD to the directory containing [PropList.txt](https://www.unicode.org/Public/17.0.0/ucd/PropList.txt) and [Blocks.txt](https://www.unicode.org/Public/17.0.0/ucd/Blocks.txt) from Unicode 17.0.0. Set CACHE to a new empty directory for the JPEG profiles. Reusing CACHE skips extraction, so only reuse it with identical inputs and software.
- Verify package checksums at the release sites before unpacking. No model weights, network services or GPU are needed for the computations.

```sh
python release.py "$SITE" "$ARCHIVES"
python audit.py "$SITE" "$UCD"
VECLIB_MAXIMUM_THREADS=2 OPENBLAS_NUM_THREADS=2 python visual.py "$SITE" "$HD" "$CACHE"
python check.py
python figures.py "$SITE" figures-en "$HD"
python figures.py "$SITE" figures-zh "$HD" zh
```

The two figure commands default to macOS Arial, Arial Bold and STHeiti Medium for labels. Set LABEL_NORMAL, LABEL_BOLD and LABEL_ZH to replacement font paths on other systems. The reset characters use the release web fonts. Images are already embedded in both source bundles. The separate snapshot.py comparison takes SITE and a working directory of kwyd-*.json records. It documents unpublished additions and is unnecessary for the paper results.

## Result map

| Files | Interpretation |
|---|---|
| release.json | Byte equality of released JSON and decompressed preview annotations, plus SHA-256 checks of each JPEG against the manifest. |
| audit.json, pages.csv | Tables 2, 3 and 5. Each row is a half-leaf. Use rows with titles greater than zero for exact-page rates. The edges condition uses open ends without overlay IDs. The linked condition retains the actual group IDs as a control. |
| examples.json | Scan addresses and per-occurrence boxes for the two grouping examples, the editorial cases and the stacked numeral. Indices are zero-based. The raised form on scan 3466 is read directly by figures.py. |
| predictions.csv, probe.json | Table 4. Each row contains counts for a page and input condition. Only pages with small type contribute. The test split has 473 scans and 467 such pages. The difference interval for context_image is relative to context, and that for both is relative to text. Proportions are stored on the unit scale. |
| snapshot.json | Labels added in the working snapshot, outside the released denominator. |
| evidence.md, sources.tex | Source checks, links and references for the Chinese review. |

The training sample consists of 339,711 small cells including 85,537 positives. The same cells feed every baseline. The single-character score uses a smoothed frequency lookup. Context features use only adjacent small glyph strings within the page. Both combined models have access to the released transcription. Image-only refers to the grayscale profile with supplied cell locations. The 2,000 paired bootstrap draws use the same page indices in both conditions. These intervals describe page sampling within a single test volume, with fixed fitted models.

No official split or independent gold accuracy is claimed. Deriving projections from the same labels checks consistency, and an evaluation using inferred text or boxes may give different results.
