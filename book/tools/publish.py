#!/usr/bin/env python3
"""Make a clean copy of the book for a public website (e.g. GitHub Pages).

    python3 book/tools/publish.py [OUT_DIR]        default OUT_DIR: <guides>/site

Copies only what the reader needs: index.html, credits.html, ch/*.html (not _template.html), assets/, img/
(not img/CREDITS.json). Leaves out tools/ (build scripts, experiments, local paths), manifest/, book.json
(lists the private source PDFs) and __pycache__. Adds .nojekyll, THIRD_PARTY_NOTICES.txt and licenses/, both
generated from img/CREDITS.json (tools/images/credits.py), and sw.js: the service worker that keeps an offline
copy (home-screen app on a phone or tablet), with this publish's file list and SHA-256 hashes filled into
tools/pwa/sw.template.js. Its version is a hash of that list, so every publish that changes a file makes readers'
devices fetch just the changed files in the background.

Licence gate first: every image under img/ must have a CREDITS.json entry with an allowed licence or match a
`generated` pattern (see tools/images/README.md). Any problem exits 1 before anything is copied.

Then scans every copied text file for things that must not be public: local paths, e-mail addresses,
"Prepared for", and every term listed in <guides>/plan/private_terms.txt (one regex per line, case-
insensitive; keep names and employer terms there, outside the published folder). Exits 1 on any hit.
The site address and the og:site_name tag (tools/seo.py) are public on purpose and skipped.
Files are only added or overwritten, never deleted: if something was removed from the book, start
from an empty OUT_DIR.
"""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

BOOK = Path(__file__).resolve().parents[1]
GUIDES = BOOK.parent
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else GUIDES / 'site'
sys.path.insert(0, str(BOOK / 'tools' / 'images'))
import credits  # noqa: E402
import seo  # noqa: E402  (book/tools, next to this file)

BASE_PATTERNS = [
    r'/Users/', r'/home/user', r'/mnt/(project-files|user-data)', r'/tmp/claude', r'C:\\Users',
    r'[A-Za-z0-9._%+-]+@(gmail|outlook|hotmail|yahoo|icloud|proton)\.', r'(?-i:Prepared (?:\w+ \d{4} )?for [A-Z])',
]


def copy(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def write_service_worker(published):
    """sw.js = tools/pwa/sw.template.js + {version, files: {path: first 16 hex of SHA-256}} of this publish."""
    hashes = {p.relative_to(OUT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in published}
    listing = json.dumps(hashes, sort_keys=True, separators=(',', ':'))
    version = hashlib.sha256(listing.encode()).hexdigest()[:10]
    tpl = (BOOK / 'tools' / 'pwa' / 'sw.template.js').read_text(encoding='utf-8')
    marker = "/*__PRECACHE__*/{ version: 'dev', files: {} }"
    assert marker in tpl, 'sw.template.js: precache marker missing'
    data = json.dumps({'version': version, 'files': hashes}, sort_keys=True, separators=(',', ':'))
    (OUT / 'sw.js').write_text(tpl.replace(marker, data), encoding='utf-8')
    size = sum(p.stat().st_size for p in published)
    print(f'sw.js: offline copy version {version}, {len(hashes)} files, {size / 1e6:.1f} MB')


def main():
    manifest = credits.load()
    gate = credits.check(manifest)
    if gate:
        print(f'{len(gate)} LICENCE GATE problems (img/CREDITS.json) — fix before publishing:')
        print('\n'.join(gate))
        sys.exit(1)
    files = [BOOK / 'index.html', BOOK / 'credits.html']
    files += [p for p in sorted((BOOK / 'ch').glob('*.html')) if not p.name.startswith('_')]
    for d in ('assets', 'img'):
        files += [p for p in sorted((BOOK / d).rglob('*')) if p.is_file() and '__pycache__' not in p.parts
                  and p.name != 'CREDITS.json']
    for p in files:
        copy(p, OUT / p.relative_to(BOOK))
    (OUT / '.nojekyll').write_text('')
    (OUT / 'THIRD_PARTY_NOTICES.txt').write_text(credits.notices(manifest))
    published = [OUT / p.relative_to(BOOK) for p in files] + [OUT / 'THIRD_PARTY_NOTICES.txt']
    for e in manifest['images']:
        for lf in e.get('license_files', []):
            copy(BOOK / lf, OUT / 'licenses' / Path(lf).name)
            published.append(OUT / 'licenses' / Path(lf).name)
    write_service_worker(sorted(set(published)))

    terms = []
    pt = GUIDES / 'plan' / 'private_terms.txt'
    if pt.exists():
        terms = [l.strip() for l in pt.read_text().splitlines() if l.strip() and not l.startswith('#')]
    rx = re.compile('|'.join(f'(?:{t})' for t in BASE_PATTERNS + terms), re.I)
    public = seo.public_strings(json.loads((BOOK / 'book.json').read_text(encoding='utf-8'))['site'])
    hits = []
    for p in sorted(OUT.rglob('*')):
        if not p.is_file() or p.suffix.lower() not in ('.html', '.js', '.css', '.json', '.txt', '.md', '.svg'):
            continue
        text = p.read_text(encoding='utf-8', errors='replace')
        for s in public:
            text = text.replace(s, '')
        for m in rx.finditer(text):
            ctx = text[max(0, m.start() - 60):m.end() + 60].replace('\n', ' ')
            hits.append(f'{p.relative_to(OUT)}: {m.group(0)!r} … {ctx}')
    size = sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())
    print(f'copied {len(files)} files to {OUT} ({size / 1e6:.1f} MB); scanned with '
          f'{len(BASE_PATTERNS)} built-in + {len(terms)} private patterns')
    if hits:
        print(f'{len(hits)} HITS — fix before publishing:')
        print('\n'.join(hits[:200]))
        sys.exit(1)
    print('licence gate and privacy scan clean')


if __name__ == '__main__':
    main()
