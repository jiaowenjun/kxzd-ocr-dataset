"""Build self-contained submission and reading bundles from the full v2 tree."""

import hashlib
import zipfile
from pathlib import Path

base = Path(__file__).resolve().parents[1]


def make(name, root, files):
    with zipfile.ZipFile(base / name, "w") as package:
        for source in sorted(files):
            entry = zipfile.ZipInfo(
                source.relative_to(root).as_posix(), (2026, 12, 19, 0, 0, 0)
            )
            entry.external_attr = 0o100644 << 16
            package.writestr(
                entry, source.read_bytes(), compress_type=zipfile.ZIP_DEFLATED
            )


for folder, archive in [
    ("paper", "KXZD-arxiv-v2.zip"),
    ("paper-zh", "KXZD-v2-zh-source.zip"),
]:
    directory = base / folder
    make(
        archive,
        directory,
        [
            directory / "main.tex",
            directory / "references.tex",
            *directory.glob("figures/*.png"),
        ],
    )
results = [
    f
    for f in (base / "research").iterdir()
    if f.suffix in {".md", ".csv", ".json", ".py", ".tex", ".txt"}
    and f.name != "package.py"
]
results += [base / "paper-zh" / "figures" / f for f in ["titles.png", "cases.png"]]
make("KXZD-research-v2.zip", base, results)


def sums(root, files, target):
    with (base / target).open("w") as f:
        for p in sorted(files):
            f.write(
                f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}\n"
            )


v1 = base.parent / "v1"
sums(v1, v1.glob("KXZD-*"), "v1-SHA256SUMS")
sums(
    base,
    [
        f
        for f in base.rglob("*")
        if f.is_file()
        and f.name != "SHA256SUMS"
        and not any(
            part.startswith(".") or part == "__pycache__"
            for part in f.relative_to(base).parts
        )
    ],
    "SHA256SUMS",
)
