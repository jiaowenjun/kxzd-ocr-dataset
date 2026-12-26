#!/usr/bin/env python3
"""Check migrated collection manifests, images, labels and coverage."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re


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


def check_collection(root: Path, entry: dict, hash_images: bool,
                     validate_pages: set[int] | None = None) -> tuple[int, int, int]:
    name = entry["name"]
    collection_root = root / "data" / name
    manifest = read_json(collection_root / "manifest.json")
    if manifest.get("collection_id") != entry["id"]:
        raise ValueError(f"{name}: collection_id 不符")
    if manifest.get("collection_name") != name:
        raise ValueError(f"{name}: collection_name 不符")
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
            if not label_path.is_file():
                raise FileNotFoundError(label_path)
            if validate_pages is None or page in validate_pages:
                document = read_json(label_path)
                if document.get("page_id") != page_id:
                    raise ValueError(f"{name} 页 {page}: 标注 page_id 不符")
                if document.get("source", {}).get("source_page") != page:
                    raise ValueError(f"{name} 页 {page}: 标注 source_page 不符")
                if status == "available":
                    document_image = document.get("image", {})
                    if document_image.get("path") != image["path"]:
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
