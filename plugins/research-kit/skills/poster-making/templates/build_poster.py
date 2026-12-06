"""Build the poster .pptx from tokens.py and parts.py. A runnable starting point: replace the content, keep the
structure (one function per panel, every position derived from the grid, text stacked by measured height).

    python build_poster.py                                   # out/poster.pptx at full size
    POSTER_SCALE=0.5 python build_poster.py                  # out/poster_check.pptx, opens in PowerPoint
    POSTER_PRESET=a0-portrait python build_poster.py

Demo assets (grey placeholders, a QR code) are generated into ../assets when missing.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

import parts as D
import tokens as T

sys.path.insert(0, str(D.SKILL / "scripts"))
from assets_util import Manifest, qr_code  # noqa: E402

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
OUT = HERE.parent / "out" / ("poster.pptx" if T.SCALE == 1.0 else "poster_check.pptx")
PROJECT_URL = "https://example.org/project/"           # the page the QR code opens

TITLE = "Short Name: One Line That States the Contribution"
AUTHORS = [("First Author", "1"), ("Second Author", "2"), ("Last Author", "1")]
AFFILS = ["1 First University", "2 Second Institute"]
LOGOS = []                                             # e.g. [ASSETS / "logos" / "mit.png"]; marks only


def demo_assets() -> None:
    """Grey placeholders and the QR code, so the template builds before real figures exist."""
    m = Manifest(ASSETS)
    for name, (w, h) in {"teaser.png": (6000, 3000), "method.png": (6000, 2500)}.items():
        p = ASSETS / "fig" / name
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            im = Image.new("RGB", (w, h), "#d5dbe2")
            ImageDraw.Draw(im).rectangle([20, 20, w - 20, h - 20], outline="#344854", width=12)
            im.save(p)
        m.record(p, "placeholder")
    for r in range(3):
        for c in range(4):
            p = ASSETS / "tiles" / f"r{r}_c{c}.png"
            if not p.exists():
                p.parent.mkdir(parents=True, exist_ok=True)
                Image.new("RGB", (1200, 1200), (200 - 30 * r, 210 - 10 * c, 220)).save(p)
            m.record(p, "placeholder")
    qr = ASSETS / "fig" / "qr.png"
    if not qr.exists():
        qr_code(PROJECT_URL, qr, m)
    m.save()


def title_bar(s) -> None:
    D.rect(s, 0, 0, T.PAGE_W, T.BAR_H, fill="soft", name="title bar")
    qr = T.BAR_H - 0.5
    D.picture(s, ASSETS / "fig" / "qr.png", T.PAGE_W - T.MARGIN - 0.1 - qr, 0.25, qr, qr)
    right = T.PAGE_W - T.MARGIN - qr - 0.6
    for logo in reversed(LOGOS):                       # right to left, same height
        _, _, lw, _ = D.picture(s, logo, right - 3.0, 0.6, 3.0, T.BAR_H - 1.2, align="right", valign="middle")
        right -= lw + 0.9
    w = right - T.MARGIN - 0.6
    x = T.MARGIN + 0.5
    y = 0.12 * T.BAR_H / 4.32
    for paras, size, bold, color in [
        (TITLE, T.SIZE_TITLE, True, "ink"),
        ([[r for k, (n, a) in enumerate(AUTHORS)
           for r in ((n, None, None), (a, None, None, "sup"), (", " if k < len(AUTHORS) - 1 else "", None, None))
           if r[0]]], T.SIZE_AUTHORS, False, "ink"),
        ([[r for a in AFFILS for r in ((a.split(" ", 1)[0], None, None, "sup"), (a.split(" ", 1)[1] + "     ",
                                                                                   None, None))]],
         T.SIZE_AFFIL, False, "muted"),
    ]:
        h = D.text_height(paras, w, size, bold) + 0.05
        D.text(s, x, y, w, h, paras, size=size, bold=bold, color=color, name="title")
        y += h + 0.05


def panel_a(s, x, y, w, h) -> None:
    cy = D.panel(s, x, y, w, h, [("A. ", "accent", None), ("Problem and idea", None, None)])
    cw = w - 2 * T.PAD
    cy = D.stack(s, x + T.PAD, cy, cw, [
        ("One sentence on the gap a reader at the board should care about.", T.SIZE_BODY, "ink"),
        ([[("Idea: ", None, True), ("what we do differently, in plain words.", None, None)]], T.SIZE_BODY, "ink"),
    ])
    _, py, _, ph = D.picture(s, ASSETS / "fig" / "teaser.png", x + T.PAD, cy + 0.4, cw, y + h - cy - 1.0 - T.PAD)
    D.text(s, x + T.PAD, py + ph + 0.15, cw, 0.8, "Caption: what to look at in the figure.", size=T.SIZE_LABEL,
           color="muted", align=PP_ALIGN.CENTER)


def panel_c(s, x, y, w, h) -> None:
    cy = D.panel(s, x, y, w, h, [("C. ", "accent", None), ("Method", None, None)])
    cw = w - 2 * T.PAD
    cap = "Inputs left, outputs right; colour marks the input type."
    cap_h = D.text_height(cap, cw, T.SIZE_LABEL) + 0.05
    _, py, _, ph = D.picture(s, ASSETS / "fig" / "method.png", x + T.PAD, cy + 0.2, cw,
                             y + h - T.PAD - cap_h - 0.2 - (cy + 0.2), valign="middle")
    D.text(s, x + T.PAD, py + ph + 0.15, cw, cap_h, cap, size=T.SIZE_LABEL, color="muted", align=PP_ALIGN.CENTER)


def panel_b(s, x, y, w, h) -> None:
    cy = D.panel(s, x, y, w, h, [("B. ", "accent", None), ("Results", None, None)])
    tiles = [[ASSETS / "tiles" / f"r{r}_c{c}.png" for c in range(4)] for r in range(3)]
    label_w = 4.0 * T.BODY / 50
    tile = min((w - 2 * T.PAD - label_w - 3 * 0.16) / 4, (h - (cy - y) - 6.0 * T.BODY / 50) / 3.4)
    gy = D.tile_grid(s, x + T.PAD, cy + 0.2, tiles, ["Recorded", "Ours", "Baseline"],
                     ["t+2", "t+4", "t+6", "t+8"], label_w=label_w, tile=tile, ours_rows=[1])
    D.stack(s, x + T.PAD, gy + 0.5, w - 2 * T.PAD, [
        ([[("Key result: ", None, True), ("+1.2 dB PSNR over the best baseline (Tab. 1).", None, None)]],
         T.SIZE_BODY, "ink"),
    ])
    D.text(s, x + T.PAD, y + h - T.PAD - D.text_height("x", w, T.SIZE_BODY) - 0.1, w - 2 * T.PAD,
           D.text_height("x", w, T.SIZE_BODY) + 0.05,
           [[("Take-away: ", "accent_dark", True), ("the one line people should remember.", None, None)]],
           size=T.SIZE_BODY, anchor=MSO_ANCHOR.BOTTOM, name="closing")


def main() -> None:
    demo_assets()
    prs = Presentation()
    # python-pptx refuses slide sizes over PowerPoint's 56 in limit; set them on the XML instead.
    sz = prs.part._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}sldSz")
    sz.set("cx", str(T.L(T.PAGE_W)))
    sz.set("cy", str(T.L(T.PAGE_H)))
    sz.attrib.pop("type", None)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = T.C["white"]
    if T.BAR_H:
        title_bar(s)
    left_w = (T.PAGE_W - 2 * T.MARGIN - T.GAP) * 0.55
    right_x = T.MARGIN + left_w + T.GAP
    a_h = (T.BOTTOM - T.TOP - T.GAP) * 0.5
    panel_a(s, T.MARGIN, T.TOP, left_w, a_h)
    panel_c(s, T.MARGIN, T.TOP + a_h + T.GAP, left_w, T.BOTTOM - T.TOP - a_h - T.GAP)
    panel_b(s, right_x, T.TOP, T.PAGE_W - T.MARGIN - right_x, T.BOTTOM - T.TOP)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
