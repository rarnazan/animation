#!/usr/bin/env python3
"""Küre geometrisi A/B (iter3, Three.js): iki PNG dizinini referansla karşılaştırır — altın maske IoU
(iter2 sphere_fit.py ile aynı fikir: R>B+50, G>B+20, S>0.35), gri SSIM (compare.py formülü), yerel SSIM (ffmpeg sabitleri).
Kullanım: sphere_ab.py DIR_A DIR_B"""
import os, subprocess, sys, glob
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
A, B = sys.argv[1], sys.argv[2]
fs = sorted(int(os.path.basename(p)[2:8]) for p in glob.glob(os.path.join(A, "t_*.png")))
sel = "+".join(f"eq(n\\,{f})" for f in fs)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, "input/reference.mp4"), "-vf", f"select='{sel}'", "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
ref = np.frombuffer(raw, np.uint8).reshape(-1, 1280, 720, 3)
def gold(x):
    x = x.astype(np.float32); r, g, b = x[..., 0], x[..., 1], x[..., 2]; mx, mn = x.max(-1), x.min(-1)
    s = (mx - mn) / np.maximum(mx, 1); return (r > b + 50) & (g > b + 20) & (s > 0.35)
def gssim(a, b):
    a = np.asarray(Image.fromarray(a).convert("L").resize((160, 284), Image.BILINEAR), float); b = np.asarray(Image.fromarray(b).convert("L").resize((160, 284), Image.BILINEAR), float)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2; ma, mb = a.mean(), b.mean(); cv = ((a - ma) * (b - mb)).mean()
    return ((2 * ma * mb + c1) * (2 * cv + c2)) / ((ma * ma + mb * mb + c1) * (a.var() + b.var() + c2))
res = {A: [], B: []}
for i, f in enumerate(fs):
    gr = gold(ref[i])
    for d in (A, B):
        im = np.asarray(Image.open(os.path.join(d, f"t_{f:06d}.png")).convert("RGB"))
        go = gold(im); iou = (gr & go).sum() / max(1, (gr | go).sum())
        res[d].append((iou, gssim(ref[i], im)))
for d in (A, B):
    v = np.array(res[d]); print(os.path.basename(d.rstrip('/')), "gold_IoU", round(v[:, 0].mean(), 4), "gray_SSIM", round(v[:, 1].mean(), 4), "n", len(v))
