#!/usr/bin/env python3
"""Worst-case stack depth from GCC's -fstack-usage -fcallgraph-info=su output (.ci files).
Usage: python3 worst_stack.py /tmp/mcu-build/d0   (after sh fw/build.sh)
Prints the deepest call path from Reset_Handler and adds the exception frames of nested interrupts."""
import re, sys, glob, functools

d = sys.argv[1] if len(sys.argv) > 1 else '/tmp/mcu-build/d0'
size, edges = {}, {}
for f in glob.glob(d + '/*.ci'):
    t = open(f).read()
    for m in re.finditer(r'node: \{ title: "([^"]+)" label: "[^"]*?(?:\\n(\d+) bytes \((\w+)\))?"', t):
        name, b, kind = m.group(1), m.group(2), m.group(3)
        if b is not None:
            size[name] = (int(b), kind)
        else:
            size.setdefault(name, (0, 'extern'))
    for m in re.finditer(r'edge: \{ sourcename: "([^"]+)" targetname: "([^"]+)"', t):
        edges.setdefault(m.group(1), set()).add(m.group(2))

@functools.lru_cache(None)
def worst(fn, depth=0):
    if depth > 50:
        raise SystemExit('recursion in call graph at ' + fn)
    best = (0, [])
    for c in edges.get(fn, ()):
        if c == fn:
            raise SystemExit('direct recursion: ' + fn)
        w = worst(c, depth + 1)
        if w[0] > best[0]:
            best = w
    own = size.get(fn, (0, 'extern'))[0]
    return own + best[0], [(fn, own)] + best[1]

total, path = worst('Reset_Handler')
print('deepest thread-mode path:', ' -> '.join(f'{n}({b})' for n, b in path), '=', total, 'bytes')
dyn = [n for n, (b, k) in size.items() if k not in ('static', 'extern')]
print('functions with dynamic/bounded stack:', dyn or 'none')
# Each nesting level adds a hardware frame (32 B basic, 104 B with FP context; +4 B possible alignment) plus the ISR's own use.
for levels, fp in ((1, False), (3, False), (3, True)):
    frame = 104 if fp else 32
    isr_own = 40          # assumed per-ISR budget incl. its callees (measure each ISR the same way)
    print(f'{levels} nested ISR level(s), {"FP" if fp else "no FP"} frames: '
          f'{total} + {levels} x ({frame} + 4 + {isr_own}) = {total + levels * (frame + 4 + isr_own)} bytes')
