#!/usr/bin/env python3
"""tools/compare.py palette() ile aynı k-means (8 renk, fps=2, 64x36, tohum 0) merkezlerini ve eşleşme
mesafelerini yazdırır: hangi palet rengi sapıyor? Kullanım: palette_diag.py out1.mp4 [out2.mp4]"""
import os, subprocess, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
def palette(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "fps=2,scale=64:36", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    px = np.frombuffer(r, np.uint8).reshape(-1, 3).astype(np.float32)[::3]
    rng = np.random.default_rng(0); c = px[rng.choice(len(px), 8, replace=False)]
    for _ in range(15):
        lab = ((px[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.stack([px[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(8)])
    share = np.bincount(lab, minlength=8) / len(lab)
    return c, share
pr, sr = palette(os.path.join(ROOT, "input/reference.mp4"))
print("ref", [(tuple(int(v) for v in c), round(float(s), 3)) for c, s in sorted(zip(pr, sr), key=lambda t: -t[1])])
for v in sys.argv[1:]:
    po, so = palette(os.path.join(ROOT, v))
    d = np.sqrt(((pr[:, None] - po[None]) ** 2).sum(-1))
    print(v, "dist", round(float((d.min(1).mean() + d.min(0).mean()) / 2), 2))
    print("  out", [(tuple(int(x) for x in c), round(float(s), 3)) for c, s in sorted(zip(po, so), key=lambda t: -t[1])])
    print("  ref->out en yakın mesafe", [round(float(x), 1) for x in d.min(1)], " out->ref", [round(float(x), 1) for x in d.min(0)])
