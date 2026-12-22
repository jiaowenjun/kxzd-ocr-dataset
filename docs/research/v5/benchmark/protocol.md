# KXZD v5 Benchmark Protocol

## Research question

Can a page-linked annotation support evaluation of logical composition and physical placement as separate reconstruction targets? The protocol therefore reports image alignment, editable composition and text reconstruction separately.

## Split and panel

The first ten collections, Zi through You, provide 5,421 training pages. Xu provides 602 validation pages. Hai and the supplement provide 473 and 327 test pages. This is collection-level generalization within the Wuyingdian source. It is not cross-edition generalization.

The image panel is a fixed page-hash sample of 400 training pages, 48 validation pages and 80 pages from each test collection. The larger 5,421-page training inventory remains available, but the released CNN run uses the 400-page panel. This distinction is reported explicitly and is not treated as a full-data training result.

## Two-stage reconstruction

1. **Logical layout.** The reference `.gj` text is interpreted with the Wuyingdian rules. A page has eight large columns. Each column has twelve large cells or two small rows of twelve cells. Large cells occupy two small-cell heights. Small runs are divided into two subcolumns according to the available capacity. Explicit blanks, circles, framed spans, raised characters and forced column breaks remain linked to their source ranges.
2. **Physical calibration.** The scan-side projection locates the inner frame. The predicted rendering is scaled to the observed frame and mapped through the frame coordinate system. The calibrated quadrilateral grid supplies physical boxes for character candidates. `scan-grid.ts` supports the same mapping for non-rectangular scan frames.
3. **Scoring.** Logical slots, reading order, marks and frame groups are scored on the editable representation. Pixel boxes and frame edges are scored separately. Text is scored only together with the slot it occupies for the joint metric.

The current baseline follows this order. It is a diagnostic baseline, not a new reconstruction method. Its main value is to expose the gap between logical grid agreement and physical localization.

## Candidate inventory

The code in `common.py` and `prepare.py` generates 760 candidate slots, 95 per logical large column. The exact inventory is 384 aligned half-width small candidates, 192 centered half-width small candidates and 184 full-width large candidates. The inventory is a strong prior. Logical-slot F1 is therefore not a substitute for pixel-box F1.

## OCR and geometry

The 800-page body OCR number is a retrospective evaluation of a fixed cache. It is recalculated by Unicode-scalar Levenshtein distance after whitespace removal, with rejected pages retained as empty output. Fold text is scored separately on 72 pages with a provided fold region. Neither channel is merged into the CNN reconstruction score.

Frame projection is compared with four human-derived edge rules on 411 pages and with exported annotation frames on the 160-page held-out panel. These pages were part of the annotation workflow. The comparisons measure locator agreement with available evidence and do not estimate residual annotation error.

## Fonts

The font sample contains up to ten unframed, single-scalar small cells per test page. The same scan crop is compared with base Song and Wuyingdian small fonts after shared Otsu binarization, foreground crop and 64 by 64 resize. We report paired deltas, median, page-bootstrap confidence interval and paired tests. The target is foreground-shape similarity under this preprocessing, not a general font-quality score.

## Distribution analysis

For every test page, we compute scalar density inside the frame, small-glyph ratio, the share of scalars outside the frozen top-1,024 training vocabulary, mean glyphs per frame group and multi-scalar-cell ratio. Spearman correlations with page CER and joint text-and-slot F1 are exploratory. They are reported separately for seeds 17 and 29, with `n=160` pages per run.

## Quality review boundary

One annotator prepared the page and a second reviewer checked text, layout, machine-proposed frames and grids before first-pass acceptance. Later `.gj` changes and commits record further human review. This is not two independent blind transcripts. The 411 pages with four human-verified frame edges are a separate geometric evidence tier. The planned 119-page reannotation sample has no measured second-pass error rate in this release.
