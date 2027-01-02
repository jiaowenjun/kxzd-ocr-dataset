"""Read-only queries over 2.0 and 3.0 pages. No export or migration."""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

SYMBOLS = frozenset("○⊙●◐◑◒◓")
ANCHORS = ("full", "half", "seam", "free", "other")
ATTRIBUTES = ("circled", "combination", "symbol", "raised", "calibrated")


@dataclass(frozen=True)
class Unit:
    id: str
    text: str
    flow: str
    position: str
    attributes: frozenset[str]
    location: dict  # 2.0 cell or seam item, or the 3.0 object containing anchor and scan
    source: dict  # glyph, seam group or 3.0 unit


class AnnotationView:
    """Index the source without moving fields out of it. Treat references as read-only."""

    def __init__(self, document: dict):
        self.document = document
        self.units: dict[str, Unit] = {}
        self.targets: dict[str, list[dict]] = {}
        if document["schema_version"] == "kangxi-page-annotation/3.0":
            self._from_v3(document)
            return
        if document["schema_version"] != "kangxi-page-annotation/2.0":
            raise ValueError("Expected kangxi-page-annotation/2.0 or 3.0")
        self.gaps = {c["id"]: c for c in document["cells"] if c["empty"]}
        self.marks = document["marks"]
        self.runs = [r for r in document["regions"] if r["class"] == "small-text-run"]
        self.accessories = document.get("page_content", {}).get("elements", [])
        self.rules = document.get("inner_rules")  # None and an explicit empty segment list differ
        profile = document["page_layout"]
        design = profile.get("design", {})
        self.figures = design.get("illustrations", [])
        self.flows = {"body": tuple(document["reading_order"])}
        for mark in self.marks:
            for target in mark.get("target_glyph_ids", []):
                self.targets.setdefault(target, []).append(mark)
        width = profile.get("grid", {}).get("width", 16)
        calibrated = {(p["band"], p["row"], w) for key, w in (("placements", 2), ("calibrated", 1))
                      for p in design.get(key, [])}
        cells = {c["id"]: c for c in document["cells"]}
        for g in document["glyphs"]:
            uid = g["id"]
            c = cells[g["cell_id"]]
            if c["empty"] or c["glyph_id"] != uid or c["column_id"] != g["column_id"]:
                raise ValueError(f"Broken glyph/cell link: {uid}")
            x, y, r, _ = c["grid_bbox"]
            flags = set()
            if g.get("circled") or any(m["class"] == "circle" for m in self.targets.get(uid, [])):
                flags.add("circled")
            if g.get("composition") or g.get("ligature"):
                flags.add("combination")
            if profile.get("rhyme") and g["text"] in SYMBOLS:
                flags.add("symbol")
            if y < 0:
                flags.add("raised")
            if (width // 2 - x // 2, y + 1, r - x) in calibrated:
                flags.add("calibrated")
            self._add(Unit(uid, g["text"], "body", {2: "full", 1: "half"}[r - x], frozenset(flags), c, g))
        if len(self.flows["body"]) != len(self.units) or set(self.flows["body"]) != self.units.keys():
            raise ValueError("Inconsistent reading order")
        for seam in document.get("seams", []):
            group = seam["id"]
            if group in self.flows:
                raise ValueError(f"Duplicate flow: {group}")
            ids = []
            for item in seam["items"]:
                i = item["index_cp"]
                uid = f"{group}-{i}"
                self._add(Unit(uid, seam["text"][i], group, "seam", frozenset(), item, seam))
                ids.append(uid)
            self.flows[group] = tuple(ids)

    def _from_v3(self, doc):
        from annotation_v3 import validate
        validate(doc)
        self.gaps = doc["gaps"]
        self.marks = doc["marks"]
        self.runs = doc["layout"]["runs"]
        self.accessories = doc.get("page_content", {}).get("elements", [])
        self.rules = doc.get("rules")
        self.figures = doc.get("figures", [])
        for mark in self.marks:
            for target in mark["targets"]:
                self.targets.setdefault(target, []).append(mark)
        self.flows = {}
        columns = {c["id"]: c["rect"] for c in doc["layout"]["columns"]}
        for flow in doc["flows"]:
            ids = tuple(i for i in flow["items"] if isinstance(i, str) and i in doc["units"])
            self.flows[flow["id"]] = ids
            for uid in ids:
                obj = doc["units"][uid]
                anchor = obj["anchor"]
                position = anchor["kind"]
                flags = set()
                if position == "grid":
                    col = columns[anchor["column"]]
                    x, y, r, _ = anchor["rect"]
                    span = (r - x) / (col[2] - col[0])
                    position = {1: "full", 0.5: "half"}.get(span, "other")
                    if y < col[1]:
                        flags.add("raised")
                if any(m["kind"] == "circle" for m in self.targets.get(uid, [])):
                    flags.add("circled")
                if "composition" in obj:
                    flags.add("combination")
                if obj.get("kind") == "symbol":
                    flags.add("symbol")
                if "band_box" in obj.get("replica", {}):
                    flags.add("calibrated")
                self._add(Unit(uid, obj["text"], flow["id"], position, frozenset(flags), obj, obj))

    def _add(self, unit: Unit):
        if unit.id in self.units or unit.id in self.gaps:
            raise ValueError(f"Duplicate unit: {unit.id}")
        self.units[unit.id] = unit

    def select(self, positions=(), attributes=(), flow=None):
        """Union within positions, intersection across required attributes."""
        positions, attributes = frozenset(positions), frozenset(attributes)
        if positions.difference(ANCHORS) or attributes.difference(ATTRIBUTES):
            raise ValueError("Unknown text filter")
        for name in self.flows if flow is None else (flow,):
            for uid in self.flows[name]:
                unit = self.units[uid]
                if (not positions or unit.position in positions) and unit.attributes.issuperset(attributes):
                    yield unit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", type=Path)
    parser.add_argument("--position", action="append", choices=ANCHORS, default=[])
    parser.add_argument("--require", action="append", choices=ATTRIBUTES, default=[])
    parser.add_argument("--flow")
    args = parser.parse_args()
    from annotation_v3 import loads
    try:
        view = AnnotationView(loads(args.page.read_bytes()))
    except (ValueError, KeyError, OSError) as exc:
        parser.error(str(exc))
    if args.flow is not None and args.flow not in view.flows:
        parser.error("Unknown flow. Available flows: " + ", ".join(view.flows))
    for unit in view.select(args.position, args.require, args.flow):
        print(json.dumps({"page": view.document["page_id"], "id": unit.id, "text": unit.text,
                          "flow": unit.flow, "position": unit.position, "attributes": sorted(unit.attributes),
                          "location": unit.location}, ensure_ascii=False))


if __name__ == "__main__":
    main()
