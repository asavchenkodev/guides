# Companion experiments for the "nn-training" chapter

All numbers and real-data figures in `ch/nn-training.html` come from these scripts (PyTorch 2.x, CPU only).
Synthetic 32x32 pedestrian crops grouped by drives (`pedsim.py`); models, training loop and metrics in `common.py`.

    python3 runs.py curves seeds leak domain imbalance calib transfer grads story   # ~1-2 h on 4 cores
    python3 ddp.py > results/ddp.txt                      # 2-process gloo DDP, gradient accumulation, ring bytes
    TORCHINDUCTOR_CACHE_DIR=$(mktemp -d) python3 internals.py > results/internals.txt   # run on an idle CPU
    python3 worked_metrics.py                             # AP / ECE / Clopper-Pearson worked examples

Results land in `results/<group>_summary.json` (numbers quoted in the text) and `results/<run>.json` (curves).
`figs.py` in the parent folder reads them to draw the figures; `assemble.py nn-training` rebuilds the page.
The numbers in `src.html` were filled from these results once; after re-running, update the prose by hand.
