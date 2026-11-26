#!/usr/bin/env python3
"""Insert Chapter 12 (C++ inference integration, 2026-11-19) into edge-ai/src.html. Idempotent: does nothing if
id="ch-cpp" is already present. Sources: cpp_part1.html, cpp_part2.html (prose with <!--CODE:file--> markers for the
listings in cpp/), cpp_part3.py (cheat sheet, questions, glossary, reading).
The cheat sheet is renumbered 12 -> 13 in its visible numbers only; its ids (ch-cheat, s-12-1..3) stay for marks.
New ids: ch-cpp, s-cpp-1..9, figures f-12-1..4.
"""
import html, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cpp_part3 as P

src_p = HERE / 'src.html'
s = src_p.read_text(encoding='utf-8')
if 'id="ch-cpp"' in s:
    print('already applied'); sys.exit(0)


def code(m):
    f = HERE / 'cpp' / m.group(1)
    return f'<pre class="hl"><code class="language-cpp">{html.escape(f.read_text(encoding="utf-8").rstrip(), quote=False)}</code></pre>'


body = ''.join((HERE / p).read_text(encoding='utf-8') for p in ('cpp_part1.html', 'cpp_part2.html'))
body = re.sub(r'<!--CODE:([\w.]+)-->', code, body)

def once(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)

# 1. chapter before the cheat sheet; cheat sheet visible numbers 12 -> 13
for k in (1, 2, 3):
    once(f'<h3><span class="num">12.{k}</span>', f'<h3><span class="num">13.{k}</span>')
once('<section class="chapter" id="ch-cheat">\n<h2><span class="num">12</span>',
     body.rstrip() + '\n\n<section class="chapter" id="ch-cheat">\n<h2><span class="num">13</span>')

# 2. cheat sheet rows and cards
i = s.index('id="s-12-1"'); j = s.index('</tbody>', i)
s = s[:j] + P.CHEAT_ROWS + s[j:]
i = s.index('<div class="cheatsheet">'); j = s.index('</div>\n</section>', i)
s = s[:j] + P.CHEAT_CARDS + s[j:]

# 3. questions
def qa(items):
    return ''.join(f'<details><summary>{q}<span class="level">{lvl}</span></summary><div class="answer"><p>{a}</p></div></details>\n'
                   for q, lvl, a in items)
i = s.index('id="s-q-1"'); j = s.index('</section>', i)
s = s[:j] + qa(P.Q1) + s[j:]
i = s.index('id="s-q-2"'); j = s.index('</section>', i)
s = s[:j] + qa(P.Q2) + s[j:]

# 4. glossary, kept in alphabetical order
i = s.index('<dl class="glossary">') + len('<dl class="glossary">\n'); j = s.index('</dl>', i)
entries = re.findall(r'<dt id="[^"]+">.*?</dd>\n', s[i:j], flags=re.S)
assert ''.join(entries) == s[i:j]
entries += [f'<dt id="{gid}">{term}</dt><dd>{d}</dd>\n' for gid, term, d in P.GLOSSARY]
key = lambda e: re.sub(r'<[^>]+>', '', e.split('</dt>')[0]).lower()
s = s[:i] + ''.join(sorted(entries, key=key)) + s[j:]

# 5. further reading
i = s.index('id="ch-reading"'); j = s.index('</ul>', i)
s = s[:j] + P.READING + '<li>Code listings of Chapter 12: tools/write/edge-ai/cpp (TensorRT build and runtime, ONNX Runtime with IoBinding, frame loop, CUDA graph capture, decode kernel, camera buffer import, timing record); experiments/check_interactive.js reproduces the numbers of Figure 12.4.</li>\n' + s[j:]

# 6. interactive script, version, subtitle, overview sentences
once('<script>\ndocument.addEventListener', '<script>\n<!--FIG:interactive-js-->\ndocument.addEventListener')
s = re.sub(r'<meta name="guide-version" content="[^"]+">', '<meta name="guide-version" content="2026-11-19">', s, count=1)
once('and the parity tests that prove the deployed model still sees what the trained one saw.</p>',
     'the parity tests that prove the deployed model still sees what the trained one saw, and the C++ code that runs the engine inside a real-time GPU pipeline.</p>')
once('and Chapter 11 walks the whole path again for each target with everything in place.',
     'Chapter 11 walks the whole path again for each target with everything in place, and Chapter 12 shows the C++ program that runs the result in the car.')
once('measurement and validation. Neighbouring topics are only recapped.</p>',
     'measurement and validation, and the C++ integration of the engine into the frame loop. Neighbouring topics are only recapped.</p>')

src_p.write_text(s, encoding='utf-8')
print('applied; src.html', len(s), 'bytes')
