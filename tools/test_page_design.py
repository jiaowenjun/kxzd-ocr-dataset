import unittest

from check_collections import check_layout


class DesignTests(unittest.TestCase):
    def setUp(self):
        self.design = dict(schema_version="kangxi-page-design/1.0", profile="kangxi-wuyingdian", spine_side="right",
                           forms=[dict(band=1, row=1, text="甲", path="M0 0 128 0 128 10Z")],
                           illustrations=[dict(id="curve", view_box=[8, 16], path="M 0 0 Q 2 0 3 1")])
        self.doc = dict(page_layout=dict(grid_profile="kangxi-wuyingdian-v1", design=self.design),
                        cells=[dict(glyph_id="a", grid_bbox=[14, 0, 16, 2])],
                        glyphs=[dict(id="a", text="甲", size_class="large")], page_id="kwyd-00010")

    def test_slot_and_text_must_agree(self):
        check_layout(self.doc)
        self.design["forms"][0]["text"] = "乙"
        with self.assertRaisesRegex(ValueError, "字形"):
            check_layout(self.doc)
        self.design["forms"][0]["row"] = 3
        with self.assertRaisesRegex(ValueError, "未对应"):
            check_layout(self.doc)

    def test_calibrated_space_has_one_logical_cell(self):
        self.design["calibrated"] = [dict(band=1, row=3, box=[0.25, 2.1, 0.75, 3.2], size=1)]
        with self.assertRaisesRegex(ValueError, "小字格"):
            check_layout(self.doc)
        self.doc["cells"].append(dict(glyph_id=None, empty=True, grid_bbox=[14, 2, 15, 3]))
        check_layout(self.doc)
        self.doc["cells"].append(dict(glyph_id=None, empty=True, grid_bbox=[15, 2, 16, 3]))
        with self.assertRaisesRegex(ValueError, "小字格"):
            check_layout(self.doc)

    def test_path_and_zone_validation(self):
        for key, value in [("illustrations", [dict(id="curve", view_box=[8, 16], path="M 1 1 Q 1")]),
                           ("zones", [dict(rows=16, bands=7, share=1, size=1)]),
                           ("placements", [dict(band=1, row=1, box=[0, 2, 1, 1], size=1)])]:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "版式"):
                check_layout(dict(self.doc, page_layout=dict(self.doc["page_layout"], design=dict(self.design, **{key: value}))))
