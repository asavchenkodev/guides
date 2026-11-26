#!/usr/bin/env python3
"""Compact plain-text view of a chapter (headings, prose, box titles, tables, captions) for review."""
import re, sys, html as H
from pathlib import Path
BOOK = Path(__file__).resolve().parents[2]
t = (BOOK / 'ch' / f'{sys.argv[1]}.html').read_text(encoding='utf-8')
t = t[t.find('<main'):t.rfind('</main>')]
t = re.sub(r'<svg\b.*?</svg>', '[svg]', t, flags=re.S)
t = re.sub(r'<script\b.*?</script>|<style\b.*?</style>', '', t, flags=re.S)
t = re.sub(r'<img\b[^>]*>', '', t)
t = re.sub(r'<h2[^>]*>', '\n\n## ', t); t = re.sub(r'<h3[^>]*>', '\n### ', t); t = re.sub(r'<h4[^>]*>', '\n#### ', t)
t = re.sub(r'<section\b[^>]*id="([^"]+)"[^>]*>', r'\n{\1}', t)
t = re.sub(r'<span class="box-title">', '\n[', t)
t = re.sub(r'<summary>', '\nQ: ', t); t = re.sub(r'<dt[^>]*>', '\n- ', t); t = re.sub(r'</dt>\s*<dd>', ': ', t)
t = re.sub(r'<figcaption>', '\n(fig) ', t)
t = re.sub(r'<(p|li|tr|div)\b[^>]*>', '\n', t); t = re.sub(r'</t[dh]>', ' | ', t)
t = re.sub(r'<[^>]+>', '', t); t = H.unescape(t)
t = re.sub(r'[ \t]+', ' ', t); t = re.sub(r'\n\s*\n+', '\n', t)
if '--brief' in sys.argv:
    out=[]; tail=False
    for line in t.split('\n'):
        if re.match(r'\{ch-(interview|glossary|cheat)', line): tail=True
        elif re.match(r'\{ch-', line): tail=False
        if tail or line.startswith(('#','{','[','Q:','- ','(fig)')) or ' | ' in line: out.append(line[:400] if not tail else line)
        else: out.append(line[:220] + ('…' if len(line)>220 else ''))
    t='\n'.join(out)
print(t)
