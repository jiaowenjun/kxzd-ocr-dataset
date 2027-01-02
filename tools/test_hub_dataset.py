"""Tests for the two dataset hubs' published view."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import hub_dataset as hub


class HubDatasetTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "VERSION").write_text("v1.2.3\n")
        self.folder = self.root / "data/補遺"
        (self.folder / "images").mkdir(parents=True)
        (self.folder / "labels/annotations").mkdir(parents=True)
        self.entry = dict(id="buyi", name="補遺", manifest="補遺/manifest.json")
        self.write("data/catalog.json", {"collections": [self.entry]})
        (self.folder / "README.md").write_text("補遺")
        self.pages = [
            dict(page=1, page_id="kwyd-00001", image_status="not_available", image=None, image_note="缺图"),
        ]
        for i, filename in [(2, "13_002_L.jpg"), (3, "13_002_R.jpg")]:
            p = self.folder / "images" / filename
            p.write_bytes(b"scan")
            image = dict(path="images/" + filename, width=19, height=33, sha256=hub.sha256(p))
            self.pages.append(dict(page=i, page_id=f"kwyd-{i:05d}", image_status="available",
                                   image=image, source_id="src"))
        self.manifest = dict(collection_id="buyi", collection_name="補遺", collection_version="1.0.0",
                             pages=self.pages,
                             sources=[dict(source_id="src", rights_status="unverified", rights_note="未核实")])
        self.write("data/補遺/manifest.json", self.manifest)
        self.write("data/補遺/labels/coverage.json", dict(pages=[
            dict(page=1, status="unannotated"), dict(page=2, status="pending")]))
        self.write("data/補遺/labels/annotations/kwyd-00003.json",
                   dict(schema_version="kangxi-page-annotation/2.0", page_id="kwyd-00003", source=dict(source_page=3), image=self.pages[2]["image"],
                        transcription="  古文\n𡥐", annotation_status=dict(transcription="first",
                        layout_geometry="machine_proposal")))

    def write(self, rel, data):
        (self.root / rel).write_text(json.dumps(data), encoding="utf8")

    def test_one_row_per_available_image_and_original_text(self):
        rows = list(hub.metadata(self.folder))
        self.assertEqual([r["file_name"] for r in rows], ["13_002_L.jpg", "13_002_R.jpg"])
        self.assertEqual(rows[0]["transcription_status"], "pending")
        self.assertFalse(rows[0]["has_annotation"])
        self.assertIsNone(rows[0]["page_kind"])
        self.assertEqual(rows[1]["page_kind"], "body")
        self.assertIsNone(rows[0]["annotation_path"])
        self.assertEqual(rows[1]["annotation_path"], "../labels/annotations/kwyd-00003.json")
        self.assertEqual(rows[1]["text"], "  古文\n𡥐")
        self.assertEqual(rows[1]["transcription_status"], "first")
        self.assertEqual(rows[1]["layout_status"], "machine_proposal")

    def test_only_manifest_assets_and_generated_metadata_are_selected(self):
        (self.folder / "images/extra.jpg").write_bytes(b"ignore")
        (self.folder / "private.zip").write_bytes(b"ignore")
        (self.folder / "labels/secret.json").write_text("{}")
        paths = hub.prepare(self.root, self.root / "build", [self.entry])
        self.assertEqual(set(paths), {"README.md", "data/catalog.json", "data/補遺/README.md",
            "data/補遺/manifest.json", "data/補遺/labels/coverage.json",
            "data/補遺/images/13_002_L.jpg", "data/補遺/images/13_002_R.jpg",
            "data/補遺/images/metadata.jsonl", "data/補遺/labels/annotations/kwyd-00003.json"})
        self.assertEqual(len(paths["data/補遺/images/metadata.jsonl"].read_text().splitlines()), 2)
        self.assertIn("data/補遺/images/*", paths["README.md"].read_text())
        self.assertFalse((self.folder / "images/metadata.jsonl").exists())

    def test_cover_has_annotation_but_body_page_is_preferred_for_preview(self):
        self.write("data/補遺/labels/coverage.json", {"pages": [{"page": 1, "status": "unannotated"}]})
        cover = {
            "schema_version": "kangxi-page-annotation/2.0",
            "page_id": "kwyd-00002", "view_id": "original-scan", "source": {"source_page": 2},
            "image": self.pages[1]["image"], "transcription": "", "glyphs": [], "reading_order": [],
            "regions": [], "marks": [], "cells": [], "annotation_status": {"transcription": "first"},
            "page_content": {
                "schema_version": "kangxi-page-content/1.0", "kind": "front_cover",
                "evidence": {"type": "original-scan"}, "note": "书衣题签",
                "elements": [dict(role=role, text=text, bbox_xyxy=None, geometry_status="unannotated")
                             for role, text in (("title", "康熙字典"), ("volume", "補遺"))],
            },
        }
        self.write("data/補遺/labels/annotations/kwyd-00002.json", cover)
        row = next(hub.metadata(self.folder))
        self.assertEqual((row["page_kind"], row["text"], row["has_annotation"]), ("front_cover", "", True))
        paths = hub.prepare(self.root, self.root / "ms", [self.entry], "ms")
        self.assertIn("kwyd-00003.json", paths["README.md"].read_text())

    def test_incremental_export_skips_unchanged_image_files(self):
        paths = hub.prepare(self.root, self.root / "build", [self.entry], hash_images=False)
        self.assertFalse(any(name.endswith(".jpg") for name in paths))
        self.assertIn("data/補遺/images/metadata.jsonl", paths)

    def test_restricted_source_is_blocked(self):
        self.manifest["sources"][0]["rights_status"] = "restricted"
        self.write("data/補遺/manifest.json", self.manifest)
        with self.assertRaisesRegex(ValueError, "restricted"):
            hub.prepare(self.root, self.root / "build", [self.entry])

    def test_cards_pin_the_dataset_tag_and_do_not_advertise_archives(self):
        for platform in ("hf", "ms"):
            paths = hub.prepare(self.root, self.root / platform, [self.entry], platform)
            card = paths["README.md"].read_text()
            self.assertIn("[v1.2.3](https://github.com/jiaowenjun/kxzd-ocr-dataset/tree/v1.2.3)", card)
            self.assertIn("## 标注内容", card)
            self.assertIn("kangxi-page-annotation/3.0", card)
            self.assertIn("`units` 和 `gaps`", card)
            self.assertIn("`flows` 的 `body`", card)
            self.assertIn("## 应用场景", card)
            self.assertIn("## 下载", card)
            self.assertIn("viewer-annotation-example.png", card)
            self.assertIn("古籍 OCR", card)
            self.assertIn("kxzd-wyd-small.ttf", card)
            self.assertNotIn("fonts/legacy", card)
            self.assertNotIn("/releases", card)
            self.assertNotIn("ZIP", card)

    def test_invalid_version_blocks_export(self):
        for value in ("1.2.3", "v0.2", "v1.2.3\nv1.2.4", "v1.2.3/../main"):
            (self.root / "VERSION").write_text(value)
            with self.assertRaisesRegex(ValueError, "VERSION"):
                hub.prepare(self.root, self.root / "build", [self.entry])

    def test_platform_removal_only_affects_that_platforms_image_and_index(self):
        original = (self.folder / "manifest.json").read_bytes()
        with patch.dict(hub.UNAVAILABLE_IMAGES, {"ms": {"kwyd-00003": "平台已撤回此图"}}):
            ms = hub.prepare(self.root, self.root / "ms", [self.entry], "ms")
            hf = hub.prepare(self.root, self.root / "hf", [self.entry], "hf")
        image = "data/補遺/images/13_002_R.jpg"
        self.assertIn(image, hf)
        self.assertNotIn(image, ms)
        self.assertIn("data/補遺/labels/annotations/kwyd-00003.json", ms)
        self.assertEqual((self.folder / "manifest.json").read_bytes(), original)
        page = hub.read_json(ms["data/補遺/manifest.json"])["pages"][-1]
        self.assertEqual(page["image_status"], "not_available")
        self.assertIsNone(page["image"])
        self.assertEqual(page["image_note"], "平台已撤回此图")
        self.assertIn("平台已撤回此图", ms["README.md"].read_text())
        self.assertNotIn("平台已撤回此图", hf["README.md"].read_text())
        self.assertIn("1 张原扫描图，1 份单页标注", ms["README.md"].read_text())
        self.assertEqual(len(ms["data/補遺/images/metadata.jsonl"].read_text().splitlines()), 1)
        self.assertIn("13_002_L.jpg?view=true", ms["README.md"].read_text())
        self.assertNotIn("[标注](", ms["README.md"].read_text())

    def test_modelscope_links_open_the_first_available_annotated_page(self):
        paths = hub.prepare(self.root, self.root / "ms", [self.entry], "ms")
        text = paths["README.md"].read_text()
        self.assertIn("示例页", text)
        self.assertIn("/images/13_002_R.jpg?view=true", text)
        self.assertIn("/annotations/kwyd-00003.json?view=true", text)
        self.assertNotIn("13_002_L.jpg", text)

    def test_incremental_diff_detects_same_size_change_and_ignores_unmanaged_files(self):
        p = self.folder / "images/13_002_L.jpg"
        remote = {"data/a.jpg": (4, hub.sha256(p)), "README.md": (5, "other")}
        paths = {"data/a.jpg": p}
        self.assertEqual(hub.changed(paths, remote), [])
        self.assertEqual(hub.changed(paths, {"data/a.jpg": (5, hub.sha256(p))}), ["data/a.jpg"])
        p.write_bytes(b"edit")
        self.assertEqual(hub.changed(paths, remote), ["data/a.jpg"])
        self.assertEqual(hub.changed(paths, {}), ["data/a.jpg"])

    def test_git_blob_and_lfs_digests_are_distinct(self):
        p = self.folder / "images/13_002_L.jpg"
        p.write_bytes(b"hello\n")
        paths = {"labels/1.json": p}
        remote = {"labels/1.json": (6, "ce013625030ba8dba906f756967f9e9ca394464a")}
        self.assertEqual(hub.changed(paths, remote), [])
        self.assertEqual(hub.changed(paths, {"labels/1.json": (6, "0" * 40)}), ["labels/1.json"])

    def test_support_files_include_only_listed_fonts_and_public_specs(self):
        (self.root / "fonts").mkdir()
        (self.root / "docs/specs").mkdir(parents=True)
        (self.root / "data/README.md").write_text("index")
        (self.root / "docs/specs/page-identity.md").write_text("page")
        (self.root / "docs/specs/draft.md").write_text("draft")
        (self.root / "fonts/a.ttf").write_bytes(b"font")
        (self.root / "fonts/README.md").write_text("unverified")
        (self.root / "fonts/draft.ttf").write_bytes(b"draft")
        (self.root / "fonts/fonts.zip").write_bytes(b"archive")
        digest = hub.sha256(self.root / "fonts/a.ttf")
        (self.root / "fonts/SHA256SUMS").write_text(f"{digest}  a.ttf\n")
        files = hub.support_files(self.root)
        self.assertEqual(set(files), {"fonts/README.md", "fonts/SHA256SUMS", "fonts/a.ttf",
                                      "data/README.md", "docs/specs/page-identity.md",
                                      "docs/specs/collection-manifest.md",
                                      "docs/specs/kangxi-page-annotation-3.0.schema.json",
                                      "docs/specs/kangxi-page-annotation-2.0.md",
                                      "docs/specs/kangxi-page-layout-1.0.schema.json",
                                      "docs/specs/kangxi-page-content-1.0.schema.json",
                                      "docs/specs/kangxi-page-design-1.0.schema.json",
                                      "docs/specs/kangxi-inner-rules-1.0.schema.json",
                                      "docs/specs/kangxi-ocr-dataset-format.md"})

    def test_split_small_fonts_are_excluded_even_if_a_legacy_manifest_exists(self):
        folder = self.root / "fonts"
        legacy = folder / "legacy"
        legacy.mkdir(parents=True)
        planes = [f"guji-wuyingdian-plane{p}.ttf" for p in ("0", "2", "f")]
        for base, names in [(folder, ["kxzd-wyd-large.ttf", "kxzd-wyd-small.ttf"]), (legacy, planes)]:
            with (base / "SHA256SUMS").open("w") as sums:
                for name in names:
                    (base / name).write_bytes(name.encode())
                    print(hub.sha256(base / name), name, file=sums)
        (legacy / "draft.ttf").write_bytes(b"private")
        files = hub.support_files(self.root)
        self.assertEqual(files["fonts/guji-large.ttf"], folder / "kxzd-wyd-large.ttf")
        self.assertFalse(any(k.startswith("fonts/legacy/") for k in files))
        self.assertEqual([k for k in files if k.endswith(".ttf") and "large" not in k],
                         ["fonts/kxzd-wyd-small.ttf"])
        for name in planes:
            (folder / name).write_bytes((legacy / name).read_bytes())
            with (folder / "SHA256SUMS").open("a") as sums:
                print(hub.sha256(folder / name), name, file=sums)
        with self.assertRaisesRegex(ValueError, "三分面小字不纳入数据集"):
            hub.support_files(self.root)

    def test_invalid_font_checksum_or_path_stops_export(self):
        folder = self.root / "fonts"
        folder.mkdir()
        (folder / "README.md").write_text("unverified")
        (folder / "a.ttf").write_bytes(b"font")
        digest = hub.sha256(folder / "a.ttf")
        for manifest in ("", "malformed", f"{'0'*64}  a.ttf", f"{digest}  ../a.ttf",
                         f"{digest}  a.zip", f"{digest}  a.ttf\n{digest}  a.ttf"):
            with self.subTest(manifest=manifest):
                (folder / "SHA256SUMS").write_text(manifest)
                with self.assertRaises(ValueError):
                    hub.support_files(self.root)

    def test_no_empty_or_duplicate_configs(self):
        for entries in ([], [self.entry, self.entry], [dict(self.entry, id="bad\nid")]):
            with self.assertRaises(ValueError):
                hub.prepare(self.root, self.root / "build", entries)

    def test_multiple_configs_have_one_default_and_accurate_totals(self):
        text = hub.card([("zi", "子集", 5, 4, 3), ("buyi", "補遺", 6, 6, 4)], "v1.2.3")
        self.assertEqual(text.count("default: true"), 1)
        self.assertIn("config_name: zi\n  default: true", text)
        self.assertIn("共 2 个分集，11 个页目，10 张原扫描图，7 份单页标注", text)
        self.assertIn("unverified", text)
        self.assertIn("`fonts/`", text)
        self.assertNotIn("fonts/", text.split("---", 2)[1])
        self.assertNotIn("apache", text.lower())

    def test_empty_diff_writes_nothing_and_full_export_is_independent(self):
        source = self.folder / "images/13_002_L.jpg"
        out = self.root / "out"
        files = {"data/a.jpg": source}
        hub.export(files, out, {"data/a.jpg": (4, hub.sha256(source))})
        self.assertFalse((out / "data/a.jpg").exists())
        hub.export(files, out, {})
        staged = out / "data/a.jpg"
        self.assertTrue(staged.is_file())
        self.assertEqual(staged.read_bytes(), b"scan")
        staged.write_bytes(b"other")
        self.assertEqual(source.read_bytes(), b"scan")


if __name__ == "__main__":
    unittest.main()
