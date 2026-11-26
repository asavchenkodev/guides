# Experiments for Chapter 15 (data engine, scene mining, closed loop), added 2026-11-19

    node check_trigger.js                 # Section 15.2 numbers from ../../interactive_de.js (Figure 15.2 model)
    python3 closed_loop.py                # Section 15.7: toy closed loop + counterfactual attribution -> closed_loop.json (~2 min)

Real-data search (Sections 15.4-15.6), run from a scratch dir with data outside the book:
1. Data: 3000 comma10k frames, `random.seed(15); random.sample(all imgs/, 3000)` of commit 6c205fe4 (MIT,
   raw.githubusercontent.com), resized to 448 px JPEG; brightness meta = mean grey level of the original PNG.
   comma2k19 Example_1 segment 40 video.hevc (commit 4c7f1a6e), decoded with `ffmpeg -vf scale=320:-2` (1200 frames).
2. Weights: OpenCLIP ViT-B-32-quickgelu LAION-400M e32 from
   github.com/mlfoundations/open_clip/releases/download/v0.2-weights/vit_b_32-quickgelu-laion400m_e32-46683a32.pt
   (huggingface and openaipublic are blocked in the container); YOLO11n from ultralytics assets v8.4.0.
3. `pip install torch torchvision open_clip_torch ultralytics` (PyPI, ~15 min), then
       python3 -I clip_embed.py W.pt SMALL_DIR SEG_DIR emb.npz          # ~15 min on 4 cores
       python3 -I yolo_reference.py PNG_DIR ref.json                     # ~10 min
       python3 -I clip_search.py W.pt emb.npz ref.json meta.json SMALL_DIR SEG_DIR
   clip_search.py prints clip_search_output.txt, writes clip_search.json (read by ../../figs_de.py) and the two
   thumbnail sheets book/img/nn-training/de-search-top.jpg and de-dedup-kcenter.jpg (credits in img/CREDITS.json).
