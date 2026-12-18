#!/usr/bin/env python3
"""Tek video için iterasyon 5 ölçümleri (ablasyon karşılaştırması): gri SSIM (160 px, global istatistik; per_shot_compare/iter4 ile aynı formül),
hareket oranları (motion_ratio ile aynı tanım), sahne içi zamansal korelasyon (temporal_corr ile aynı), SSIM sahne bazında.
Kullanım: python3 eval_video.py out.mp4 [json]"""
import sys, os, json, numpy as np, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, os.path.dirname(__file__))
from _common import read_gray_frames  # noqa
import temporal_corr as TC
def ssim_g(x, y):
    x = x.astype(np.float64); y = y.astype(np.float64); c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mx, my = x.mean(), y.mean(); vx, vy, cxy = x.var(), y.var(), ((x - mx) * (y - my)).mean()
    return ((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx ** 2 + my ** 2 + c1) * (vx + vy + c2))
def run(path, outjson=None, cache={}):
    shots = json.load(open(os.path.join(ROOT, "analysis/shots.json")))["shots"]
    if "rf" not in cache:
        cache["rf"], _ = read_gray_frames(os.path.join(ROOT, "input/reference.mp4"), width=160); cache["R"] = TC.frames(os.path.join(ROOT, "input/reference.mp4"))
    rf, R = cache["rf"], cache["R"]
    of, _ = read_gray_frames(os.path.join(ROOT, path), width=160); T = TC.frames(os.path.join(ROOT, path)); n = min(len(rf), len(of), len(R), len(T))
    ss = np.array([ssim_g(rf[i], of[i]) for i in range(n)])
    H = 320; bg, ch = slice(0, int(H * .35)), slice(int(H * .35), int(H * .85))
    rows = []
    for s in shots:
        a, b = s["start_frame"] + 3, min(s["end_frame"], n - 1)
        if b - a < 6: continue
        dr, dt = np.abs(np.diff(R[a - 1:b], axis=0)), np.abs(np.diff(T[a - 1:b], axis=0))
        e = lambda d, sl=slice(None): d[:, sl].mean((1, 2))
        rows.append({"shot": s["id"], "ssim_gray": float(ss[s["start_frame"]:s["end_frame"] + 1].mean()), "bg_ref": float(dr[:, bg].mean()), "bg_out": float(dt[:, bg].mean()), "char_ref": float(dr[:, ch].mean()), "char_out": float(dt[:, ch].mean()),
                     "movpx_ref": float((dr > 6).mean()), "movpx_out": float((dt > 6).mean()), "r_full": TC.corr(e(dr), e(dt)), "r_bg": TC.corr(e(dr, bg), e(dt, bg)), "r_char": TC.corr(e(dr, ch), e(dt, ch)), "frames": b - a})
    m = lambda k: float(np.mean([r[k] for r in rows])); av = lambda k: float(np.mean([r[k] for r in rows if r[k] is not None]))
    summ = {"ssim_gray_mean": float(ss.mean()), "bg_ratio": m("bg_out") / m("bg_ref"), "char_ratio": m("char_out") / m("char_ref"), "movpx_ratio": m("movpx_out") / m("movpx_ref"),
            "temporal_r_full": av("r_full"), "temporal_r_bg": av("r_bg"), "temporal_r_char": av("r_char")}
    res = {"output": path, "summary": summ, "per_shot": rows}
    if outjson: json.dump(res, open(os.path.join(ROOT, outjson), "w"), ensure_ascii=False, indent=1)
    return res
if __name__ == "__main__":
    r = run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None); print({k: round(v, 4) for k, v in r["summary"].items()})
