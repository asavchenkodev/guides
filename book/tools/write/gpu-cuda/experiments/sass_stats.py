#!/usr/bin/env python3
"""Per-kernel SASS statistics from build/kernels.sm_87.sass.txt: instruction count and memory/special opcodes."""
import re, sys, collections
from pathlib import Path
txt = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / 'build' / 'kernels.sm_87.sass.txt').read_text()
funcs = re.split(r'\n\s*\.text\.(\S+):', txt)
out = {}
for name, body in zip(funcs[1::2], funcs[2::2]):
    ins = re.findall(r'/\*[0-9a-f]{4}\*/\s+(?:@!?U?P\w+\s+)?([A-Z0-9_.]+)', body)
    ins = [i for i in ins if not i.startswith('BMOV')]   # nvdisasm 13 prologue noise
    c = collections.Counter(i for i in ins)
    mem = {k: v for k, v in c.items() if re.match(r'(LDG|STG|LDS|STS|ATOMS|ATOMG|RED|SHFL|HMMA|BAR|LDSM|BSSY|BSYNC|WARPSYNC)', k)}
    out[name] = (len(ins), mem)
    print(f'{name:55s} {len(ins):4d}  ' + ' '.join(f'{k}x{v}' for k, v in sorted(mem.items())))
