"""Text layout for one-slide posters built with python-pptx, shared by preview.py, export_pdf.py and parts.py.

Lays every paragraph out once at LAYOUT_PPI (288) with the real font metrics, greedy word wrap as PowerPoint
does, and returns positions in inches and sizes in points, so the preview, the PDF and parts.text_height all
use the same line breaks whatever resolution they draw at.

Handles: runs (family, size, bold, italic, RGB colour), superscript/subscript (a:rPr baseline), a:br line breaks,
empty paragraphs, tabs (a:tabLst stops, else the default tab size), alignment, vertical anchor, text-frame
insets, line spacing as a multiple, space before/after, hanging indents (marL/indent). Words made of several runs
with no space between them ("Author" + superscript "1" + ",") are never broken apart.
Not handled: autofit, columns, line spacing in points, right-to-left text, character spacing, theme colours
(drawn black and reported by preview.py).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from typing import Iterable, Optional

from lxml import etree
from PIL import ImageFont
from pptx.enum.dml import MSO_COLOR_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

from fonts import BASELINE, font_file, line_em

EMU = 914400
LAYOUT_PPI = 288
DEFAULT_FAMILY = "Calibri"
DEFAULT_PT = 18.0
DEFAULT_TAB = 1.0                      # inches, PowerPoint's defTabSz default
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


@lru_cache(maxsize=512)
def pil_font(family: str, bold: bool, italic: bool, px: int) -> ImageFont.FreeTypeFont:
    path, index = font_file(family, bold, italic)
    return ImageFont.truetype(str(path), max(px, 1), index=index)


def rgb(c) -> tuple:
    return tuple(int(str(c)[i:i + 2], 16) for i in (0, 2, 4))


def color_of(fmt) -> Optional[tuple]:
    """RGB of a python-pptx ColorFormat, or None when it is unset or a theme colour."""
    try:
        return rgb(fmt.rgb) if fmt.type == MSO_COLOR_TYPE.RGB else None
    except AttributeError:
        return None


@dataclass
class Frag:
    """One styled fragment (text without spaces) of a word, as the layout input."""
    text: str
    family: str
    bold: bool
    italic: bool
    pt: float                # drawn size (reduced for super/subscript)
    line_pt: float           # nominal size, sets the line height
    color: tuple
    theme_color: bool        # colour could not be resolved (drawn black)
    dy: float                # baseline shift in pt, negative = up

    @property
    def font(self) -> ImageFont.FreeTypeFont:
        return pil_font(self.family, self.bold, self.italic, int(round(self.pt / 72 * LAYOUT_PPI)))

    def width(self, text: Optional[str] = None) -> float:
        """Advance width in inches."""
        return self.font.getlength(self.text if text is None else text) / LAYOUT_PPI


@dataclass
class Piece:
    x: float                 # inches from the inner left edge of the box, before alignment
    frag: Frag


@dataclass
class Line:
    start: float
    pieces: list = field(default_factory=list)
    pt: float = 0.0          # largest nominal size on the line
    family: str = DEFAULT_FAMILY
    height: float = 0.0      # inches

    def width(self) -> float:
        if not self.pieces:
            return 0.0
        last = self.pieces[-1]
        return last.x + last.frag.width() - self.start


@dataclass
class Para:
    lines: list
    before: float            # inches
    after: float
    align: object
    sizes: set               # every run size in pt, nominal (for the size census and the minimum-size check)
    theme_color: bool


def _tokens(runs: Iterable[tuple]) -> list:
    """(kind, payload) tokens from (text, style) runs: kind is "frag", "space", "tab" or "br"."""
    out = []
    for text, style in runs:
        if text is None:
            out.append(("br", style))
            continue
        buf = ""
        for ch in text:
            if ch in " \t\u000b\n":
                if buf:
                    out.append(("frag", Frag(buf, **style)))
                    buf = ""
                out.append(({" ": "space", "\t": "tab"}.get(ch, "br"), style))
            else:
                buf += ch
        if buf:
            out.append(("frag", Frag(buf, **style)))
    return out


def break_lines(runs: Iterable[tuple], width: float, marl: float = 0.0, indent: float = 0.0,
                tabs: tuple = (), spacing: float = 1.0, empty_style: Optional[dict] = None) -> list:
    """Greedy word wrap. runs are (text, style dict for Frag) with text None for a hard break. Inches throughout."""
    toks = _tokens(runs)
    lines = [Line(marl + indent)]
    x, space = marl + indent, 0.0
    word: list = []

    def flush() -> None:
        nonlocal x, space, word
        if not word:
            return
        w = sum(f.width() for f in word)
        if x + space + w > width + 1e-4 and lines[-1].pieces:
            lines.append(Line(marl))
            x, space = marl, 0.0
        x += space
        for f in word:
            lines[-1].pieces.append(Piece(x, f))
            x += f.width()
        space, word = 0.0, []

    for kind, payload in toks:
        if kind == "frag":
            word.append(payload)
            continue
        flush()
        if kind == "space":
            space += Frag(" ", **payload).width(" ") if isinstance(payload, dict) else 0.0
        elif kind == "tab":
            pos = x + space
            if pos < marl - 1e-6:                          # hanging indent: the first tab goes to marL
                x = marl
            else:
                stops = [t for t in tabs if t > pos + 1e-6]
                x = stops[0] if stops else (int(pos / DEFAULT_TAB) + 1) * DEFAULT_TAB
            space = 0.0
        else:                                              # br
            lines.append(Line(marl))
            x, space = marl, 0.0
            if isinstance(payload, dict):
                lines[-2].pt = max(lines[-2].pt, payload["line_pt"])
    flush()
    for ln in lines:
        for pc in ln.pieces:
            if pc.frag.line_pt >= ln.pt:
                ln.pt, ln.family = pc.frag.line_pt, pc.frag.family
        if not ln.pt and empty_style:
            ln.pt, ln.family = empty_style["line_pt"], empty_style["family"]
        ln.pt = ln.pt or DEFAULT_PT
        ln.height = ln.pt / 72 * line_em(ln.family) * spacing
    return lines


def _style(run_el, para, default_family: str) -> dict:
    from pptx.text.text import _Run
    f = _Run(run_el, para).font
    pt = f.size.pt if f.size else DEFAULT_PT
    rPr = run_el.find(f"{_A}rPr")
    base = int(rPr.get("baseline", 0)) if rPr is not None else 0
    col = color_of(f.color)
    return dict(family=f.name or default_family, bold=bool(f.bold), italic=bool(f.italic),
                pt=pt * (0.66 if base else 1.0), line_pt=pt, color=col or (0, 0, 0),
                theme_color=col is None and f.color.type not in (None,), dy=-base / 100000 * pt)


def layout_paragraph(p, width: float, default_family: str = DEFAULT_FAMILY) -> Para:
    """Lay out one python-pptx paragraph in a box `width` inches wide."""
    pPr = p._p.pPr
    marl = int(pPr.get("marL", 0)) / EMU if pPr is not None else 0.0
    indent = int(pPr.get("indent", 0)) / EMU if pPr is not None else 0.0
    tabs = tuple(sorted(int(t.get("pos")) / EMU for t in pPr.iter(f"{_A}tab"))) if pPr is not None else ()
    runs = []
    for child in p._p:
        tag = etree.QName(child).localname
        if tag in ("r", "fld"):
            t = child.find(f"{_A}t")
            runs.append((t.text if t is not None and t.text else "", _style(child, p, default_family)))
        elif tag == "br":
            runs.append((None, _style(child, p, default_family)))
    end = p._p.find(f"{_A}endParaRPr")
    end_pt = int(end.get("sz")) / 100 if end is not None and end.get("sz") else (
        runs[-1][1]["line_pt"] if runs else DEFAULT_PT)
    empty = {"line_pt": end_pt, "family": default_family}
    spacing = p.line_spacing if isinstance(p.line_spacing, float) else 1.0
    lines = break_lines(runs, width, marl, indent, tabs, spacing, empty)
    sizes = {round(st["line_pt"], 1) for text, st in runs if text}      # nominal: scripts count at run size
    before = p.space_before.pt / 72 if p.space_before is not None else 0.0
    after = p.space_after.pt / 72 if p.space_after is not None else 0.0
    return Para(lines, before, after, p.alignment, sizes, any(st["theme_color"] for _, st in runs))


@dataclass
class Box:
    paras: list
    left: float              # inner box, inches
    top: float               # first line's top, inches (after the vertical anchor)
    width: float
    height: float
    text_h: float
    text_w: float            # widest line, from the inner left edge


def layout_box(sh, default_family: str = DEFAULT_FAMILY) -> Box:
    tf = sh.text_frame
    ins = {s: getattr(tf, f"margin_{s}") / EMU for s in ("left", "right", "top", "bottom")}
    w = sh.width / EMU - ins["left"] - ins["right"]
    h = sh.height / EMU - ins["top"] - ins["bottom"]
    paras = [layout_paragraph(p, w, default_family) for p in tf.paragraphs]
    total = 0.0
    for i, pa in enumerate(paras):
        total += (pa.before if i else 0) + sum(ln.height for ln in pa.lines) + (pa.after if i < len(paras) - 1 else 0)
    widest = max((ln.start + ln.width() for pa in paras for ln in pa.lines), default=0.0)
    top = sh.top / EMU + ins["top"] + {MSO_ANCHOR.MIDDLE: (h - total) / 2,
                                       MSO_ANCHOR.BOTTOM: h - total}.get(tf.vertical_anchor, 0)
    return Box(paras, sh.left / EMU + ins["left"], top, w, h, total, widest)


def placed(box: Box):
    """Yield (x_in, baseline_in, Frag) for every word fragment, in page inches."""
    y = box.top
    for i, pa in enumerate(box.paras):
        y += pa.before if i else 0
        for ln in pa.lines:
            lw = ln.width()
            shift = {PP_ALIGN.CENTER: (box.width - ln.start - lw) / 2,
                     PP_ALIGN.RIGHT: box.width - ln.start - lw}.get(pa.align, 0)
            base = y + ln.height * BASELINE
            for pc in ln.pieces:
                yield box.left + pc.x + shift, base + pc.frag.dy / 72, pc.frag
            y += ln.height
        y += pa.after
