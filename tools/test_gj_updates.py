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
