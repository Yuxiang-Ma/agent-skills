# <Project> poster: plan and build notes

Venue: <conference, session>. Board: <width x height, orientation>. Print: <shop / venue / self>, limit <MB>.
Template: <none / venue template path>. Preset: <72x48 | 48x36 | a0-portrait | ...>.
Project URL (QR): <https://...>. Logos: <institutions, marks only>.
Highlight (the one message): <sentence>.

Decisions (user, <YYYY-MM-DD>): <size, highlight, logos, anything ruled out>.

## Panels

| Panel | Box (in) | Claim | Evidence | Source |
|---|---|---|---|---|
| Title bar | full width | <title>, authors, affiliations | logos, QR | paper author block |
| A. <name> | <x, y, w, h> | <full-sentence claim> | <figure / table / number> | <Sec., Tab., Fig.> |
| B. <name> | | | | |
| C. <name> | | | | |
| D. <name> | | | | |

Word budget: <300-800> words of body text. Derived numbers: <value = inputs (Tab. N)>.

## Build

```
cd poster/build
python make_assets.py                       # pictures -> ../assets, sources in assets/manifest.yaml
python build_poster.py                      # ../out/poster.pptx (full size)
POSTER_SCALE=0.5 python build_poster.py     # ../out/poster_check.pptx (PowerPoint-sized)
python <skill>/scripts/preview.py ../out/poster.pptx ../out/preview.png --ppi 40 --panel-top <TOP> --min-pt <label>
python <skill>/scripts/export_pdf.py ../out/poster.pptx ../out/poster.pdf --title "<title>"
python <skill>/scripts/assets_util.py verify-qr ../out/poster.pdf --expect <URL>
```

## Review rounds

1. (<date>) <what the user or reviewer asked> -> <what changed>; checks: <preview exit 0, size MB>.

## Open items

- <item>
