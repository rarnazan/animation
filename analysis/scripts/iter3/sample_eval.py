#!/usr/bin/env python3
"""Hızlı ayar döngüsü: örnek kareler (PNG dizini, t_NNNNNN.png) için gri SSIM (compare.py formülü, 160 px)
referans ve iterasyon 2 (output/render_silent.mp4) ile; shot başına ortalama. Kullanım: sample_eval.py PNG_DIR"""
import glob, json, os, subprocess, sys
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
d = [a for a in sys.argv[1:] if not a.startswith("--")][0]
files = sorted(glob.glob(os.path.join(d, "t_*.png")))
fs = [int(os.path.basename(f)[2:8]) for f in files]
def frames(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=160:284", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, 284, 160)
ref = frames(os.path.join(ROOT, "input/reference.mp4")); it2 = frames(os.path.join(ROOT, "output/render_silent.mp4"))
def s(x, y):
    x = x.astype(float); y = y.astype(float); c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mx, my = x.mean(), y.mean(); cxy = ((x - mx) * (y - my)).mean()
    return ((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx ** 2 + my ** 2 + c1) * (x.var() + y.var() + c2))
P = json.load(open(os.path.join(ROOT, "reconstruction/scenes/params.json")))
# ffmpeg ssim filtresine yakın yerel SSIM: 8x8 blok, adım 4, Y/U/V (BT.601 tam aralık değil; yaklaşık), All=(4Y+U+V)/6
def yuv(rgb):
    r, g, b = [rgb[..., i].astype(np.float64) for i in range(3)]
    y = 16 + (65.481 * r + 128.553 * g + 24.966 * b) / 255
    u = 128 + (-37.797 * r - 74.203 * g + 112.0 * b) / 255
    v = 128 + (112.0 * r - 93.786 * g - 18.214 * b) / 255
    return y, u[::2, ::2], v[::2, ::2]
def blocks(x, k=8, st=4):
    sh = ((x.shape[0] - k) // st + 1, (x.shape[1] - k) // st + 1, k, k)
    strides = (x.strides[0] * st, x.strides[1] * st, x.strides[0], x.strides[1])
    return np.lib.stride_tricks.as_strided(x, sh, strides)
def lssim(a, b):  # ffmpeg vf_ssim ssim_end1 sabitleri: c1=.01^2*255^2*64, c2=.03^2*255^2*64*63; ss=Σa²+Σb²
    c1, c2 = 416.0, 235960.0
    A, B = blocks(np.ascontiguousarray(a)), blocks(np.ascontiguousarray(b))
    s1, s2 = A.sum((2, 3)), B.sum((2, 3)); ss = (A * A).sum((2, 3)) + (B * B).sum((2, 3)); s12 = (A * B).sum((2, 3))
    vars_ = ss * 64 - s1 * s1 - s2 * s2; cov = s12 * 64 - s1 * s2
    return float((((2 * s1 * s2 + c1) * (2 * cov + c2)) / ((s1 * s1 + s2 * s2 + c1) * (vars_ + c2))).mean())
def ffall(ra, rb):
    ya, ua, va = yuv(ra); yb, ub, vb = yuv(rb)
    return (4 * lssim(ya, yb) + lssim(ua, ub) + lssim(va, vb)) / 6
_cache = {}
def rgbframe(path, f):  # örnek kareleri tek geçişte çöz
    if path not in _cache:
        sel = "+".join(f"eq(n\\,{x})" for x in fs)
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select='{sel}'", "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        arr = np.frombuffer(r, np.uint8).reshape(-1, 1280, 720, 3)
        _cache[path] = {x: arr[i] for i, x in enumerate(fs)}
    return _cache[path][f]
DO_FF = "--ff" in sys.argv
rows = {}
for f, p in zip(fs, files):
    im = np.asarray(Image.open(p).convert("L").resize((160, 284), Image.BILINEAR))
    sh = next(x["id"] for x in P["shots"] if x["start_frame"] <= f <= x["end_frame"])
    if DO_FF:
        rr = rgbframe(os.path.join(ROOT, "input/reference.mp4"), f)
        rows.setdefault(sh, []).append((s(ref[f], it2[f]), s(ref[f], im), ffall(rr, rgbframe(os.path.join(ROOT, "output/render_silent.mp4"), f)), ffall(rr, np.asarray(Image.open(p).convert("RGB")))))
    else:
        rows.setdefault(sh, []).append((s(ref[f], it2[f]), s(ref[f], im)))
a2 = np.mean([v[0] for r in rows.values() for v in r]); a3 = np.mean([v[1] for r in rows.values() for v in r])
for k, r in rows.items():
    print(k, round(np.mean([v[0] for v in r]), 3), "->", round(np.mean([v[1] for v in r]), 3), *(["ff", round(np.mean([v[2] for v in r]), 3), "->", round(np.mean([v[3] for v in r]), 3)] if DO_FF else []))
print("ORT", round(a2, 4), "->", round(a3, 4), "n", len(fs))
# örnek karelerde palet mesafesi (compare.py palette() ile aynı k-means; 64x36, tohum 0)
def kpal(px):
    px = px.reshape(-1, 3).astype(np.float32)[::3]
    rng_ = np.random.default_rng(0); c = px[rng_.choice(len(px), 8, replace=False)]
    for _ in range(15):
        lab = ((px[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.stack([px[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(8)])
    return c
def pdist(a, b):
    d = np.sqrt(((a[:, None] - b[None]) ** 2).sum(-1)); return float((d.min(1).mean() + d.min(0).mean()) / 2)
small = lambda arr: np.stack([np.asarray(Image.fromarray(x).resize((64, 36), Image.BILINEAR)) for x in arr])
if DO_FF:
    R0 = small([rgbframe(os.path.join(ROOT, "input/reference.mp4"), f) for f in fs])
    R2 = small([rgbframe(os.path.join(ROOT, "output/render_silent.mp4"), f) for f in fs])
    R3 = small([np.asarray(Image.open(p_).convert("RGB")) for p_ in files])
    pr_ = kpal(R0); print("PALET", round(pdist(pr_, kpal(R2)), 2), "->", round(pdist(pr_, kpal(R3)), 2))
if DO_FF:
    print("ORT_FF", round(np.mean([v[2] for r in rows.values() for v in r]), 4), "->", round(np.mean([v[3] for r in rows.values() for v in r]), 4))
