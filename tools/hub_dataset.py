#!/usr/bin/env python3
"""Build the raw dataset for Hugging Face and ModelScope on the work volume."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

from annotation_v3 import VERSION, read_flow
from check_collections import check_collection, checked_path, read_json, sha256


REPO_ID = "jiaowenjun/kxzd-ocr"
# ModelScope restored kwyd-05781 in 924157b. Record only active exclusions here.
UNAVAILABLE_IMAGES: dict[str, dict[str, str]] = {}


def metadata(folder: Path, manifest: dict | None = None):
    """Yield one ImageFolder example per scan. Coverage is not a transcription."""
    if manifest is None:
        manifest = read_json(folder / "manifest.json")
    coverage = {r["page"]: r["status"] for r in read_json(folder / "labels/coverage.json")["pages"]}
    for row in manifest["pages"]:
        image = row["image"]
        if image is None:
            continue
        relative = checked_path(image["path"]).relative_to("images")
        page_id = row["page_id"]
        annotation = f"labels/annotations/{page_id}.json"
        missing = coverage.get(row["page"])
        doc = {} if missing else read_json(folder / annotation)
        status = doc.get("annotation_status", {})
        yield {
            "file_name": relative.as_posix(),
            "page_id": page_id,
            "page": row["page"],
            "collection": folder.name,
            "text": read_flow(doc)[0] if doc.get("schema_version") == VERSION else doc.get("transcription"),
            "page_kind": None if missing else doc.get("page_content", {}).get("kind", "body"),
            "has_annotation": not missing,
            "transcription_status": missing or status.get("transcription", "unknown"),
            "layout_status": status.get("layout_geometry"),
            "annotation_path": None if missing else "../" + annotation,
            "width": image["width"],
            "height": image["height"],
        }


def card(counts: list[tuple[str, str, int, int, int]], version: str, notes: tuple[str, ...] = (),
         examples: dict[str, dict] | None = None) -> str:
    lines = ["---", "language:", "- zh", "tags:", "- ocr", "- chinese-classics", "configs:"]
    for index, (identifier, name, *_) in enumerate(counts):
        lines.append(f"- config_name: {identifier}")
        if index == 0:
            lines.append("  default: true")
        lines.extend(["  data_files:", "  - split: train", f'    path: "data/{name}/images/*"'])
    pages, scans, labels = (sum(row[i] for row in counts) for i in range(2, 5))
    lines.extend([
        "---", "", "# 《康熙字典》武英殿本 OCR 数据集", "",
        f"数据版本 [{version}](https://github.com/jiaowenjun/kxzd-ocr-dataset/tree/{version})。"
        "各分集版本见对应的 `manifest.json`。", "",
        f"共 {len(counts)} 个分集，{pages:,} 个页目，{scans:,} 张原扫描图，{labels:,} 份单页标注。",
        *notes,
        "每个分集可以单独加载。每行对应一张扫描图，包含原书页码、转写文字、标注状态和标注路径。",
        "数据适合古籍 OCR、版面分析、异体字研究、全文检索和数字化阅读。",
        "查看器支持原图、排版正文、OCR 文本和标注图层联动。",
        "",
        "![原始扫描图与标注层示意](https://raw.githubusercontent.com/jiaowenjun/kxzd-ocr-dataset/main/docs/images/viewer-annotation-example.png)",
        "",
        "左侧是原始扫描图，右侧是根据单页 JSON 绘制的标注层示意。实际使用请以仓库中的 JPG 和 JSON 为准。",
        "",
        "| 分集 | 配置名 | 页目 | 原图 | 标注 |",
        "| --- | --- | ---: | ---: | ---: |",
    ])
    if examples:
        lines[-2] += " 示例页 |"
        lines[-1] += " --- |"
    for key, name, n, i, a in counts:
        row = f"| {name} | `{key}` | {n} | {i} | {a} |"
        if examples:
            sample = examples[name]
            base = f"https://www.modelscope.cn/datasets/{REPO_ID}/resolve/master/data/{quote(name)}"
            image = f"{base}/images/{quote(sample['file_name'])}?view=true"
            row += f" [第 {sample['page']} 页原图]({image})"
            if sample["has_annotation"]:
                label = f"{base}/labels/annotations/{sample['page_id']}.json?view=true"
                row += f" · [标注]({label})"
            row += " |"
        lines.append(row)
    lines.extend([
        "", "## 标注内容", "",
        "单页格式为 `kangxi-page-annotation/3.0`。预览行的 `text` 按 `flows` 的 `body` 流生成，保留异体字、扩展字符、空格和换行。",
        "`page_kind` 为 `body` 的行有正文。其余有标注的行通过 `page_content` 记录页面类别、题字或其他可见内容。"
        "书衣、扉页、印记及空栏不计入正文，不能仅凭正文为空判断纸面空白。",
        "`units` 和 `gaps` 分别记录文字单元和显式空位。列缝字有独立文字流，不计入正文。"
        "组合字使用 `composition`，圈记与书名框通过 `marks.targets` 关联文字。",
        "`frame`、`layout.columns`、`layout.runs` 和 `figures` 分别记录版框、正文栏、小字行段和图饰。",
        "部分页面的 `rules` 记录内容框内的横竖界栏，包含原图中心折线与复刻直线。空线段数组表示该页没有内部界栏。",
        "`first` 表示已初校，`machine_proposal` 表示机器版面候选，`human_derived` 表示人工整理的几何结果，`human_verified` 表示相应人工核验已经完成。",
        "`pending` 和 `unannotated` 不表示扫描页为空白，空白叶按 `page_kind` 为 `blank_leaf` 筛选。", "",
        "## 应用场景", "",
        "- **古籍 OCR**：使用原图、转写文本、字格位置和阅读顺序训练字符检测、文字识别和版面恢复模型。",
        "- **异体字研究**：利用传统字形、罕见字和 Unicode 扩展字符进行字形检索、相似度研究和识别评估。",
        "- **版面分析**：使用版框、竖排文字列、大小字区域和字格几何训练页面结构与阅读顺序模型。",
        "- **数字阅读与检索**：用转写正文支持全文搜索、页码导航、可复制文本和数字校勘。", "",
        "## 如何读取", "",
        "选择上表中的配置名，读取该分集的 `train`。这是平台加载用的单一划分，尚未划分独立的训练集和测试集。",
        "同一原书页始终以 `page_id` 标识。分集清单 `data/<集名>/manifest.json` 保留缺图页，不为它们生成预览行。无独立原图的页码不做校对或标注。",
        "图像目录中的 `metadata.jsonl` 以 `file_name` 关联同目录原图。"
        "`annotation_path` 相对于该图像目录，指向 `../labels/annotations/<page_id>.json`。",
        "标注 JSON 内部的 `image.path` 相对于分集根目录。完整几何、阅读顺序和核验状态以单页 JSON 为准。",
        "", "无标注的图片保留在预览中，`has_annotation` 为 false，`text` 和 `annotation_path` 为空。"
        "`pending` 和 `unannotated` 的原因见 `labels/coverage.json`，旧清单的 `blank` 不宜直接用作空白叶分类。",
        "`first` 表示已初校，`machine_proposal` 表示机器提出的候选几何，均不代表人工终审。",
        "", "## 下载", "",
        'Hugging Face 可以使用 `hf download jiaowenjun/kxzd-ocr --repo-type dataset --include "data/子集/**" "fonts/**" --local-dir ./kxzd-ocr`。',
        'ModelScope 可以使用 `modelscope download --dataset jiaowenjun/kxzd-ocr --include "data/子集/**" "fonts/**" --local_dir ./kxzd-ocr`。',
        'Python 用户可以使用 `datasets.load_dataset("jiaowenjun/kxzd-ocr", "zi", split="train")` 读取 Hugging Face 分集。',
        "", "## 来源与使用条件", "",
        "[数据源、格式规范与问题反馈](https://github.com/jiaowenjun/kxzd-ocr-dataset) · "
        "[标注查看器](https://github.com/jiaowenjun/kxzd-dataset-viewer)",
        "", "配套字体见 `fonts/`。大字为 `kxzd-wyd-large.ttf`，小字为 `kxzd-wyd-small.ttf`。"
        "小字请使用合并版。校验清单见 `fonts/SHA256SUMS`。"
        "本批扫描图、转写标注及配套字体的再分发条件尚未核实（`unverified`）。"
        "请在进一步使用和分发前核对来源与许可。", "",
    ])
    return "\n".join(lines)


def prepare(root: Path, output: Path, entries: list[dict], platform: str = "hf",
            hash_images: bool = True) -> dict[str, Path]:
    """Validate source files first. Generate platform metadata outside the source tree."""
    version = (root / "VERSION").read_text(encoding="utf8").strip()
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("VERSION 必须为 v主版本.次版本.修订号")
    if not entries or len({e["id"] for e in entries}) != len(entries):
        raise ValueError("catalog 分集为空或重复")
    paths = {"data/catalog.json": root / "data/catalog.json"}
    counts = []
    seen = set()
    unavailable = UNAVAILABLE_IMAGES.get(platform, {})
    notes = []
    examples = {}
    for entry in entries:
        name = entry["name"]
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", entry["id"]):
            raise ValueError(f"分集 ID 无效 {entry['id']}")
        if checked_path(name).name != name or entry["manifest"] != f"{name}/manifest.json":
            raise ValueError(f"分集目录无效 {name}")
        folder = root / "data" / name
        manifest = read_json(folder / "manifest.json")
        if any(s["rights_status"] == "restricted" for s in manifest["sources"]):
            raise ValueError(f"{name} restricted")
        pages, scans, labels = check_collection(root, entry, hash_images)
        for rel in ("manifest.json", "README.md", "labels/coverage.json"):
            paths[f"data/{name}/{rel}"] = folder / rel
        for row in manifest["pages"]:
            key = row["page_id"]
            if key in seen:
                raise ValueError(f"重复 page_id {key}")
            seen.add(key)
            if row["image"] and key in unavailable:
                note = unavailable[key]
                row.update(image=None, image_status="not_available", image_note=note)
                notes.append(note)
                continue
            if row["image"] and hash_images:
                rel = row["image"]["path"]
                if checked_path(rel).parent.as_posix() != "images":
                    raise ValueError(f"图片必须直接位于 images/ 下 {rel}")
                paths[f"data/{name}/{rel}"] = folder / rel
        available = sum(row["image"] is not None for row in manifest["pages"])
        if not available:
            raise ValueError(f"{name} 没有可供预览的扫描图")
        counts.append((entry["id"], name, pages, available, labels))
        if available != scans:
            rel = f"data/{name}/manifest.json"
            paths[rel] = output / rel
            paths[rel].parent.mkdir(parents=True, exist_ok=True)
            paths[rel].write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        for path in sorted((folder / "labels/annotations").glob("kwyd-*.json")):
            paths[path.relative_to(root).as_posix()] = path
        meta = f"data/{name}/images/metadata.jsonl"
        paths[meta] = output / meta
        paths[meta].parent.mkdir(parents=True, exist_ok=True)
        with paths[meta].open("x", encoding="utf8") as f:
            for record in metadata(folder, manifest):
                if platform == "ms":
                    example = examples.setdefault(name, record)
                    if ((record["has_annotation"] and not example["has_annotation"])
                            or (record["page_kind"] == "body" and example["page_kind"] != "body")):
                        examples[name] = record
                print(json.dumps(record, ensure_ascii=False, separators=(",", ":")), file=f)
    paths["README.md"] = output / "README.md"
    paths["README.md"].write_text(card(counts, version, tuple(notes), examples), encoding="utf8")
    return paths


def support_files(root: Path) -> dict[str, Path]:
    """Include the data index, public schemas and checksummed TTF files."""
    items = ("data/README.md", "docs/specs/collection-manifest.md",
             "docs/specs/page-identity.md", "docs/specs/kangxi-ocr-dataset-format.md",
             "docs/specs/kangxi-page-annotation-3.0.schema.json",
             "docs/specs/kangxi-page-annotation-2.0.md",
             "docs/specs/kangxi-page-layout-1.0.schema.json", "docs/specs/kangxi-page-content-1.0.schema.json",
             "docs/specs/kangxi-page-design-1.0.schema.json",
             "docs/specs/kangxi-inner-rules-1.0.schema.json", "fonts/README.md")
    paths = {item: root / item for item in items}
    fonts = root / "fonts"
    paths.update({f"fonts/{name}": path for name, path in font_files(fonts).items()})
    # The existing large-font URL on both hubs points to the same bytes.
    if "fonts/kxzd-wyd-large.ttf" in paths:
        paths["fonts/guji-large.ttf"] = paths["fonts/kxzd-wyd-large.ttf"]
    return paths


def font_files(folder: Path) -> dict[str, Path]:
    """Allow only TTF files verified against this directory's own manifest."""
    manifest = folder / "SHA256SUMS"
    if folder.is_symlink() or manifest.is_symlink():
        raise ValueError(f"无效的字体目录或清单 {folder}")
    paths = {"SHA256SUMS": manifest}
    lines = manifest.read_text(encoding="utf8").splitlines()
    if not lines:
        raise ValueError("字体摘要清单为空")
    for line in lines:
        digest, name = line.split(maxsplit=1)
        if checked_path(name).name != name or not name.endswith(".ttf") or name in paths:
            raise ValueError(f"无效或重复的字体路径 {name}")
        if name.startswith("guji-wuyingdian-plane"):
            raise ValueError(f"三分面小字不纳入数据集 {name}")
        path = folder / name
        if path.is_symlink() or sha256(path) != digest:
            raise ValueError(f"字体文件或摘要无效 {name}")
        paths[name] = path
    return paths


def remote_files(platform: str) -> dict[str, tuple[int, str]]:
    """Return byte lengths and content digests, excluding directory entries."""
    if platform == "hf":
        from huggingface_hub import HfApi
        files = HfApi().list_repo_tree(REPO_ID, repo_type="dataset", recursive=True)
        return {f.path: (f.size, f.lfs.sha256 if f.lfs else f.blob_id)
                for f in files if hasattr(f, "blob_id")}
    if platform == "ms":
        from modelscope_hub.api import HubApi
        files = HubApi().list_repo_files(REPO_ID, "dataset", revision="master", recursive=True)
        return {f.path: (f.size, f.sha256) for f in files if f.type == "blob"}
    raise ValueError(platform)


def changed(paths: dict[str, Path], remote: dict[str, tuple[int, str]]) -> list[str]:
    result = []
    for name, path in paths.items():
        size, digest = remote.get(name, (-1, ""))
        if size != path.stat().st_size or not digest:
            result.append(name)
            continue
        if len(digest) == 40:
            # Hugging Face returns a Git blob ID for ordinary Git files.
            content = path.read_bytes()
            local = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
        else:
            local = sha256(path)
        if local != digest:
            result.append(name)
    return result


def export(paths: dict[str, Path], output: Path, remote: dict[str, tuple[int, str]]):
    for name, path in paths.items():
        # ``TemporaryDirectory`` on macOS may be exposed through the /var
        # symlink while ``resolve()`` returns /private/var.  Check that the
        # source is an absolute regular file and reject a symlinked file
        # itself, without rejecting a valid absolute path with a symlinked
        # parent directory.
        if not path.is_absolute() or path.is_symlink() or not path.is_file():
            raise ValueError(f"无效源文件 {name}")
    for name in changed(paths, remote):
        target = output / checked_path(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(paths[name], target)
        print(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="新的外置暂存目录")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--compare", choices=("hf", "ms"), help="只导出与指定平台不同的文件")
    mode.add_argument("--platform", choices=("hf", "ms"), help="按指定平台规则导出完整副本，默认 hf")
    parser.add_argument("--skip-image-hash", action="store_true",
                        help="原图未变更时跳过原图字节摘要读取，仍检查清单、路径和标注")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    if root == output or root in output.parents or output.exists():
        parser.error("请使用仓库外尚不存在的输出目录")
    output.parent.mkdir(parents=True, exist_ok=True)
    entries = read_json(root / "data/catalog.json")["collections"]
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        skip_unchanged_images = bool(args.compare and args.skip_image_hash)
        paths = prepare(root, Path(work), entries, args.compare or args.platform or "hf",
                        hash_images=not skip_unchanged_images)
        paths.update(support_files(root))
        remote = remote_files(args.compare) if args.compare else {}
        for name in sorted(remote.keys() - paths.keys() - {".gitattributes"}):
            print(f"仅远端存在，未删除 {name}", file=sys.stderr)
        # Do not leave a partially populated publication directory on failure.
        stage = Path(work) / "stage"
        stage.mkdir()
        export(paths, stage, remote)
        stage.rename(output)


if __name__ == "__main__":
    main()
