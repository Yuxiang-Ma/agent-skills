"""Write a one-slide poster .pptx to a print PDF (vector text and shapes), and optionally a PNG, without PowerPoint.

    python export_pdf.py poster.pptx poster.pdf [--title "..."] [--subject "..."] [--png 300]

Use when PowerPoint cannot open the file (slides over 56 in) or its automation fails. Same layout as
preview.py (pptx_layout.py): text as real glyphs with the fonts embedded as subsets, background, rectangles,
rounded rectangles, text-box fills, dashed outlines and arrows as vectors, pictures at their stored resolution.
--png also writes poster.png at that dpi (graphical abstracts, social posts). Covers only the shapes the
templates write.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import pymupdf
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from pptx_layout import EMU, color_of, layout_box, placed
from preview import corner, fill_of, iter_shapes, line_of

PT = 72                     # PDF units per inch


def col(c):
    return None if c is None else tuple(v / 255 for v in c)


def draw_text(page: pymupdf.Page, sh, fonts: dict) -> None:
    for x, base, f in placed(layout_box(sh)):
        path = f.font.path
        if path not in fonts:                          # embed only the faces in use
            fonts[path] = f"f{len(fonts)}"
            page.insert_font(fontname=fonts[path], fontfile=path)
        page.insert_text((x * PT, base * PT), f.text, fontname=fonts[path], fontsize=f.pt, color=col(f.color))


def draw_line(page: pymupdf.Page, sh) -> None:
    x1, y1, x2, y2 = (v / EMU * PT for v in (sh.begin_x, sh.begin_y, sh.end_x, sh.end_y))
    c, lw = col(color_of(sh.line.color) or (0, 0, 0)), sh.line.width.pt
    if "tailEnd" not in sh._element.xml:
        page.draw_line((x1, y1), (x2, y2), color=c, width=lw)
        return
    a, s = math.atan2(y2 - y1, x2 - x1), lw * 3       # stop the shaft at the head's base, then fill the head
    page.draw_line((x1, y1), (x2 - s * 0.8 * math.cos(a), y2 - s * 0.8 * math.sin(a)), color=c, width=lw)
    tri = [(x2, y2), (x2 - s * math.cos(a - 0.45), y2 - s * math.sin(a - 0.45)),
           (x2 - s * math.cos(a + 0.45), y2 - s * math.sin(a + 0.45))]
    page.draw_polyline(tri + [tri[0]], color=c, fill=c, width=0, closePath=True)


def export(deck: Path, out: Path, title: str = "", subject: str = "", png_dpi: int = 0) -> None:
    prs = Presentation(deck)
    slide = prs.slides[0]
    doc = pymupdf.open()
    page = doc.new_page(width=prs.slide_width / EMU * PT, height=prs.slide_height / EMU * PT)
    try:
        bg = color_of(slide.background.fill.fore_color) if slide.background.fill.type == 1 else None
    except (AttributeError, TypeError):
        bg = None
    if bg and bg != (255, 255, 255):
        page.draw_rect(page.rect, color=None, fill=col(bg), width=0)
    fonts: dict = {}
    for sh in iter_shapes(slide.shapes):
        x, y, w, h = (v / EMU * PT for v in (sh.left, sh.top, sh.width, sh.height))
        if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
            page.insert_image(pymupdf.Rect(x, y, x + w, y + h), stream=sh.image.blob, keep_proportion=False)
            continue
        if sh.shape_type == MSO_SHAPE_TYPE.LINE:
            draw_line(page, sh)
            continue
        fill, line = col(fill_of(sh)), col(line_of(sh))
        if fill or line:
            lw = sh.line.width.pt if line and sh.line.width else 0
            dashes = f"[{3 * lw:.2f} {2 * lw:.2f}] 0" if 'prstDash val="dash"' in sh._element.xml else None
            page.draw_rect(pymupdf.Rect(x, y, x + w, y + h), color=line, fill=fill, width=lw,
                           dashes=dashes, radius=corner(sh))
        if sh.has_text_frame and sh.text_frame.text.strip():
            draw_text(page, sh, fonts)
    doc.subset_fonts()
    doc.set_metadata({"title": title or deck.stem, "subject": subject})
    doc.save(out, garbage=4, deflate=True)
    if png_dpi:
        png = out.with_suffix(".png")
        pymupdf.open(out)[0].get_pixmap(dpi=png_dpi, alpha=False).save(png)
        print(f"wrote {png}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--title", default="")
    ap.add_argument("--subject", default="")
    ap.add_argument("--png", type=int, default=0, metavar="DPI")
    a = ap.parse_args()
    export(a.deck, a.out, a.title, a.subject, a.png)
    print(f"wrote {a.out} ({a.out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
