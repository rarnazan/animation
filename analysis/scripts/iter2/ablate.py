"""Ablasyon: params.json geçici değiştirilir, render edilir, shot başına gri SSIM (compare.py ile aynı global SSIM, genişlik 160) hesaplanır; params geri yüklenir.
usage: ablate.py <none|expr_off|sphere_off|head_off> <çıktı.json>"""
import json, sys, shutil, subprocess, os, numpy as np
sys.path.insert(0, "/home/user/tersinem-hendislik/tools")
from _common import read_gray_frames, ROOT
mode, outj = sys.argv[1:3]
pp = os.path.join(ROOT, "reconstruction/scenes/params.json"); shutil.copy(pp, pp + ".bak")
bakout = {n: open(os.path.join(ROOT, "output", n), "rb").read() for n in ("render.mp4", "render_silent.mp4")}
try:
    P = json.load(open(pp))
    if mode == "expr_off": P["expressions"]["schedule"] = {k: [] for k in P["expressions"]["schedule"]}
    if mode == "sphere_off":
        for s in P["shots"]: s["sphere"] = None
    if mode == "head_off":
        for s in P["shots"]: s["framing"]["head_w_frac_H_predolly"] = None
    json.dump(P, open(pp, "w"), ensure_ascii=False)
    subprocess.run([sys.executable, os.path.join(ROOT, "reconstruction/scenes/render.py")], check=True, capture_output=True)
    rf, _ = read_gray_frames(os.path.join(ROOT, "input/reference.mp4"), width=160); of, _ = read_gray_frames(os.path.join(ROOT, "output/render_silent.mp4"), width=160, fps=30.0)
    def ssim_g(x, y):
        x = x.astype(np.float64); y = y.astype(np.float64); c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
        mx, my = x.mean(), y.mean(); vx, vy, cxy = x.var(), y.var(), ((x - mx) * (y - my)).mean()
        return ((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx ** 2 + my ** 2 + c1) * (vx + vy + c2))
    n = min(len(rf), len(of)); pf = np.array([ssim_g(rf[i], of[i]) for i in range(n)])
    res = {"mode": mode, "ssim_gray_mean": round(float(pf.mean()), 4), "per_shot": {s["id"]: round(float(pf[s["start_frame"]:s["end_frame"] + 1].mean()), 4) for s in P["shots"]}}
    json.dump(res, open(outj, "w"), indent=1); print(mode, res["ssim_gray_mean"]); shutil.copy(os.path.join(ROOT, "output/render_silent.mp4"), outj + ".mp4")
finally:
    shutil.move(pp + ".bak", pp)
    for n, b in bakout.items(): open(os.path.join(ROOT, "output", n), "wb").write(b)
