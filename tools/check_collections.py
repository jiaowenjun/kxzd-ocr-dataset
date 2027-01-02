#!/usr/bin/env python3
"""Check migrated collection manifests, images, labels and coverage."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re

from annotation_v3 import VERSION, loads, validate


SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def read_json(path: Path):
    return json.loads(path.read_bytes())


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def checked_path(value: str) -> PurePosixPath:
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or ".." in path.parts
        or not path.parts
        or path.as_posix() != value
        or "\\" in value
    ):
        raise ValueError(f"无效相对路径：{value!r}")
    return path


def check_inner_rules(doc: dict):
    """Validate the independent scan and replica coordinates, including unruled leaves."""
    if "inner_rules" not in doc:
        return
    rules, page = doc["inner_rules"], doc["page_id"]

    def vector(value, count):
        return (isinstance(value, list) and len(value) == count
                and all(type(x) in (int, float) and math.isfinite(x) for x in value))

    if (doc.get("view_id") != "original-scan" or not doc.get("frame_annotation")
            or not isinstance(rules, dict) or rules.get("schema_version") != "kangxi-inner-rules/1.0"
            or rules.get("coordinate_space") != "original-image-pixels"
            or rules.get("annotation_source") not in ("algorithm", "human")
            or rules.get("status") not in ("machine_proposal", "human_verified", "human_corrected")
            or not vector(rules.get("view_box"), 2) or min(rules["view_box"]) <= 0
            or not isinstance(rules.get("segments"), list)):
        raise ValueError(f"{page} 界栏线标注版本、来源或画幅无效")
    width, height = rules["view_box"]
    image = doc["image"]
    ids, spans = set(), {}
    for line in rules["segments"]:
        if (not isinstance(line, dict) or not isinstance(line.get("id"), str) or not line["id"]
                or line["id"] in ids or not vector(line.get("grid_line"), 4)):
            raise ValueError(f"{page} 界栏线标识或逻辑坐标无效")
        ids.add(line["id"])
        x, y, r, b = line["grid_line"]
        if line.get("axis") == "vertical" and 0 < x == r < width and 0 <= y < b <= height:
            dim, start, end = 1, y, b
        elif line.get("axis") == "horizontal" and 0 < y == b < height and 0 <= x < r <= width:
            dim, start, end = 0, x, r
        else:
            raise ValueError(f"{page} 界栏线方向或范围无效")
        intervals = spans.setdefault((dim, x if dim else y), [])
        if any(start < right and end > left for left, right in intervals):
            raise ValueError(f"{page} 界栏线同轴重叠")
        intervals.append((start, end))
        geom = line.get("geometry")
        if (not isinstance(geom, dict) or geom.get("type") != "polyline"
                or not isinstance(geom.get("points"), list) or len(geom["points"]) < 2):
            raise ValueError(f"{page} 界栏线须有原图折线")
        previous = -1
        for point in geom["points"]:
            if (not vector(point, 2) or not 0 <= point[0] < image["width"]
                    or not 0 <= point[1] < image["height"] or point[dim] <= previous):
                raise ValueError(f"{page} 界栏线像素坐标或点序无效")
            previous = point[dim]


def check_design(doc: dict):
    """Check references in the optional, independently versioned drawing layer."""
    layout = doc.get("page_layout", {})
    if "design" not in layout:
        return
    d, page = layout["design"], doc["page_id"]
    grid = layout.get("grid", {"width": 16, "height": 24, "large_cell_height": 2})
    bands, rows = grid["width"] // 2, grid["height"]

    def require(ok, detail):
        if not ok:
            raise ValueError(f"{page} 版式标注无效，{detail}")

    def positive(v):
        return type(v) in (float, int) and math.isfinite(v) and v > 0

    def records(key):
        items = d.get(key, [])
        require(isinstance(items, list) and all(isinstance(i, dict) for i in items), key)
        return items

    require(isinstance(d, dict) and d.get("schema_version") == "kangxi-page-design/1.0", "版本")
    require(d.get("spine_side") in ("left", "right"), "书脑方向")
    profile = d.get("profile")
    require(isinstance(profile, str) and re.fullmatch("[a-z][a-z0-9-]*", profile)
            and layout["grid_profile"] == ("none" if profile == "none" else profile + "-v1"), "网格名称")
    heights = []
    for zone in records("zones"):
        n, h = zone.get("bands"), zone.get("rows")
        require(type(n) is int and 0 < n <= bands and type(h) is int and 0 < h <= rows
                and positive(zone.get("share")) and positive(zone.get("size")), "分区尺寸")
        heights.extend([h] * n)
    if "zones" in d:
        require(len(heights) == bands and grid["large_cell_height"] == 1, "分区与页头不符")
    else:
        heights = [rows] * bands
    for key in ("signature", "roster"):
        if key in d:
            require(isinstance(d[key], dict) and d[key] and all(k.isdigit() and 1 <= int(k) <= bands
                    and isinstance(v, dict) for k, v in d[key].items()), "校准列号")
    for note in records("notes"):
        require(isinstance(note.get("text"), str) and len(note["text"]) == 3
                and note.get("side") in ("left", "right"), "夹注")
    cells = {c["glyph_id"]: c["grid_bbox"] for c in doc["cells"] if c.get("glyph_id")}
    slots = {}
    for glyph in doc["glyphs"]:
        x, y, r, b = cells[glyph["id"]]
        band = bands - math.floor(x / 2)
        require(1 <= band <= bands and b <= heights[band - 1], "字格超出分区")
        slots[band, y + 1, glyph["size_class"]] = glyph
    # 校准以大列和行号为键。空格也有实际位置，同一行并排两格时则不能靠此键区分。
    small_slots = Counter()
    if d.get("calibrated"):
        for cell in doc["cells"]:
            x, y, r, _ = cell["grid_bbox"]
            if r - x == 1:
                small_slots[bands - math.floor(x / 2), y + 1] += 1
    for key in ("placements", "calibrated", "forms"):
        seen = set()
        for item in records(key):
            n, row = item.get("band"), item.get("row")
            require(type(n) is int and type(row) is int and 0 < n <= bands and 0 < row <= heights[n - 1]
                    and (n, row) not in seen, f"{key} 格位重复或越界")
            seen.add((n, row))
            if key == "calibrated":
                require(small_slots[n, row] == 1, "calibrated 未对应唯一小字格")
            else:
                glyph = slots.get((n, row, "large"))
                require(glyph, f"{key} 未对应文字")
            if key == "forms":
                path = item.get("path")
                require(item.get("text") == glyph["text"] and not glyph.get("ligature") and not glyph.get("circled")
                        and isinstance(path, str) and re.fullmatch(r"(?:M\d+ \d+(?: \d+ \d+)+Z\s*)+", path)
                        and all(int(x) <= 128 for x in re.findall(r"\d+", path)), "原刻字形")
            else:
                box = item.get("box")
                require(positive(item.get("size")) and isinstance(box, list) and len(box) == 4
                        and all(type(x) in (int, float) and math.isfinite(x) for x in box)
                        and 0 <= box[0] < box[2] <= 1 and 0 <= box[1] < box[3] <= heights[n - 1], key)
    ids = set()
    for art in records("illustrations"):
        name, view, path = art.get("id"), art.get("view_box"), art.get("path")
        require(isinstance(name, str) and name and name not in ids and isinstance(view, list) and len(view) == 2
                and all(positive(v) for v in view) and isinstance(path, str) and path.startswith("M ")
                and re.fullmatch(r"(?:(?:[ML](?: -?\d+(?:\.\d+)?){2}|Q(?: -?\d+(?:\.\d+)?){4})(?: |$))+", path)
                and all(math.isfinite(float(v)) for v in path.split() if v not in ("M", "L", "Q")), "图饰")
        ids.add(name)


def check_layout(doc: dict):
    """Check optional layout data and its references into the base document."""
    layout = doc.get("page_layout", {})
    check_design(doc)
    if ("seams" not in doc and not layout.keys() & {"schema_version", "grid", "rhyme"}
            and not any("composition" in g for g in doc.get("glyphs", []))):
        return
    page = doc["page_id"]
    if layout.get("schema_version") != "kangxi-page-layout/1.0":
        raise ValueError(f"{page} 缺少或不支持的版面扩展版本")
    grid = layout["grid"]
    if any(type(grid[key]) is not int or grid[key] <= 0
           for key in ("width", "height", "large_cell_width", "large_cell_height")):
        raise ValueError(f"{page} 逻辑网格尺寸无效")
    columns = {c["id"]: c for c in doc["columns"] if c["class"] == "body-column"}
    for col in columns.values():
        x, y, r, b = col["grid_bbox"]
        if not (0 <= x < r <= grid["width"] and 0 <= y < b <= grid["height"]):
            raise ValueError(f"{page} 正文列超出逻辑网格")
    lengths = {"diagonal-rl": (2,), "horizontal-rl": (2,), "two-columns": (3, 4)}
    for glyph in doc.get("glyphs", []):
        if "composition" in glyph:
            if not glyph["ligature"] or len(glyph["text"]) not in lengths.get(glyph["composition"], ()):
                raise ValueError(f"{page} 同格字的排法与码点数不符")
    if "seams" not in doc:
        return
    ids = set(doc["reading_order"])
    if not isinstance(doc["seams"], list):
        raise ValueError(f"{page} seams 必须是数组")
    previous = -1
    for seam in doc["seams"]:
        right = columns.get(seam["right_column_id"])
        left = columns.get(seam["left_column_id"])
        if (not right or not left or right["order"] <= previous or left["order"] != right["order"] + 1
                or right["grid_bbox"][0] != left["grid_bbox"][2]
                or right["grid_bbox"][1::2] != left["grid_bbox"][1::2]):
            raise ValueError(f"{page} 列缝两侧须为相邻的右列和左列")
        previous = right["order"]
        x, top, _, bottom = right["grid_bbox"]
        start, text = seam["start_row"], seam["text"]
        if (seam["id"] in ids or not isinstance(text, str) or not text
                or seam["placement"] != ("segments" if start is None else "run")
                or start is not None and (type(start) is not int or not 1 <= start <= bottom - top)):
            raise ValueError(f"{page} 列缝标识、文本或起始行无效")
        ids.add(seam["id"])
        if [i["index_cp"] for i in seam["items"]] != [i for i, ch in enumerate(text) if ch != "*"]:
            raise ValueError(f"{page} 列缝字与码点位置不符")
        last_y = top
        for item in seam["items"]:
            gx, gy = item["grid_anchor"]
            x0, y0, x1, y1 = item["bbox_xyxy"]
            if (gx != x or not last_y < gy < bottom
                    or start is not None and len(text) == 1 and gy != top + start - .5
                    or not 0 <= x0 < x1 <= doc["image"]["width"]
                    or not 0 <= y0 < y1 <= doc["image"]["height"]):
                raise ValueError(f"{page} 列缝字锚点或像素框无效")
            last_y = gy


def check_page_content(doc: dict):
    """A page with no body needs an observation, not an empty OCR placeholder."""
    page = doc["page_id"]
    content = doc.get("page_content")
    text = doc.get("transcription")
    if not isinstance(text, str):
        raise ValueError(f"{page} 正文转写必须为字符串")
    if content is None:
        if not text.strip():
            raise ValueError(f"{page} 无正文且缺少页面内容标注")
        return
    if (content["schema_version"] != "kangxi-page-content/1.0" or not content["note"].strip()
            or text.strip() or doc["glyphs"] or doc["reading_order"]
            or doc["regions"] or doc["marks"] or doc.get("seams")
            or any(not c["empty"] or c["glyph_id"] is not None for c in doc["cells"])):
        raise ValueError(f"{page} 无正文页的类型、说明或读序不符")
    kind, evidence, elements = content["kind"], content["evidence"], content["elements"]
    roles = {
        "blank_leaf": set(), "front_cover": {"title", "volume", "seal"},
        "back_cover": {"stamp"}, "title_page": {"heading", "title"},
        "seal_leaf": {"seal"}, "ruled_blank": {"print_fragment"}, "marked_leaf": {"print_fragment"},
    }
    required = {"front_cover": {"title", "volume"}, "title_page": {"heading", "title"},
                "seal_leaf": {"seal"}, "marked_leaf": {"print_fragment"}}
    found = {e["role"] for e in elements}
    if kind not in roles or not required.get(kind, set()) <= found <= roles[kind]:
        raise ValueError(f"{page} 页面分类和附属内容不符")
    image = doc["image"]
    if not image or doc["view_id"] != "original-scan" or evidence["type"] != "original-scan":
        raise ValueError(f"{page} 原图来源不符")
    for element in elements:
        if element["role"] in ("heading", "title", "volume") and not (element["text"] or "").strip():
            raise ValueError(f"{page} 题字内容缺失")
        box = element["bbox_xyxy"]
        if box is None:
            if element["geometry_status"] != "unannotated":
                raise ValueError(f"{page} 附属内容无坐标时须标记未定位")
        elif (len(box) != 4
              or element["geometry_status"] not in ("machine_proposal", "human_derived", "human_verified")
              or not 0 <= box[0] < box[2] <= image["width"] or not 0 <= box[1] < box[3] <= image["height"]):
            raise ValueError(f"{page} 附属内容坐标与原图不符")


def check_annotation(path: Path, expected: str) -> dict:
    """Check the declared format before entering a version-specific validator."""
    try:
        doc = loads(path.read_bytes())
        if not isinstance(doc, dict) or doc.get("schema_version") != expected:
            raise ValueError(f"标注版本应为 {expected}")
        if expected == VERSION:
            validate(doc)
        elif expected == "kangxi-page-annotation/2.0":
            check_inner_rules(doc)
            check_layout(doc)
            check_page_content(doc)
        else:
            raise ValueError("不支持的标注格式")
        return doc
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"{path.name}: {exc}") from exc


def check_collection(root: Path, entry: dict, hash_images: bool,
                     validate_pages: set[int] | None = None) -> tuple[int, int, int]:
    name = entry["name"]
    collection_root = root / "data" / name
    manifest = read_json(collection_root / "manifest.json")
    if manifest.get("collection_id") != entry["id"]:
        raise ValueError(f"{name}: collection_id 不符")
    if manifest.get("collection_name") != name:
        raise ValueError(f"{name}: collection_name 不符")
    # 分集 2.x 切换至单页 3.0。旧分集仍可用同一工具核查，不能把一页错版当作空页。
    version = manifest.get("collection_version", "")
    if not isinstance(version, str) or not re.fullmatch(r"[12]\.\d+\.\d+", version):
        raise ValueError(f"{name}: 不支持的分集版本")
    expected = VERSION if version.startswith("2.") else "kangxi-page-annotation/2.0"
    sources = manifest.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError(f"{name}: 缺少 sources")
    source_ids = set()
    for source in sources:
        source_id = source.get("source_id")
        if not isinstance(source_id, str) or not source_id or source_id in source_ids:
            raise ValueError(f"{name}: source_id 无效或重复")
        if source.get("rights_status") not in {"unverified", "cleared", "restricted"}:
            raise ValueError(f"{name}: rights_status 无效")
        if not source.get("rights_note"):
            raise ValueError(f"{name}: 缺少 rights_note")
        source_ids.add(source_id)
    pages = manifest.get("pages")
    if not isinstance(pages, list) or not pages:
        raise ValueError(f"{name}: pages 为空")
    numbers = [row.get("page") for row in pages]
    if numbers != sorted(set(numbers)) or any(type(n) is not int or n <= 0 for n in numbers):
        raise ValueError(f"{name}: 页码不是严格递增的正整数")
    coverage = read_json(collection_root / "labels/coverage.json")
    coverage_rows = coverage.get("pages")
    if not isinstance(coverage_rows, list):
        raise ValueError(f"{name}: coverage.pages 不是数组")
    coverage_numbers = [row.get("page") for row in coverage_rows]
    if coverage_numbers != sorted(set(coverage_numbers)):
        raise ValueError(f"{name}: coverage 页码重复或无序")
    if any(row.get("status") not in {"pending", "unannotated", "blank"} for row in coverage_rows):
        raise ValueError(f"{name}: coverage status 无效")
    page_set = set(numbers)
    coverage_set = set(coverage_numbers)
    if not coverage_set.issubset(page_set):
        raise ValueError(f"{name}: coverage 包含清单外页码")
    annotation_dir = collection_root / "labels/annotations"
    actual_labels = {path.name for path in annotation_dir.glob("*.json") if path.is_file()}
    expected_labels = set()
    seen_images = set()
    image_count = 0
    label_count = 0
    for row in pages:
        page = row["page"]
        page_id = row.get("page_id")
        expected_id = f"kwyd-{page:05d}"
        if page_id != expected_id:
            raise ValueError(f"{name} 页 {page}: page_id 不符")
        status = row.get("image_status")
        image = row.get("image")
        if status == "available":
            if not isinstance(image, dict):
                raise ValueError(f"{name} 页 {page}: 缺少 image")
            if row.get("source_id") not in source_ids:
                raise ValueError(f"{name} 页 {page}: source_id 不在 sources 中")
            relative = checked_path(image.get("path", ""))
            if relative.parts[0] != "images" or relative.suffix.lower() not in {".jpg", ".jpeg"}:
                raise ValueError(f"{name} 页 {page}: image.path 不是 JPG")
            if relative in seen_images:
                raise ValueError(f"{name} 页 {page}: 重复原图")
            seen_images.add(relative)
            image_path = collection_root / relative
            if not image_path.is_file():
                raise FileNotFoundError(image_path)
            if not SHA256.fullmatch(image.get("sha256", "")):
                raise ValueError(f"{name} 页 {page}: SHA-256 格式错误")
            if hash_images and sha256(image_path) != image["sha256"]:
                raise ValueError(f"{name} 页 {page}: 图片 SHA-256 不符")
            image_count += 1
        elif status == "not_available":
            if image is not None or not row.get("image_note"):
                raise ValueError(f"{name} 页 {page}: 缺图说明不完整")
        else:
            raise ValueError(f"{name} 页 {page}: image_status 无效")
        label_path = annotation_dir / f"{page_id}.json"
        if page not in coverage_set:
            if image is None:
                raise ValueError(f"{name} 页 {page}: 无独立原图不得生成单页标注")
            if not label_path.is_file():
                raise FileNotFoundError(label_path)
            if validate_pages is None or page in validate_pages:
                document = check_annotation(label_path, expected)
                if document.get("page_id") != page_id:
                    raise ValueError(f"{name} 页 {page}: 标注 page_id 不符")
                if document.get("source", {}).get("source_page") != page:
                    raise ValueError(f"{name} 页 {page}: 标注 source_page 不符")
                document_image = document.get("image")
                if not document_image or document_image.get("path") != image["path"]:
                    raise ValueError(f"{name} 页 {page}: 标注图片路径不符")
                for key in ("width", "height", "sha256"):
                    if document_image.get(key) != image[key]:
                        raise ValueError(f"{name} 页 {page}: 标注图片 {key} 不符")
            expected_labels.add(label_path.name)
            label_count += 1
    if actual_labels != expected_labels:
        raise ValueError(f"{name}: 标注文件集合不符")
    return len(pages), image_count, label_count


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--skip-image-hash", action="store_true")
    parser.add_argument("--pages", type=int, nargs="+",
                        help="只解析并校验指定页的单页 JSON，清单和覆盖结构仍按全书检查")
    args = parser.parse_args()
    root = args.root.resolve()
    catalog = read_json(root / "data/catalog.json")
    entries = catalog.get("collections")
    if not isinstance(entries, list) or not entries:
        raise ValueError("data/catalog.json 没有分集")
    seen_ids = set()
    seen_pages = set()
    total_pages = total_images = total_labels = 0
    selected_pages = set(args.pages) if args.pages else None
    found_selected_pages = set()
    for entry in entries:
        if entry.get("id") in seen_ids:
            raise ValueError(f"重复分集 ID：{entry.get('id')}")
        seen_ids.add(entry.get("id"))
        manifest = read_json(root / "data" / entry["name"] / "manifest.json")
        if selected_pages is not None:
            found_selected_pages.update(row["page"] for row in manifest["pages"]
                                        if row["page"] in selected_pages)
        pages, images, labels = check_collection(root, entry, not args.skip_image_hash,
                                                 selected_pages)
        for row in manifest["pages"]:
            if row["page_id"] in seen_pages:
                raise ValueError(f"重复全局 page_id：{row['page_id']}")
            seen_pages.add(row["page_id"])
        total_pages += pages
        total_images += images
        total_labels += labels
        print(f"{entry['name']}: pages={pages} images={images} labels={labels}")
    if selected_pages is not None and found_selected_pages != selected_pages:
        missing = sorted(selected_pages - found_selected_pages)
        raise ValueError(f"指定页码未出现在分集清单中：{missing}")
    print(f"total: pages={total_pages} images={total_images} labels={total_labels}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        raise SystemExit(f"检查失败：{error}")
