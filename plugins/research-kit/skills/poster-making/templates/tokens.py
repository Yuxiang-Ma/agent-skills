"""Design tokens: page, grid, type scale and colour roles. Geometry in poster inches, sizes in poster points.

Copy into <project>/poster/build/ and edit. Pick a preset with POSTER_PRESET (default below), and set
POSTER_SCALE=0.5 to emit a half-size copy that PowerPoint can open (its slide limit is 56 in).

The type scale has three panel sizes only (panel title, text, label) derived from BODY; the title bar has its own
three. Ratios come from a 72 x 48 in CoRL poster that read well from 2-3 m: body 50, panel title 78, label 40,
title 110, authors 54, affiliations 40.
"""
from __future__ import annotations

import os

from pptx.dml.color import RGBColor
from pptx.util import Emu

# name: (width in, height in, body pt, title-bar height in, font)
PRESETS = {
    "72x48": (72.0, 48.0, 50, 4.32, "Calibri"),        # CoRL / most US robotics boards (4 x 8 ft)
    "48x36": (48.0, 36.0, 36, 3.4, "Calibri"),
    "a0-portrait": (33.11, 46.81, 32, 4.2, "Calibri"),  # 841 x 1189 mm, most EU/Asia venues
    "a0-landscape": (46.81, 33.11, 32, 3.2, "Calibri"),
    # Graphical abstracts (references/graphical-abstract.md): no title bar, Arial.
    "ga-elsevier": (5.228, 2.091, 11, 0.0, "Arial"),    # 13.28 x 5.31 cm; export >= 1328 x 531 px (254+ dpi)
    "ga-cell": (4.0, 4.0, 15, 0.0, "Arial"),            # 1200 x 1200 px at 300 dpi; Cell asks Arial 12-16 pt
}
PRESET = os.environ.get("POSTER_PRESET", "72x48")
SCALE = float(os.environ.get("POSTER_SCALE", "1.0"))

PAGE_W, PAGE_H, BODY, BAR_H, FONT = PRESETS[PRESET]   # FONT must be in scripts/fonts.py FAMILIES
LANG = "en-US"

# Grid
MARGIN = round(PAGE_W * 0.0049, 2)        # 0.35 in on 72 in
GAP = round(PAGE_W * 0.0058, 2)           # 0.42 in between panels
TOP = BAR_H + (GAP + 0.1 if BAR_H else MARGIN)
BOTTOM = PAGE_H - MARGIN
PAD = round(BODY / 50 * 0.55, 2)          # inner panel padding
PANEL_LINE_PT = BODY / 50 * 3.0
CORNER_ADJ = 3030                         # roundRect radius, 1/100000 of the short side

# Type scale (pt at full size)
SIZE_TITLE = round(BODY * 2.2)
SIZE_AUTHORS = round(BODY * 1.08)
SIZE_AFFIL = round(BODY * 0.8)
SIZE_PANEL = round(BODY * 1.56)           # panel titles
SIZE_BODY = BODY                          # subheads (bold), body, key results, closing lines
SIZE_LABEL = round(BODY * 0.8)            # figure labels, table cells, captions; the smallest text on the page
PANEL_SIZES = {SIZE_PANEL, SIZE_BODY, SIZE_LABEL}

# Colour roles: one colour per meaning, used the same way in every panel and figure.
HEX = {
    "ink": "1D232B",
    "muted": "4A5462",
    "frame": "344854",
    "line": "D5DBE2",
    "soft": "F4F6F8",
    "white": "FFFFFF",
    "accent": "B5522B",           # ours (and only ours)
    "accent_dark": "8A3A1C",
    "accent_soft": "F8E9E2",
    "role2": "2F5D8A",            # a second modality / input type
    "role2_soft": "E3EBF4",
}
C = {k: RGBColor.from_string(v) for k, v in HEX.items()}


def L(inches: float) -> Emu:
    """A poster length in inches, scaled, as EMU."""
    return Emu(int(round(inches * SCALE * 914400)))


def P(points: float) -> float:
    """A poster font size or line weight in points, scaled."""
    return points * SCALE


def _lum(hex_: str) -> float:
    def ch(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(fg: str, bg: str) -> float:
    a, b = sorted((_lum(fg), _lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


if __name__ == "__main__":
    print(f"{PRESET}: {PAGE_W} x {PAGE_H} in, sizes title {SIZE_TITLE} / panel {SIZE_PANEL} / body {SIZE_BODY} / "
          f"label {SIZE_LABEL} pt")
    for fg, bg in [("ink", "white"), ("muted", "white"), ("accent", "white"), ("role2", "white"),
                   ("accent_dark", "accent_soft"), ("role2", "role2_soft"), ("muted", "soft")]:
        r = contrast(HEX[fg], HEX[bg])
        print(f"{fg:12s} on {bg:12s} {r:5.2f} {'ok' if r >= 4.5 else 'LOW'}")
