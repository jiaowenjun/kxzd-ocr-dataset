#!/usr/bin/env python3
"""Create one collection ZIP and SHA256SUMS outside the repository."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_catalog() -> dict:
    return json.loads((ROOT / "data/catalog.json").read_bytes())


def collection_entry(collection_id: str) -> dict:
    for entry in read_catalog()["collections"]:
        if entry["id"] == collection_id:
            return entry
    raise ValueError(f"找不到分集：{collection_id}")


def run_check(collection_id: str) -> None:
    subprocess.run(
        [sys.executable, str(ROOT / "tools/check_collections.py")],
        cwd=ROOT,
        check=True,
    )
    if collection_id not in {entry["id"] for entry in read_catalog()["collections"]}:
        raise ValueError(f"清单中没有分集：{collection_id}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--collection", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--skip-check",
        action="store_true",
        help="跳过全仓库校验，仅在同一批打包前已完成校验时使用",
    )
    args = parser.parse_args()
    entry = collection_entry(args.collection)
    if not args.skip_check:
        run_check(args.collection)
    collection_root = ROOT / "data" / entry["name"]
    output_root = args.output.resolve()
    output_root.parent.mkdir(parents=True, exist_ok=True)
    archive = Path(str(output_root) + ".zip")
    if archive.exists():
        raise FileExistsError(archive)
    files = sorted(
        path
        for path in collection_root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    )
    manifest = json.loads((collection_root / "manifest.json").read_bytes())
    image_hashes = {
        page["image"]["path"]: page["image"]["sha256"]
        for page in manifest["pages"]
        if page.get("image_status") == "available"
    }
    checksum_rows = []
    for path in files:
        relative = path.relative_to(collection_root).as_posix()
        digest = image_hashes.get(relative) if relative.startswith("images/") else None
        checksum_rows.append(f"{digest or sha256(path)}  {relative}")
    sums = "\n".join(checksum_rows) + "\n"
    temporary_archive = archive.with_name(archive.name + ".partial")
    try:
        with ZipFile(temporary_archive, "w", ZIP_DEFLATED, compresslevel=6) as stream:
            for path in files:
                compression = (
                    ZIP_STORED if path.suffix.lower() in {".jpg", ".jpeg"} else ZIP_DEFLATED
                )
                stream.write(
                    path,
                    f"{entry['name']}/{path.relative_to(collection_root).as_posix()}",
                    compress_type=compression,
                )
            stream.writestr(f"{entry['name']}/SHA256SUMS", sums)
        os.replace(temporary_archive, archive)
        archive_sum = archive.with_name(archive.name + ".sha256")
        archive_sum.write_text(f"{sha256(archive)}  {archive.name}\n", encoding="utf-8")
    finally:
        temporary_archive.unlink(missing_ok=True)
    print(archive)
    print(archive_sum)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
