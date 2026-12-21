#!/usr/bin/env python3
"""Migrate one collection from the former root-level dataset layout."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import sys


COLLECTIONS = (
    ("zi", "子集", 1, 783, ("00.总目", "01.子集")),
    ("chou", "丑集", 784, 1299, ("02.丑集",)),
    ("yin", "寅集", 1300, 1785, ("03.寅集",)),
    ("mao", "卯集", 1786, 2323, ("04.卯集",)),
    ("chen", "辰集", 2324, 2873, ("05.辰集",)),
    ("si", "巳集", 2874, 3455, ("06.巳集",)),
    ("wu", "午集", 3456, 4181, ("07.午集",)),
    ("wei", "未集", 4182, 4861, ("08.未集",)),
    ("shen", "申集", 4862, 5413, ("09.申集",)),
    ("you", "酉集", 5414, 6193, ("10.酉集",)),
    ("xu", "戌集", 6194, 6849, ("11.戌集",)),
    ("hai", "亥集", 6850, 7381, ("12.亥集",)),
    ("buyi", "補遺", 7382, 7738, ("13.补遗",)),
)

SOURCE_IDS = {
    "00.总目": "scan-00-zongmu",
    "01.子集": "scan-01-zi",
    "02.丑集": "scan-02-chou",
    "03.寅集": "scan-03-yin",
    "04.卯集": "scan-04-mao",
    "05.辰集": "scan-05-chen",
    "06.巳集": "scan-06-si",
    "07.午集": "scan-07-wu",
    "08.未集": "scan-08-wei",
    "09.申集": "scan-09-shen",
    "10.酉集": "scan-10-you",
    "11.戌集": "scan-11-xu",
    "12.亥集": "scan-12-hai",
    "13.补遗": "scan-13-buyi",
}

PENDING_REASONS = {
    9: "正文跨栏情况待处理，尚无可靠版面标签。",
    25: "正文跨栏情况待处理，尚无可靠版面标签。",
    28: "未检测到稳定的正文网格，版面标签待复核。",
    29: "未检测到稳定的正文网格，版面标签待复核。",
}


def read_json(path: Path):
    return json.loads(path.read_bytes())


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def image_source(path_value: str) -> tuple[str, str]:
    path = PurePosixPath(path_value)
    if (
        path.is_absolute()
        or ".." in path.parts
        or len(path.parts) != 3
        or path.parts[0] != "images"
        or path.suffix != ".jpg"
        or path.as_posix() != path_value
        or "\\" in path_value
    ):
        raise ValueError(f"旧清单中的图像路径无效：{path_value}")
    source_volume = path.parts[1]
    if source_volume not in SOURCE_IDS:
        raise ValueError(f"未登记的旧扫描目录：{source_volume}")
    return source_volume, path.name


def copy_verified_image(source: Path, target: Path, expected_sha256: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError(f"无效的 SHA-256：{expected_sha256}")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if target.stat().st_size == source.stat().st_size:
            if sha256(target) == expected_sha256:
                return
            raise ValueError(f"目标图片已存在但摘要不同：{target}")
        target.unlink()
    shutil.copy2(source, target)
    if sha256(target) != expected_sha256:
        target.unlink(missing_ok=True)
        raise ValueError(f"复制后 SHA-256 不符：{source}")


def collection_for(collection_id: str):
    for collection in COLLECTIONS:
        if collection[0] == collection_id:
            return collection
    raise ValueError(f"不支持的分集 ID：{collection_id}")


def migrate(source_root: Path, destination_root: Path, collection_id: str) -> None:
    collection_id, name, first_page, last_page, allowed_sources = collection_for(
        collection_id
    )
    source_root = source_root.resolve()
    destination_root = destination_root.resolve()
    old_manifest = read_json(source_root / "manifest.json")
    old_coverage = read_json(source_root / "labels/coverage.json")
    old_pages = old_manifest.get("pages")
    if not isinstance(old_pages, list):
        raise ValueError("旧 manifest.json 缺少 pages 数组")
    pages_by_number = {row.get("page"): row for row in old_pages}
    expected_numbers = set(range(first_page, last_page + 1))
    if len(pages_by_number) != len(old_pages):
        raise ValueError("旧 manifest.json 含重复页码")
    if not expected_numbers.issubset(pages_by_number):
        raise ValueError(
            f"{name} 页码不完整，缺少 "
            f"{sorted(expected_numbers.difference(pages_by_number))[:10]}"
        )

    coverage_sets = {}
    for key in ("blank", "pending", "covers"):
        values = old_coverage.get(key)
        if not isinstance(values, list):
            raise ValueError(f"旧覆盖清单缺少 {key} 数组")
        if any(type(page) is not int for page in values) or values != sorted(set(values)):
            raise ValueError(f"旧覆盖清单 {key} 页码无效")
        coverage_sets[key] = set(values)
    blank = coverage_sets["blank"] & expected_numbers
    pending = coverage_sets["pending"] & expected_numbers
    covers = coverage_sets["covers"] & expected_numbers
    if blank & pending or (blank | pending) & covers:
        raise ValueError(f"{name} 的旧覆盖状态存在重叠")

    collection_root = destination_root / "data" / name
    if collection_root.exists() and any(collection_root.iterdir()):
        # Re-running is safe only when existing image content matches source.
        print(f"继续检查已存在的分集目录：{collection_root}", file=sys.stderr)
    else:
        collection_root.mkdir(parents=True, exist_ok=True)

    new_pages = []
    seen_names = set()
    source_ids_used = set()
    image_count = 0
    image_bytes = 0
    label_count = 0
    missing_image_pages = []

    for page_number in range(first_page, last_page + 1):
        old_entry = pages_by_number[page_number]
        old_image_path = old_entry.get("image")
        page_id = f"kwyd-{page_number:05d}"
        row = {
            "page": page_number,
            "page_id": page_id,
        }
        if old_image_path is None:
            row["image_status"] = "not_available"
            row["image"] = None
            row["image_note"] = "旧版 manifest.json 未登记对应扫描图。"
            missing_image_pages.append(page_number)
        else:
            if not isinstance(old_image_path, str):
                raise ValueError(f"页 {page_number} 的旧 image 字段类型错误")
            source_volume, filename = image_source(old_image_path)
            if source_volume not in allowed_sources:
                raise ValueError(
                    f"页 {page_number} 属于 {source_volume}，不能迁入 {name}"
                )
            if filename in seen_names:
                raise ValueError(f"{name} 中原图文件名重复：{filename}")
            seen_names.add(filename)
            source_id = SOURCE_IDS[source_volume]
            source_ids_used.add(source_id)
            source_image = source_root / PurePosixPath(old_image_path)
            if not source_image.is_file():
                raise FileNotFoundError(source_image)
            relative_image_path = f"images/{filename}"
            target_image = collection_root / relative_image_path
            expected_sha = old_entry.get("sha256")
            copy_verified_image(source_image, target_image, expected_sha)
            row.update(
                {
                    "source_id": source_id,
                    "image_status": "available",
                    "image": {
                        "path": relative_image_path,
                        "width": old_entry["width"],
                        "height": old_entry["height"],
                        "sha256": expected_sha,
                    },
                }
            )
            image_count += 1
            image_bytes += target_image.stat().st_size

        label_name = f"{page_id}.json"
        old_label = source_root / "labels/annotations" / label_name
        should_have_label = page_number not in blank and page_number not in pending
        if should_have_label:
            if not old_label.is_file():
                raise FileNotFoundError(f"缺少正式标注：{old_label}")
            if old_image_path is None:
                raise ValueError(f"无原图的页存在正式标注：{page_number}")
            document = read_json(old_label)
            if (
                document.get("page_id") != page_id
                or document.get("source", {}).get("source_page") != page_number
                or document.get("image", {}).get("path") != old_image_path
            ):
                raise ValueError(f"旧标注身份或图片路径不符：{old_label}")
            document["image"]["path"] = f"images/{PurePosixPath(old_image_path).name}"
            new_label = collection_root / "labels/annotations" / label_name
            write_json(new_label, document)
            label_count += 1
        new_pages.append(row)

    if missing_image_pages and not set(missing_image_pages).issubset(blank | pending):
        unexpected = sorted(set(missing_image_pages).difference(blank | pending))
        raise ValueError(f"无图且没有覆盖说明的页：{unexpected[:20]}")

    sources = []
    for source_volume in allowed_sources:
        source_id = SOURCE_IDS[source_volume]
        if source_id not in source_ids_used:
            continue
        sources.append(
            {
                "source_id": source_id,
                "title": "康熙字典",
                "edition": "武英殿本",
                "provider": f"旧仓库扫描目录 images/{source_volume}/",
                "rights_status": "unverified",
                "rights_note": "迁移源未包含该扫描目录的授权记录。",
            }
        )
    manifest = {
        "schema_version": "kxzd-collection-manifest/1.0",
        "collection_id": collection_id,
        "collection_name": name,
        "collection_version": "1.0.0",
        "sources": sources,
        "pages": new_pages,
    }
    coverage_pages = []
    for page_number in sorted(blank):
        coverage_pages.append(
            {
                "page": page_number,
                "status": "unannotated",
                "reason": (
                    "旧覆盖清单将该页列为 blank；没有正式单页 JSON，"
                    "纸面是否空白未逐页确认。"
                ),
            }
        )
    for page_number in sorted(pending):
        coverage_pages.append(
            {
                "page": page_number,
                "status": "pending",
                "reason": PENDING_REASONS.get(
                    page_number, "旧覆盖清单标为待处理，需继续核对。"
                ),
            }
        )
    coverage_pages.sort(key=lambda row: row["page"])
    coverage = {
        "schema_version": "kxzd-label-coverage/1.0",
        "pages": coverage_pages,
    }
    readme = (
        f"# {name}\n\n"
        f"分集 ID：{collection_id}\n\n"
        f"原书页码范围：{first_page}–{last_page}\n\n"
        "页目、原图和标注以本目录下的 manifest.json、images/ 和 "
        "labels/ 为准。目录结构和发布规则见仓库 docs/。\n"
    )

    write_json(collection_root / "manifest.json", manifest)
    write_json(collection_root / "labels/coverage.json", coverage)
    (collection_root / "README.md").write_text(readme, encoding="utf-8")

    catalog_path = destination_root / "data/catalog.json"
    catalog = read_json(catalog_path)
    entries = catalog.get("collections")
    if not isinstance(entries, list):
        raise ValueError("data/catalog.json 缺少 collections 数组")
    existing = [entry for entry in entries if entry.get("id") == collection_id]
    catalog_entry = {
        "id": collection_id,
        "name": name,
        "order": next(
            index for index, item in enumerate(COLLECTIONS, start=1)
            if item[0] == collection_id
        ),
        "manifest": f"{name}/manifest.json",
    }
    if existing and existing[0] != catalog_entry:
        raise ValueError(f"catalog 已有冲突条目：{collection_id}")
    if not existing:
        entries.append(catalog_entry)
    entries.sort(key=lambda entry: entry["order"])
    write_json(catalog_path, catalog)

    print(
        f"{name} 已迁移：页目 {len(new_pages)}，原图 {image_count} "
        f"({image_bytes} bytes)，标注 {label_count}，"
        f"未标注 {len(coverage_pages)}，无图 {len(missing_image_pages)}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="旧 kxzd-dataset 工作副本")
    parser.add_argument(
        "--collection",
        required=True,
        choices=[item[0] for item in COLLECTIONS],
        help="本次迁移一个分集，完成后单独提交和推送",
    )
    parser.add_argument(
        "--destination",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="新仓库根目录，默认是当前仓库",
    )
    args = parser.parse_args()
    migrate(args.source, args.destination, args.collection)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"迁移失败：{error}")
