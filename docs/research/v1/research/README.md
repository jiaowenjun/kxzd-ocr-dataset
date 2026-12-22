# KXZD paper replication files

The analysis uses the unmodified [KXZD v0.0.1 release](https://github.com/jiaowenjun/kxzd-dataset/releases/tag/v0.0.1). Unpack all ten archives together after checking their SHA-256 values. The release source repository has a verification script. The site directory must contain manifest.json, fonts, annotations and images. This package contains no scan collection, font files or editable transcriptions.

## Reproduce

Use Python 3.13 in a fresh environment. Run these commands from the directory containing this README. The scripts overwrite derived outputs in the current directory. Keep the distributed results in a separate copy for comparison.

```sh
python -m pip install -r requirements.txt
SITE=/absolute/path/to/unpacked/site
unset KX_ORIGINAL
python audit.py "$SITE"
python recognition.py "$SITE"
python templates.py "$SITE"
python rings.py "$SITE"
python metrics.py
```

For the original-image experiment, the source tree must have the directory and file names under source.source_image_path in the annotations. The originals are planned for a separate release. They are absent from v0.0.1. The image reader verifies original hashes and dimensions before use. Run the following from the same folder with an absolute SITE value.

```sh
export KX_ORIGINAL=/absolute/path/to/pages_original
mkdir -p original
(
  cd original
  python ../recognition.py "$SITE"
  python ../templates.py "$SITE"
  python ../rings.py "$SITE"
  python ../metrics.py
)
unset KX_ORIGINAL
python compare.py
```

## Files and interpretation

- audit.json stores corpus totals, code-point and outline coverage, error lists and the SHA-256 of the manifest and concatenated gzip streams in that order. The 16 by 24 grid admits the raised form on page 3466. Font outlines use nonzero contour count including composites. The coverage computation and actual rendering are separate checks.
- pages.csv defines the study split by scan directory. Each page has order recall numerators ending in _hit. The denominator is edges. Exact order is marked by _ok. The method called band restarts lanes at each full-width glyph.
- pua-locations.json maps private-use code points to [page number, glyph ID, size class] records. Follow the glyph's cell_id in the page JSON for the location. This is an occurrence index only. It does not assign standardized character identities.
- recognition.json and recognition-pages.csv give counts from size-specific single-code-point centroid recognition. Each two-element group reports [number of queries, number correct]. The central sampling grid uses pixel centers and OpenCV bilinear remapping. OpenCV builds and floating-point backends may change some near ties. This run uses OpenCV 4.12.0.88 and NumPy 2.2.6.
- template-results.csv uses zero-based page-local glyph indices, decimal code points for label, large and song, and binary top-five hits. In templates.json the vector is [queries, large correct, large top-five correct, Song correct, Song top-five correct, large-only correct, Song-only correct]. Here new means unseen in single-code-point large training glyphs. All template scores use the two families' intersection. Both banks were subset using the entire edition.
- paired.json gives the two fonts' top-1 agreement in large then Song order, the difference and the page bootstrap interval in percentage points. The seed is 312 with groups sampled in the order in metrics.py. ring-results.csv records a post-hoc mask with the reference circle flag.
- The original subfolder has the same outputs for the high-resolution JPEGs. views.json uses 10,000 resamples of contributing pages with seed 6772 to compare original with preview. No images are required to run compare.py on distributed predictions.
- The body of the Chinese review is in review.md. Its tables and figure references are interpreted by review.py. The renderer uses macOS Songti SC, Heiti SC and Arial. It reads ../paper/references.tex and ../paper/figures, supplied separately in the TeX source archive. The figures use the release previews. To rebuild them run `python figures.py "$SITE" ../paper/figures` with macOS Arial or specify LABEL_NORMAL and LABEL_BOLD as paths to two TrueType fonts. The scan diagrams are generated examples, independent of the browser UI.
