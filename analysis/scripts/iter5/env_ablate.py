#!/usr/bin/env python3
"""env_ablate.sh çıktısı: DIR/{none,rain,flash,both}/t_XXXXXX.png (k603-709) -> sahne başı gri SSIM (160 px), hareket enerjisi oranı, enerji-eğrisi korelasyonu. Çıktı: validation/iter5_env_ablation.json"""
import sys, os, json, glob, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, os.path.join(ROOT, "analysis/scripts/iter4"))
from _common import read_gray_frames
import importlib.util
spec = importlib.util.spec_from_file_location("m4", os.path.join(ROOT, "analysis/scripts/iter4/measure.py")); src = open(spec.origin).read().replace("\nmain()\n", "\n")
ns = {"__name__": "m4", "__file__": spec.origin}; exec(compile(src, spec.origin, "exec"), ns)
rf, _ = read_gray_frames(os.path.join(ROOT, "input/reference.mp4"), width=160)
D = sys.argv[1]; res = {}
for cfg in ("none", "rain", "flash", "both"):
    files = sorted(glob.glob(f"{D}/{cfg}/t_*.png")); idx = [int(os.path.basename(f)[2:8]) for f in files]
    g = ns["png_gray"](files); o = {i: g[k] for k, i in enumerate(idx)}; r = {i: rf[i] for i in idx}
    out = {}
    for sid, (a, b) in {"SHOT-011": (605, 652), "SHOT-012": (653, 709)}.items():
        ii = [i for i in idx if a <= i <= b]
        st = ns["stats"](r, o, ii); out[sid] = {k: st[k] for k in ("ssim_gray", "motion_ratio", "motion_corr")}
    res[cfg] = out; print(cfg, out)
json.dump({"method": __doc__, "configs": res}, open(os.path.join(ROOT, "validation/iter5_env_ablation.json"), "w"), indent=1)
