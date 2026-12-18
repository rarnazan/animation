#!/usr/bin/env python3
"""Yüz bölgesi SSIM (YAKLAŞIK): önde-yerleşimli (lead) karakterin kafa kutusu = params.framing (head_cx/cy/w), dolly ölçeği
timeline.json S ile kare merkezine göre büyütülür (kamera ötelemesi paralaksı dikkate alınmadı; sarsıntı dikkate alınmadı). Kutu kenarı 1.5 kafa genişliği.
Kullanım: face_ssim.py name=video.mp4 ... -> validation/iter4_face_ssim.json (kare başına her 2. kare)."""
import json, os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from _common import read_gray_frames  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "analysis/scripts/iter4"))
P = json.load(open(os.path.join(ROOT, "reconstruction/scenes/params.json")))
TL = json.load(open(os.path.join(ROOT, "reconstruction/threejs/timeline.json")))["frames"]
W, H = P["video"]["width"], P["video"]["height"]; WID = 360; sc = WID / W
def ssim_g(x, y):
    x = x.astype(np.float64); y = y.astype(np.float64); c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mx, my = x.mean(), y.mean(); vx, vy, cxy = x.var(), y.var(), ((x - mx) * (y - my)).mean()
    return ((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx ** 2 + my ** 2 + c1) * (vx + vy + c2))
def box(shot, f):
    fr = shot["framing"]; n = len(shot["cast"])
    if not n or not fr.get("head_w_frac_H_predolly"): return None
    x = (fr["subject_x_pct"] / 100 if n == 1 else fr["two_subject_x_pct"][0] / 100) * W
    y = fr["head_cy_frac_H_predolly"] * H; hw = fr["head_w_frac_H_predolly"] * H
    S = TL[f]["S"]; cx = W / 2 + (x - W / 2) * S; cy = H / 2 + (y - H / 2) * S; r = 0.75 * hw * S
    return [int(max(0, (cx - r) * sc)), int(min(WID, (cx + r) * sc)), int(max(0, (cy - r) * sc)), int(min(H * sc, (cy + r) * sc))]
ref, _ = read_gray_frames(os.path.join(ROOT, "input/reference.mp4"), width=WID)
out = {}
shot_of = {}
for s in P["shots"]:
    for f in range(s["start_frame"], s["end_frame"] + 1): shot_of[f] = s
for a in sys.argv[1:]:
    name, v = a.split("=")
    g, _ = read_gray_frames(os.path.join(ROOT, v), width=WID)
    vals = {}
    for f in range(0, min(len(ref), len(g)), 2):
        b = box(shot_of[f], f)
        if b and b[1] - b[0] > 8 and b[3] - b[2] > 8:
            vals[f] = ssim_g(ref[f][b[2]:b[3], b[0]:b[1]], g[f][b[2]:b[3], b[0]:b[1]])
    lipf = [f for f in vals if 1170 <= f <= 1382]
    out[name] = {"face_ssim_mean": round(float(np.mean(list(vals.values()))), 4), "n": len(vals),
                 "face_ssim_lip_window_1170_1382": round(float(np.mean([vals[f] for f in lipf])), 4) if lipf else None}
    print(name, out[name])
json.dump({"generator": "analysis/scripts/iter4/face_ssim.py", "confidence": "measured (kutu yaklaşık)", "results": out}, open(os.path.join(ROOT, "validation/iter4_face_ssim.json"), "w"), indent=1)
