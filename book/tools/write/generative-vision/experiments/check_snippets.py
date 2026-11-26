"""Run every PyTorch snippet of the chapter (extracted from src.html) on tiny tensors and check shapes and invariants.
Run: python3 book/tools/write/generative-vision/experiments/check_snippets.py   (needs torch, CPU is enough)"""
import html, math, re
from pathlib import Path
import torch, torch.nn as nn, torch.nn.functional as F

src = (Path(__file__).resolve().parent.parent / 'src.html').read_text(encoding='utf-8')
blocks = [html.unescape(b) for b in re.findall(r'<code class="language-python">(.*?)</code>', src, re.S)]
ns = {}
for i, b in enumerate(blocks):
    exec(compile(b, f'snippet{i + 1}', 'exec'), ns)
print(f'{len(blocks)} snippets executed')
torch.manual_seed(0)

# VAE
vae = ns['VAE']()
x = torch.rand(8, 784)
x_hat, mu, logvar = vae(x)
loss = ns['vae_loss'](x, x_hat, mu, logvar)
loss.backward()
print('VAE: x_hat', tuple(x_hat.shape), 'mu', tuple(mu.shape), 'loss', round(loss.item(), 2), 'encoder grad ok', vae.enc[0].weight.grad is not None)

# diffusion loss, sampler, flow matching with a toy conditional model
class Toy(nn.Module):
    def __init__(self):
        super().__init__(); self.conv = nn.Conv2d(4, 4, 3, padding=1); self.emb = nn.Linear(8, 4)
    def forward(self, x, t, cond):
        return self.conv(x) + self.emb(cond.mean(1)).view(-1, 4, 1, 1) + (t.float().view(-1, 1, 1, 1) / 1000)
m = Toy()
x0 = torch.randn(3, 4, 8, 8); cond = torch.randn(3, 5, 8)
l = ns['diffusion_loss'](m, x0, cond); l.backward()
print('diffusion_loss', round(l.item(), 3), 'T', ns['T'], 'abar[249]', round(ns['abar'][249].item(), 4), 'abar[-1]', f"{ns['abar'][-1].item():.3g}")
out = ns['sample'](m, cond, (3, 4, 8, 8), steps=5, w=7.5)
print('sample', tuple(out.shape), 'finite', bool(torch.isfinite(out).all()))
fl = ns['flow_matching_loss'](m, x0, cond); fl.backward()
print('flow_matching_loss', round(fl.item(), 3))

# CLIP loss at chance and for perfect alignment
N, D = 64, 512
ls = nn.Parameter(torch.tensor(1 / 0.07).log())
rand = ns['clip_loss'](torch.randn(N, D), torch.randn(N, D), ls)
e = torch.randn(N, D)
perfect = ns['clip_loss'](e, e, ls)
print(f'clip_loss random={rand.item():.3f} (ln N={math.log(N):.3f})  identical pairs={perfect.item():.4f}  scale={ls.exp().item():.2f}')
probs = ns['zero_shot'](torch.randn(2, 16), ['dog', 'cat', 'fox'], lambda texts: torch.randn(len(texts), 16))
print('zero_shot probs', tuple(probs.shape), 'rows sum to', [round(v, 4) for v in probs.sum(-1).tolist()])

# LoRA: identical output at start, parameter count
base = nn.Linear(768, 768)
lora = ns['LoRALinear'](base, r=8)
xx = torch.randn(4, 768)
same = torch.allclose(lora(xx), base(xx))
trainable = sum(p.numel() for p in lora.parameters() if p.requires_grad)
print('LoRA: output equals base at init', same, ' trainable', trainable, ' frozen weight', base.weight.numel(), f' share {trainable / base.weight.numel():.1%}')

# VLM pixel-shuffle projector
feats = torch.randn(2, 576, 1024)
merged = ns['pixel_shuffle_merge'](feats)
tok = ns['projector'](merged)
print('VLM: ViT features', tuple(feats.shape), '-> merged', tuple(merged.shape), '-> visual tokens', tuple(tok.shape))
