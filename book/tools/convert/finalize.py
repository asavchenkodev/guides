"""Install a reviewed draft chapter into the book: titles from book.json, strip review attributes, copy used images."""
import json, os, re, shutil, html

W = '/tmp/claude-0/w'
BOOK = f'{W}/book'

def finalize(src, slug, img_src=None):
    cfg = json.load(open(f'{BOOK}/book.json'))['chapters'][slug]
    e = lambda s: html.escape(s, quote=False)
    src = re.sub(r' data-p="\d+"', '', src)
    src = re.sub(r'<meta name="guide-id" content="[^"]*">', f'<meta name="guide-id" content="{slug}">', src)
    src = re.sub(r'<title>.*?</title>', f'<title>{e(cfg["title"])}</title>', src, count=1)
    src = re.sub(r'<h1>.*?</h1>', f'<h1>{e(cfg["title"])}</h1>', src, count=1)
    src = re.sub(r'<p class="subtitle">.*?</p>', f'<p class="subtitle">{e(cfg.get("subtitle", ""))}</p>', src, count=1)
    # images: copy only what the page uses
    img_src = img_src or f'{W}/out/img/{slug}'
    dst = f'{BOOK}/img/{slug}'
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.makedirs(dst)
    for name in sorted(set(re.findall(rf'\.\./img/{re.escape(slug)}/([^"\s]+)', src))):
        p = os.path.join(img_src, name)
        if os.path.exists(p):
            shutil.copy(p, dst)
        else:
            print('  ! missing image', name)
    open(f'{BOOK}/ch/{slug}.html', 'w').write(src)
    print(f'installed ch/{slug}.html ({len(src)//1024} KB), {len(os.listdir(dst))} images')

def glossary_dl(src, start, end):
    """Turn <h4>term</h4><p>def</p> (and <p><b>term</b> def</p>) pairs between two anchors into dl.glossary."""
    i = src.index(start) + len(start); j = src.index(end, i)
    chunk = src[i:j]
    items = []
    for m in re.finditer(r'<h4[^>]*>(.*?)</h4>\s*<p[^>]*>(.*?)</p>|<p[^>]*><b>(.*?)</b>\s*(.*?)</p>', chunk, re.S):
        t, d = (m.group(1), m.group(2)) if m.group(1) is not None else (m.group(3), m.group(4))
        items.append((t.strip(), re.sub(r'(\w)- (\w)', r'\1-\2', d.strip())))
    items.sort(key=lambda x: re.sub(r'<[^>]+>', '', x[0]).lower())
    dl = '\n<dl class="glossary">\n' + '\n'.join(f'<dt>{t}</dt><dd>{d}</dd>' for t, d in items) + '\n</dl>\n'
    return src[:i] + dl + src[j:], len(items)

import atexit, subprocess
atexit.register(lambda: subprocess.run(['python3', f'{BOOK}/tools/build_book.py'], stdout=subprocess.DEVNULL))
