"""Find font files and their line metrics, so layout outside PowerPoint wraps text the way PowerPoint does.

    from fonts import font_file, line_em
    font_file("Calibri", bold=True)   # -> (Path to calibrib.ttf, face index 0)
    line_em("Calibri")                # -> 1.2207 (hhea ascent + descent + line gap, in em)

PowerPoint's single line spacing is the font's hhea ascent + descent + line gap. The first baseline sits at
about 0.78 of that line height (calibrated on Calibri against PowerPoint renders); BASELINE holds the ratio.

Each face lists candidate file names: Windows names first, then macOS and Linux names, then metric-compatible
substitutes (Carlito for Calibri, Liberation Sans for Arial: same advance widths, so wraps stay the same).
No silent fallback to another family: a missing font raises, because wraps measured with the wrong font are
wrong. Extra folders: POSTER_FONT_DIRS (os.pathsep separated).
"""
from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

BASELINE = 0.78

# (bold, italic) -> candidate file names without extension, in order of preference.
FAMILIES: dict[str, dict[tuple, list[str]]] = {
    "Calibri": {
        (False, False): ["calibri", "Calibri", "Carlito-Regular"],
        (True, False): ["calibrib", "Calibri Bold", "Carlito-Bold"],
        (False, True): ["calibrii", "Calibri Italic", "Carlito-Italic"],
        (True, True): ["calibriz", "Calibri Bold Italic", "Carlito-BoldItalic"],
    },
    "Arial": {
        (False, False): ["arial", "Arial", "LiberationSans-Regular"],
        (True, False): ["arialbd", "Arial Bold", "LiberationSans-Bold"],
        (False, True): ["ariali", "Arial Italic", "LiberationSans-Italic"],
        (True, True): ["arialbi", "Arial Bold Italic", "LiberationSans-BoldItalic"],
    },
    "Segoe UI": {
        (False, False): ["segoeui"], (True, False): ["segoeuib"], (False, True): ["segoeuii"],
        (True, True): ["segoeuiz"],
    },
    "DejaVu Sans": {
        (False, False): ["DejaVuSans"], (True, False): ["DejaVuSans-Bold"], (False, True): ["DejaVuSans-Oblique"],
        (True, True): ["DejaVuSans-BoldOblique"],
    },
}
EXTS = (".ttf", ".TTF", ".otf", ".ttc")


def _dirs() -> list[Path]:
    out = [Path(p) for p in os.environ.get("POSTER_FONT_DIRS", "").split(os.pathsep) if p]
    if sys.platform == "win32":
        out += [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
                Path.home() / "AppData/Local/Microsoft/Windows/Fonts"]
    elif sys.platform == "darwin":
        out += [Path.home() / "Library/Fonts", Path("/Library/Fonts"), Path("/System/Library/Fonts"),
                Path("/System/Library/Fonts/Supplemental"),
                Path("/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts")]
    else:
        out += [Path.home() / ".fonts", Path.home() / ".local/share/fonts", Path("/usr/share/fonts"),
                Path("/usr/local/share/fonts")]
    try:                                            # matplotlib ships DejaVu Sans
        import matplotlib
        out.append(Path(matplotlib.get_data_path()) / "fonts" / "ttf")
    except ImportError:
        pass
    return [d for d in out if d.is_dir()]


@lru_cache(maxsize=64)
def font_file(family: str, bold: bool = False, italic: bool = False) -> tuple[Path, int]:
    """(path, face index) for this family and face. Raises FileNotFoundError listing the folders searched."""
    names = FAMILIES.get(family, {}).get((bold, italic))
    if names is None:
        raise KeyError(f"font family {family!r} not in fonts.FAMILIES; add its file names")
    dirs = _dirs()
    for search in (lambda d, n: [d / n], lambda d, n: d.rglob(n)):   # direct hits first, then subfolders
        for name in names:
            for d in dirs:
                for ext in EXTS:
                    for p in search(d, name + ext):
                        if p.is_file():
                            return p, 0
    raise FileNotFoundError(f"{family} bold={bold} italic={italic} ({names}) not found in "
                            f"{[str(d) for d in dirs]}; install it or set POSTER_FONT_DIRS")


@lru_cache(maxsize=16)
def line_em(family: str) -> float:
    """Single line height in em: hhea ascent + descent + line gap over units per em."""
    from fontTools.ttLib import TTFont
    path, index = font_file(family)
    f = TTFont(str(path), fontNumber=index)
    h = f["hhea"]
    return (h.ascent - h.descent + h.lineGap) / f["head"].unitsPerEm


if __name__ == "__main__":
    for fam in sys.argv[1:] or ["Calibri"]:
        for key in FAMILIES[fam]:
            try:
                print(fam, key, font_file(fam, *key)[0])
            except FileNotFoundError as e:
                print(fam, key, "MISSING", e)
        print(fam, "line_em", round(line_em(fam), 4))
