"""Drawing primitives for a one-slide poster. Positions in poster inches, sizes in poster points (tokens.py).

Copy into <project>/poster/build/ next to tokens.py. Sizes passed here are print-size points; T.P() scales
them. Only these shape kinds are used, because
scripts/preview.py and scripts/export_pdf.py draw exactly these: text boxes, rectangles, rounded rectangles,
straight connectors with an arrowhead, pictures. No groups, charts, SmartArt or autofit.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional, Sequence, Union

from lxml import etree
from PIL import Image
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Pt

import tokens as T

def _find_skill() -> Path:
    """The poster-making skill folder: $POSTER_SKILL, else a project install (.claude/skills/poster-making in this
    folder or a parent), else the user install (~/.claude/skills), else a Claude Code plugin install."""
    if os.environ.get("POSTER_SKILL"):
        return Path(os.environ["POSTER_SKILL"])
    here = Path(__file__).resolve().parent
    candidates = [d / ".claude" / "skills" / "poster-making" for d in (here, *here.parents)]
    candidates.append(Path.home() / ".claude" / "skills" / "poster-making")
    candidates += sorted((Path.home() / ".claude" / "plugins").glob("**/skills/poster-making"))
    for c in candidates:
        if (c / "scripts" / "pptx_layout.py").is_file():
            return c
    raise FileNotFoundError("poster-making skill not found; set POSTER_SKILL to its folder")


SKILL = _find_skill()
sys.path.insert(0, str(SKILL / "scripts"))
from pptx_layout import break_lines  # noqa: E402

Run = tuple                       # (text, colour key or None, bold or None[, "sup" | "sub"])
Para = Union[str, Sequence[Run]]

# Schema order of <a:pPr> children; PowerPoint refuses files whose children are out of order.
_PPR = ["a:lnSpc", "a:spcBef", "a:spcAft", "a:buClrTx", "a:buClr", "a:buSzTx", "a:buSzPct", "a:buSzPts",
        "a:buFontTx", "a:buFont", "a:buNone", "a:buAutoNum", "a:buChar", "a:buBlip", "a:tabLst", "a:defRPr",
        "a:extLst"]


def _no_bullet(p) -> None:
    pPr = p._p.get_or_add_pPr()
    el = etree.Element(qn("a:buNone"))
    rank = _PPR.index("a:buNone")
    for i, child in enumerate(pPr):
        tag = etree.QName(child).localname
        if f"a:{tag}" in _PPR and _PPR.index(f"a:{tag}") > rank:
            pPr.insert(i, el)
            return
    pPr.append(el)


def _paras(paras) -> list:
    """Normalize to a list of paragraphs; a newline in a plain string starts a new paragraph."""
    paras = [paras] if isinstance(paras, str) or (paras and isinstance(paras[0], tuple)) else list(paras)
    out = []
    for p in paras:
        if isinstance(p, str):
            out.extend(p.split(chr(10)))
        else:
            if any(chr(10) in r[0] or chr(11) in r[0] for r in p):
                raise ValueError(f"line break inside a run {p!r}: pass separate paragraphs instead")
            out.append(p)
    return out


def text(slide, x, y, w, h, paras: Union[Para, Sequence[Para]], *, size, color="ink", bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name: Optional[str] = None, bullet: bool = False,
         space_after: float = 0.0, line: float = 0.95):
    """A text box with zero insets. `paras` is one paragraph or a list; a paragraph is a string or a list of runs.
    Every run gets font, size, bold, italic and colour set explicitly (nothing inherited)."""
    box = slide.shapes.add_textbox(T.L(x), T.L(y), T.L(w), T.L(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.vertical_anchor = anchor
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, f"margin_{side}", 0)
    for i, para in enumerate(_paras(paras)):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line
        p.space_after = Pt(T.P(space_after))
        _no_bullet(p)
        runs = [(para, None, None)] if isinstance(para, str) else list(para)
        if bullet:                                   # hanging "•" drawn as a run: no bullet XML needed
            indent = T.L(size / 72 * 0.62)
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(indent))
            pPr.set("indent", str(-indent))
            runs = [("•\t", None, None)] + runs
        for run in runs:
            t, c, b = run[:3]
            r = p.add_run()
            r.text = t                               # never text_frame.text = ...: it drops run styling
            f = r.font
            f.name, f.size, f.italic = T.FONT, Pt(T.P(size)), False
            f.bold = bold if b is None else b
            f.color.rgb = T.C[c or color]
            rPr = r._r.get_or_add_rPr()
            rPr.set("lang", T.LANG)
            if len(run) > 3 and run[3]:
                rPr.set("baseline", "30000" if run[3] == "sup" else "-25000")
    return box


def text_height(paras: Union[Para, Sequence[Para]], w: float, size: float, bold: bool = False,
                space_after: float = 0.0, line: float = 0.95) -> float:
    """Inches that `text` needs for these paragraphs in a box w inches wide. Uses the same line breaking as
    scripts/preview.py and export_pdf.py (pptx_layout.break_lines), at print size."""
    total = 0.0
    for para in _paras(paras):
        runs = [(para, None, None)] if isinstance(para, str) else list(para)
        styled = []
        for run in runs:
            script = len(run) > 3 and run[3]
            styled.append((run[0], dict(family=T.FONT, bold=bool(bold if run[2] is None else run[2]), italic=False,
                                        pt=size * (0.66 if script else 1.0), line_pt=size, color=(0, 0, 0),
                                        theme_color=False, dy=0.0)))
        lines = break_lines(styled, w, spacing=line)
        total += sum(ln.height for ln in lines) + space_after / 72
    return total


def stack(slide, x, y, w, blocks: Sequence[tuple], gap: float = 0.4) -> float:
    """Text blocks (paras, size, colour) one under another, each box as tall as its wrapped text.
    Returns the bottom y. Use it instead of hand-placed y values so edits never cause overlaps."""
    for paras, size, color in blocks:
        h = text_height(paras, w, size) + 0.05
        text(slide, x, y, w, h, paras, size=size, color=color, name="block")
        y += h + gap
    return y - gap


def rect(slide, x, y, w, h, *, fill: Optional[str] = "white", line: Optional[str] = None, line_pt: float = 0,
         rounded: bool = False, dash: bool = False, name: Optional[str] = None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
                               T.L(x), T.L(y), T.L(w), T.L(h))
    if name:
        s.name = name
    if rounded:
        s.adjustments[0] = T.CORNER_ADJ / 100000
    if fill:
        s.fill.solid()
        s.fill.fore_color.rgb = T.C[fill]
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = T.C[line]
        s.line.width = Pt(T.P(line_pt))
        if dash:
            s.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    return s


def picture(slide, path: Path, x, y, w, h, align: str = "center", valign: str = "top"):
    """Fit a picture inside the box without cropping or stretching. Returns the placed (x, y, w, h)."""
    iw, ih = Image.open(path).size
    k = min(w / iw, h / ih)
    pw, ph = iw * k, ih * k
    px = {"left": x, "center": x + (w - pw) / 2, "right": x + w - pw}[align]
    py = {"top": y, "middle": y + (h - ph) / 2, "bottom": y + h - ph}[valign]
    slide.shapes.add_picture(str(path), T.L(px), T.L(py), T.L(pw), T.L(ph))
    return px, py, pw, ph


def arrow(slide, x1, y1, x2, y2, color: str = "frame", pt: float = 4.0):
    """A straight connector with a triangle head at (x2, y2)."""
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, T.L(x1), T.L(y1), T.L(x2), T.L(y2))
    c.line.color.rgb = T.C[color]
    c.line.width = Pt(T.P(pt))
    tail = etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd"))
    tail.set("type", "triangle")
    tail.set("w", "med")
    tail.set("len", "med")
    c.name = "arrow"
    return c


def panel(slide, x, y, w, h, title_runs: Sequence[Run]) -> float:
    """White rounded panel, slate outline, centred bold title. Returns the y where content starts."""
    rect(slide, x, y, w, h, fill="white", line="frame", line_pt=T.PANEL_LINE_PT, rounded=True, name="panel")
    th = text_height([title_runs], w - 2 * T.PAD, T.SIZE_PANEL, bold=True) + 0.1
    text(slide, x + T.PAD, y + T.PAD * 0.4, w - 2 * T.PAD, th, [title_runs], size=T.SIZE_PANEL, bold=True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="panel title")
    return y + T.PAD * 0.4 + th + T.PAD * 0.4


def tile_grid(slide, x, y, tiles: Sequence[Sequence[Path]], row_labels: Sequence[str], col_labels: Sequence[str],
              *, label_w: float, tile: float, gap: float = 0.16, ours_rows: Sequence[int] = ()) -> float:
    """Rows of square tiles (e.g. recorded / ours / baseline over time), row labels left, column labels on top.
    Rows of our method get an accent outline. Returns the bottom y."""
    col_h = text_height("Ag", tile, T.SIZE_LABEL) + 0.1
    for c, lab in enumerate(col_labels):
        text(slide, x + label_w + c * (tile + gap), y, tile, col_h, lab, size=T.SIZE_LABEL, color="muted",
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="col label")
    y0 = y + col_h + 0.08
    for r, row in enumerate(tiles):
        yy = y0 + r * (tile + gap)
        text(slide, x, yy, label_w - 0.25, tile, row_labels[r], size=T.SIZE_LABEL, bold=True,
             color="accent_dark" if r in ours_rows else "ink", align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE,
             name="row label")
        for c, p in enumerate(row):
            xx = x + label_w + c * (tile + gap)
            picture(slide, p, xx, yy, tile, tile, valign="middle")      # fit, never stretch
            if r in ours_rows:
                rect(slide, xx, yy, tile, tile, fill=None, line="accent", line_pt=T.PANEL_LINE_PT * 1.6)
    return y0 + len(tiles) * (tile + gap) - gap
