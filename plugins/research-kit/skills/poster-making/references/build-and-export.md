# Build, check, export, print

## Project layout

```
<project>/poster/
  PLAN.md                 panel table, decisions, numbered review rounds
  build/
    tokens.py             preset, grid, type scale, colours (from templates/)
    parts.py              primitives (from templates/)
    make_assets.py        project-specific: pictures -> assets/, manifest
    build_poster.py       one function per panel
  assets/                 prepared pictures + manifest.yaml; downloads in their own subfolders (*_dl/)
  out/                    poster.pptx, poster_check.pptx, preview.png, poster.pdf
```

Build commands go at the top of `PLAN.md`, so a later session can rebuild from scratch.

## Pages over 56 in

PowerPoint's slide limit is 56 x 56 in.
- **Writing the size:** python-pptx refuses larger sizes, so `build_poster.py` writes `p:sldSz` cx/cy
  directly and drops its `type` attribute.
- **Who opens the full-size file:** Google Slides opens it; PowerPoint does not.
- **Check copy:** `POSTER_SCALE=0.5` multiplies every length and font size and writes `poster_check.pptx`,
  which PowerPoint can open. Print it at 200 %, or use it only for checks. Run `preview.py` on it with
  `--print-scale 0.5` so sizes, ppi and `--panel-top` are judged at print size.
- **Alternative:** design on a smaller canvas with the same aspect ratio and print at scale. Then final
  pt = design pt x scale, and the minimum-size and resolution checks must use the final values.

## python-pptx pitfalls

- **Run styling:** set text with `run.text`. `text_frame.text = ...` collapses all runs into one unstyled run.
- **Explicit properties:** set font name, size, bold, italic and colour on every run (`parts.text` does).
  Text boxes otherwise inherit from the theme.
- **XML order:** keep `<a:pPr>` children in schema order (`parts._no_bullet`). PowerPoint refuses files
  with out-of-order children even when schema validation passes. `slides-making` has more such faults
  (`scripts/pptx_safe.py`).
- **Shapes:** no groups, charts, SmartArt or autofit. The checks and the PDF exporter handle only text boxes,
  rectangles, rounded rectangles, straight connectors and pictures, and flat geometry keeps overlap checks
  meaningful.
- **Pictures:** fit inside their box, never stretch (`parts.picture`). Crop in `make_assets.py`, not with
  pptx crop properties.
- **Text order:** add text in reading order; screen readers and PDF text extraction follow shape order.

## preview.py: what it checks and what it cannot

- **What it renders:** the slide with PIL, using the same line breaking as PowerPoint (greedy word wrap on
  the font's real advance widths, line height = hhea ascent + descent + line gap). Text is laid out once at
  288 ppi (`pptx_layout.py`), so the preview at any `--ppi`, the PDF and `parts.text_height` share line breaks.
- **Calibration:** on the ACTS poster its wraps matched PowerPoint and Google Slides; the first-baseline
  ratio (`fonts.BASELINE` = 0.78) is calibrated on Calibri.
- **Checks:**
  - `FIT`: text taller or wider than its box.
  - `PAGE`: a shape outside the page.
  - `OVERLAP`: the text extents of two boxes intersect.
  - `SIZES`: more than `--max-sizes` distinct sizes below `--panel-top`.
  - `SMALL`: text under `--min-pt`.
  - `RES`: a picture under `--min-ppi` on either axis.
  - `ASPECT`: a stretched picture.
  - `COLOR`: a theme colour the preview cannot resolve.
- **Exit code:** 1 when anything is flagged, so it can gate a build script.
- **Limits:**
  - kerning differences;
  - fonts missing on the machine (`fonts.py` raises);
  - autofit, line spacing in points, columns;
  - overlaps between text and pictures. Look at the render for those.
- **Inspection:** render the full page at 40 ppi and panels at 120 ppi with `--crop x,y,w,h`. At 25 % scale,
  a page viewed at 25 % of the real distance is a fair proxy for the board.

## export_pdf.py

- **Use:** export the print PDF when PowerPoint cannot. On the ACTS machine PowerPoint COM automation
  failed with an out-of-memory error even on a one-slide file.
- **Output:**
  - Text is drawn as real glyphs with only the used faces embedded and subset (`subset_fonts`).
  - Shapes are vectors, including dashed outlines and filled arrowheads.
  - Pictures are inserted at their stored resolution.
- **PNG:** `--png 300` also writes a PNG (graphical abstracts, social posts).
- **When PowerPoint works:** its own export is fine. Choose Standard quality, not Minimum size. On a Mac,
  "Best for electronic distribution" sends the file to an online service.

## File size

- **Photos:** flatten transparent PNG photos onto the panel colour as JPEG q90-94 (`flatten_jpeg`). This
  took the ACTS poster from 12.4 MB to 6.5 MB.
- **Video tiles:** JPEG q94.
- **Diagrams, logos, QR:** keep PNG.
- **Logos:** 1000 px tall is enough.

## Printing checklist

- [ ] `preview.py` exits 0 on the full-size file.
- [ ] PDF page size equals the board size: `python -c "import pymupdf; r=pymupdf.open('out/poster.pdf')[0].rect;
      print(r.width/72, r.height/72)"`.
- [ ] All fonts embedded: `pymupdf` `page.get_fonts()` lists subset names such as `ABCDEF+Calibri`, or run
      `pdffonts`.
- [ ] One page; file size under the print shop's or venue's limit.
- [ ] QR decodes from the PDF at 60 dpi (`assets_util.py verify-qr`), opens the right page on two phones, and
      the page is live.
- [ ] No leftover placeholders: search for `xxx|lorem|ipsum|TODO|\[insert|placeholder` in the build script.
- [ ] Every number matches the paper table it cites; the author list and affiliations match the camera-ready
      version.
- [ ] The PDF opened once next to the Google Slides or PowerPoint view of the .pptx: same wraps, nothing
      missing.
- [ ] For a reduced-size proof, A0 printed on A4 is about 25 % scale. Judge it at a quarter of the viewing
      distance.
