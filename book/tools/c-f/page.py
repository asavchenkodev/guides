#!/usr/bin/env python3
"""Wrap a converted body into a book chapter page. usage: page.py cfg.json key out_dir [body_file]"""
import json, sys, os, html
cfgs = json.load(open(sys.argv[1])); key = sys.argv[2]; out = sys.argv[3]
c = cfgs[key]
body_file = sys.argv[4] if len(sys.argv) > 4 else os.path.join(out, 'draft', c['slug'] + '.body.html')
body = open(body_file).read()
e = lambda s: html.escape(s, quote=True)
page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="guide-id" content="{c['slug']}">
<meta name="guide-version" content="{c.get('version', '2026-10-29')}">
<title>{e(c.get('title', c['slug']))}</title>
<!-- book:head -->
<link rel="stylesheet" href="../assets/guide.css">
<link rel="stylesheet" href="../assets/book.css">
<script src="../assets/guide.js" defer></script>
<script src="../assets/marks.js" defer></script>
<script src="../assets/book.js" defer></script>
<!-- /book:head -->
</head>
<body>
<div class="g-layout">
<nav class="g-toc" aria-label="Contents"></nav>
<main class="g-doc" data-guide>

<header class="g-title">
  <div class="kicker">{e(c.get('kicker', ''))}</div>
  <h1>{e(c.get('title', ''))}</h1>
  <p class="subtitle">{e(c.get('subtitle', ''))}</p>
</header>

{body}

</main>
</div>
</body>
</html>
'''
os.makedirs(os.path.join(out, 'ch'), exist_ok=True)
open(os.path.join(out, 'ch', c['slug'] + '.html'), 'w').write(page)
print('wrote', os.path.join(out, 'ch', c['slug'] + '.html'))
