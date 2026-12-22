> FICTIONAL WORKING DRAFT. All performance values in Section 7 are invented placeholders. Do not cite.

# KXZD: A Page-Linked Dataset for Reconstructing the Wuyingdian Kangxi Dictionary

Jiao Wenjun

## Abstract
Readers checking a revised quotation need to recover both its printed wording and the frame that separates it from its source title. KXZD links 6,824 half-leaves to ordered occurrences, cells, type sizes, visual groups and edition fonts. We distinguish editable composition, image alignment and glyph appearance and design a collection-held-out evaluation.

## 1 Introduction
Under 事, the attribution and the quotation touch. Removing the border can conceal where a correction begins. The legible ruling, frequent commentary and unusual headwords make this imperial edition a useful source for joint recognition and textual criticism.

## 2 Related work
SCUT-CAB describes page regions, HisDoc1B supplies ordered text at scale, and work on imperial editions measures line order. Here a reader can follow a single framed sequence across a line break and inspect the corresponding cells. TEI facsimile links offer a way to share those addresses.

## 3 Representation
Each page record identifies a scanned half-leaf when available. Body and fold have separate channels. Every occupied cell corresponds to one occurrence with a possibly multi-scalar span. Empty cells keep space. Page-local groups bind one or more visible frame fragments, leaving bibliographical identification open.

## 4 Quality
A second person approves each first-pass transcript. Later source commits document human revision. The inventory includes 6,823 approved pages and one draft. The 411 pages with human frame lines provide a geometric check. Cell coordinates remain proposals and independent double annotation is outstanding.

## 5 Statistics
There are 2,246,624 occurrences, 2,248,370 scalars and 54,243 explicit blanks. Counting 238,049 fragments as independent sources would obscure the 219,032 recorded groups.

## 6 Characters and fonts
The body covers 48,656 Unicode 18 unified ideographs. Each of the 189 private values needs a font version and a witness. Comparison with scan crops distinguishes display support from resemblance.

## 7 Benchmark and collation
**Invented example only.** Suppose body CER is 18.88%, frame IoU 0.9555, cell recall 81.11%, exact group F1 0.6333 and order correlation 0.9777. Compare a scan, a reference reconstruction, an automatic reconstruction and an error map. Replace the entire performance paragraph after measurement.

On page 362 the border encloses 書大禹謨 before 三事正德利用後生. An online editor explicitly substitutes 六府三事允治. Link this revision to the old span. On page 349 a component description points to one cell under 乑 and can be indexed separately.

## 8 Availability and limitations
The snapshot is v0.0.2. Rights remain to be verified for scans, annotations and fonts. Holding out collections within one impression does not establish transfer to another edition.

## 9 Conclusion
A stable occurrence address keeps an editorial change distinct from a recognition error and preserves the layout needed to check both.
