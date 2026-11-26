#!/usr/bin/env python3
"""Real PyTorch output quoted in the nn-training chapter (autograd graph, in-place error, mixed precision,
torch.compile graph breaks, torch.export, a custom op). CPU only.  python3 internals.py > results/internals.txt
"""
import time, warnings
import torch, torch.nn as nn, torch.nn.functional as F

warnings.filterwarnings('ignore')
torch.manual_seed(0)
print('torch', torch.__version__)


def section(t):
    print('\n=== ' + t)


section('autograd graph of a tiny computation')
w = torch.tensor([0.5, -1.0], requires_grad=True)
b = torch.tensor(0.1, requires_grad=True)
x = torch.tensor([2.0, 1.0])
z = (w * x).sum() + b
p = torch.sigmoid(z)
loss = -torch.log(p)


def walk(fn, depth=0):
    if fn is None:
        return
    print('  ' * depth + type(fn).__name__)
    for nxt, _ in fn.next_functions:
        walk(nxt, depth + 1)


walk(loss.grad_fn)
print('saved by SigmoidBackward0:', [k for k in dir(p.grad_fn) if k.startswith('_saved')])
loss.backward()
print('z =', round(z.item(), 4), 'p =', round(p.item(), 4), 'loss =', round(loss.item(), 4))
print('dL/dw =', [round(v, 4) for v in w.grad.tolist()], 'dL/db =', round(b.grad.item(), 4),
      '(analytic: (p-1)*x =', [round((p.item() - 1) * v, 4) for v in x.tolist()], ')')
try:
    loss.backward()
except RuntimeError as e:
    print('second backward:', str(e).split('.')[0] + '.')

section('in-place modification of a saved tensor')
a = torch.randn(3, requires_grad=True)
s = torch.sigmoid(a)
s.mul_(2)
try:
    s.sum().backward()
except RuntimeError as e:
    print(str(e)[:220])

section('memory: activations kept for backward')
m = nn.Sequential(*[nn.Sequential(nn.Conv2d(32, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU()) for _ in range(8)])
xx = torch.randn(16, 32, 64, 64)
packed = []
def pack(t):
    packed.append(t.numel() * t.element_size()); return t
with torch.autograd.graph.saved_tensors_hooks(pack, lambda t: t):
    y = m(xx)
params = sum(p.numel() * 4 for p in m.parameters())
print(f'parameters {params / 1e6:.2f} MB, saved for backward {sum(packed) / 1e6:.1f} MB '
      f'({len(packed)} tensors), input {xx.numel() * 4 / 1e6:.1f} MB')
with torch.no_grad():
    packed.clear()
    with torch.autograd.graph.saved_tensors_hooks(pack, lambda t: t):
        y = m(xx)
print('under no_grad: saved', sum(packed), 'bytes')

section('fp16 range and loss scaling')
g = torch.tensor([1e-3, 1e-5, 1e-7, 1e-8])
print('fp32 grads      ', g.tolist())
print('as fp16         ', g.half().float().tolist())
print('scaled 65536 fp16', (g * 65536).half().float().tolist(), '-> /65536 in fp32:',
      [f'{v:.2e}' for v in ((g * 65536).half().float() / 65536).tolist()])
print('as bf16         ', [f'{v:.3e}' for v in g.bfloat16().float().tolist()])
print('fp16 max', torch.finfo(torch.float16).max, 'tiny', torch.finfo(torch.float16).tiny,
      '| bf16 max %.3g' % torch.finfo(torch.bfloat16).max, 'eps fp16', torch.finfo(torch.float16).eps,
      'eps bf16', torch.finfo(torch.bfloat16).eps)
print('1 + 1e-3 in bf16 =', (torch.tensor(1.0, dtype=torch.bfloat16) + 1e-3).item(),
      '| in fp16 =', (torch.tensor(1.0, dtype=torch.float16) + 1e-3).item())

section('autocast: which dtype each op produces (CPU, bfloat16)')
lin = nn.Linear(64, 10); xa = torch.randn(8, 64)
with torch.autocast('cpu', dtype=torch.bfloat16):
    h = lin(xa); sm = F.softmax(h, 1); ce = F.cross_entropy(h, torch.zeros(8, dtype=torch.long)); r = F.relu(h)
print('linear ->', h.dtype, '| softmax ->', sm.dtype, '| cross_entropy ->', ce.dtype, '| relu ->', r.dtype,
      '| weight stays', lin.weight.dtype)

section('torch.compile: graph breaks')
def f(x):
    y = torch.relu(x) * 2
    if y.sum() > 0:          # data-dependent Python control flow
        y = y + 1
    print('side effect')     # Python side effect
    return y.sin()
exp = torch._dynamo.explain(f)(torch.randn(10))
print('graphs:', exp.graph_count, 'graph breaks:', exp.graph_break_count)
for r in exp.break_reasons:
    print(' -', str(r.reason).split('\n')[0][:110])

section('torch.compile speed on a small MLP (CPU, inductor)')
mlp = nn.Sequential(nn.Linear(512, 2048), nn.GELU(), nn.Linear(2048, 2048), nn.GELU(), nn.Linear(2048, 10))
xm = torch.randn(64, 512)
def bench(fn, n=50):
    for _ in range(5):
        fn(xm)
    t = time.perf_counter()
    for _ in range(n):
        fn(xm)
    return (time.perf_counter() - t) / n * 1e3
with torch.no_grad():
    t_eager = bench(mlp)
    t0 = time.perf_counter(); cm = torch.compile(mlp); cm(xm); t_first = time.perf_counter() - t0
    t_comp = bench(cm)
print(f'eager {t_eager:.2f} ms, compiled {t_comp:.2f} ms, first call (compilation) {t_first:.1f} s')

section('torch.export')
class Tiny(nn.Module):
    def __init__(self):
        super().__init__(); self.c = nn.Conv2d(3, 8, 3, padding=1); self.bn = nn.BatchNorm2d(8)
    def forward(self, x):
        return torch.relu(self.bn(self.c(x))).mean((2, 3))
tm = Tiny().eval()
batch = torch.export.Dim('batch', min=1, max=16)
ep = torch.export.export(tm, (torch.randn(2, 3, 32, 32),), dynamic_shapes={'x': {0: batch}})
print(ep.graph_module.code.strip()[:900])
print('inputs:', [s.arg.name for s in ep.graph_signature.input_specs][:8])
print('range constraints:', {str(k): str(v) for k, v in ep.range_constraints.items()})
try:
    ep.module()(torch.randn(32, 3, 32, 32))
except Exception as e:
    print('batch 32 ->', type(e).__name__, str(e).split('\n')[0][:120])

section('custom op')
@torch.library.custom_op('guide::box_decode', mutates_args=())
def box_decode(offsets: torch.Tensor, stride: float) -> torch.Tensor:
    # stand-in for a hand-written kernel (e.g. CUDA): turn per-cell offsets into box corners
    n, _, h, w = offsets.shape
    ys, xs = torch.meshgrid(torch.arange(h), torch.arange(w), indexing='ij')
    cx, cy = (xs + 0.5) * stride, (ys + 0.5) * stride
    l, t, r, b = offsets.unbind(1)
    return torch.stack([cx - l * stride, cy - t * stride, cx + r * stride, cy + b * stride], 1)

@box_decode.register_fake
def _(offsets, stride):
    return torch.empty_like(offsets)

def _bwd(ctx, grad):
    g = grad.clone(); g[:, 0:2] *= -ctx.stride; g[:, 2:4] *= ctx.stride
    return g, None
def _setup(ctx, inputs, output):
    ctx.stride = inputs[1]
box_decode.register_autograd(_bwd, setup_context=_setup)

class Head(nn.Module):
    def forward(self, o):
        return box_decode(torch.relu(o), 8.0)
off = torch.rand(1, 4, 4, 5, requires_grad=True)
res = torch.library.opcheck(box_decode, (off, 8.0))
print('opcheck:', {k: v for k, v in res.items()})
ep2 = torch.export.export(Head(), (torch.rand(1, 4, 4, 5),))
print([n.target for n in ep2.graph.nodes if n.op == 'call_function'])
print('compile + backward ok:', torch.compile(Head())(off).sum().backward() is None)

section('torch.compile on element-wise work (fusion)')
def act(x):
    return 0.5 * x * (1 + torch.tanh(0.79788456 * (x + 0.044715 * x ** 3))) * torch.sigmoid(x) + x.clamp(-1, 1)
xb = torch.randn(4_000_000)
ca = torch.compile(act)
def bench2(fn, n=30):
    for _ in range(3):
        fn(xb)
    t = time.perf_counter()
    for _ in range(n):
        fn(xb)
    return (time.perf_counter() - t) / n * 1e3
print(f'eager {bench2(act):.2f} ms, compiled {bench2(ca):.2f} ms for 11 element-wise ops on 4M floats')
