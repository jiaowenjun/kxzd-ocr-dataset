import json
import os
from collections import Counter
import unittest
from pathlib import Path

from annotation_view import AnnotationView


def page(number):
    folder = Path(__file__).resolve().parents[1] / "data" / "子集" / "labels" / "annotations"
    return json.loads((folder / f"kwyd-{number:05}.json").read_bytes())


class AnnotationViewTests(unittest.TestCase):
    def test_preserves_source_and_keeps_seams_separate(self):
        source = page(195)
        source["future_extension"] = {"fields": ["not", "interpreted"]}
        original = json.dumps(source)
        view = AnnotationView(source)
        self.assertIs(view.document, source)
        self.assertEqual([u.id for u in view.select(flow="body")], source["reading_order"])
        self.assertEqual("".join(u.text for u in view.select(["seam"])), "開口")
        self.assertEqual(view.units["seam-04-0"].source["left_column_id"], "col-05")
        self.assertEqual(len(view.units) + len(view.gaps), len(source["cells"]) + 2)
        target = view.targets["p0195-b0-l0-e6-g0"][0]
        self.assertEqual(target["geometry_status"], "unannotated")
        self.assertEqual(json.dumps(source), original)

    def test_intersect_filters_without_repeating_instances(self):
        view = AnnotationView(page(362))
        units = list(view.select(["full", "half"], ["circled", "combination"]))
        stacked = [u for u in units if u.id == "p0362-b6-l6-e0-g0"]
        self.assertEqual(len(stacked), 1)
        self.assertEqual(stacked[0].text, "十一")
        mark = view.targets[stacked[0].id][0]
        self.assertNotEqual(mark["bbox_xyxy"], stacked[0].location["bbox_xyxy"])
        self.assertEqual(list(view.select(["half"], ["circled"])), [])

    def test_empty_and_partial_layers(self):
        title = AnnotationView(page(5))
        self.assertEqual(len(title.units), 0)
        self.assertEqual(len(title.accessories), 2)
        self.assertIsNone(title.rules)
        self.assertEqual(AnnotationView(page(195)).rules["segments"], [])
        end = AnnotationView(page(293))
        self.assertEqual(len(end.gaps), 13)
        self.assertTrue(end.rules["segments"])
        self.assertFalse(end.units)

    def test_grid_width_and_calibration_are_independent(self):
        view = AnnotationView(page(202))
        self.assertEqual(len(list(view.select(["full"], ["calibrated"]))), 4)
        self.assertEqual(len(view.figures), 1)
        self.assertEqual(len(list(AnnotationView(page(284)).select(["seam"]))), 6)

    @unittest.skipUnless(os.environ.get("KXZD_AUDIT_ALL") == "1", "full collection audit")
    def test_all_pages(self):
        root = Path(__file__).resolve().parents[1] / "data"
        totals = Counter()
        for path in sorted(root.glob("*/labels/annotations/kwyd-*.json")):
            with self.subTest(page=path.stem):
                document = json.loads(path.read_bytes())
                before = json.dumps(document, ensure_ascii=False)
                view = AnnotationView(document)
                self.assertEqual(json.dumps(view.document, ensure_ascii=False), before)
                self.assertEqual("".join(u.text for u in view.select(flow="body")),
                                 "".join(document["transcription"].split()))
                for group in document.get("seams", []):
                    self.assertEqual("".join(u.text for u in view.select(flow=group["id"])),
                                     group["text"].replace("*", ""))
                totals.update(u.position for u in view.units.values())
                totals.update(flag for u in view.units.values() for flag in u.attributes)
                totals.update(pages=1, gaps=len(view.gaps), runs=len(view.runs), marks=len(view.marks))
        self.assertGreater(totals["pages"], 0)
        print(json.dumps(totals, sort_keys=True))

    def test_reject_broken_links(self):
        doc = page(195)
        doc["cells"][0]["glyph_id"] = "mismatch"
        with self.assertRaises(ValueError):
            AnnotationView(doc)


if __name__ == "__main__":
    unittest.main()
