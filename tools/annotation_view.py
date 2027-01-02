"""Read-only queries over an original 2.0 page. No export or migration."""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

SYMBOLS = frozenset("○⊙●◐◑◒◓")
ANCHORS = ("full", "half", "seam")
ATTRIBUTES = ("circled", "combination", "symbol", "raised", "calibrated")


@dataclass(frozen=True)
class Unit:
    id: str
    text: str
    flow: str
    position: str
    attributes: frozenset[str]
    location: dict  # original cell or seam item, including geometry and status
    source: dict  # glyph or complete seam group, with original offsets


class AnnotationView:
    """Index the source without moving fields out of it. Treat references as read-only."""

    def __init__(self, document: dict):
        if document["schema_version"] != "kangxi-page-annotation/2.0":
            raise ValueError("Expected kangxi-page-annotation/2.0")
        self.document = document
        self.units: dict[str, Unit] = {}
        self.gaps = {c["id"]: c for c in document["cells"] if c["empty"]}
        self.marks = document["marks"]
        self.runs = [r for r in document["regions"] if r["class"] == "small-text-run"]
        self.accessories = document.get("page_content", {}).get("elements", [])
        self.rules = document.get("inner_rules")  # None and an explicit empty segment list differ
        profile = document["page_layout"]
        design = profile.get("design", {})
        self.figures = design.get("illustrations", [])
        self.flows = {"body": tuple(document["reading_order"])}
        self.targets: dict[str, list[dict]] = {}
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
    view = AnnotationView(json.loads(args.page.read_bytes()))
    if args.flow is not None and args.flow not in view.flows:
        parser.error("Unknown flow. Available flows: " + ", ".join(view.flows))
    for unit in view.select(args.position, args.require, args.flow):
        print(json.dumps({"page": view.document["page_id"], "id": unit.id, "text": unit.text,
                          "flow": unit.flow, "position": unit.position, "attributes": sorted(unit.attributes),
                          "location": unit.location}, ensure_ascii=False))


if __name__ == "__main__":
    main()
