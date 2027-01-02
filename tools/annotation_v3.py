"""Reader and semantic checks for 3.0 page annotations. Works without 2.0 files or sidecars."""
from __future__ import annotations

from functools import lru_cache
import json
import math
from pathlib import Path

VERSION = "kangxi-page-annotation/3.0"
SPEC = Path(__file__).resolve().parents[1] / "docs/specs/kangxi-page-annotation-3.0.schema.json"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def unique(rows):
    items = {entry["id"]: entry for entry in rows}
    check(len(items) == len(rows), "duplicate ID")
    return items


def _object(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "duplicate JSON key")
    return result


def _finite(value):
    raise ValueError(f"invalid JSON number: {value}")


def loads(raw):
    return json.loads(raw, object_pairs_hook=_object, parse_constant=_finite)


@lru_cache(maxsize=1)
def schema():
    try:
        import jsonschema_rs
    except ModuleNotFoundError as exc:
        raise ValueError("3.0 validation requires tools/requirements-v3.txt") from exc
    return jsonschema_rs.Draft202012Validator(loads(SPEC.read_bytes()))


def read_flow(page, flow_id="body", *, placeholders=False):
    """Return verbatim text and an ordered ID-to-codepoint interval map for one flow."""
    flow = unique(page["flows"])[flow_id]
    text, spans = [], {}
    offset = 0
    for item in flow["items"]:
        if isinstance(item, str):
            if item in page["gaps"]:
                text.append(" ")
            else:
                word = page["units"][item]["text"]
                text.append(word)
                spans[item] = [offset, offset + len(word)]
                offset += len(word)
        elif "break" in item:
            text.append("\n")
        elif placeholders:
            text.append("*" * item["skip"])
    return "".join(text), spans


def _rect(box, where):
    x, y, r, b = box
    check(all(math.isfinite(v) for v in box) and x < r and y < b, f"{where}: invalid rectangle")


def _scan(item, extent, image, *, line=False):
    loc = item["scan"]
    check(loc["extent"] == extent, f"wrong scan extent for {extent}")
    if loc["status"] == "unannotated":
        return
    check(("polyline" in loc) == line, f"wrong geometry for {extent}")
    if "xyxy" in loc:
        box = loc["xyxy"]
        _rect(box, extent)
        points = (box[:2], box[2:])
    else:
        points = loc["polyline" if line else "polygon"]
    check(all(0 <= x <= image["width"] and 0 <= y <= image["height"] for x, y in points),
          f"{extent} outside image")


def _columns(layout, image):
    cols = unique(layout["columns"])
    if not cols:
        check("grid" not in layout and "zones" not in layout and not layout["runs"], "grid without columns")
        return cols
    grid = layout["grid"]
    zones = layout.get("zones", [])
    if zones:
        check(sum(z["bands"] for z in zones) == len(cols), "zone column count")
        heights = [z["rows"] for z in zones for _ in range(z["bands"])]
    else:
        heights = [grid["height"]] * len(cols)
    last = grid["width"]
    for i, c in enumerate(cols.values()):
        _rect(c["rect"], c["id"])
        x, y, r, b = c["rect"]
        check(c["order"] == i and 0 <= x < r <= last and 0 <= y < b <= grid["height"], "column order or bounds")
        check(b - y == heights[i], "zone height")
        _scan(c, "column", image)
        last = x
    if "register" in layout:
        reg = layout["register"]
        check(reg["id"] not in cols, "register in body")
        _scan(reg, "column", image)
    return cols


def _unit(key, obj, cols, regions, image, gap):
    a = obj["anchor"]
    kind = a["kind"]
    if kind == "grid":
        check(a["column"] in cols, f"{key}: dangling column")
        c = cols[a["column"]]["rect"]
        _rect(a["rect"], key)
        x, y, r, b = a["rect"]
        check(c[0] <= x < r <= c[2] and b <= c[3], f"{key}: grid address outside column")
        if "band_box" in obj.get("replica", {}):
            box = obj["replica"]["band_box"]
            _rect(box, key)
            check(0 <= box[0] < box[2] <= 1 and 0 <= box[1] < box[3] <= c[3] - c[1],
                  f"{key}: band_box outside zone")
    elif kind == "free":
        check(a["region"] in regions, "unknown free region")
        check(obj["scan"]["status"] != "unannotated" or obj.get("replica"), "unlocated free unit")
    _scan(obj, {"grid": "slot", "seam": "seam_estimate", "free": "region"}[kind], image)
    if gap:
        return
    if "ink" in obj:
        _scan({"scan": obj["ink"]}, "ink", image)
    text = obj["text"]
    composition = obj.get("composition")
    if composition in ("diagonal-rl", "horizontal-rl", "two-columns"):
        check(len(text) in ((3, 4) if composition == "two-columns" else (2,)), f"{key}: composition length")
    previous = 0
    for part in obj.get("parts", []):
        start, end = part["span_cp"]
        check(previous <= start < end <= len(text) and part.get("text", text[start:end]) == text[start:end],
              f"{key}: invalid component interval")
        if "scan" in part:
            _scan(part, "ink", image)
        previous = end


def _flows(page, cols, slots):
    flows = unique(page["flows"])
    check("body" in flows and flows["body"]["role"] == "body", "missing body flow")
    seen = set()
    rank = {}
    for f in flows.values():
        role = f["role"]
        cp = 0
        column_index = 0
        if role == "seam":
            pair = f["between"]
            check(pair["right"] in cols and pair["left"] in cols, "unknown seam column")
            right, left = cols[pair["right"]], cols[pair["left"]]
            x, top, _, bottom = right["rect"]
            check(right["order"] + 1 == left["order"] and x == left["rect"][2]
                  and left["rect"][1::2] == [top, bottom], "nonadjacent seam")
            src = f["source"]
            start = src["start_row"]
            check((start is None and src["placement"] == "segments") or
                  (start is not None and src["placement"] == "run" and 1 <= start <= bottom - top),
                  "invalid seam placement")
            lo, hi = src["source_range_utf16"]
            check(lo < hi, "invalid seam source range")
            last = top
        for i, event in enumerate(f["items"]):
            if not isinstance(event, str):
                if "break" in event:
                    column_index += 1
                else:
                    cp += event["skip"]
                continue
            check(event in slots and event not in seen, f"{event}: unresolved or repeated flow item")
            seen.add(event)
            obj = slots[event]
            a = obj["anchor"]
            if role == "body":
                check(a["kind"] == "grid" and cols[a["column"]]["order"] == column_index,
                      f"{event}: wrong body column")
                rank[event] = i
            elif role == "seam":
                check(a["kind"] == "seam" and obj["source"]["index_cp"] == cp and len(obj["text"]) == 1
                      and obj["text"] != "*", f"{event}: seam index")
                px, py = a["point"]
                check(px == x and last < py < bottom, f"{event}: seam anchor")
                last = py
                cp += 1
            else:
                check(a["kind"] == "free", "non-free item in ancillary flow")
        if role == "body":
            check(column_index == len(cols), "missing or excess line breaks")
    check(seen == slots.keys(), "unreferenced slots")
    return rank


def _runs(layout, slots, rank, image):
    runs = unique(layout["runs"])
    used, paired = set(), set()
    for run in runs.values():
        _rect(run["rect"], "run")
        _scan(run, "run", image)
        prev = None
        for member in run["members"]:
            check(member in rank and member not in used and slots[member]["anchor"]["column"] == run["column"],
                  "invalid or shared run member")
            check(prev is None or rank[member] == prev + 1, "run order")
            prev = rank[member]
            used.add(member)
    for group in unique(layout.get("parallel_groups", [])).values():
        prev, col = -1, None
        for rid in group["runs"]:
            check(rid in runs and rid not in paired, "invalid parallel group")
            start = rank[runs[rid]["members"][0]]
            check(prev < start and (col is None or runs[rid]["column"] == col), "parallel group order")
            prev, col = start, runs[rid]["column"]
            paired.add(rid)


def _rules(rules, image):
    width, height = rules["view_box"]
    lines = {}
    for segment in unique(rules["segments"]).values():
        _scan(segment, "outline", image, line=True)
        x, y, r, b = segment["replica"]["line"]
        if segment["axis"] == "vertical":
            check(0 < x == r < width and 0 <= y < b <= height, "vertical rule")
            dim, axis, start, end = 1, x, y, b
        else:
            check(0 < y == b < height and 0 <= x < r <= width, "horizontal rule")
            dim, axis, start, end = 0, y, x, r
        spans = lines.setdefault((dim, axis), [])
        check(not any(start < hi and end > lo for lo, hi in spans), "overlapping rule segments")
        spans.append((start, end))
        prev = -1
        for pt in segment["scan"].get("polyline", []):
            check(pt[dim] > prev, "rule point order")
            prev = pt[dim]


def validate(page):
    """Require a conforming 3.0 document and validate references independently of any legacy file."""
    schema().validate(page)
    try:
        _validate(page)
    except KeyError as exc:
        raise ValueError(f"unresolved field or ID: {exc}") from exc


def _validate(page):
    image = page["image"]
    check(page["page_id"] == "kwyd-%05d" % page["source"]["source_page"], "wrong page identity")
    units, gaps = page["units"], page["gaps"]
    check(units.keys().isdisjoint(gaps), "unit/gap collision")
    slots = units | gaps
    layout = page["layout"]
    cols = _columns(layout, image)
    content = page.get("page_content", {})
    elements = unique(content.get("elements", []))
    figures = unique(page.get("figures", []))
    regions = set(elements) | set(figures)
    check(len(regions) == len(elements) + len(figures), "ambiguous region")
    for item in elements.values():
        _scan(item, "region", image)
    for art in figures.values():
        if "scan" in art:
            _scan(art, "figure", image)
    for key, item in slots.items():
        _unit(key, item, cols, regions, image, key in gaps)
    rank = _flows(page, cols, slots)
    _runs(layout, slots, rank, image)
    marks = unique(page["marks"])
    groups = {}
    for m in marks.values():
        targets = m["targets"]
        check(len(targets) == len(set(targets)) and all(t in units for t in targets), "dangling mark")
        ring = m["kind"] == "circle"
        _scan(m, "ring" if ring else "outline", image)
        if not ring:
            _rect(m["rect"], "book title")
            x, y, r, b = m["rect"]
            group = groups.setdefault(m["group"], set())
            check(group.isdisjoint(targets), "title fragments share targets")
            group.update(targets)
            check(all(t in rank for t in targets) and targets == sorted(targets, key=rank.get),
                  "title target order")
            for t in targets:
                left, top, right, bottom = units[t]["anchor"]["rect"]
                check(x <= left < right <= r and y <= top < bottom <= b, "target outside title fragment")
    frame = page.get("frame")
    if frame:
        _scan(frame, "outline", image)
        check(frame["scan"]["status"] == page["annotation_status"]["frame_geometry"], "frame status conflict")
        sides = set()
        for edge in unique(frame["edges"]).values():
            _scan(edge, "outline", image, line=True)
            check(edge["side"] not in sides, "duplicate frame side")
            sides.add(edge["side"])
    statuses = page["annotation_status"]
    if not frame or frame["scan"]["status"] == "unannotated":
        check(statuses["frame_geometry"] == "unannotated", "frame verification without frame")
    if not frame or not frame["edges"]:
        check(statuses["frame_edges"] == "unannotated", "edge verification without edges")
    if "rules" in page:
        _rules(page["rules"], image)
    body = any(uid in units for uid in rank)
    check(body or content, "missing non-body observation")
    facts = {"body": body, "page_content": content, "rules": page.get("rules", {}).get("segments"),
             "gaps": gaps, "frame": frame, "marks": marks, "figures": figures,
             "ink": any(u.get("ink", {}).get("status", "unannotated") != "unannotated" for u in units.values())}
    for name, value in facts.items():
        if value:
            check(page["coverage"].get(name) not in ("explicit_none", "unannotated"), f"coverage conflicts with {name}")
    refs = {"unit": units, "gap": gaps, "mark": marks, "column": cols, "region": elements, "figure": figures,
            "run": unique(layout["runs"]), "flow": unique(page["flows"])}
    for link in page.get("relations", []):
        for end in (link["from"], link["to"]):
            check(end["type"] in refs, "unknown relation type")
            if end.get("page_id", page["page_id"]) == page["page_id"]:
                check(end["id"] in refs[end["type"]], "dangling relation")
