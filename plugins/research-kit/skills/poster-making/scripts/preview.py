"""Render a one-slide poster .pptx with PIL and run the fit checks, without PowerPoint.

    python preview.py poster.pptx preview.png [--ppi 40] [--crop x,y,w,h] [--max-sizes 3]
                      [--min-pt 24] [--min-ppi 150] [--panel-top 4.8] [--print-scale 1.0]

Draws the slide background, rectangles, rounded rectangles, text-box fills, straight connectors with arrowheads,
pictures and text (pptx_layout.py: laid out once at 288 ppi, so wraps match export_pdf.py at any --ppi).
Checks, each printed as one line:

  FIT      text taller or wider than its box
  PAGE     shape outside the page
  OVERLAP  the text of two boxes overlaps (actual text extent, not box extent)
  SIZES    more distinct run sizes below --panel-top than --max-sizes (title bar excluded)
  SMALL    a run below --min-pt points at print size
  RES      picture below --min-ppi pixels per inch at print size (the smaller of the two axes)
  ASPECT   picture stretched (placed aspect differs from the image's by more than 1 %)
  COLOR    theme colour that the preview cannot resolve (drawn black; the PDF will differ)

--print-scale: the file's size relative to print (0.5 for poster_check.pptx). Sizes, --panel-top and ppi are
converted to print values, so the same limits apply to both files. Exit code 1 when any check fails.
Wraps match PowerPoint closely but not exactly: open the file once in PowerPoint or Google Slides before printing.
"""
from __future__ import annotations

import argparse
import io
import math
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from pptx_layout import EMU, color_of, layout_box, pil_font, placed


def iter_shapes(shapes):
    for sh in shapes:
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from iter_shapes(sh.shapes)
        else:
            yield sh


def fill_of(sh):
    try:
        return color_of(sh.fill.fore_color) if sh.fill.type == 1 else None
    except (AttributeError, TypeError):
        return None


def line_of(sh):
    try:
        return color_of(sh.line.color) if sh.line.fill.type == 1 else None
    except (AttributeError, TypeError):
        return None


def corner(sh) -> float | None:
    """roundRect radius as a fraction of the short side, clamped as PowerPoint does; None if not rounded."""
    if "roundRect" not in sh._element.xml[:2000]:
        return None
    r = min(max(sh.adjustments[0], 0.0), 0.5)
    return r or None


def draw_shape(d: ImageDraw.ImageDraw, img: Image.Image, sh, ppi: float) -> None:
    x, y = sh.left / EMU * ppi, sh.top / EMU * ppi
    w, h = sh.width / EMU * ppi, sh.height / EMU * ppi
    if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
        pic = Image.open(io.BytesIO(sh.image.blob)).convert("RGBA")
        pic = pic.resize((max(int(w), 1), max(int(h), 1)), Image.LANCZOS)
        img.paste(pic, (int(x), int(y)), pic)
        return
    if sh.shape_type == MSO_SHAPE_TYPE.LINE:
        x1, y1, x2, y2 = (v / EMU * ppi for v in (sh.begin_x, sh.begin_y, sh.end_x, sh.end_y))
        color = color_of(sh.line.color) or (0, 0, 0)
        lw = max(int(round(sh.line.width.pt / 72 * ppi)), 1)
        d.line([(x1, y1), (x2, y2)], fill=color, width=lw)
        if "tailEnd" in sh._element.xml:
            a, s = math.atan2(y2 - y1, x2 - x1), lw * 3
            d.polygon([(x2, y2), (x2 - s * math.cos(a - 0.45), y2 - s * math.sin(a - 0.45)),
                       (x2 - s * math.cos(a + 0.45), y2 - s * math.sin(a + 0.45))], fill=color)
        return
    fill, line = fill_of(sh), line_of(sh)
    if fill or line:
        lw = max(int(round(sh.line.width.pt / 72 * ppi)), 1) if line and sh.line.width else 0
        box = [x, y, x + w, y + h]
        r = corner(sh)
        if r:
            d.rounded_rectangle(box, r * min(w, h), fill=fill, outline=line, width=lw)
        else:
            d.rectangle(box, fill=fill, outline=line, width=lw)


def render(deck: Path, out: Path, ppi: float, crop=None, max_sizes: int = 3, min_pt: float = 24,
           min_ppi: float = 150, panel_top: float = 0.0, print_scale: float = 1.0) -> list[str]:
    prs = Presentation(deck)
    W, H = prs.slide_width / EMU, prs.slide_height / EMU
    slide = prs.slides[0]
    img = Image.new("RGB", (int(W * ppi), int(H * ppi)), "white")
    d = ImageDraw.Draw(img)
    try:
        bg = color_of(slide.background.fill.fore_color) if slide.background.fill.type == 1 else None
    except (AttributeError, TypeError):
        bg = None
    if bg:
        d.rectangle([0, 0, img.width, img.height], fill=bg)
    k = 1.0 / print_scale                               # file inches / points -> print inches / points
    issues: list[str] = []
    extents: list[tuple] = []
    sizes: Counter = Counter()
    for i, sh in enumerate(iter_shapes(slide.shapes)):
        name = f"#{i} {sh.name}"
        x, y, w, h = (v / EMU for v in (sh.left, sh.top, sh.width, sh.height))
        if x < -0.01 or y < -0.01 or x + w > W + 0.01 or y + h > H + 0.01:
            issues.append(f"PAGE {name}: ({x:.2f}, {y:.2f}, {w:.2f}, {h:.2f}) in on a {W:.0f} x {H:.0f} in page")
        draw_shape(d, img, sh, ppi)
        if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
            pw, ph = Image.open(io.BytesIO(sh.image.blob)).size
            eff = min(pw / max(w * k, 1e-6), ph / max(h * k, 1e-6))
            if eff < min_ppi:
                issues.append(f"RES {name}: {eff:.0f} ppi at {w * k:.2f} x {h * k:.2f} in printed ({pw} x {ph} px)")
            if h > 0 and ph > 0 and abs((pw / ph) / (w / h) - 1) > 0.01:
                issues.append(f"ASPECT {name}: image {pw}x{ph} px placed at {w:.2f} x {h:.2f} in (stretched)")
            continue
        if not (sh.has_text_frame and sh.text_frame.text.strip()):
            continue
        box = layout_box(sh)
        if box.text_h > box.height + 0.02 or box.text_w > box.width + 0.02:
            issues.append(f"FIT {name}: text {box.text_h:.2f} x {box.text_w:.2f} in, box {box.height:.2f} x "
                          f"{box.width:.2f} in :: {sh.text_frame.text[:60]!r}")
        for pa in box.paras:
            if pa.theme_color:
                issues.append(f"COLOR {name}: theme colour drawn black :: {sh.text_frame.text[:40]!r}")
            for pt in pa.sizes:
                pt_print = round(pt * k, 1)
                if y * k >= panel_top:
                    sizes[pt_print] += 1
                if pt_print < min_pt:
                    issues.append(f"SMALL {name}: {pt_print:g} pt :: {sh.text_frame.text[:40]!r}")
        frags = list(placed(box))
        if frags:
            xs = [(fx, fx + f.width()) for fx, _, f in frags]
            extents.append((name, min(a for a, _ in xs), box.top, max(b for _, b in xs), box.top + box.text_h,
                            sh.text_frame.text[:30]))
        for fx, base, f in frags:
            d.text((fx * ppi, base * ppi), f.text, font=pil_font(f.family, f.bold, f.italic,
                                                                    int(round(f.pt / 72 * ppi))),
                   fill=f.color, anchor="ls")
    for a in range(len(extents)):
        for b in range(a + 1, len(extents)):
            n1, l1, t1, r1, b1, s1 = extents[a]
            n2, l2, t2, r2, b2, s2 = extents[b]
            if min(r1, r2) - max(l1, l2) > 0.02 and min(b1, b2) - max(t1, t2) > 0.02:
                issues.append(f"OVERLAP {n1} {s1!r} / {n2} {s2!r}")
    if len(sizes) > max_sizes:
        issues.append(f"SIZES {len(sizes)} sizes below y = {panel_top} in (max {max_sizes}): "
                      + ", ".join(f"{s:g} pt x{n}" for s, n in sorted(sizes.items(), reverse=True)))
    print("run sizes at print scale (pt x paragraphs):",
          ", ".join(f"{s:g}x{n}" for s, n in sorted(sizes.items(), reverse=True)))
    if crop:
        cx, cy, cw, ch = crop
        img = img.crop((int(cx * ppi), int(cy * ppi), int((cx + cw) * ppi), int((cy + ch) * ppi)))
    img.save(out)
    return issues


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--ppi", type=float, default=40)
    ap.add_argument("--crop", type=lambda s: tuple(float(v) for v in s.split(",")), help="x,y,w,h in file inches")
    ap.add_argument("--max-sizes", type=int, default=3)
    ap.add_argument("--min-pt", type=float, default=24, help="smallest allowed run size at print scale")
    ap.add_argument("--min-ppi", type=float, default=150, help="smallest allowed picture ppi at print scale")
    ap.add_argument("--panel-top", type=float, default=0.0, help="print-scale y (in) where the panels start; "
                    "sizes above it (title bar) are not counted")
    ap.add_argument("--print-scale", type=float, default=1.0, help="file size / print size (0.5 for the check copy)")
    a = ap.parse_args()
    issues = render(a.deck, a.out, a.ppi, a.crop, a.max_sizes, a.min_pt, a.min_ppi, a.panel_top, a.print_scale)
    for m in issues:
        print(m)
    print(f"{len(issues)} issue(s); wrote {a.out}")
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()
