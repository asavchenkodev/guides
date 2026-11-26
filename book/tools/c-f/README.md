# Converter and clean-up scripts for parts C–F

These scripts turned nine PDF guides into the book chapters in `../../ch/`.
They expect a work directory with `out/` (raw converter output) and `book/` (finished chapters);
the paths inside are set to `/tmp/claude-0/work`, so copy the folder there or edit the paths.

1. `run_all.sh <keys>` runs `pdf2html.py` and `page.py` for PDFs listed in `cfg.json`
   (keys: ecu, gpu, std, swe, def, src, emb, gles, raster). Output: `out/ch/<slug>.html`, `out/img/`, `out/figlog/`.
2. `finish.sh <slugs>` copies each chapter to `book/ch/`, runs `fix_common.py`, then `fix_<slug>.py`.
   Hand-picked figure crops are written to `book/img/<slug>/` and logged in `book/figlog-recrop.json`.
3. Checks:
   - `anom2.py` flags leftover conversion patterns (short cards, bold-only paragraphs, empty cells).
   - `coverage.py <key> <slug>` lists PDF text lines missing from the HTML, ignoring text inside figures.
   - `capcheck.py <key> <slug>` compares every figure caption with the PDF caption.
   - `shotsel.js <html> <prefix> <selector…>` takes element screenshots with Playwright.

The `aspice` chapter (key `swe`) is edited by hand: change `../../ch/aspice.html` directly and do not convert it again.
The figures of its example are in `../restructure/aspice/figs.py`.
