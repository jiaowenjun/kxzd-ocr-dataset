#!/usr/bin/env python3
"""Create one collection ZIP and SHA256SUMS outside the repository."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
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
        ["python3", str(ROOT / "tools/check_collections.py")],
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
    temporary_root = Path(tempfile.mkdtemp(prefix="collection-", dir=str(output_root.parent)))
    try:
        package_root = temporary_root / entry["name"]
        shutil.copytree(
            collection_root,
            package_root,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        files = sorted(path for path in package_root.rglob("*") if path.is_file())
        sums = "\n".join(
            f"{sha256(path)}  {path.relative_to(package_root).as_posix()}"
            for path in files
        ) + "\n"
        (package_root / "SHA256SUMS").write_text(sums, encoding="utf-8")
        archive = Path(str(output_root) + ".zip")
        if archive.exists():
            raise FileExistsError(archive)
        with ZipFile(archive, "w", ZIP_DEFLATED, compresslevel=6) as stream:
            for path in sorted(package_root.rglob("*")):
                if path.is_file():
                    compression = (
                        ZIP_STORED if path.suffix.lower() in {".jpg", ".jpeg"} else ZIP_DEFLATED
                    )
                    stream.write(
                        path,
                        path.relative_to(package_root.parent).as_posix(),
                        compress_type=compression,
                    )
        archive_sum = archive.with_name(archive.name + ".sha256")
        archive_sum.write_text(f"{sha256(archive)}  {archive.name}\n", encoding="utf-8")
        print(archive)
        print(archive_sum)
    finally:
        shutil.rmtree(temporary_root, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
