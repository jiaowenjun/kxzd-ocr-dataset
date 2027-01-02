"""Project one checked 2.0 page and its .gj layout. No writes to the input tree."""
from __future__ import annotations

from collections import Counter, defaultdict

from annotation_view import SYMBOLS
from annotation_v3 import VERSION, check, unique
from check_collections import check_inner_rules, check_layout, check_page_content


def scan(record, extent, *, status=None):
    status = status or record["geometry_status"]
    result = {"extent": extent, "status": status}
    geometry = record.get("geometry")
    if geometry:
        kind = geometry["type"]
        check(kind in ("polygon", "polyline", "bbox"), "unknown geometry")
        if kind == "bbox":
            result["xyxy"] = geometry["xyxy"]
        else:
            result[kind] = geometry["points"]
    elif record.get("bbox_xyxy") is not None:
        result["xyxy"] = record["bbox_xyxy"]
    return result


def frame_layer(frame, edges):
    value = {"id": frame["id"], "spine_side": frame["spine_side"],
             "annotation_source": frame["annotation_source"], "provenance": frame["provenance"],
             "scan": scan(frame, "outline", status=frame["status"]), "edges": []}
    if "point_order" in frame.get("geometry", {}):
        value["point_order"] = frame["geometry"]["point_order"]
    for edge in edges:
        check(edge["frame_id"] == frame["id"], "unlinked frame edge")
        value["edges"].append({"id": edge["id"], "side": edge["side"],
                               "annotation_source": edge["annotation_source"],
                               "scan": scan(edge, "outline", status=edge["status"])})
    return value


def rule_layer(rules):
    return {"view_box": rules["view_box"], "annotation_source": rules["annotation_source"],
            "status": rules["status"], "segments": [
                {"id": line["id"], "axis": line["axis"],
                 "scan": scan(line, "outline", status=rules["status"]),
                 "replica": {"line": line["grid_line"]}} for line in rules["segments"]]}


def content_layer(content):
    counts = Counter()
    elements = []
    for item in content["elements"]:
        role = item["role"]
        counts[role] += 1
        elements.append({"id": f"{role}-{counts[role]}", "role": role, "text": item["text"],
                         "granularity": "region", "scan": scan(item, "region")})
    return {k: content[k] for k in ("kind", "note", "evidence")} | {"elements": elements}


def bind_design(page, design):
    slots = defaultdict(list)
    columns = {c["id"]: c for c in page["layout"]["columns"]}
    for table in (page["units"], page["gaps"]):
        for obj in table.values():
            anchor = obj["anchor"]
            if anchor["kind"] == "grid":
                column = columns[anchor["column"]]
                x, y, r, _ = anchor["rect"]
                slots[column["order"] + 1, y + 1, r - x].append(obj)
    for name in ("placements", "calibrated", "forms"):
        for entry in design.get(name, []):
            objects = slots[entry["band"], entry["row"], 1 if name == "calibrated" else 2]
            check(len(objects) == 1, f"ambiguous {name} placement")
            obj = objects[0]
            replica = obj.setdefault("replica", {})
            if name == "forms":
                check(obj.get("text") == entry["text"], "outline target differs")
                replica["outline"] = {"view_box": [128, 128], "fill_rule": "evenodd", "path": entry["path"],
                                      "source": {"band": entry["band"], "row": entry["row"]}}
            else:
                replica.update(band_box=entry["box"], font_size_rows=entry["size"])
    if "illustrations" in design:
        page["figures"] = [{"id": art["id"], "kind": "illustration",
                            "replica": {"path": art["path"], "view_box": art["view_box"]}}
                           for art in design["illustrations"]]


def layout_layer(doc, gj):
    old = doc["page_layout"]
    design = old.get("design", {})
    layout = {k: old[k] for k in ("grid_profile", "split_group", "writing_mode") if k in old}
    columns = []
    for col in doc["columns"]:
        if col["class"] == "body-column":
            columns.append({"id": col["id"], "order": col["order"], "rect": col["grid_bbox"],
                            "source_id": col["source_id"], "scan": scan(col, "column")})
        else:
            check(col["class"] == "fish-tail-column" and "register" not in layout, "unknown column")
            layout["register"] = {"id": col["id"], "side": col["side"], "scan": scan(col, "column"),
                                  "source": doc["layout_detection"]["fish_tail_column"]}
    layout["columns"] = sorted(columns, key=lambda c: c["order"])
    layout["runs"] = []
    if gj["groups"]:
        layout["parallel_groups"] = [{"id": "parallel-" + ids[0], "runs": ids} for ids in gj["groups"]]
    if columns:
        if "grid" not in old:
            check(old["grid_profile"] == "kangxi-wuyingdian-v1", "no grid for profile")
        layout["grid"] = old.get("grid", {"width": 16, "height": 24, "large_cell_width": 2,
                                         "large_cell_height": 2})
        layout["default_full_face"] = old.get("rhyme", {}).get("body_font", "large")
    if "rhyme" in old:
        layout["chart"] = old["rhyme"]["chart"]
    for k in ("zones", "signature", "roster", "notes", "spine_side"):
        if k in design:
            layout[k] = design[k]
    return layout


def body_slots(page, old, gj):
    # The parser supplies the ID at *every* source position, including consecutive spaces.
    glyphs = unique(old["glyphs"])
    cells = unique(old["cells"])
    regions = unique(old["regions"])
    members = defaultdict(list)
    circles = {u for m in old["marks"] if m["class"] == "circle" for u in m["target_glyph_ids"]}
    columns = page["layout"]["columns"]
    check(len(columns) == len(gj["columns"]), "column count differs from source")
    items, order, offset = [], [], 0
    for col, sequence in zip(columns, gj["columns"]):
        for uid, text, rect, composition in sequence:
            g = glyphs.get(uid)
            cell_id = g["cell_id"] if g else uid
            c = cells.pop(cell_id)
            check(c["column_id"] == col["id"] and c["grid_bbox"] == rect, f"{uid}: source address")
            check(c["empty"] == (text is None) and c["glyph_id"] == (uid if text else None),
                  f"{uid}: source occupancy")
            anchor = {"kind": "grid", "column": col["id"], "rect": rect}
            obj = {"anchor": anchor, "scan": scan(c, "slot")}
            items.append(uid)
            if text is None:
                check(not g, f"{uid}: gap collides with unit")
                page["gaps"][uid] = obj
                # Run IDs and within-run indices are emitted by the source parser.
                parent = uid.removeprefix("cell-").rsplit("-g", 1)[0]
                if parent in regions:
                    members[parent].append(uid)
                continue
            check(g and g["text"] == text and g["column_id"] == col["id"]
                  and g["geometry_status"]["cell"] == c["geometry_status"], f"{uid}: glyph link")
            full = rect[2] - rect[0] == col["rect"][2] - col["rect"][0]
            check(g["size_class"] == ("large" if full else "small")
                  and g["circled"] == (uid in circles), f"{uid}: size or circle conflict")
            check(g.get("composition") == composition and g["text_span_cp"] == [offset, offset + len(text)],
                  f"{uid}: composition or offset")
            check(g["geometry_status"]["ink"] == "unannotated" and g.get("ink_bbox_xyxy") is None,
                  f"{uid}: independent ink requires review")
            order.append(uid)
            offset += len(text)
            members[g["region_id"]].append(uid)
            obj.update(text=text, source=g["source"])
            if g.get("semantic_role") is not None:
                obj["semantic_role"] = g["semantic_role"]
            if "chart" in page["layout"] and text in SYMBOLS:
                obj["kind"] = "symbol"
            if g["ligature"]:
                obj["composition"] = composition or "unspecified"
            if not full or uid in circles:
                obj["style"] = {"face": "small"}
            page["units"][uid] = obj
        items.append({"break": "line"})
    check(not cells and len(order) == len(glyphs) and order == old["reading_order"], "incomplete body mapping")
    check(set(members) == set(regions), "unresolved region membership")
    page["flows"].append({"id": "body", "role": "body", "items": items})
    originals = {c["id"]: c for c in old["cells"]}
    for rid, region in regions.items():
        ids = members[rid]
        occupied = [key for key in ids if key in page["units"]]
        check(occupied == region["glyph_ids"], f"{rid}: region order")
        if region["class"] == "small-text-run":
            page["layout"]["runs"].append({"id": rid, "column": region["column_id"],
                "members": ids, "rect": region["grid_bbox"], "scan": scan(region, "run")})
        else:
            check(region["class"] == "large-glyph-region" and len(ids) == 1, f"{rid}: unfolded region")
            g = glyphs[ids[0]]
            unit = page["units"][ids[0]]
            check(region.get("bbox_xyxy") == originals[g["cell_id"]].get("bbox_xyxy")
                  and g["ligature"] == region["ligature"] and g["size_class"] == region["size_class"]
                  and g["column_id"] == region["column_id"] and unit["anchor"]["rect"] == region["grid_bbox"]
                  and unit["scan"] == scan(region, "slot"), f"{rid}: independent single-glyph region")


def seam_flows(page, doc, gj):
    columns = {c["id"]: c["source_id"] for c in page["layout"]["columns"]}
    seams = doc.get("seams", [])
    check(len(seams) == len(gj["seams"]), "seam count differs from source")
    for group, src in zip(seams, gj["seams"]):
        right, left = group["right_column_id"], group["left_column_id"]
        check(columns[right] == src["right_band"] and columns[left] == src["left_band"]
              and all(group[k] == src[k] for k in ("text", "start_row", "source_range_utf16")), "seam source")
        events = []
        loci = {x["index_cp"]: x for x in group["items"]}
        for i, ch in enumerate(group["text"]):
            if ch == "*":
                events.append({"skip": 1})
                continue
            item = loci[i]
            key = f"{group['id']}-{i}"
            check(key not in page["units"] and key not in page["gaps"], "seam ID conflict")
            page["units"][key] = {"text": ch, "anchor": {"kind": "seam", "point": item["grid_anchor"]},
                                  "scan": scan(item, "seam_estimate"), "source": {"index_cp": i},
                                  "style": {"face": "small"}}
            events.append(key)
        page["flows"].append({"id": group["id"], "role": "seam", "between": {"right": right, "left": left},
                              "items": events, "source": {k: group[k] for k in
                              ("placement", "start_row", "source_range_utf16")}})


def convert(doc, gj, digest):
    check(doc["schema_version"] == "kangxi-page-annotation/2.0", "expected 2.0 input")
    known = {"schema_version", "page_id", "view_id", "image", "source", "annotation_status",
             "page_content", "page_layout", "frame_annotation", "frame_edges", "layout_detection",
             "columns", "regions", "cells", "glyphs", "marks", "transcription", "reading_order",
             "seams", "inner_rules", "provenance"}
    extra = doc.keys() - known
    check(not extra, f"unknown 2.0 extension, review before migration: {sorted(extra)}")
    check("conversion" not in doc["provenance"], "reserved conversion provenance already present")
    check(doc["source"]["source_page"] == gj["page"] and doc["provenance"]["source_text_sha256"] == gj["sha256"],
          "source identity or digest mismatch")
    check(doc["transcription"] == gj["transcription"], "source transcription mismatch")
    for key in ("design", "rhyme"):
        check(doc["page_layout"].get(key) == gj.get(key), f"source {key} mismatch")
    check(doc.get("inner_rules") == gj.get("rules"), "source rules mismatch")
    check_layout(doc)
    check_inner_rules(doc)
    check_page_content(doc)
    page = {k: doc[k] for k in ("page_id", "view_id", "source", "image", "annotation_status")}
    page["schema_version"] = VERSION
    page["provenance"] = doc["provenance"] | {"conversion": {"version": "2-to-3/1", "input_sha256": digest}}
    page.update(layout=layout_layer(doc, gj), units={}, gaps={}, flows=[], marks=[])
    body_slots(page, doc, gj)
    seam_flows(page, doc, gj)
    bind_design(page, doc["page_layout"].get("design", {}))
    for mark in doc["marks"]:
        kind = mark["class"]
        obj = {"id": mark["id"], "kind": kind, "targets": mark["target_glyph_ids"],
               "scan": scan(mark, "ring" if kind == "circle" else "outline")}
        if kind == "book-title-box":
            obj.update(group=mark["source_overlay_id"], rect=mark["grid_bbox"], open_edges=mark["open_edges"])
        page["marks"].append(obj)
    if doc["frame_annotation"]:
        page["frame"] = frame_layer(doc["frame_annotation"], doc["frame_edges"])
    if "inner_rules" in doc:
        page["rules"] = rule_layer(doc["inner_rules"])
    if "page_content" in doc:
        page["page_content"] = content_layer(doc["page_content"])
    coverage = {"body": "partial" if doc["glyphs"] else "explicit_none", "ink": "unannotated",
                "rules": "unknown" if "rules" not in page else
                "partial" if page["rules"]["segments"] else "explicit_none"}
    for key in ("page_content", "figures", "marks", "frame", "gaps"):
        if page.get(key):
            coverage[key] = "partial"
    page["coverage"] = coverage
    return page
