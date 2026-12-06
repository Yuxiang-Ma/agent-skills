# Graphical abstracts

A graphical abstract is a single picture of the paper's main finding, shown in the journal's table of contents
and on the article page. Build it with `templates/build_ga.py`, which uses the same tokens, parts and checks as
the poster.

## Journal specs (check the journal's current author guide; specs change)

### Elsevier (read 2026-12-06)

Source: https://www.elsevier.com/researcher/author/tools-and-resources/graphical-abstract

- **Size:** at least 1328 x 531 px (width x height), ratio 500:200, at least 300 dpi. Preset `ga-elsevier`
  is 13.28 x 5.31 cm; export with `--png 300` (1569 x 628 px).
- **Files:** TIFF, EPS, PDF or MS Office.
- **Fonts:** Times, Arial, Courier or Symbol, legible when shrunk to the 200 px-tall contents view.
- **Flow:** a clear start and end, read left to right or top to bottom.
- **Don'ts:** no "Graphical abstract" heading inside the image, no extra white space.

### Cell Press

Source: https://crosstalk.cell.com/blog/attract-readers-at-a-glance-with-your-graphical-abstract

- **Size:** 1200 x 1200 px square at 300 dpi. Preset `ga-cell` is 4 x 4 in, Arial.
- **Fonts:** Arial 12-16 pt. A copy of Cell's PDF guide seen only in search results says 8-12 pt; the
  official PDF was not reachable.
- **Files:** TIFF, PDF or JPG. PowerPoint files are not accepted, so export first.
- **Flow:** top to bottom or left to right.
- **Don'ts:** no data plots, no highlights text, no jargon, no caricatures. Extra white border or space is
  named as the most common mistake.

### Not verified

- **Other journals:** ACS TOC graphics (often quoted as 3.25 x 1.75 in at 300 dpi) and Wiley (about
  500 x 300 px) come from secondary sources only.
- **Before use:** read the journal's guide before relying on them, and add a preset to `tokens.py` once
  confirmed.

## Rules

- **Content:**
  - 3-4 steps: problem, approach, finding (and optionally the implication).
  - Lead with the finding. The last step carries the main result, ideally with one number.
- **Flow:**
  - One reading direction. Arrows only between steps, all the same weight and colour.
  - `build_ga.py` uses one row on a wide canvas. On a square canvas it puts the first steps in a row and
    the finding across the full width below, so no band of space is left empty.
- **Labels:** a few words each, all in the body size. The title, citations and numbers stay as editable text
  in the source, not baked into pictures.
- **Colour:**
  - 3-5 colours, with the same roles as the poster and paper figures.
  - Check the image in greyscale (`PIL.ImageOps.grayscale`); steps must still be distinguishable.
- **Legibility:** look at the PNG at the journal's thumbnail size (200 px tall for Elsevier, about 25 %
  zoom). Every label must still read.
- **Pictures:**
  - Use real figures, photos and diagrams from the paper, cropped to the point.
  - Generated images are acceptable only for schematic icons, never for data or results. Read every label
    an image model produced; misspellings are its most common error.
- **Claims:** a simplified picture must not strengthen the paper's claim (association is not mechanism,
  support is not proof).

## Check and export

```
POSTER_PRESET=ga-cell python build_ga.py
python <skill>/scripts/preview.py ../out/ga_ga-cell.pptx ../out/ga_prev.png --ppi 300 --min-pt 9
python <skill>/scripts/export_pdf.py ../out/ga_ga-cell.pptx ../out/ga_ga-cell.pdf --png 300
```

Upload the PNG (or convert it to TIFF with Pillow) and keep the PDF as the vector master. Confirm the pixel size
matches the spec.
