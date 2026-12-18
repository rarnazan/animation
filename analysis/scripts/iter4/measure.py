#!/usr/bin/env python3
"""Iterasyon 4 ölçümü. İki mod:
  ablation DIR   : DIR/<config>/t_XXXXXX.png kare kümesi (yalnız hareketli kareler) -> gri SSIM, hareket enerjisi oranı/korelasyonu,
                   zamanlama pencereleri. Çıktı: validation/iter4_ablation.json
  video  V.mp4   : tam video -> sahne içi (kesim hariç) hareket oranı/korelasyonu, sahne başı SSIM, pencere zamanlaması.
Gri SSIM ve enerji formülleri analysis/scripts/iter3/per_shot_compare.py ile aynı (160 px gri, tools/_common.read_gray_frames)."""
import json, os, subprocess, sys, glob, tempfile
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from _common import read_gray_frames  # noqa: E402
REF = os.path.join(ROOT, "input/reference.mp4")
P = json.load(open(os.path.join(ROOT, "reconstruction/scenes/params.json")))
CUTS = set(s["start_frame"] for s in P["shots"][1:])
WIN = {"MOT-STEP-001": (975, 995), "MOT-PUSH-001": (1024, 1046), "MOT-LIP-001": (1170, 1382), "MOT-CYC-001": (504, 604), "MOT-LEAN/BAL-001": (1047, 1103)}


def ssim_g(x, y):
    x = x.astype(np.float64); y = y.astype(np.float64)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mx, my = x.mean(), y.mean(); vx, vy, cxy = x.var(), y.var(), ((x - mx) * (y - my)).mean()
    return ((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx ** 2 + my ** 2 + c1) * (vx + vy + c2))


def corr(a, b):
    return float(np.corrcoef(a, b)[0, 1]) if len(a) > 2 and a.std() > 0 and b.std() > 0 else None


def png_gray(files, width=160):
    h = int(round(1280 * width / 720 / 2) * 2)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as t:
        for f in files:
            t.write(f"file '{f}'\nduration 0.0333333\n")
        lst = t.name
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-vf", f"scale={width}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-vsync", "passthrough", "-"], capture_output=True, check=True)
    os.unlink(lst)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, h, width)


def stats(ref, out, idx):
    """ref/out: dict frame->gray. idx: sıralı kare listesi."""
    ss = np.array([ssim_g(ref[i], out[i]) for i in idx])
    pairs = [i for i in idx if (i - 1) in out and i not in CUTS and (i - 1) not in CUTS and (i - 1) in ref]
    en = lambda d, i: float(np.abs(d[i].astype(np.float32) / 255 - d[i - 1].astype(np.float32) / 255).mean())
    er = np.array([en(ref, i) for i in pairs]); eo = np.array([en(out, i) for i in pairs])
    res = {"frames": len(idx), "ssim_gray": round(float(ss.mean()), 4), "pairs": len(pairs),
           "motion_ratio": round(float(eo.mean() / er.mean()), 3), "motion_corr": None if corr(er, eo) is None else round(corr(er, eo), 3)}
    wins = {}
    for k, (a, b) in WIN.items():
        pp = [i for i in pairs if a <= i <= b]
        if len(pp) > 4:
            x = np.array([en(ref, i) for i in pp]); y = np.array([en(out, i) for i in pp])
            wins[k] = {"n": len(pp), "ratio": round(float(y.mean() / x.mean()), 3), "corr": None if corr(x, y) is None else round(corr(x, y), 3),
                       "ref_peak_frame": pp[int(x.argmax())], "out_peak_frame": pp[int(y.argmax())]}
    res["windows"] = wins
    return res


def main():
    mode = sys.argv[1]
    rf, _ = read_gray_frames(REF, width=160)
    if mode == "ablation":
        d = sys.argv[2]
        out = {}
        for c in sorted(glob.glob(os.path.join(d, "*/"))):
            name = os.path.basename(c.rstrip("/"))
            files = sorted(glob.glob(c + "t_*.png"))
            if not files:
                continue
            idx = [int(os.path.basename(f)[2:8]) for f in files]
            g = png_gray(files)
            o = {i: g[k] for k, i in enumerate(idx)}; r = {i: rf[i] for i in idx}
            out[name] = stats(r, o, idx)
            print(name, json.dumps({k: v for k, v in out[name].items() if k != "windows"}))
        json.dump({"generator": "analysis/scripts/iter4/measure.py ablation", "confidence": "measured", "note": "yalnız mot!=null kareleri (+önceki kare); expr kapalı; leave-one-out", "configs": out},
                  open(os.path.join(ROOT, "validation/iter4_ablation.json"), "w"), ensure_ascii=False, indent=1)
    else:
        v = sys.argv[2]
        of, _ = read_gray_frames(os.path.join(ROOT, v), width=160)
        n = min(len(rf), len(of))
        idx = list(range(1, n))
        res = stats({i: rf[i] for i in range(n)}, {i: of[i] for i in range(n)}, idx)
        # tüm kareler (kesim kareleri hariç tutulmuş çiftler) -> sahne içi oran
        print(json.dumps(res, indent=1))
        json.dump(res, open(os.path.join(ROOT, "validation", f"iter4_video_{os.path.basename(v)[:-4]}.json"), "w"), indent=1)


main()
