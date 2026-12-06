# Design: layout, type, colour, figures

Values are for a 72 x 48 in landscape poster unless stated; `templates/tokens.py` scales them per preset.

## Read order

- **People at the board** give a poster 10-30 s from 2-3 m. In that time the title, the panel titles, the key
  figure and the closing line of each panel must carry the message.
- **Order:** problem and data (top left), method (left bottom or right top), results (right), take-away
  (each panel's last line). The hero figure goes near the centre-left; the QR code goes in the title bar or at
  the bottom right.
- **Panel titles are letters plus a short noun phrase** ("A. React: data from human hands"); the letter is in
  the accent colour.

## Grid (tokens.py)

- **Spacing:**
  - Margin: 0.35 in.
  - Gap between panels: 0.42 in.
  - Inner padding: 0.55 in.
  - Margin and gap scale with the page width, padding with the body size.
- **Panels:** white rounded rectangles (radius `CORNER_ADJ` 3030), 3 pt slate outline.
- **Columns:** two or three. Give the results column the width that its widest figure needs.
- **Placement:** derive every position from the grid constants and the bottom of the previous block. A
  literal y coordinate in `build_poster.py` is a bug waiting for the next text edit.
- **Picture aspect ratio decides the column.** Wide figures (over 2:1) go in the widest column, portrait
  figures in the narrowest. A wide figure in a narrow column is the main cause of empty bands.

## Type

- **Font:** one family. Calibri or Arial preview at the same width in every tool; avoid Aptos, Georgia,
  Garamond and Palatino, which some renderers substitute at a different width.
- **Panel sizes (exactly three):**

  | Role | 72 x 48 in | Ratio to body |
  |---|---|---|
  | Panel title | 78 pt | 1.56 |
  | Text (body, bold subheads, key results, closing lines) | 50 pt | 1.0 |
  | Label (figure labels, table cells, captions) | 40 pt | 0.8 |

- **Title bar sizes:** title 110 pt, authors 54 pt, affiliations 40 pt. The title bar is 4.32 in tall.
- **Body size by page:** about 1 pt per inch of page height on landscape boards. For A0 portrait, use 28-36 pt
  body at final size. Microsoft's 18 pt minimum is a slide rule, not a poster rule.
- **Minimum size:** the label size is the floor.
  - When text does not fit at the floor, cut words or enlarge the box; never shrink.
  - Run `preview.py --min-pt <label>` on the full-size file, or add `--print-scale 0.5` on the half-size copy.
- **Labels inside paper figures:** they are usually far too small at poster scale (13-22 pt). Paint them out
  (`assets_util.paint_out`) and set them as poster text at the label size, placed at fractions of the
  figure's height so they follow the figure when it is resized.
- **Equations:**
  - Render at body size with matplotlib mathtext (STIX), transparent PNG at 300 dpi.
  - Colour the term that the poster is about in the accent colour.
- **Line breaks:** use non-breaking spaces (U+00A0) where a line break would orphan a word or split a
  number from its unit ("no robot data", "21.7 mm").

## Colour

- **One colour per meaning**, the same in text, outlines, figure borders and equation terms. On the ACTS
  poster:
  - blue = vision;
  - orange-brown = touch and ACTS (accent);
  - slate = frames and arrows.

  The accent outline marks only "ours"; using it for a modality as well confused reviewers.
- **Palette size:**
  - Three to five colours in total.
  - One colour carries most of the visual weight; the accent is used sparingly.
- **Contrast:** run `python tokens.py`. Text needs 4.5:1 (large text and graphics 3:1).
- **Never colour alone:** pair each colour with a label or an outline.
- **Avoid:** decorative bars, accent lines under titles and gradient backgrounds. They read as generated
  and carry no information.

## Content per panel

- **Opening:** one claim sentence, then evidence (figure or table).
- **Closing:** one sentence that states the result with its number. Use bold for the result, not for whole
  sentences.
- **Bullets:** at most three per block, each one line.
- **Sources:** source lines and long captions go in `PLAN.md`, not on the poster, unless the venue requires
  them. Numbers must match the paper's tables exactly; derived numbers (differences, ratios) are recorded in
  `PLAN.md` with their inputs.
- **Claims:** keep them inside the paper's evidence. A simplified picture must not strengthen a claim
  (association is not mechanism).

## Figures

- **Comparison grids:**
  - rows are methods (recorded / ours / baseline);
  - columns are time steps or sensor streams;
  - the "ours" row gets an accent outline.

  Use the same grid grammar in every panel; one block that reads in columns next to others that read in
  rows confuses readers.
- **Video frames:** extract with OpenCV and crop to the region of interest (contact area, imprint).
  - Small tiles (256 px): upscale 3x (Lanczos) so a 3 in tile prints at ~250 ppi, and note the upscale in
    the manifest.
  - Tactile or low-contrast images: stretch contrast about the mean (2x on the ACTS poster); say so in the
    caption or the manifest.
- **Diagrams from the paper:**
  - Redraw them at poster size when their text is unreadable. Otherwise rasterize the vector PDF with
    `pdf_page_png` at a dpi that gives >= 200 ppi at the printed width.
  - Check that labels and subscripts in the paper figure are consistent before reusing it.
- **Resolution:** effective ppi = pixels / printed inches; aim for >= 150, ideally 200-300.
  - `preview.py` flags anything under `--min-ppi`.
  - The dpi stored in the image file is irrelevant.

## Title bar

- **Rows:** title (one line if possible), authors with superscript affiliation numbers, affiliations.
  Equal-contribution and corresponding-author marks follow the paper.
- **Logos:**
  - Marks only (shield, seal, monogram); no wordmarks next to a title.
  - Same visual height. Place them right to left with equal gaps.
  - Cap the height at 1000 px (`logo_mark`); crop a shield away from its wordmark with `keep_cols`.
  - Prefer official brand files or Wikimedia Commons. Record the page URL in the manifest.
- **QR code:**
  - Black on white, error level M, 2-module quiet zone, exact integer module scale (`qr_code`).
  - About 3.5-4 in on a 48 in tall poster.
  - Point it at the public project page (not the PDF), and check the page is live before printing.
  - Print the URL as text near the code when space allows.
