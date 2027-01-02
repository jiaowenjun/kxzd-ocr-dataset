import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import gj_updates


class RevisionTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.gold = root / "gold"
        self.repo = root / "repo"
        self.folder = self.repo / "data/卯集"
        (self.gold / "annotations").mkdir(parents=True)
        (self.folder / "labels/annotations").mkdir(parents=True)
        self.gj = self.gold / "annotations/2051.gj"
        self.gj.write_bytes("@2051\n 積粟\n".encode())
        self.image = dict(path="images/04_001.jpg", width=10, height=20, sha256="a"*64)
        self.page = dict(page=2051, page_id="kwyd-02051", image=self.image)
        self.write(self.repo / "data/catalog.json", {"collections": [{"name": "卯集"}]})
        self.write(self.folder / "manifest.json", {"pages": [self.page]})
        self.write(self.folder / "labels/coverage.json", {"pages": []})
        self.label = self.folder / "labels/annotations/kwyd-02051.json"
        self.doc = dict(page_id="kwyd-02051", source={"source_page": 2051},
                        image=dict(self.image), provenance={"source_text_sha256": "b"*64})
        self.write(self.label, self.doc)

    def write(self, path, obj):
        path.write_text(json.dumps(obj), encoding="utf8")

    def test_digest_covers_original_bytes_including_spaces(self):
        self.assertEqual(list(gj_updates.stale_pages(self.repo, self.gold)), [2051])
        self.doc["provenance"]["source_text_sha256"] = hashlib.sha256(self.gj.read_bytes()).hexdigest()
        self.write(self.label, self.doc)
        self.assertEqual(list(gj_updates.stale_pages(self.repo, self.gold)), [])
        self.gj.write_bytes(self.gj.read_bytes().replace(b" ", b""))
        self.assertEqual(list(gj_updates.stale_pages(self.repo, self.gold)), [2051])

    def test_page_selection_skips_unrelated_inputs_and_reports_missing_pages(self):
        manifest = self.folder / "manifest.json"
        other = dict(self.page, page=2052, page_id="kwyd-02052")
        self.write(manifest, {"pages": [self.page, other]})
        # The second page has neither a local label nor a source file.
        selected = gj_updates.stale_pages(self.repo, self.gold, {2051})
        self.assertEqual(list(selected), [2051])
        self.assertEqual(gj_updates.stale_pages(self.repo, self.gold, set()), {})
        with self.assertRaisesRegex(ValueError, "9999"):
            gj_updates.stale_pages(self.repo, self.gold, {2051, 9999})

    def test_coverage_is_never_automatically_promoted(self):
        self.label.unlink()
        self.write(self.folder / "labels/coverage.json", {"pages": [{"page": 2051, "status": "pending"}]})
        self.assertEqual(list(gj_updates.stale_pages(self.repo, self.gold)), [])

    def test_empty_grid_distinguishes_blank_slots_from_labels(self):
        empty = "@293 [2列×18字 全大字]\n\n*$\n*$\n"
        self.assertTrue(gj_updates.empty_draft(empty, 293))
        self.assertFalse(gj_updates.empty_draft(empty.replace("*", "字", 1), 293))
        self.assertFalse(gj_updates.empty_draft(empty.replace("*$", "*$\n|4:口$", 1), 293))

    def test_missing_original_has_neither_source_nor_annotation(self):
        self.gj.unlink()
        self.label.unlink()
        self.page["image"] = None
        self.write(self.folder / "manifest.json", {"pages": [self.page]})
        self.write(self.folder / "labels/coverage.json", {"pages": [dict(page=2051, status="unannotated")]})
        self.assertEqual(gj_updates.stale_pages(self.repo, self.gold), {})
        with self.assertRaisesRegex(ValueError, "无独立原图"):
            gj_updates.normalize(dict(self.doc, image=None), self.page, self.gj)

    def test_non_body_must_match_the_original_and_stay_out_of_reading_order(self):
        self.gj.write_text("@2051\n")
        self.doc.update(
            view_id="original-scan", transcription="", glyphs=[], reading_order=[], regions=[], cells=[], marks=[],
            provenance={"source_text_sha256": hashlib.sha256(self.gj.read_bytes()).hexdigest()},
            page_content={
                "schema_version": "kangxi-page-content/1.0", "kind": "title_page", "note": "御製扉页",
                "evidence": dict(type="original-scan"),
                "elements": [dict(role=role, text=text, bbox_xyxy=None, geometry_status="unannotated")
                             for role, text in (("heading", "御製"), ("title", "康熙字典"))],
            },
        )
        self.assertEqual(gj_updates.normalize(self.doc, self.page, self.gj), self.doc)
        for change in (dict(transcription="康熙字典"), dict(view_id="page-record"), dict(reading_order=["title"])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                gj_updates.normalize(dict(self.doc, **change), self.page, self.gj)
        self.doc["page_content"]["elements"][0].update(bbox_xyxy=[1, 1, 11, 8], geometry_status="machine_proposal")
        with self.assertRaisesRegex(ValueError, "坐标"):
            gj_updates.normalize(self.doc, self.page, self.gj)

    def test_empty_transcription_alone_is_not_a_page_annotation(self):
        with self.assertRaisesRegex(ValueError, "缺少页面内容"):
            gj_updates.check_page_content(dict(page_id="kwyd-02051", transcription=" \n"))

    def test_seams_require_neighbours_and_exact_utf16_source(self):
        prefix = "@2051\r\n𦣛$\r\n"
        self.gj.write_bytes((prefix + "|4:開$\r\n端$\r\n").encode())
        start = len(prefix.encode("utf-16-le")) // 2
        self.doc.update(
            provenance={"source_text_sha256": hashlib.sha256(self.gj.read_bytes()).hexdigest()},
            page_layout={"schema_version": "kangxi-page-layout/1.0",
                         "grid": dict(width=4, height=8, large_cell_width=2, large_cell_height=1)},
            columns=[{"id": "right", "order": 0, "grid_bbox": [2, 0, 4, 8], "class": "body-column"},
                     {"id": "left", "order": 1, "grid_bbox": [0, 0, 2, 8], "class": "body-column"}],
            reading_order=["g1", "g2"],
        )
        with self.assertRaisesRegex(ValueError, "数量"):
            gj_updates.normalize(self.doc, self.page, self.gj)
        seam = dict(id="seam-01", right_column_id="right", left_column_id="left", text="開",
                    placement="run", start_row=4, source_range_utf16=[start, start + 5],
                    items=[dict(index_cp=0, grid_anchor=[2, 3.5], bbox_xyxy=[4, 8, 6, 10])])
        self.doc["seams"] = [seam]
        self.assertEqual(gj_updates.normalize(self.doc, self.page, self.gj), self.doc)
        for change in (dict(left_column_id="right"), dict(text="口"), dict(items=[]),
                       dict(source_range_utf16=[start - 1, start + 4]), dict(id="g1")):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "列缝"):
                gj_updates.normalize(dict(self.doc, seams=[dict(seam, **change)]), self.page, self.gj)

    def test_inner_rules_allow_gaps_and_reject_invalid_spans_and_pixel_paths(self):
        first = dict(id="left", axis="horizontal", grid_line=[0, 1, 1, 1],
                     geometry=dict(type="polyline", points=[[0, 10], [2, 11]]))
        second = dict(id="right", axis="horizontal", grid_line=[2, 1, 4, 1],
                      geometry=dict(type="polyline", points=[[5, 11], [7, 9], [9, 10]]))
        rules = dict(schema_version="kangxi-inner-rules/1.0", coordinate_space="original-image-pixels",
                     annotation_source="algorithm", status="machine_proposal", view_box=[4, 2], segments=[])
        doc = dict(self.doc, view_id="original-scan", frame_annotation={"bbox_xyxy": [0, 0, 10, 20]})
        gj_updates.check_inner_rules(doc)
        gj_updates.check_inner_rules(dict(doc, inner_rules=rules))
        rules["segments"] = [first, second]
        gj_updates.check_inner_rules(dict(doc, inner_rules=rules))
        for change in (dict(id="left"), dict(grid_line=[0.5, 1, 4, 1]), dict(grid_line=[2, 2, 4, 2]),
                       dict(grid_line=[True, 1, 4, 1]), dict(axis="vertical"),
                       dict(geometry=dict(type="polyline", points=[[8, 5], [6, 5]])),
                       dict(geometry=dict(type="polyline", points=[[6, 5], [10, 6]]))):
            rules["segments"] = [first, dict(second, **change)]
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "界栏线"):
                gj_updates.check_inner_rules(dict(doc, inner_rules=rules))

    def test_staging_requires_source_rules_and_guards_the_frame(self):
        rules = dict(schema_version="kangxi-inner-rules/1.0", coordinate_space="original-image-pixels",
                     annotation_source="algorithm", status="machine_proposal", view_box=[4, 2], segments=[])
        self.doc.update(schema_version="kangxi-page-annotation/2.0", view_id="original-scan",
                        annotation_status={}, frame_annotation={"bbox_xyxy": [0, 0, 10, 20]})
        self.write(self.label, dict(self.doc, inner_rules=rules))
        changes = gj_updates.stale_pages(self.repo, self.gold)
        generated, out = self.repo.parent / "new", self.repo.parent / "stage"
        generated.mkdir()
        self.gj.write_text("@2051\n 積粟\n\n//%rules 1 4x2 human human_verified\n", encoding="utf8")
        self.doc["provenance"]["source_text_sha256"] = hashlib.sha256(self.gj.read_bytes()).hexdigest()
        revised = dict(rules, annotation_source="human", status="human_verified")
        for wrong in (self.doc, dict(self.doc, inner_rules=revised, frame_annotation={"bbox_xyxy": [1, 1, 10, 20]})):
            self.write(generated / self.label.name, wrong)
            with self.assertRaisesRegex(ValueError, "界栏线"):
                gj_updates.stage(self.repo, changes, generated, out)
        self.write(generated / self.label.name, dict(self.doc, inner_rules=revised))
        gj_updates.stage(self.repo, changes, generated, out)
        self.assertEqual(json.loads((out / self.label.relative_to(self.repo)).read_bytes())["inner_rules"], revised)

    def test_empty_draft_keeps_rule_metadata_separate(self):
        rules = "\n//%rules 1 8x16 algorithm machine_proposal\n//%V 1 0 16 v1 1,0 1,17\n"
        self.assertTrue(gj_updates.empty_draft("@2051\n" + rules, 2051))
        self.assertTrue(gj_updates.empty_draft("@2051 [1列×16字 全大字]\n*$\n" + rules, 2051))
        self.assertFalse(gj_updates.empty_draft("@2051\n積粟\n" + rules, 2051))

    def test_staging_protects_reviewed_frames_and_leaves_source_untouched(self):
        self.doc.update(schema_version="kangxi-page-annotation/2.0", view_id="original-scan",
                        annotation_status={"frame_edges": "human_verified"},
                        frame_edges=[{"x": 1}], frame_annotation={})
        self.write(self.label, self.doc)
        before = self.label.read_bytes()
        changes = gj_updates.stale_pages(self.repo, self.gold)
        generated, out = self.repo.parent / "new", self.repo.parent / "stage"
        generated.mkdir()
        updated = dict(self.doc, provenance={"source_text_sha256": hashlib.sha256(self.gj.read_bytes()).hexdigest()})
        self.write(generated / self.label.name, dict(updated, frame_edges=[]))
        with self.assertRaisesRegex(ValueError, "人工框线"):
            gj_updates.stage(self.repo, changes, generated, out)
        self.assertFalse(out.exists())
        self.write(generated / self.label.name, updated)
        gj_updates.stage(self.repo, changes, generated, out)
        self.assertEqual(json.loads((out / self.label.relative_to(self.repo)).read_bytes()), updated)
        self.assertEqual(self.label.read_bytes(), before)

    def test_new_document_must_identify_the_same_scan_and_current_source(self):
        self.doc["image"]["path"] = "images/04.卯集/04_001.jpg"
        with self.assertRaises(ValueError):
            gj_updates.normalize(self.doc, self.page, self.gj)
        self.doc["provenance"]["source_text_sha256"] = hashlib.sha256(self.gj.read_bytes()).hexdigest()
        self.assertEqual(gj_updates.normalize(self.doc, self.page, self.gj)["image"], self.image)
        for key, wrong in (("path", "images/wrong.jpg"), ("width", 11), ("sha256", "b"*64)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                gj_updates.normalize(dict(self.doc, image=dict(self.image, **{key: wrong})), self.page, self.gj)
        with self.assertRaises(ValueError):
            gj_updates.normalize(dict(self.doc, page_id="kwyd-00001"), self.page, self.gj)
