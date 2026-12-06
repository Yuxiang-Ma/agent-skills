"""Build a graphical abstract: one row of steps read left to right, joined by arrows, no title and no heading.

    POSTER_PRESET=ga-cell python build_ga.py        # 4 x 4 in square (Cell Press), Arial
    POSTER_PRESET=ga-elsevier python build_ga.py    # 13.28 x 5.31 cm (Elsevier), Arial

Then: preview.py --ppi 300 --min-pt <label size>, and export_pdf.py --png 300 for the journal upload
(PNG/TIFF; Cell does not accept PowerPoint). Each step is a picture with a short label under it; the last step
states the finding, not the method. Demo pictures are generated into ../assets/ga when missing.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

import parts as D
import tokens as T

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets" / "ga"
OUT = HERE.parent / "out" / f"ga_{T.PRESET}.pptx"

# (picture, label, colour role). Three to four steps; labels of a few words; the finding last, with its number.
STEPS = [
    ("problem.png", "Robots cannot see contact", "ink"),
    ("method.png", "Learn touch from human hands", "role2"),
    ("result.png", "Predicts contact on a robot, 0 robot data", "accent_dark"),
]
WIDTHS = [1.0, 1.0, 1.25]                   # relative widths within a row: the result gets the most room


def demo_assets() -> None:
    for i, (name, _, _) in enumerate(STEPS):
        p = ASSETS / name
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGB", (1200, 1200), ("#d5dbe2", "#e3ebf4", "#f8e9e2")[i % 3]).save(p)


def main() -> None:
    demo_assets()
    prs = Presentation()
    sz = prs.part._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}sldSz")
    sz.set("cx", str(T.L(T.PAGE_W)))
    sz.set("cy", str(T.L(T.PAGE_H)))
    sz.attrib.pop("type", None)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = T.C["white"]

    m = T.MARGIN + 0.04
    # Wide canvas: one row read left to right. Square or tall canvas: the first steps in a row, the finding
    # across the full width below, so no band of empty space is left (the most common rejection).
    rows = [list(range(len(STEPS)))] if T.PAGE_W / T.PAGE_H > 1.6 else [list(range(len(STEPS) - 1)), [len(STEPS) - 1]]
    gap = T.PAGE_W * 0.06                    # space that holds an arrow
    row_h = (T.PAGE_H - 2 * m - gap * (len(rows) - 1)) / len(rows)
    y = m
    for r, idx in enumerate(rows):
        usable = T.PAGE_W - 2 * m - gap * (len(idx) - 1)
        widths = [usable * WIDTHS[i] / sum(WIDTHS[j] for j in idx) for i in idx]
        label_h = max(D.text_height(STEPS[i][1], w, T.SIZE_BODY, bold=True) for i, w in zip(idx, widths)) + 0.03
        pic_h = row_h - label_h - 0.06
        x = m
        for k, (i, w) in enumerate(zip(idx, widths)):
            name, label, role = STEPS[i]
            D.picture(s, ASSETS / name, x, y, w, pic_h, valign="middle")
            D.text(s, x, y + pic_h + 0.06, w, label_h, label, size=T.SIZE_BODY, bold=True, color=role,
                   align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.TOP, name="step label")
            if k < len(idx) - 1:
                D.arrow(s, x + w + gap * 0.15, y + pic_h / 2, x + w + gap * 0.85, y + pic_h / 2, pt=T.BODY / 5)
            x += w + gap
        if r < len(rows) - 1:
            D.arrow(s, T.PAGE_W / 2, y + row_h + gap * 0.1, T.PAGE_W / 2, y + row_h + gap * 0.9, pt=T.BODY / 5)
        y += row_h + gap
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
