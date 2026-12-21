#!/usr/bin/env python3
"""Create a standalone font ZIP and SHA-256 file outside the repository."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    font_root = ROOT / "fonts"
    files = sorted(
        [font_root / "README.md", font_root / "SHA256SUMS"]
        + list(font_root.glob("*.ttf"))
    )
    if not files or not all(path.is_file() for path in files):
        raise FileNotFoundError("fonts/ 缺少说明、摘要或字体文件")
    archive = args.output.resolve().with_suffix(".zip")
    archive.parent.mkdir(parents=True, exist_ok=True)
    if archive.exists():
        raise FileExistsError(archive)
    with ZipFile(archive, "w", ZIP_DEFLATED, compresslevel=6) as stream:
        for path in files:
            stream.write(path, f"fonts/{path.name}")
    checksum = archive.with_name(archive.name + ".sha256")
    checksum.write_text(f"{sha256(archive)}  {archive.name}\n", encoding="utf-8")
    print(archive)
    print(checksum)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
