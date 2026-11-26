#!/usr/bin/env python3
"""DDP on CPU with the gloo backend: two processes, each with half of a batch.
Shows that after backward() every rank holds the same averaged gradient, equal to the gradient of the full batch
on one process; that gradient accumulation gives the same gradient without BN and a different one with BN;
and what the gradient all-reduce costs in bytes.   python3 ddp.py > results/ddp.txt
"""
import os, torch, torch.nn as nn, torch.nn.functional as F
import torch.distributed as dist, torch.multiprocessing as mp
from torch.nn.parallel import DistributedDataParallel as DDP


def model(bn):
    torch.manual_seed(0)
    layers = [nn.Conv2d(1, 8, 3, padding=1)] + ([nn.BatchNorm2d(8)] if bn else []) + [nn.ReLU(), nn.Flatten(),
                                                                                       nn.Linear(8 * 16 * 16, 2)]
    return nn.Sequential(*layers)


def data():
    g = torch.Generator().manual_seed(1)
    return torch.randn(16, 1, 16, 16, generator=g), torch.randint(0, 2, (16,), generator=g)


def flat_grad(m):
    return torch.cat([p.grad.flatten() for p in m.parameters()])


def worker(rank, world, q):
    os.environ['MASTER_ADDR'] = '127.0.0.1'; os.environ['MASTER_PORT'] = '29513'
    dist.init_process_group('gloo', rank=rank, world_size=world)
    x, y = data(); xs, ys = x.chunk(world)[rank], y.chunk(world)[rank]
    m = model(False)
    local = model(False); F.cross_entropy(local(xs), ys).backward()
    d = DDP(m)
    F.cross_entropy(d(xs), ys).backward()
    torch.save((rank, flat_grad(local), flat_grad(m)), f'{q}/rank{rank}.pt')
    dist.destroy_process_group()


if __name__ == '__main__':
    torch.set_num_threads(1)
    import tempfile; world = 2; q = tempfile.mkdtemp()
    mp.spawn(worker, args=(world, q), nprocs=world, join=True)
    got = [torch.load(f'{q}/rank{r}.pt') for r in range(world)]
    x, y = data(); ref = model(False); F.cross_entropy(ref(x), y).backward(); full = flat_grad(ref)
    print('params', full.numel())
    for r, loc, ddp in got:
        print(f'rank {r}: |local grad - full-batch grad| max {(loc - full).abs().max():.3e}; '
              f'after DDP all-reduce max diff {(ddp - full).abs().max():.3e}')
    print('ranks identical after all-reduce:', torch.equal(got[0][2], got[1][2]))

    for bn in (False, True):
        m = model(bn); F.cross_entropy(m(x), y).backward(); g_full = flat_grad(m)
        m = model(bn)
        for xs, ys in zip(x.chunk(4), y.chunk(4)):          # 4 micro-batches of 4, loss divided by 4
            (F.cross_entropy(m(xs), ys) / 4).backward()
        g_acc = flat_grad(m)
        rel = ((g_acc - g_full).norm() / g_full.norm()).item()
        print(f'gradient accumulation 4x4 vs batch 16, BN={bn}: relative difference {rel:.2e}')

    # bytes on the wire for a ring all-reduce of the gradients
    for name, n in [('ResNet-50', 25.6e6), ('detector 7M', 7e6), ('ViT-L', 304e6), ('7B LLM', 7e9)]:
        b = n * 2  # bf16/fp16 gradients
        for N in (8,):
            per_gpu = 2 * (N - 1) / N * b
            print(f'{name}: {b / 1e9:.2f} GB of gradients, ring all-reduce sends {per_gpu / 1e9:.2f} GB per GPU per step '
                  f'(N={N}); at 25 GB/s {per_gpu / 25e9 * 1e3:.1f} ms, at 300 GB/s {per_gpu / 300e9 * 1e3:.2f} ms')
