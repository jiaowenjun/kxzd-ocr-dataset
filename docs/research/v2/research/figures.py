import gzip
import hashlib
import io
import json
import os
import sys
from functools import lru_cache
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

original = Path(sys.argv[3])
zh = len(sys.argv) > 4


def tr(en, cn):
    return cn if zh else en


root = Path(sys.argv[1])
dest = Path(sys.argv[2])
dest.mkdir(exist_ok=True, parents=True)
md = {x["page"]: x for x in json.loads((root / "manifest.json").read_text())["pages"]}
B = "#18354B"
T = "#006860"
R = "#B03D1C"
G = "#465665"


@lru_cache(None)
def page(n):
    e = md[n]
    d = json.loads(gzip.decompress((root / e["annotation"]).read_bytes()))
    p = original / d["source"]["source_image_path"]
    if not p.is_file():
        p = original / d["image"]["path"]
    if not p.is_file():
        p = original / (d["page_id"] + ".jpg")
    assert hashlib.sha256(p.read_bytes()).hexdigest() == e["sha256"]
    im = Image.open(p).convert("RGB")
    return d, im, im.width / e["width"], im.height / e["height"]


def crop(n, box):
    _, im, s, t = page(n)
    return im.crop(
        tuple(round(x * (s if i % 2 == 0 else t)) for i, x in enumerate(box))
    )


def datum(n, i):
    d = page(n)[0]
    g = d["glyphs"][i]
    c = next(c for c in d["cells"] if c["id"] == g["cell_id"])
    return g, c


@lru_cache(None)
def bank(file):
    with TTFont(file) as ft:
        cmap = set(ft.getBestCmap())
        buf = io.BytesIO()
        ft.flavor = None
        ft.save(buf)
    return cmap, buf.getvalue()


@lru_cache(None)
def getfont(ch, fam, px):
    patterns = {
        "L": ["guji-large-*.woff2", "guji-plane*.woff2"],
        "W": ["guji-wuyingdian-plane*.woff2"],
        "S": ["guji-plane*.woff2"],
    }[fam]
    for pat in patterns:
        for file in sorted((root / "fonts").glob(pat)):
            codes, b = bank(file)
            if ord(ch) in codes:
                return ImageFont.truetype(
                    io.BytesIO(b), px, layout_engine=ImageFont.Layout.BASIC
                )
    raise ValueError((ch, fam))


def ink(ch, fam, width, height):
    face = getfont(ch, fam, 140)
    mask = face.getmask(ch, mode="L")
    a = Image.frombytes("L", mask.size, bytes(mask))
    a = a.crop(a.getbbox())
    q = min(width / a.width, height / a.height)
    return a.resize(
        (max(1, int(a.width * q)), max(1, int(a.height * q))), Image.Resampling.LANCZOS
    )


def paint(img, ch, fam, cx, cy, width, height, color="#171814"):
    a = ink(ch, fam, width, height)
    img.paste(
        color,
        (
            round(cx - a.width / 2),
            round(cy - a.height / 2),
            round(cx - a.width / 2) + a.width,
            round(cy - a.height / 2) + a.height,
        ),
        a,
    )


def label(img, x, y, text, size, fill=B, bold=False, anchor="mm"):
    path = os.environ.get(
        "LABEL_BOLD" if bold else "LABEL_NORMAL",
        "/System/Library/Fonts/Supplemental/Arial" + (" Bold" if bold else "") + ".ttf",
    )
    if zh:
        path = os.environ.get("LABEL_ZH", "/System/Library/Fonts/STHeiti Medium.ttc")
    ImageDraw.Draw(img).text(
        (x, y), text, fill, font=ImageFont.truetype(path, size), anchor=anchor
    )


def grid(n, u=80):
    d = page(n)[0]
    o = Image.new("RGB", (16 * u + 2, 24 * u + 2), "#fffefb")
    dr = ImageDraw.Draw(o)
    for x in range(0, 17, 2):
        dr.line((u * x, 0, u * x, u * 24), "#302b24", 3)
    dr.rectangle((0, 0, 16 * u, 24 * u), outline="#302b24", width=4)
    gs = {g["id"]: g for g in d["glyphs"]}
    for c in d["cells"]:
        if c["empty"]:
            continue
        g = gs[c["glyph_id"]]
        x, y, X, Y = [z * u for z in c["grid_bbox"]]
        text = g["text"]
        L = g["size_class"] == "large"
        k = 0.69 if g["circled"] else 0.84 if L else 0.8
        for j, ch in enumerate(text):
            paint(
                o,
                ch,
                "L" if L else "W",
                (x + X) / 2,
                y + (Y - y) * (j + 0.5) / len(text),
                (X - x) * k,
                (Y - y) * k / len(text),
            )
    for m in d["marks"]:
        x, y, X, Y = [z * u for z in m["grid_bbox"]]
        delta = u * 0.035
        if m["class"] == "circle":
            dr.ellipse(
                (x + 4 * delta, y + 4 * delta, X - 4 * delta, Y - 4 * delta),
                outline="black",
                width=3,
            )
        else:
            dr.line((x + delta, y, x + delta, Y), "black", 3)
            dr.line((X - delta, y, X - delta, Y), "black", 3)
            for side, coord in [("top", y), ("bottom", Y)]:
                if side not in m["open_edges"]:
                    dr.line((x + delta, coord, X - delta, coord), "black", 3)
    return o


def paste(out, pic, center, y, w, h):
    scale = min(w / pic.width, h / pic.height)
    pic = pic.resize(
        (round(pic.width * scale), round(pic.height * scale)), Image.Resampling.LANCZOS
    )
    out.paste(pic, (center - pic.width // 2, y + (h - pic.height) // 2))


def titles():
    out = Image.new("RGB", (2100, 548), "white")
    d = ImageDraw.Draw(out)
    d.line((972, 12, 972, 530), "#B8CBCF", 3)
    for x, y, box in [
        (146, 55, (910, 1230, 1059, 1668)),
        (1106, 60, (631, 2607, 775, 2952)),
        (1330, 60, (534, 674, 681, 925)),
    ]:
        paste(out, crop(312, box), x, y, 205, 417)
    label(out, 613, 68, tr("A   Two adjacent titles", "A   两个书名紧邻"), 48, B, True)
    label(
        out, 1750, 68, tr("B   One title in two parts", "B   同一书名跨行"), 46, B, True
    )
    for i, start in enumerate([13, 93]):
        for j in range(4 + i):
            x = (385 if not i else 1506) + j * (148 if not i else 121)
            paint(out, datum(312, start + j)[0]["text"], "W", x, 255, 104, 110)
            label(out, x, 366, str(start + j), 39, G)
    for x1, x2, t, c in [
        (319, 598, "o0", T),
        (620, 890, "o1", R),
        (1443, 2055, "o10", T),
    ]:
        d.line((x1, 424, x2, 424), c, 7)
        label(out, (x1 + x2) // 2, 489, t, 45, c, True)
    for x, a in [(146, "4"), (1106, "5"), (1330, "6")]:
        label(out, x, 510, tr("Col. " + a, "第" + a + "行"), 38, G)
    out.save(dest / "titles.png")


def sheet():
    n = 362
    d, im, _, _ = page(n)
    x, y, X, Y = d["frame_annotation"]["bbox_xyxy"]
    r = (0, int(y) - 38, int(X) + 40, int(Y) + 38)
    scene = im.crop(r)
    ol = Image.blend(scene, Image.new("RGB", scene.size, "white"), 0.63)
    dr = ImageDraw.Draw(ol)

    def mark(rec, color, sz, delta=0):
        a, b, c, e = rec["bbox_xyxy"]
        dr.rectangle(
            (a + delta, b - r[1] + delta, c - delta, e - r[1] - delta),
            outline=color,
            width=sz,
        )

    for c in d["columns"]:
        mark(c, T if c["class"] == "body-column" else "#683D98", 7, 2)
    for region in d["regions"]:
        if region["column_id"] in ("col-01", "col-02", "col-03", "col-04"):
            mark(region, "#0F498C", 5, 7)
    for c in d["cells"]:
        if c["column_id"] not in ("col-01", "col-02", "col-03", "col-04"):
            mark(c, "#0F498C", 4, 3)
    for m in d["marks"]:
        if not m["bbox_xyxy"]:
            continue
        a, b, c, e = m["bbox_xyxy"]
        if m["class"] == "circle":
            dr.ellipse((a + 8, b + 8 - r[1], c - 8, e - r[1] - 8), outline=R, width=9)
        else:
            dr.line((a + 4, b - r[1], a + 4, e - r[1]), R, 7)
            dr.line((c - 4, b - r[1], c - 4, e - r[1]), R, 7)
            for edge, z in [("top", b), ("bottom", e)]:
                if edge not in m["open_edges"]:
                    dr.line((a, z - r[1], c, z - r[1]), R, 7)
    mark(d["frame_annotation"], T, 9)
    out = Image.new("RGB", (2360, 1200), "white")
    for x, z, t in [
        (407, scene, tr("A   Original scan", "A   原刻扫描图")),
        (1210, ol, tr("B   Linked regions", "B   区域、行款与字格")),
        (1990, grid(n), tr("C   Body reset by cell", "C   正文按格重排")),
    ]:
        label(out, x, 40, t, 51, B, True)
        paste(out, z, x, 100, 783 if x != 1990 else 726, 1090)
    out.save(dest / "sheet.png")


def cases():
    out = Image.new("RGB", (2100, 560), "white")
    d = ImageDraw.Draw(out)
    d.line((705, 14, 705, 548), "#B8CBCF", 3)
    label(
        out,
        350,
        54,
        tr("A   A single rare form", "A   描述字形与原刻单字"),
        46,
        B,
        True,
    )
    label(
        out,
        1410,
        54,
        tr("B   The wording under scrutiny", "B   考证所涉的原刻文字"),
        46,
        B,
        True,
    )
    paste(out, crop(349, (1418, 665, 1564, 818)), 178, 118, 261, 263)
    paint(out, datum(349, 48)[0]["text"], "W", 505, 247, 217, 213)
    label(out, 174, 437, tr("Scan 349", "第 349 页"), 41, T, True)
    label(out, 504, 437, "U+E701", 41, T, True)
    label(
        out,
        351,
        518,
        tr("Column 2     /     index 48", "第 2 行     /     序号 48"),
        37,
        G,
    )
    for i in range(12):
        x = 836 + 104 * i
        g, c = datum(362, 70 + i)
        a, b, h, w = c["bbox_xyxy"]
        paste(out, crop(362, (a, b, h, w)), x, 134, 104, 104)
        paint(out, g["text"], "W", x, 336, 79, 79)
        label(out, x, 436, str(i + 70), 36, G)
    d.line((786, 262, 1199, 262), T, 6)
    d.line((1209, 262, 2032, 262), R, 6)
    label(out, 994, 520, tr("Source title", "所引书名"), 39, T, True)
    label(
        out,
        1620,
        520,
        tr("Scan 362    /    quoted passage", "第 362 页    /    所引原文"),
        39,
        R,
        True,
    )
    out.save(dest / "cases.png")


def cells():
    out = Image.new("RGB", (2100, 472), "white")
    for k, (n, i, heading, sub) in enumerate(
        [
            (
                349,
                345,
                tr("Circled large type", "带圈大字"),
                tr("1 cell, 1 code point", "一格一码位"),
            ),
            (
                540,
                171,
                tr("Stacked numeral", "数词合刻"),
                tr("1 cell, 3 code points", "一格三码位"),
            ),
            (
                3466,
                9,
                tr("Raised type", "抬头出格"),
                tr("Grid starts at y = -2", "起于网格 y = -2"),
            ),
        ]
    ):
        x = 350 + 700 * k
        if k:
            ImageDraw.Draw(out).line((x - 350, 10, x - 350, 460), "#B8CBCF", 3)
        label(out, x, 38, heading, 47, B, True)
        g, c = datum(n, i)
        paste(out, crop(n, c["bbox_xyxy"]), x - 148, 92, 208, 208)
        z = len(g["text"])
        for l, ch in enumerate(g["text"]):
            mask = ink(ch, "L", 148, 160)
            if z > 1:
                mask = mask.resize(
                    (mask.width, round(mask.height / z)), Image.Resampling.LANCZOS
                )
            a = x + 140 - mask.width // 2
            b = round(196 + (l - (z - 1) * 0.5) * 153 / z - mask.height / 2)
            out.paste("#14171a", (a, b, a + mask.width, b + mask.height), mask)
        if g["circled"]:
            ImageDraw.Draw(out).ellipse(
                (x + 43, 99, x + 237, 293), outline="black", width=4
            )
        label(out, x, 357, sub, 41, T, True)
        label(
            out,
            x,
            430,
            tr(f"Scan {n}    /    index {i}", f"第 {n} 页    /    序号 {i}"),
            38,
            G,
        )
    out.save(dest / "cells.png")


titles()
sheet()
cases()
cells()
