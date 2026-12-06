"""Picture preparation for posters and graphical abstracts. Every output is recorded in a manifest with its source.

    import sys; sys.path.insert(0, "<skill>/scripts")
    from assets_util import Manifest, qr_code, verify_qr, logo_mark, paint_out, flatten_jpeg, pdf_page_png, upscale

    m = Manifest(Path("poster/assets"))
    qr_code("https://project.page/", m.root / "qr.png", m)        # also decodes it back
    m.save()                                                      # poster/assets/manifest.yaml

CLI: python assets_util.py verify-qr out/poster.pdf [--dpi 60] [--expect URL]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image


class Manifest:
    """Source and credit of every prepared picture, written to <root>/manifest.yaml."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.items: dict[str, dict] = {}

    def record(self, path: Path, source: str, credit: str = "This work", **extra) -> None:
        self.items[Path(path).relative_to(self.root).as_posix()] = {"source": source, "credit": credit, **extra}

    def save(self) -> Path:
        import yaml
        out = self.root / "manifest.yaml"
        out.write_text(yaml.safe_dump(self.items, sort_keys=True, allow_unicode=True), encoding="utf-8")
        return out


def _out(path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def qr_code(url: str, out: Path, manifest: Optional[Manifest] = None, scale: int = 30, border: int = 2,
            error: str = "m") -> Path:
    """Black-on-white QR, exact module scale, 2-module quiet zone, error level M. Decodes it back or raises."""
    import segno
    code = segno.make(url, error=error, micro=False)
    code.save(_out(out), scale=scale, border=border, dark="#000000", light="#ffffff")
    got = verify_qr(out)
    if url not in got:
        raise RuntimeError(f"QR at {out} decodes to {got}, expected {url}")
    if manifest:
        manifest.record(out, f"segno QR code for {url}", version=code.version, error=error.upper())
    return Path(out)


def verify_qr(path: Path, dpi: int = 60) -> list[str]:
    """Decode every QR code in a PNG/JPEG, or in page 1 of a PDF rendered at `dpi` (60 dpi ~ reading a printed
    poster from a phone at arm's length). Returns the decoded strings."""
    import cv2
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        import pymupdf
        pix = pymupdf.open(path)[0].get_pixmap(dpi=dpi, alpha=False)
        img = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 3)[:, :, ::-1].copy()
    else:
        # cv2.imread fails on non-ASCII Windows paths; decode from bytes instead
        img = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"cannot read image {path}")
    det = cv2.QRCodeDetector()
    ok, texts, *_ = det.detectAndDecodeMulti(img)
    found = [t for t in (texts if ok else []) if t]
    if not found:
        t, *_ = det.detectAndDecode(img)
        found = [t] if t else []
    return found


def logo_mark(src: Path, out: Path, manifest: Optional[Manifest] = None, source: str = "",
              keep_cols: Optional[tuple[int, int]] = None, max_px: int = 1000) -> Path:
    """An institution mark without its wordmark: trim to the visible pixels, optionally keep only a column range
    measured on the trimmed image (e.g. the shield left of the text), trim again, cap the height at max_px
    (1000 px at 2 in is 500 ppi)."""
    im = Image.open(src).convert("RGBA")
    im = im.crop(_bbox(im))
    if keep_cols:
        im = im.crop((keep_cols[0], 0, keep_cols[1], im.height))
        im = im.crop(_bbox(im))
    if im.height > max_px:
        im = im.resize((round(im.width * max_px / im.height), max_px), Image.LANCZOS)
    im.save(_out(out))
    if manifest:
        manifest.record(out, source or str(src), credit="Institution logo")
    return Path(out)


def _bbox(im: Image.Image) -> tuple:
    """Bounding box of non-transparent, non-white pixels."""
    a = np.array(im.convert("RGBA"))
    ink = (a[:, :, 3] > 8) & (a[:, :, :3].min(axis=2) < 248)
    ys, xs = np.nonzero(ink)
    if not len(xs):
        return (0, 0, im.width, im.height)
    return (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)


def paint_out(src: Path, out: Path, boxes: list[tuple[int, int, int, int]], sample: tuple[int, int],
              crop: Optional[tuple[int, int, int, int]] = None, manifest: Optional[Manifest] = None,
              source: str = "") -> Path:
    """Remove labels baked into a figure raster so the poster can set them as text in its own type scale.
    boxes are (x0, y0, x1, y1) px filled with the colour at `sample` (x, y); crop is (x0, y0, x1, y1)."""
    a = np.array(Image.open(src).convert("RGB"))
    bg = a[sample[1], sample[0]].copy()
    for x0, y0, x1, y1 in boxes:
        a[y0:y1, x0:x1] = bg
    im = Image.fromarray(a)
    if crop:
        im = im.crop(crop)
    im.save(_out(out))
    if manifest:
        manifest.record(out, (source or str(src)) + f"; labels painted out at {boxes}")
    return Path(out)


def flatten_jpeg(src: Path, out: Path, bg: str = "#ffffff", quality: int = 92,
                 manifest: Optional[Manifest] = None, source: str = "") -> Path:
    """Transparent PNG photo -> JPEG on the panel colour. Typically 5-10x smaller; keeps the poster file small."""
    im = Image.open(src).convert("RGBA")
    im = im.crop(_bbox(im))
    flat = Image.new("RGB", im.size, bg)
    flat.paste(im, mask=im.getchannel("A"))
    flat.save(_out(out), quality=quality)
    if manifest:
        manifest.record(out, (source or str(src)) + f", flattened on {bg}")
    return Path(out)


def pdf_page_png(pdf: Path, out: Path, dpi: int = 400, page: int = 0, manifest: Optional[Manifest] = None) -> Path:
    """A vector paper figure rasterized for the poster. Pick dpi so pixels / printed inches >= 200."""
    import pymupdf
    pymupdf.open(pdf)[page].get_pixmap(dpi=dpi, alpha=False).save(_out(out))
    if manifest:
        manifest.record(out, f"{pdf} page {page + 1} at {dpi} dpi")
    return Path(out)


def upscale(img: np.ndarray, factor: int = 3) -> np.ndarray:
    """Video frames are small (e.g. 256 px). A 3x Lanczos upscale keeps a 3-4 in printed tile smooth; it adds
    no detail, so say so in the manifest."""
    import cv2
    h, w = img.shape[:2]
    return cv2.resize(img, (w * factor, h * factor), interpolation=cv2.INTER_LANCZOS4)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify-qr")
    v.add_argument("path", type=Path)
    v.add_argument("--dpi", type=int, default=60)
    v.add_argument("--expect")
    a = ap.parse_args()
    found = verify_qr(a.path, a.dpi)
    print("decoded:", found or "nothing")
    sys.exit(0 if found and (not a.expect or a.expect in found) else 1)


if __name__ == "__main__":
    main()
