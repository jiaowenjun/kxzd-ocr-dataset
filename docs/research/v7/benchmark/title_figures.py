"""Redraw the panels containing title frames in Figures 2 and 5 (Pillow 13).

Use the frozen v5 plates for their bilingual headings, original scans and
cell-error map. Rebuild the four illustrated panels from the underlying data.
"""
import hashlib
import json
from functools import lru_cache
from itertools import groupby
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
V5 = HERE.parent / "v5"
CORNER = 0.3  # dataset-viewer/renderer/matrix.css: .m-book, in small cells
SONGTI = "/System/Library/Fonts/Supplemental/Songti.ttc"


def title(image, box, edges, color, stroke, unit=None):
    """Draw one fragment. Extend an open end past the mask to omit both corners."""
    x, y, right, bottom = map(int, box)
    if unit is None:
        unit = right - x
    radius = min(CORNER * unit, (right - x) / 2, (bottom - y) / 2)
    pad = (stroke - 1) // 2
    w, h = right - x + stroke, bottom - y + stroke
    scale = 8
    mask = Image.new("L", (w * scale, h * scale))
    r = round(radius * scale)
    top = -r if "top" in edges else 0
    end = mask.height - 1 + (r if "bottom" in edges else 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, top, mask.width - 1, end), radius=r, outline=255, width=stroke * scale
    )
    image.paste(color, (x - pad, y - pad, x - pad + w, y - pad + h),
                mask.resize((w, h), Image.Resampling.BOX))


@lru_cache(None)
def face(filename, size):
    return ImageFont.truetype(filename, size, layout_engine=ImageFont.Layout.BASIC)


def font_path(ch, large=False):
    if large:
        return ROOT / "fonts/guji-large.ttf"
    return ROOT / "fonts" / f"guji-wuyingdian-plane{ord(ch) >> 16:x}.ttf"


def reset(page):
    unit = 80
    image = Image.new("RGB", (16 * unit + 2, 24 * unit + 2), "#fffefb")
    draw = ImageDraw.Draw(image)
    for x in range(0, 17, 2):
        draw.line((x * unit, 0, x * unit, 24 * unit), "#302b24", 3)
    draw.rectangle((0, 0, 16 * unit, 24 * unit), outline="#302b24", width=4)
    glyphs = {g["id"]: g for g in page["glyphs"]}
    for cell in page["cells"]:
        if cell["empty"]:
            continue
        glyph = glyphs[cell["glyph_id"]]
        x, y, right, bottom = (v * unit for v in cell["grid_bbox"])
        large = glyph["size_class"] == "large"
        factor = 0.69 if glyph["circled"] else 0.84 if large else 0.8
        height = (bottom - y) / len(glyph["text"])
        for i, ch in enumerate(glyph["text"]):
            ink = face(font_path(ch, large), 140).getmask(ch, mode="L")
            mask = Image.frombytes("L", ink.size, bytes(ink))
            mask = mask.crop(mask.getbbox())
            scale = min((right - x) * factor / mask.width, height * factor / mask.height)
            w, h = int(mask.width * scale), int(mask.height * scale)
            a, b = round((x + right - w) / 2), round(y + height * (i + 0.5) - h / 2)
            image.paste("#171814", (a, b, a + w, b + h),
                        mask.resize((w, h), Image.Resampling.LANCZOS))
    for mark in page["marks"]:
        a, b, c, d = (v * unit for v in mark["grid_bbox"])
        if mark["class"] == "circle":
            pad = unit * 0.14
            draw.ellipse((a + pad, b + pad, c - pad, d - pad), outline="black", width=3)
        elif mark["class"] == "book-title-box":
            pad = unit * 0.035
            title(image, (a + pad, b, c - pad, d), mark["open_edges"], "black", 3, unit)
    return image


def overlay(page, scan):
    _, y, right, bottom = page["frame_annotation"]["bbox_xyxy"]
    origin = int(y) - 38
    scene = scan.crop((0, origin, int(right) + 40, int(bottom) + 38))
    image = Image.blend(scene, Image.new("RGB", scene.size, "white"), 0.63)
    draw = ImageDraw.Draw(image)

    def outline(record, color, width, pad=0):
        a, b, c, d = record["bbox_xyxy"]
        draw.rectangle((a + pad, b - origin + pad, c - pad, d - origin - pad),
                       outline=color, width=width)

    for col in page["columns"]:
        outline(col, "#006860" if col["class"] == "body-column" else "#683D98", 7, 2)
    first_half = {"col-01", "col-02", "col-03", "col-04"}
    for region in page["regions"]:
        if region["column_id"] in first_half:
            outline(region, "#0F498C", 5, 7)
    for cell in page["cells"]:
        if cell["column_id"] not in first_half:
            outline(cell, "#0F498C", 4, 3)
    for mark in page["marks"]:
        a, b, c, d = mark["bbox_xyxy"]
        if mark["class"] == "circle":
            draw.ellipse((a + 8, b + 8 - origin, c - 8, d - origin - 8),
                         outline="#B03D1C", width=9)
        elif mark["class"] == "book-title-box":
            title(image, (a + 4, b - origin, c - 4, d - origin), mark["open_edges"],
                  "#B03D1C", 7, c - a)
    outline(page["frame_annotation"], "#006860", 9)
    return image


def fragments(data):
    if "marks" in data:
        for mark in data["marks"]:
            if mark["class"] == "book-title-box":
                yield mark["bbox_xyxy"], mark["open_edges"]
        return

    # Use the saved reading-order groups. A predicted continuation (role 4)
    # keeps its open top even when the model missed the preceding title start.
    cells = {tuple(g): (role, box) for g, _, role, box in data["objects"]}
    for group in data["groups"]:
        runs = [list(run) for _, run in groupby(group, key=lambda g: g[0])]
        for i, run in enumerate(runs):
            role, (left, top, right, _) = cells[tuple(run[0])]
            bottom = cells[tuple(run[-1])][1][3]
            edges = ["top"] if role == 4 else []
            if i + 1 < len(runs):
                edges.append("bottom")
            yield (left, top, right, bottom), edges


def comparison(data, frame):
    x, y, right, bottom = frame
    scale = 608 / (right - x)
    # Preserve the common scan scale. The predicted frame extends into the
    # gutter at the left, top and bottom of the original comparison panel.
    left = min(x, data["frame"][0])
    top = min(y, data["frame"][1])
    dx = round((x - left) * scale)
    dy = round((y - top) * scale)
    height = round((bottom - y) * scale)
    if data["frame"][3] > bottom:
        height = round((data["frame"][3] - y) * scale) + 2  # include the bottom stroke
    image = Image.new("RGB", (608 + dx, height + dy), "#faf9f3")
    draw = ImageDraw.Draw(image)

    def pixels(box):
        a, b, c, d = box
        return (round((a - x) * scale) + dx, round((b - y) * scale) + dy,
                round((c - x) * scale) + dx, round((d - y) * scale) + dy)

    for _, text, role, box in data["objects"]:
        if role == 1:
            continue
        a, b, c, d = pixels(box)
        size = int(0.84 * min(c - a, d - b) / len(text))
        if role == 5:
            draw.ellipse((a + 2, b + 2, c - 2, d - 2), outline="#17384c", width=2)
        for i, ch in enumerate(text):
            font = face(SONGTI if ch == "□" else font_path(ch), size)
            center = ((a + c) // 2, (b + d) // 2 + (i - (len(text) - 1) / 2) * size)
            draw.text(center, ch, font=font, fill="#17384c", anchor="mm")
    for box, edges in fragments(data):
        title(image, pixels(box), edges, "#00796e", 2)
    return image, dx, dy


def main():
    collection = ROOT / "data/子集"
    page = json.loads((collection / "labels/annotations/kwyd-00362.json").read_bytes())
    scan = collection / page["image"]["path"]
    assert hashlib.sha256(scan.read_bytes()).hexdigest() == page["image"]["sha256"]
    with Image.open(scan) as source:
        layers = overlay(page, source.convert("RGB"))
    body = reset(page)
    ref, pred = (json.loads((V5 / f"results/example-{key}.json").read_bytes())
                 for key in ("reference", "prediction"))
    assert int(ref["page"]) == int(pred["page"]) == 6863
    panels = [comparison(data, ref["frame"]) for data in (ref, pred)]
    for lang in ("paper", "paper-zh"):
        src, dest = (base / lang / "figures" for base in (V5, HERE))
        sheet = Image.open(src / "sheet.png").convert("RGB")
        for center, width, panel in [(1210, 783, layers), (1990, 726, body)]:
            h = round(panel.height * width / panel.width)
            sheet.paste(panel.resize((width, h), Image.Resampling.LANCZOS),
                        (center - width // 2, 100 + (1090 - h) // 2))
        sheet.save(dest / "sheet.png")
        plate = Image.open(src / "comparison.png").convert("RGB")
        for offset, (panel, dx, dy) in zip((638, 1276), panels):
            plate.paste(panel, (offset - dx, 80 - dy))
        plate.save(dest / "comparison.png")


if __name__ == "__main__":
    main()
