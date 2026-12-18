#!/usr/bin/env python3
"""İterasyon 3 ölçümü: sahne bazında SSIM (gri, 160 px; tools/compare.py ile aynı formül) ve shot-içi hareket
enerjisi — referans vs iterasyon 2 (output/render.mp4, Pillow) vs iterasyon 3 (output/render_three.mp4, Three.js).
Ayrıca ffmpeg ssim/psnr filtresiyle sahne bazında tam çözünürlük SSIM (Y) / PSNR.
Çıktı: validation/iter3_measurements.json
Kullanım: python3 analysis/scripts/iter3/per_shot_compare.py [iter2.mp4] [iter3.mp4]
"""
import json, os, re, subprocess, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from _common import read_gray_frames  # noqa: E402

REF = os.path.join(ROOT, "input/reference.mp4")
V2 = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else "output/render.mp4")
V3 = os.path.join(ROOT, sys.argv[2] if len(sys.argv) > 2 else "output/render_three.mp4")
P = json.load(open(os.path.join(ROOT, "reconstruction/scenes/params.json")))


def ssim_g(x, y):
    x = x.astype(np.float64); y = y.astype(np.float64)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mx, my = x.mean(), y.mean()
    vx, vy, cxy = x.var(), y.var(), ((x - mx) * (y - my)).mean()
    return ((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx ** 2 + my ** 2 + c1) * (vx + vy + c2))


def ff_perframe(out):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", REF, "-i", out, "-lavfi",
                        "[0:v]setsar=1[r];[1:v]setsar=1[o];[o][r]ssim=stats_file=-", "-f", "null", "-"], capture_output=True, text=True)
    ss = [float(m) for m in re.findall(r"All:([\d.]+)", r.stdout)]
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", REF, "-i", out, "-lavfi",
                        "[0:v]setsar=1[r];[1:v]setsar=1[o];[o][r]psnr=stats_file=-", "-f", "null", "-"], capture_output=True, text=True)
    ps = [float(m) if m != "inf" else 99.0 for m in re.findall(r"psnr_avg:([\d.inf]+)", r.stdout)]
    return np.array(ss), np.array(ps)


rf, _ = read_gray_frames(REF, width=160)
o2, _ = read_gray_frames(V2, width=160)
o3, _ = read_gray_frames(V3, width=160)
n = min(len(rf), len(o2), len(o3))
s2 = np.array([ssim_g(rf[i], o2[i]) for i in range(n)])
s3 = np.array([ssim_g(rf[i], o3[i]) for i in range(n)])
ff2, pp2 = ff_perframe(V2)
ff3, pp3 = ff_perframe(V3)
en = lambda fr: np.concatenate([[0], np.abs(np.diff(fr.astype(np.float32) / 255, axis=0)).mean(axis=(1, 2))])
er, e2, e3 = en(rf[:n]), en(o2[:n]), en(o3[:n])
cuts = set(s["start_frame"] for s in P["shots"][1:])
mask = np.array([i not in cuts and i - 1 not in cuts and i > 0 for i in range(n)])
corr = lambda a, b: float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else None
rows = []
for s in P["shots"]:
    a, b = s["start_frame"], min(s["end_frame"] + 1, n)
    m = mask[a:b]
    rows.append({"id": s["id"], "source_shots": s["source_shots"], "frames": [a, b - 1], "proxy_kind": s["proxy_kind"],
                 "ssim_gray_iter2": round(float(s2[a:b].mean()), 4), "ssim_gray_iter3": round(float(s3[a:b].mean()), 4),
                 "ssim_gray_delta": round(float(s3[a:b].mean() - s2[a:b].mean()), 4),
                 "ssim_ffmpeg_iter2": round(float(ff2[a:b].mean()), 4), "ssim_ffmpeg_iter3": round(float(ff3[a:b].mean()), 4),
                 "psnr_iter2": round(float(pp2[a:b].mean()), 3), "psnr_iter3": round(float(pp3[a:b].mean()), 3),
                 "motion_energy_ratio_iter2": round(float(e2[a:b][m].mean() / max(1e-9, er[a:b][m].mean())), 3),
                 "motion_energy_ratio_iter3": round(float(e3[a:b][m].mean() / max(1e-9, er[a:b][m].mean())), 3),
                 "motion_corr_iter2": None if corr(er[a:b][m], e2[a:b][m]) is None else round(corr(er[a:b][m], e2[a:b][m]), 3),
                 "motion_corr_iter3": None if corr(er[a:b][m], e3[a:b][m]) is None else round(corr(er[a:b][m], e3[a:b][m]), 3)})
summ = {
    "ssim_gray_mean": {"iter2": round(float(s2.mean()), 4), "iter3": round(float(s3.mean()), 4)},
    "ssim_ffmpeg_mean_Yall": {"iter2": round(float(ff2.mean()), 4), "iter3": round(float(ff3.mean()), 4)},
    "psnr_mean": {"iter2": round(float(pp2.mean()), 3), "iter3": round(float(pp3.mean()), 3)},
    "shots_improved_ssim_gray": sum(r["ssim_gray_delta"] > 0 for r in rows), "shots_worse_ssim_gray": sum(r["ssim_gray_delta"] < 0 for r in rows),
    "within_shot_motion_energy_ratio": {"iter2": round(float(e2[mask].mean() / er[mask].mean()), 3), "iter3": round(float(e3[mask].mean() / er[mask].mean()), 3)},
    "within_shot_motion_corr_excl_cuts": {"iter2": round(corr(er[mask], e2[mask]), 4), "iter3": round(corr(er[mask], e3[mask]), 4)},
    "median_per_shot_motion_corr": {"iter2": round(float(np.median([r["motion_corr_iter2"] for r in rows if r["motion_corr_iter2"] is not None])), 3),
                                    "iter3": round(float(np.median([r["motion_corr_iter3"] for r in rows if r["motion_corr_iter3"] is not None])), 3)},
}
out = {"generator": "analysis/scripts/iter3/per_shot_compare.py", "confidence": "measured", "reference": "input/reference.mp4",
       "iter2": os.path.relpath(V2, ROOT), "iter3": os.path.relpath(V3, ROOT), "frames": n, "summary": summ,
       "per_shot": sorted(rows, key=lambda r: r["ssim_gray_delta"])}
json.dump(out, open(os.path.join(ROOT, "validation/iter3_measurements.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(summ, indent=1))
for r in out["per_shot"]:
    print(r["id"], r["source_shots"][0], r["proxy_kind"][:18], r["ssim_gray_iter2"], "->", r["ssim_gray_iter3"], f"({r['ssim_gray_delta']:+.4f})", "ffssim", r["ssim_ffmpeg_iter2"], "->", r["ssim_ffmpeg_iter3"], "ME", r["motion_energy_ratio_iter2"], "->", r["motion_energy_ratio_iter3"])
