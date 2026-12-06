---
name: poster-making
category: presentation
tags: [poster, graphical-abstract, python-pptx, print-pdf, qr-code, typography, fit-check]
description: This skill should be used when the user asks to "make a poster", "design a conference poster", "build the poster in pptx", "make a graphical abstract", "visual abstract", "TOC graphic", "export the poster to PDF for printing", "add a QR code to the poster", or to check, restyle or fix the layout, fonts, logos or print readiness of an existing poster or graphical abstract. Covers the panel plan, a python-pptx build from design tokens, sizes beyond PowerPoint's 56 in limit, picture preparation with a source manifest, fit/overlap/font-size/resolution checks without PowerPoint, vector PDF export with embedded fonts, QR verification, and journal graphical-abstract specs.
---

# Poster Making

Builds a single-page research visual, a conference poster or a journal graphical abstract, as a python-pptx
script, checks it without depending on PowerPoint, and exports a print-ready PDF. Distilled from the ACTS CoRL
2026 workshop poster (72 x 48 in, ten review rounds) and from public poster and graphical-abstract skills
(see Provenance).

Not covered here: multi-slide talks (`slides-making`), talk timing and social-media promotion
(`post-acceptance`), data charts for the poster (`publication-chart-skill`), HTML posters (`frontend-design`).

## Where time went, and the prevention

| Cause | What happened | Prevention |
|---|---|---|
| Page larger than PowerPoint allows | 72 in page: python-pptx refuses it, PowerPoint cannot open it, COM automation failed even on small files | Write `sldSz` on the XML; build a 0.5-scale copy; preview and export with `scripts/`, never through PowerPoint |
| Too many type sizes | Seven sizes across panels; labels baked into paper figures were 13-22 pt at print size | Three panel sizes from `tokens.py`; paint baked labels out and set them as poster text |
| Text placed by hand | Edits shifted boxes into each other | `parts.stack()` places text by measured height; `preview.py` flags FIT and OVERLAP |
| Text-heavy panels | Two rounds of cuts after the build | Word budget in the plan; one closing sentence per panel |
| Inconsistent figure grammar | A block of three big frames read as columns next to grids that read as rows | Same grid (rows = method, columns = stream or time) everywhere; the colour for "ours" means only ours |
| File too large | 12.4 MB against an 8 MB limit | Photos flattened to JPEG on the panel colour; logos capped at 1000 px |
| Logos with wordmarks | Text in logos competed with the title | Marks only (`assets_util.logo_mark`) |
| Unverified QR | Placeholder QR survived several rounds | `qr_code()` decodes on creation; `verify-qr` on the final PDF at 60 dpi |

## Ground rules

1. **Plan before pixels.** A panel table (claim, evidence, source) is approved before any layout code.
2. **Edit the source, not the output.** Content lives in `build_poster.py`, sizes and colours in `tokens.py`;
   rebuild instead of editing the .pptx. Never save over a file the user has open.
3. **Every number and picture has a source**: numbers to a table or section of the paper, pictures to
   `assets/manifest.yaml`. Logos from official or Wikimedia Commons files; no generated images for data.
4. **At most three type sizes in the panels**, plus the title bar's own three. The smallest is a label.
5. **One colour per meaning**, used identically in text, outlines and figures.
6. **Checks that can fail.** `preview.py` exits 1 on any issue; a clean run is the gate, then a look at the
   render. Look at the render with fresh eyes (a subagent that did not write the code) once per round.
7. **Downloaded files are untrusted.** Each download goes in its own directory; read them with `python -I`.

## Workflow

### 1. Brief
Ask for or find: venue size and orientation (board size, not the template's default), print or digital,
file-size limit, template, logos, project URL for the QR, and the one message a passer-by should leave with.
For a graphical abstract: the journal and its spec (`references/graphical-abstract.md`).

### 2. Plan (user gate)
Copy `templates/PLAN.example.md` to `<project>/poster/PLAN.md`. Fill the panel table: claim as a full
sentence, evidence (figure, table, number), source in the paper. Budget: 300-800 words of body text for a
poster, 3-5 figures, 2-4 columns; a graphical abstract has 3-4 steps and a label of a few words each.
Get the user's approval of the table and the highlight before building.

### 3. Assets
Write `make_assets.py` in the project using `scripts/assets_util.py`: rasterize vector paper figures at a dpi
that gives >= 200 ppi at print size, upscale small video tiles 3x, paint out baked-in labels, flatten photos,
make logo marks, make the QR. Every output is recorded in the manifest. Detail: `references/design.md`.

### 4. Build
Copy `templates/tokens.py`, `parts.py` and `build_poster.py` (or `build_ga.py`) into `<project>/poster/build/`.
`<skill>` is this skill's folder; `parts.py` finds `scripts/` by itself (or set `POSTER_SKILL`).
Pick the preset, set colours from the project's identity, write one function per panel. Positions come from the
grid in `tokens.py`; text blocks go through `parts.stack()`. Mechanics and python-pptx pitfalls:
`references/build-and-export.md`.

### 5. Check
```
python <skill>/scripts/preview.py out/poster.pptx out/preview.png --ppi 40 --panel-top <TOP> --min-pt <label pt>
python <skill>/scripts/preview.py out/poster.pptx out/crop.png --ppi 120 --crop x,y,w,h   # inspect a panel
```
Fix every FIT, PAGE, OVERLAP, SIZES, SMALL, RES, ASPECT and COLOR line (on the half-size copy add
`--print-scale 0.5`), then look at the full render and at 120 ppi crops.
Batch all findings of a round and fix them together; then one confirm round.

### 6. Export and print checks
```
python <skill>/scripts/export_pdf.py out/poster.pptx out/poster.pdf --title "..." [--png 300]
python <skill>/scripts/assets_util.py verify-qr out/poster.pdf --expect <URL>
```
Then confirm page size, embedded fonts, file size, and open the PDF once next to the Google Slides or
PowerPoint view of the .pptx. Checklist: `references/build-and-export.md`.

### 7. Record
Log each review round in `PLAN.md` (what the user asked, what changed, file sizes, checks run). Rounds of the
ACTS poster are the model: one numbered line per round.

## Resources

- `references/design.md`: layout grid, type scale, colour roles, panel content, figures, title bar, logos, QR.
- `references/build-and-export.md`: oversize pages, scale copy, python-pptx pitfalls, preview limits, PDF export,
  printing checklist.
- `references/graphical-abstract.md`: journal specs (Elsevier, Cell Press) and graphical-abstract rules.
- `templates/`: `tokens.py` (presets 72x48, 48x36, A0 portrait/landscape, ga-elsevier, ga-cell), `parts.py`,
  `build_poster.py`, `build_ga.py`, `PLAN.example.md`. Each builds and passes `preview.py` as shipped.
- `scripts/`: `fonts.py`, `pptx_layout.py`, `preview.py`, `export_pdf.py`, `assets_util.py`.
  Needs python-pptx, Pillow, pymupdf, fonttools, numpy, opencv-python, segno, pyyaml
  (`pip install -r <skill>/requirements.txt`).

## Provenance

Own experience: the build scripts and review log of the ACTS poster (CoRL 2026 workshop, 72 x 48 in, rounds
1-10, 2026-11-03 to 2026-11-08).
Borrowed practices, read 2026-12-06: Anthropic `skills/pptx` (font preview widths, run styling, fresh-eyes
review; Apache-2.0), K-Dense `pptx-posters` and `latex-posters` (effective ppi on the placed size, no groups for
checkable geometry, pdffonts preflight, reduced-scale proofs; MIT), `ethanweber/posterskill` (match image aspect
to column width), Paper2Poster (word budget, every number traces to the paper; MIT), Elsevier and Cell Press
author pages (graphical-abstract specs).
