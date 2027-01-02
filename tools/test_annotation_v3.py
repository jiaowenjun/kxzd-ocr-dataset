"""Reader, attachment and real-page migration regression cases."""
import copy
import gzip
import importlib.util
import os
from pathlib import Path
import subprocess
import unittest
from tempfile import TemporaryDirectory

from check_collections import check_annotation
from gj_updates import check_revision, stage
from hub_dataset import metadata
from annotation_v3 import VERSION, loads, read_flow, validate
from audit_v3 import attach, audit, digest, encode, restore
from convert_v3 import convert
from migrate_v3 import ROOT, check_report, source_pages

SCHEMA_AVAILABLE = importlib.util.find_spec("jsonschema_rs") is not None
GUJI = os.environ.get("KXZD_GUJI_ROOT")
ARCHIVE = ROOT / "migrations/2.0-to-3.0"
CUTOVER = "7680f89a6063a0fd2a8deb1bd8e67b1175d52641"
# Only reviewed corrections may differ from the byte-for-byte migration fixtures.
REVISED_SAMPLES = {244}


def current_page(n):
    return (ROOT / f"data/子集/labels/annotations/kwyd-{n:05}.json").read_bytes()


def git_blob(root, revision, path):
    try:
        return subprocess.check_output(["git", "cat-file", "blob", f"{revision}:{path}"], cwd=root,
                                       env=dict(os.environ, GIT_NO_LAZY_FETCH="1"), stderr=subprocess.PIPE)
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        raise unittest.SkipTest(f"requires Git history for {revision}:{path}") from exc


def cutover_page(n):
    if n in REVISED_SAMPLES:
        return git_blob(ROOT, CUTOVER, f"data/子集/labels/annotations/kwyd-{n:05}.json")
    return current_page(n)


def cutover_sources(guji, pages):
    # Run the real parser with a temporary overlay of the original .gj samples.
    revision = loads((ARCHIVE / "verification.json").read_bytes())["input_revisions"]["guji-ocr"]
    gold = Path("datasets/kangxi-gold")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / gold / "annotations").mkdir(parents=True)
        for path in ("tools", "apps", gold / "manifest.json", gold / "dataset-config.json"):
            (root / path).symlink_to(guji / path)
        for n in pages:
            path = gold / f"annotations/{n:04}.gj"
            if n in REVISED_SAMPLES:
                (root / path).write_bytes(git_blob(guji, revision, path))
            else:
                (root / path).symlink_to(guji / path)
        yield from source_pages(root, pages)


def raw_page(n):
    candidate = cutover_page(n)
    path = ARCHIVE / f"attachments/子集/kwyd-{n:05}.migration.json.gz"
    if (ARCHIVE / "attachments").is_dir():
        return restore(path.read_bytes(), candidate)

    # A public checkout has the ledger and Git history, but no private sidecars.
    revision = loads((ARCHIVE / "cutover.json").read_bytes())["previous_commit"]
    raw = git_blob(ROOT, revision, f"data/子集/labels/annotations/kwyd-{n:05}.json")
    if digest(raw) != loads(candidate)["provenance"]["conversion"]["input_sha256"]:
        raise ValueError(f"page {n}: incorrect 2.0 fixture")
    return raw


def title(raw):
    doc = loads(raw)
    gj = dict(page=5, sha256=doc["provenance"]["source_text_sha256"], columns=[], groups=[], seams=[],
              transcription="")
    return convert(doc, gj, digest(raw))


class CutoverTests(unittest.TestCase):
    def test_dengyun_title_has_taller_cells(self):
        page = loads(current_page(244))
        columns = page["layout"]["columns"]
        self.assertEqual([col["rect"][3] for col in columns], [16] + [17] * 9)
        self.assertEqual(page["rules"]["view_box"], [10, 17])
        self.assertEqual([(z["bands"], z["rows"]) for z in page["layout"]["zones"]], [(1, 16), (9, 17)])
        frame = columns[0]["scan"]["polygon"]
        for i, ch in enumerate("等韻切音指南"):
            unit = page["units"][f"p0244-b0-l0-e{i}-g0"]
            self.assertEqual(unit["text"], ch)
            polygon = unit["scan"]["polygon"]
            for a, b in ((0, 3), (1, 2)):
                top = frame[a][1]
                step = (frame[b][1] - top) / 16
                self.assertAlmostEqual(polygon[a][1], top + step * i, delta=.002)
                self.assertAlmostEqual(polygon[b][1], top + step * (i + 1), delta=.002)
        if GUJI:
            source = next(source_pages(Path(GUJI), [244]))
            self.assertEqual(page["provenance"]["source_text_sha256"], source["sha256"])

    def test_preview_matches_legacy_body_and_classification(self):
        folder = ROOT / "data/子集"
        records = loads((folder / "manifest.json").read_bytes())["pages"]
        pages = [r for r in records if r["page"] in (1, 5, 195, 293, 362)]
        preview = list(metadata(folder, {"pages": pages}))
        self.assertEqual([r["page"] for r in preview], [5, 195, 293, 362])
        for row in preview:
            source = loads(raw_page(row["page"]))
            self.assertEqual(row["text"], source["transcription"])
            self.assertEqual(row["page_kind"], source.get("page_content", {}).get("kind", "body"))

    @unittest.skipUnless(SCHEMA_AVAILABLE, "requires the 3.0 schema validator")
    def test_reject_mixed_versions_and_dangling_references(self):
        path = ROOT / "data/子集/labels/annotations/kwyd-00195.json"
        page = check_annotation(path, VERSION)
        with self.assertRaisesRegex(ValueError, "标注版本"):
            check_annotation(path, "kangxi-page-annotation/2.0")
        with self.assertRaisesRegex(ValueError, "界栏线标注缺失"):
            check_revision(page, {k: v for k, v in page.items() if k != "rules"}, path)
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / path.name
            file.write_bytes(raw_page(195))
            with self.assertRaisesRegex(ValueError, "标注版本"):
                check_annotation(file, VERSION)
            page["flows"][0]["items"][0] = "missing-unit"
            file.write_bytes(encode(page))
            with self.assertRaises(ValueError):
                check_annotation(file, VERSION)

    @unittest.skipUnless(SCHEMA_AVAILABLE and GUJI, "requires source layouts and schema validator")
    def test_stage_keeps_3_0_and_separate_supplements(self):
        folder = ROOT / "data/子集"
        pages = loads((folder / "manifest.json").read_bytes())["pages"]
        with TemporaryDirectory() as tmp:
            generated, output = Path(tmp) / "generated", Path(tmp) / "output"
            generated.mkdir()
            changes = {}
            for row in pages:
                n = row["page"]
                if n not in (195, 200, 202, 284, 293, 316, 362):
                    continue
                label = folder / "labels/annotations" / (row["page_id"] + ".json")
                gj = Path(GUJI) / f"datasets/kangxi-gold/annotations/{n:04}.gj"
                (generated / label.name).write_bytes(raw_page(n))
                changes[n] = row, label, gj
            stage(ROOT, changes, generated, output, Path(GUJI))
            for n, (_, label, _) in changes.items():
                current = (output / label.relative_to(ROOT)).read_bytes()
                attachment = output / f"attachments/子集/kwyd-{n:05}.migration.json.gz"
                self.assertEqual(loads(current)["schema_version"], VERSION)
                restored = restore(attachment.read_bytes(), current)
                self.assertEqual(loads(restored), loads(raw_page(n)))


class AttachmentTests(unittest.TestCase):
    def test_duplicate_keys_and_bad_numbers(self):
        for value in ('{"units":{"a":1,"a":2}}', '{"a":NaN}', '{"b":Infinity}'):
            with self.assertRaises(ValueError):
                loads(value)

    def test_reject_inconsistent_report(self):
        report = {"format": "kangxi-page-annotation/3.0", "inputs": {}, "requested": 2,
                  "status": "passed", "failed": 0, "totals": {"pages": 2}}
        check_report(report, {}, 2, b"")
        for field, value in [("requested", 1), ("failed", 1), ("inputs", {"extra": 1}),
                             ("format", "old"), ("status", "review"), ("totals", {"pages": 1})]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                check_report(report | {field: value}, {}, 2, b"")
        with self.assertRaises(ValueError):
            check_report(report, {}, 2, b'{"error":"missing page"}')

    def test_byte_identity_even_for_unmapped_fields(self):
        raw = raw_page(5)
        doc = loads(raw)
        doc["provenance"]["measurement_notes"] = {"revision": 3}
        doc["page_content"]["elements"][0]["legacy_review"] = "未释读"
        source = b"  " + encode(doc) + b"\r\n"
        page = title(source)
        self.assertNotIn("legacy_review", page["page_content"]["elements"][0])
        data = encode(page)
        archive = attach(source, doc, data)
        self.assertEqual(restore(archive, data), source)
        with self.assertRaisesRegex(ValueError, "changed"):
            restore(archive, data + b" ")
        meta = loads(gzip.decompress(archive))
        for name, value in [("source_json", "{}"), ("page_id", "kwyd-00006"), ("id_map", {})]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                restore(gzip.compress(encode(meta | {name: value})), data)

    @unittest.skipUnless(SCHEMA_AVAILABLE, "install requirements-v3.txt")
    def test_region_text_does_not_create_units(self):
        page = title(raw_page(5))
        validate(page)
        self.assertEqual(read_flow(page), ("", {}))
        self.assertEqual(page["units"], {})
        self.assertEqual([e["text"] for e in page["page_content"]["elements"]], ["御製", "康熙字典"])
        self.assertEqual(page["coverage"]["rules"], "unknown")
        page["units"]["spurious"] = {"text": "御"}
        with self.assertRaises(ValueError):
            validate(page)


@unittest.skipUnless(GUJI and SCHEMA_AVAILABLE, "set KXZD_GUJI_ROOT and install requirements-v3.txt")
class MigrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.expected = loads(Path(__file__).with_name("annotation-v3-cases.json").read_bytes())
        pages = [int(key) for key in cls.expected]
        cls.gj = {item["page"]: item for item in cutover_sources(Path(GUJI).resolve(), pages)}
        cls.raw = {n: raw_page(n) for n in pages}
        cls.pages = {n: convert(loads(raw), cls.gj[n], digest(raw)) for n, raw in cls.raw.items()}

    def test_complete_serialized_pages_and_reverse_migration(self):
        for n, raw in self.raw.items():
            with self.subTest(page=n):
                doc, data = loads(raw), encode(self.pages[n])
                self.assertEqual(cutover_page(n), data)
                golden = self.expected[str(n)]
                self.assertEqual(digest(raw), golden["input_sha256"])
                self.assertEqual(digest(data), golden["expected_sha256"])
                audit(doc, loads(data))
                archive = attach(raw, doc, data)
                self.assertEqual(restore(archive, data), raw)
                if n == 195:
                    old = loads(gzip.decompress(archive))["id_map"]
                    uid = "p0195-b0-l0-e2-g0"
                    self.assertEqual(old["cells_to_units"]["cell-" + uid], [uid])
                    self.assertEqual(old["regions_to_units"]["p0195-b0-l0-e2"], [uid])

    def test_seam_flows_and_offsets(self):
        p = self.pages[195]
        self.assertEqual(read_flow(p, "seam-04")[0], "開")
        self.assertEqual(read_flow(p, "seam-10")[0], "口")
        self.assertEqual(read_flow(p)[1]["p0195-b0-l0-e2-g0"], [2, 4])
        self.assertEqual(p["units"]["p0195-b0-l0-e1-g0"]["kind"], "symbol")
        self.assertEqual(p["marks"][0]["scan"], {"status": "unannotated", "extent": "ring"})
        self.assertEqual(p["coverage"]["rules"], "explicit_none")
        self.assertEqual(len(self.pages[199]["flows"]), 4)
        self.assertEqual(read_flow(self.pages[200], "seam-02")[0], "韻")
        self.assertEqual(read_flow(self.pages[284], "seam-07")[0], "開口呼")
        self.assertEqual(read_flow(self.pages[284], "seam-10")[0], "合口呼")
        self.assertEqual(read_flow(self.pages[293])[0], " \n" * 13)
        page = copy.deepcopy(self.pages[191])
        seam = page["flows"][1]
        seam["items"].insert(1, {"skip": 2})
        page["units"][seam["items"][2]]["source"]["index_cp"] = 3
        validate(page)
        self.assertEqual(read_flow(page, seam["id"], placeholders=True)[0], "開**合")
        self.assertEqual(read_flow(page, seam["id"])[0], "開合")

    def test_replica_positions_and_distinct_geometry(self):
        for name, count in (("gaps", 79), ("units", 513)):
            self.assertEqual(sum("replica" in x for n in (26, 32, 33, 34, 35, 36)
                                 for x in self.pages[n][name].values()), count)
        self.assertEqual(self.pages[200]["layout"]["zones"][1]["rows"], 16)
        self.assertEqual(self.pages[200]["rules"]["view_box"], [8, 16])
        self.assertEqual(self.pages[202]["units"]["p0202-b4-l0-e1-g0"]["replica"]["band_box"],
                         [.49, 1.01, .99, 1.51])
        self.assertEqual(self.pages[202]["figures"][0]["id"], "palm")
        self.assertEqual(self.pages[153]["units"]["p0153-b0-l2-e0-g0"]["replica"]["outline"]["fill_rule"],
                         "evenodd")
        self.assertEqual(len(self.pages[254]["rules"]["segments"]), 9)
        self.assertEqual(len(self.pages[316]["frame"]["edges"]), 4)
        p = self.pages[362]
        self.assertEqual(read_flow(p)[1]["p0362-b6-l6-e0-g0"], [297, 299])
        self.assertEqual(p["units"]["p0362-b6-l6-e0-g0"]["composition"], "unspecified")
        self.assertEqual(next(m["scan"]["xyxy"][0] for m in p["marks"] if m["id"] == "o24"), 329.84)
        self.assertEqual(self.pages[244]["units"]["p0244-b6-l0-e1-g0"]["composition"], "two-columns")

    def test_reject_wrong_source_before_projection(self):
        raw = self.raw[195]
        for changes in ({"sha256": "0" * 64}, {"transcription": "incorrect"}, {"seams": []}):
            with self.assertRaises(ValueError):
                convert(loads(raw), self.gj[195] | changes, digest(raw))

    def test_unknown_extension_needs_review(self):
        raw = self.raw[195]
        with self.assertRaisesRegex(ValueError, "unknown 2.0 extension"):
            convert(loads(raw) | {"unknown_layout_layer": []}, self.gj[195], digest(raw))

    def test_query_compatibility(self):
        from annotation_view import AnnotationView
        view = AnnotationView(self.pages[362])
        hits = list(view.select(["full"], ["circled", "combination"]))
        self.assertEqual(sum(h.id == "p0362-b6-l6-e0-g0" and h.text == "十一" for h in hits), 1)
        self.assertEqual([u.text for u in AnnotationView(self.pages[195]).select(["seam"])], ["開", "口"])

    def test_invalid_documents(self):
        key = "p0195-b0-l0-e2-g0"
        mutations = [
            (195, lambda p: p["gaps"].update({key: next(iter(p["gaps"].values()))})),
            (195, lambda p: p["units"][key]["anchor"].update(point=[0, 0])),
            (195, lambda p: p["units"][key].update(parts=[{"span_cp": [0, 3]}])),
            (195, lambda p: p["flows"][0]["items"].pop(3)),
            (195, lambda p: p["flows"][0]["items"].append(key)),
            (195, lambda p: p["marks"][0].update(targets=["missing"])),
            (195, lambda p: p["marks"][0]["scan"].update(status="human_verified")),
            (195, lambda p: p["flows"][1]["between"].update(left="col-07")),
            (195, lambda p: p["units"]["seam-04-0"]["anchor"].update(point=[2, 3.5])),
            (200, lambda p: p["layout"]["zones"][0].update(bands=2)),
            (202, lambda p: p["units"]["p0202-b4-l0-e1-g0"]["replica"].update(band_box=[0, 0, 2, 2])),
            (254, lambda p: p["coverage"].update(rules="explicit_none")),
            (293, lambda p: p["flows"][0]["items"].pop()),
            (316, lambda p: p["layout"]["columns"].reverse()),
            (316, lambda p: p["frame"]["edges"].clear()),
            (362, lambda p: p["layout"]["runs"][0]["members"].reverse()),
            (362, lambda p: p["layout"]["parallel_groups"][0]["runs"].reverse()),
        ]
        for index, (n, mutate) in enumerate(mutations):
            with self.subTest(case=index, page=n):
                p = copy.deepcopy(self.pages[n])
                mutate(p)
                with self.assertRaises(ValueError):
                    validate(p)

    def test_archive_is_not_a_substitute_for_a_correct_main_file(self):
        page = copy.deepcopy(self.pages[316])
        page["frame"]["edges"][0]["scan"]["polyline"][0][0] += 0.125
        validate(page)
        with self.assertRaisesRegex(ValueError, "vertices"):
            audit(loads(self.raw[316]), page)


if __name__ == "__main__":
    unittest.main()
