#!/usr/bin/env python3
"""Build the single Wuyingdian small TTF from the archived three planes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from annotation_v3 import VERSION
from annotation_view import SYMBOLS
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [f"guji-wuyingdian-plane{p}.ttf" for p in "02f"]


def book_characters(data, optional=None):
    """Include transcription, register and glyphs, including multi-codepoint cells."""
    chars = set("康熙字典 　")
    small = set()
    count = 0
    for collection in json.loads((data / "catalog.json").read_bytes())["collections"]:
        manifest = data / collection["manifest"]
        labels = manifest.parent / "labels"
        skipped = {row["page"] for row in json.loads((labels / "coverage.json").read_bytes())["pages"]}
        for page in json.loads(manifest.read_bytes())["pages"]:
            if page["page"] in skipped:
                continue
            doc = json.loads((labels / "annotations" / (page["page_id"] + ".json")).read_bytes())
            count += 1
            if doc["schema_version"] == VERSION:
                layout = doc["layout"]
                register = layout.get("register", {}).get("source") or {}
                small.update((register.get("source_register") or "").strip("{}"))
                for unit in doc["units"].values():
                    # Only this occurrence is drawn. Require a glyph if the same character
                    # also appears as ordinary text, and keep available source glyphs.
                    if ("outline" in unit.get("replica", {}) or
                            ("chart" in layout and unit.get("kind") == "symbol" and unit["text"] in SYMBOLS)):
                        if optional is not None:
                            optional.update(map(ord, unit["text"]))
                        continue
                    face = unit.get("style", {}).get("face", layout.get("default_full_face", "large"))
                    (small if face == "small" else chars).update(unit["text"])
                continue
            chars.update(doc["transcription"])
            tail = doc["layout_detection"]["fish_tail_column"] or {}
            small.update((tail.get("source_register") or "").strip("{}"))
            for glyph in doc["glyphs"]:
                (chars if glyph["size_class"] == "large" else small).update(glyph["text"])
    if not count:
        raise ValueError("No annotated pages")
    print(f"{count} annotated pages")
    return set(map(ord, chars | small)) - {10, 13}, set(map(ord, small))


def merged_names(table):
    # The old typographic family (name 16) already omits the plane suffix.
    for record in table.names:
        if record.nameID in (1, 4):
            family = table.getName(16, record.platformID, record.platEncID, record.langID)
            record.string = family.string
        elif record.nameID in (3, 6):
            record.string = "KangxiDictionarySmallWuyingdian"
    table.names = [r for r in table.names if r.nameID not in (16, 17)]


def append_plane(font, cmap, source, wanted):
    # The three originals share the grid and hint programs. Keep the complete
    # BMP font (including GSUB and vertical forms) and its precedence on overlaps.
    if (font["head"].unitsPerEm != source["head"].unitsPerEm
            or any(font.getTableData(t) != source.getTableData(t) for t in ("fpgm", "prep", "cvt "))):
        raise ValueError("Incompatible source metrics or hinting")
    for field in ("maxFunctionDefs", "maxSizeOfInstructions", "maxStackElements"):
        setattr(font["maxp"], field, max(getattr(f["maxp"], field) for f in (font, source)))
    for cp, name in sorted(source.getBestCmap().items()):
        if cp in cmap or cp not in wanted:
            continue
        glyph = source["glyf"][name]
        if glyph.isComposite():
            raise ValueError(f"Unexpected composite U+{cp:X}")
        target = f"u{cp:X}"
        if target in font["glyf"]:
            raise ValueError(f"Duplicate glyph {target}")
        font["glyf"][target] = glyph
        font["hmtx"][target] = source["hmtx"][name]
        # Supplementary fonts lack vmtx. Use the BMP ideograph advance and origin.
        font["vmtx"][target] = (1024, 870 - getattr(glyph, "yMax", 0))
        cmap[cp] = target


def verify(path, sources, expected):
    with TTFont(path, lazy=True) as actual:
        result = actual.getBestCmap()
        if set(result) != expected or actual["maxp"].numGlyphs > 65535:
            raise ValueError("Unexpected coverage or glyph count")
        remaining = expected.copy()
        for src in sources:
            with TTFont(src, lazy=True) as original:
                before = original.getBestCmap()
                for cp in remaining.intersection(before):
                    a, b = before[cp], result[cp]
                    if (original["hmtx"][a] != actual["hmtx"][b]
                            or original["glyf"][a].compile(original["glyf"]) !=
                            actual["glyf"][b].compile(actual["glyf"])
                            or ("vmtx" in original and original["vmtx"][a] != actual["vmtx"][b])):
                        raise ValueError(f"Changed glyph or metrics U+{cp:X}")
                remaining.difference_update(before)
        if remaining:
            raise ValueError("Unverified characters")
        print(f"{len(result)} codepoints, {actual['maxp'].numGlyphs} glyphs verified")


def build(sources, output, chars, small, extra):
    with TTFont(ROOT / "fonts/kxzd-wyd-large.ttf", lazy=True) as large:
        heads = set(large.getBestCmap())
    wanted = chars | heads | extra
    with TTFont(sources[0], recalcTimestamp=False) as font:
        cmap = font.getBestCmap().copy()
        for path in sources[1:]:
            with TTFont(path) as source:
                append_plane(font, cmap, source, wanted)
        missing = (chars - heads - cmap.keys()) | (small - cmap.keys())
        if missing:
            raise ValueError(f"Missing book characters: {sorted(map(hex, missing))}")
        if len(font.getGlyphOrder()) > 65535:
            raise ValueError("Too many glyphs for a single TTF")
        for platform, encoding in [(0, 4), (3, 10)]:
            sub = CmapSubtable.newSubtable(12)
            sub.platformID, sub.platEncID, sub.language = platform, encoding, 0
            sub.cmap = cmap
            font["cmap"].tables.append(sub)
        merged_names(font["name"])
        font["OS/2"].recalcUnicodeRanges(font)
        with TemporaryDirectory(dir=output.parent) as work:
            staged = Path(work) / "kxzd-wyd-small.ttf"
            font.save(staged)
            verify(staged, sources, set(cmap))
            staged.replace(output)
    print(sha256(output.read_bytes()).hexdigest(), output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path, help="archived planes and their SHA256SUMS")
    parser.add_argument("output", type=Path, help="new TTF file")
    parser.add_argument("--extra-text", type=Path, help="additional proofreading characters (UTF-8)")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("Choose an unused output path")
    sources = [args.sources / name for name in SOURCES]
    sums = {name: digest for digest, name in
            (line.split() for line in (args.sources / "SHA256SUMS").read_text().splitlines())}
    for src in sources:
        if sha256(src.read_bytes()).hexdigest() != sums[src.name]:
            raise ValueError(f"Source checksum mismatch: {src}")
    # Proofreading additions absent from the released annotations and headwords.
    extra = set(map(ord, Path(__file__).with_name("small-font-extras.txt").read_text(encoding="utf-8").strip()))
    if args.extra_text:
        extra.update(map(ord, args.extra_text.read_text(encoding="utf-8")))
    chars, small = book_characters(ROOT / "data", optional=extra)
    build(sources, args.output, chars, small, extra)


if __name__ == "__main__":
    main()
