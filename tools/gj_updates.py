"""List stale page annotations or stage fresh guji-ocr exports for review."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from annotation_v3 import VERSION, check, loads, validate
from audit_v3 import attach, audit, digest, encode, restore
from convert_v3 import convert
from check_collections import SHA256, check_inner_rules, check_layout, check_page_content, checked_path, read_json, sha256


BRIDGE = Path(__file__).with_name("gj_layout_v3.mjs")


def source_pages(guji, numbers):
    # Spool the source verification to the configured external temporary directory.
    with tempfile.TemporaryFile() as spool:
        subprocess.run(["node", str(BRIDGE), str(guji)], input=encode(numbers), stdout=spool, check=True)
        spool.seek(0)
        for n in numbers:
            data = loads(spool.readline())
            check(data["page"] == n, "source projection order")
            yield data
        check(not spool.read(1), "unexpected source projection")


def empty_draft(text: str, page: int) -> bool:
    """A structural grid with only blank slots has no OCR text to promote."""
    lines = [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("//%")]
    if lines == [f"@{page}"]:
        return True
    header = re.fullmatch(rf"@{page} \[(\d+)列×\d+字 全大字\]", lines[0]) if lines else None
    return bool(header and len(lines) - 1 == int(header[1]) and all(line == "*$" for line in lines[1:]))


def source_hash(doc: dict, page: dict) -> str:
    if doc["page_id"] != page["page_id"] or doc["source"]["source_page"] != page["page"]:
        raise ValueError(f"{page['page_id']} 标注身份不一致")
    digest = doc["provenance"]["source_text_sha256"]
    if not SHA256.fullmatch(digest):
        raise ValueError(f"{page['page_id']} 缺少有效转写稿摘要")
    return digest


def stale_pages(root: Path, gold: Path, pages: set[int] | None = None) -> dict[int, tuple[dict, Path, Path]]:
    result = {}
    seen = set()
    for entry in read_json(root / "data/catalog.json")["collections"]:
        folder = root / "data" / checked_path(entry["name"])
        coverage = {p["page"]: p["status"] for p in read_json(folder / "labels/coverage.json")["pages"]}
        for page in read_json(folder / "manifest.json")["pages"]:
            number = page["page"]
            if pages is not None and number not in pages:
                continue
            if number in seen or page["page_id"] != f"kwyd-{number:05d}":
                raise ValueError(f"页码错误或重复 {number}")
            seen.add(number)
            gj = gold / "annotations" / f"{number:04d}.gj"
            label = folder / "labels/annotations" / f"kwyd-{number:05d}.json"
            if number in coverage:
                if label.exists():
                    raise ValueError(f"{number} 同时有标注和覆盖记录")
                if page["image"] is not None and coverage[number] == "unannotated" and not empty_draft(gj.read_text(encoding="utf8"), number):
                    print(f"{number} 未标注页已有转写，需单独核对覆盖状态", file=sys.stderr)
                continue
            if source_hash(read_json(label), page) != sha256(gj):
                result[number] = page, label, gj
    if pages is not None and (missing := pages - seen):
        raise ValueError(f"未在分集清单中找到指定页码 {sorted(missing)}")
    return result


def normalize(doc: dict, page: dict, gj: Path) -> dict:
    """Verify identity before mapping the exporter’s volume path to the collection."""
    scan, image = page["image"], doc["image"]
    if not scan or not image:
        raise ValueError(f"{page['page_id']} 无独立原图，不导入标注")
    data = gj.read_bytes()
    if source_hash(doc, page) != hashlib.sha256(data).hexdigest():
        raise ValueError(f"{gj.name} 已变更，请重新导出")
    source = data.decode("utf8")
    has_design = bool(re.search(r"(?m)^[ \t]*//%layout\b", source))
    if has_design != ("design" in doc.get("page_layout", {})):
        raise ValueError(f"{gj.name} 的版式声明与导出结果不符")
    has_rules = bool(re.search(r"(?m)^[ \t]*//%(?:rules|V|H)\b", source))
    if has_rules != ("inner_rules" in doc):
        raise ValueError(f"{gj.name} 的界栏线声明与导出结果不符")
    check_inner_rules(doc)
    if "page_content" in doc:
        check_page_content(doc)
        if not empty_draft(source, page["page"]):
            raise ValueError(f"{gj.name} 源稿已有内容，须重核页面分类")
    if (any(scan[k] != image[k] for k in ("width", "height", "sha256"))
            or checked_path(image["path"]).name != checked_path(scan["path"]).name):
        raise ValueError(f"{page['page_id']} 原图不符")
    check_layout(doc)
    records = re.findall(r"(?m)^\|(?:[1-9]\d{0,2}:)?(?:[^\W_]|\*)+\$(?=[ \t]*\r?$)", source)
    if len(records) != len(doc.get("seams", [])):
        raise ValueError(f"{gj.name} 列缝标注数量不符")
    if records:
        utf16 = source.encode("utf-16-le")
        for raw, seam in zip(records, doc["seams"]):
            lo, hi = seam["source_range_utf16"]
            prefix = f"{seam['start_row']}:" if seam["start_row"] else ""
            if (not 0 <= lo < hi <= len(utf16) // 2 or raw != f"|{prefix}{seam['text']}$"
                    or utf16[2*lo:2*hi] != raw.encode("utf-16-le")):
                raise ValueError(f"{gj.name} 列缝字与源稿位置不符")
    return dict(doc, image=dict(image, path=scan["path"]))


def check_revision(old, doc, label):
    if old.get("page_content") != doc.get("page_content"):
        raise ValueError(f"{label.name} 的页面内容标注变化，需单独复核")
    for key in ("schema_version", "view_id", "source", "image", "annotation_status"):
        if old[key] != doc[key]:
            raise ValueError(f"{label.name} 的 {key} 变化，需单独复核")
    human = (old["annotation_status"].get("frame_edges") == "human_verified"
             or old["annotation_status"].get("frame_geometry", "").startswith("human_"))
    if old["schema_version"] == VERSION:
        if human and old.get("frame") != doc.get("frame"):
            raise ValueError(f"{label.name} 的人工框线变化，需单独复核")
        if "rules" in old:
            if "rules" not in doc:
                raise ValueError(f"{label.name} 的界栏线标注缺失，无界栏请保留空清单")
            keys = ("grid", "grid_profile", "split_group", "writing_mode")
            if old.get("frame") != doc.get("frame") or any(
                    old["layout"].get(k) != doc["layout"].get(k) for k in keys):
                raise ValueError(f"{label.name} 的界栏线所依附的版框或版面变化，需单独复核")
        for key in ("zones", "signature", "roster", "notes", "spine_side", "chart"):
            if key in old["layout"] and key not in doc["layout"]:
                raise ValueError(f"{label.name} 的版式标注缺失 {key}")
        if old.get("figures") and not doc.get("figures"):
            raise ValueError(f"{label.name} 的图饰标注缺失")
        if old.get("relations") or any("ink" in u or u["anchor"]["kind"] == "free"
                                       for u in old["units"].values()):
            raise ValueError(f"{label.name} 有上游无法表达的标注，需单独复核")
        return
    if human and any(old[k] != doc[k] for k in ("frame_edges", "frame_annotation")):
        raise ValueError(f"{label.name} 的人工框线变化，需单独复核")
    # 同页校改由源稿提供。禁止因旧导出器或误删声明而清空已核对的界栏。
    if "design" in old.get("page_layout", {}) and "design" not in doc.get("page_layout", {}):
        raise ValueError(f"{label.name} 的版式标注缺失")
    if "inner_rules" in old:
        if "inner_rules" not in doc:
            raise ValueError(f"{label.name} 的界栏线标注缺失，无界栏请保留空清单")
        def frame_layout(page):
            return {k: v for k, v in page.get("page_layout", {}).items() if k not in ("design", "rhyme")}
        if old.get("frame_annotation") != doc.get("frame_annotation") or frame_layout(old) != frame_layout(doc):
            raise ValueError(f"{label.name} 的界栏线所依附的版框或版面变化，需单独复核")


def stage(root: Path, changes: dict, generated: Path, output: Path, guji: Path | None = None):
    if output.exists() or output == root or root in output.parents:
        raise ValueError("请使用仓库外尚不存在的暂存目录")
    if {path.name for path in generated.glob("*.json")} != {label.name for _, label, _ in changes.values()}:
        raise ValueError("导出页集合与当前待更新页不符")
    # The guji-ocr exporter emits a 2.0 intermediate. Preserve the destination format.
    v3 = [n for n, (_, label, _) in changes.items() if read_json(label)["schema_version"] == VERSION]
    if v3:
        if guji is None:
            raise ValueError("3.0 导出需要 guji-ocr 源码目录")
        projections = source_pages(guji, v3)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "pages"
        staged.mkdir()
        for page, label, gj in changes.values():
            doc = normalize(loads((generated / label.name).read_bytes()), page, gj)
            old = loads(label.read_bytes())
            raw = (json.dumps(doc, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode()
            data = raw
            if old["schema_version"] == VERSION:
                validate(old)
                projected = convert(doc, next(projections), digest(raw))
                data = encode(projected)
                audit(doc, loads(data))
                archive = attach(raw, doc, data)
                if restore(archive, data) != raw:
                    raise ValueError(f"{label.name} 无法还原中间文件")
                side = staged / "attachments" / label.parents[2].name / (label.stem + ".migration.json.gz")
                side.parent.mkdir(parents=True, exist_ok=True)
                side.write_bytes(archive)
                doc = projected
            check_revision(old, doc, label)
            target = staged / label.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        if v3 and next(projections, None) is not None:
            raise ValueError("未消费的源稿投影")
        staged.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold", type=Path, required=True, help="guji-ocr 的 datasets/kangxi-gold 目录")
    parser.add_argument("--generated", type=Path, help="本批新导出的单页 JSON 所在目录")
    parser.add_argument("--output", type=Path, help="仓库外的全新目录，仅暂存待复核文件")
    parser.add_argument("--pages", type=int, nargs="+", help="只检查指定页码，不扫描全书")
    args = parser.parse_args()
    if bool(args.generated) != bool(args.output):
        parser.error("--generated 和 --output 需同时指定")
    root = Path(__file__).resolve().parents[1]
    try:
        changes = stale_pages(root, args.gold, set(args.pages) if args.pages else None)
    except ValueError as error:
        parser.error(str(error))
    if args.generated:
        stage(root, changes, args.generated, args.output.resolve(), args.gold.resolve().parents[1])
    for page in changes:
        print(page)


if __name__ == "__main__":
    main()
