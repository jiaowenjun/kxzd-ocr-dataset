"""Migration attachment and cross-format checks. The 3.0 reader never imports this module."""
from __future__ import annotations

from collections import Counter
import gzip
from hashlib import sha256
import json

from annotation_v3 import check, loads, read_flow, unique
from annotation_view import AnnotationView

ATTACHMENT = "kangxi-annotation-migration/1.0"


def encode(value):
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode()


def digest(data):
    return sha256(data).hexdigest()


def mapping(doc):
    """One snapshot per file. Unchanged identifiers have a typed identity mapping."""
    return {
        "identity": {"glyphs": "units", "marks": "marks", "seams": "flows",
                     "small-text-run": "layout.runs", "body-column": "layout.columns",
                     "fish-tail-column": "layout.register", "empty-cell": "gaps"},
        "cells_to_units": {c["id"]: [c["glyph_id"]] for c in doc["cells"] if not c["empty"]},
        "regions_to_units": {r["id"]: r["glyph_ids"] for r in doc["regions"]
                             if r["class"] == "large-glyph-region"},
        "seam_items": {s["id"]: {str(i["index_cp"]): [f"{s['id']}-{i['index_cp']}"] for i in s["items"]}
                       for s in doc.get("seams", [])},
    }


def attach(raw, doc, candidate):
    # Retain the exact UTF-8 source, including whitespace, key order and future opaque fields.
    supplement = {"schema_version": ATTACHMENT, "page_id": doc["page_id"],
                  "source_sha256": digest(raw), "candidate_sha256": digest(candidate),
                  "id_map": mapping(doc), "source_json": raw.decode("utf-8")}
    return gzip.compress(encode(supplement), compresslevel=5, mtime=0)


def restore(attachment, candidate):
    meta = loads(gzip.decompress(attachment))
    check(meta["schema_version"] == ATTACHMENT, "unknown supplement")
    check(digest(candidate) == meta["candidate_sha256"], "wrong or changed 3.0 file")
    raw = meta["source_json"].encode("utf-8")
    check(digest(raw) == meta["source_sha256"], "source digest mismatch")
    doc, page = loads(raw), loads(candidate)
    check(doc["page_id"] == meta["page_id"] == page["page_id"], "wrong supplement page")
    check(page["provenance"]["conversion"]["input_sha256"] == digest(raw), "wrong source snapshot")
    check(meta["id_map"] == mapping(doc), "invalid ID map")
    return raw


def _geometry(old, new, status=None):
    loc = new["scan"]
    check(loc["status"] == (status or old["geometry_status"]), "geometry status changed")
    geom = old.get("geometry") or {}
    if "points" in geom:
        check(loc[geom["type"]] == geom["points"], "original vertices changed")
    else:
        check(loc.get("xyxy") == geom.get("xyxy", old.get("bbox_xyxy")), "original box changed")


def _design(old, page):
    layout = page["layout"]
    design = old.get("design", {})
    for name in ("spine_side", "signature", "roster", "notes", "zones"):
        check(design.get(name) == layout.get(name), f"layout {name}")
    if "grid" in old:
        check(old["grid"] == layout["grid"], "grid changed")
    check(old.get("rhyme", {}).get("chart") == layout.get("chart"), "wrong chart")
    if layout["columns"]:
        check(old.get("rhyme", {}).get("body_font", "large") == layout["default_full_face"], "wrong face")
    art = unique(page.get("figures", []))
    check(len(art) == len(design.get("illustrations", [])), "figure count")
    for item in design.get("illustrations", []):
        check(item == {"id": item["id"], **art[item["id"]]["replica"]}, "figure changed")
    slots, forms = {}, {}
    columns = unique(layout["columns"])
    for record in (page["units"] | page["gaps"]).values():
        replica = record.get("replica", {})
        if not replica:
            continue
        anchor = record["anchor"]
        x, y, r, _ = anchor["rect"]
        key = columns[anchor["column"]]["order"] + 1, y + 1
        if "band_box" in replica:
            slots[(*key, r - x)] = (replica["band_box"], replica["font_size_rows"])
        if "outline" in replica:
            outline = replica["outline"]
            check(outline["view_box"] == [128, 128] and outline["fill_rule"] == "evenodd", "outline units")
            forms[key] = (record["text"], outline["path"])
    check(slots == {(row["band"], row["row"], w): (row["box"], row["size"])
                    for name, w in (("placements", 2), ("calibrated", 1)) for row in design.get(name, [])},
          "calibration changed")
    check(forms == {(f["band"], f["row"]): (f["text"], f["path"]) for f in design.get("forms", [])},
          "outline changed")


def audit(doc, page):
    """Compare printed facts directly on the main file, independently of the archive."""
    candidate = AnnotationView(page)
    for k in ("page_id", "view_id", "source", "image", "annotation_status"):
        check(doc[k] == page[k], f"{k} changed")
    check(doc["provenance"] == {k: v for k, v in page["provenance"].items() if k != "conversion"},
          "provenance changed")
    text, spans = read_flow(page)
    check(text == doc["transcription"] and list(spans) == doc["reading_order"], "body mismatch")
    view = AnnotationView(doc)
    check(candidate.flows == view.flows, "ordered IDs differ between query views")
    columns = unique(page["layout"]["columns"])
    for c in doc["columns"]:
        new = columns[c["id"]] if c["class"] == "body-column" else page["layout"]["register"]
        _geometry(c, new)
        check(c["id"] == new["id"] and c["grid_bbox"] == new.get("rect"), "column mismatch")
        if c["class"] == "fish-tail-column":
            check(new["source"] == doc["layout_detection"]["fish_tail_column"], "register mismatch")
    check(view.gaps.keys() == page["gaps"].keys() and view.units.keys() == page["units"].keys(), "slot IDs")
    counts = Counter(pages=1, body=len(spans), units=len(view.units), gaps=len(view.gaps),
                     breaks=text.count("\n"), runs=len(view.runs), marks=len(view.marks),
                     seam_groups=len(view.flows)-1, parallel_groups=len(page["layout"].get("parallel_groups", [])))
    for uid, gap in view.gaps.items():
        new = page["gaps"][uid]
        _geometry(gap, new)
        check(new["anchor"]["rect"] == gap["grid_bbox"] and new["anchor"]["column"] == gap["column_id"],
              "gap location changed")
        counts["calibrated_gaps"] += int("replica" in new)
    for unit in view.units.values():
        u = page["units"][unit.id]
        queried = candidate.units[unit.id]
        check(unit.position == queried.position and unit.attributes == queried.attributes
              and unit.flow == queried.flow, f"{unit.id}: query attributes differ")
        counts[unit.position] += 1
        check(unit.text == u["text"], "unit text changed")
        _geometry(unit.location, u)
        if unit.flow == "body":
            check(spans[unit.id] == unit.source["text_span_cp"] and u["source"] == unit.source["source"],
                  "offset or source changed")
            check(u["anchor"]["rect"] == unit.location["grid_bbox"] and
                  u["anchor"]["column"] == unit.location["column_id"], "unit address changed")
            check(u.get("composition") == (unit.source.get("composition", "unspecified")
                  if unit.source["ligature"] else None), "composition changed")
            check((u.get("kind") == "symbol") == ("symbol" in unit.attributes), "symbol changed")
        else:
            check(u["anchor"]["point"] == unit.location["grid_anchor"], "seam point changed")
        counts["calibrated_units"] += int("band_box" in u.get("replica", {}))
        counts["forms"] += int("outline" in u.get("replica", {}))
    flows = unique(page["flows"])
    for group in doc.get("seams", []):
        f = flows[group["id"]]
        check(read_flow(page, f["id"], placeholders=True)[0] == group["text"], "seam text or placeholders")
        check(all(group[k] == f["source"][k] for k in ("source_range_utf16", "start_row", "placement"))
              and all(group[k + "_column_id"] == f["between"][k] for k in ("left", "right")), "seam group")
    runs = unique(page["layout"]["runs"])
    check(len(runs) == len(view.runs), "run count")
    for run in view.runs:
        new = runs[run["id"]]
        _geometry(run, new)
        check(run["grid_bbox"] == new["rect"] and run["column_id"] == new["column"]
              and run["glyph_ids"] == [i for i in new["members"] if i in spans], "run membership")
    marks = unique(page["marks"])
    check(len(marks) == len(view.marks), "mark count")
    for m in view.marks:
        new = marks[m["id"]]
        _geometry(m, new)
        check(new["targets"] == m["target_glyph_ids"] and m["class"] == new["kind"], "mark link changed")
        if m["class"] == "book-title-box":
            check(new["group"] == m["source_overlay_id"] and new["open_edges"] == m["open_edges"]
                  and new["rect"] == m["grid_bbox"], "title fragments changed")
    if doc["frame_annotation"]:
        original, frame = doc["frame_annotation"], page["frame"]
        _geometry(original, frame, original["status"])
        for k in ("id", "spine_side", "annotation_source", "provenance"):
            check(original[k] == frame[k], "frame history changed")
        edges = unique(frame["edges"])
        check(len(edges) == len(doc["frame_edges"]), "edge count")
        for edge in doc["frame_edges"]:
            _geometry(edge, edges[edge["id"]], edge["status"])
            check(edge["side"] == edges[edge["id"]]["side"], "frame side")
        counts["frame_edges"] += len(edges)
    if view.rules is not None:
        rules = page["rules"]
        for k in ("view_box", "status", "annotation_source"):
            check(rules[k] == view.rules[k], "rule provenance")
        entries = unique(rules["segments"])
        check(len(entries) == len(view.rules["segments"]), "rule count")
        for item in view.rules["segments"]:
            line = entries[item["id"]]
            _geometry(item, line, view.rules["status"])
            check(item["grid_line"] == line["replica"]["line"] and item["axis"] == line["axis"], "rule mismatch")
        counts["segments"] += len(entries)
    if doc.get("page_content"):
        content = page["page_content"]
        for k in ("kind", "note", "evidence"):
            check(doc["page_content"][k] == content[k], f"content {k}")
        check(len(content["elements"]) == len(view.accessories), "accessory count")
        for old, new in zip(view.accessories, content["elements"]):
            _geometry(old, new)
            check(new["role"] == old["role"] and new["text"] == old["text"], "accessory mismatch")
        counts["no_body"] += 1
        counts["elements"] += len(view.accessories)
    _design(doc["page_layout"], page)
    counts["figures"] += len(view.figures)
    return counts
