#!/usr/bin/env python3
"""Zamansal uyum: sahne içinde (kesimler hariç, sahne başı 3 kare atlanır) referans ve çıktı kare-kare hareket enerjisi eğrilerinin Pearson korelasyonu.
Enerji = mean|Δgri| (180x320): tüm kare, arka plan bandı (üst %35), karakter bandı (%35-85). Özet: sahne ortalaması (eşit ağırlık) ve kare ağırlıklı.
Kullanım: python3 temporal_corr.py out.mp4 out.json"""
import subprocess, sys, json, os, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
W, H = 180, 320
def frames(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W).astype(np.float32)
def corr(a, b): return float(np.corrcoef(a, b)[0, 1]) if len(a) > 4 and a.std() > 1e-6 and b.std() > 1e-6 else None
if __name__ == "__main__":
    R = frames(os.path.join(ROOT, "input/reference.mp4")); T = frames(os.path.join(ROOT, sys.argv[1])); n = min(len(R), len(T))
    bg, ch = slice(0, int(H * .35)), slice(int(H * .35), int(H * .85))
    rows = []
    for s in json.load(open(os.path.join(ROOT, "analysis/shots.json")))["shots"]:
        a, b = s["start_frame"] + 3, min(s["end_frame"], n - 1)
        if b - a < 6: continue
        dr, dt = np.abs(np.diff(R[a - 1:b], axis=0)), np.abs(np.diff(T[a - 1:b], axis=0))
        e = lambda d, sl=slice(None): d[:, sl].mean((1, 2))
        rows.append({"shot": s["id"], "frames": b - a, "r_full": corr(e(dr), e(dt)), "r_bg": corr(e(dr, bg), e(dt, bg)), "r_char": corr(e(dr, ch), e(dt, ch)),
                     "mean_ref": float(e(dr).mean()), "mean_out": float(e(dt).mean())})
    def avg(k, w=False):
        v = [(r[k], r["frames"]) for r in rows if r[k] is not None]
        return float(np.average([x for x, _ in v], weights=[f for _, f in v] if w else None)) if v else None
    summ = {k: avg(k) for k in ("r_full", "r_bg", "r_char")}; summ.update({k + "_frameweighted": avg(k, True) for k in ("r_full", "r_bg", "r_char")})
    json.dump({"output": sys.argv[1], "method": __doc__, "summary": summ, "per_shot": rows}, open(os.path.join(ROOT, sys.argv[2]), "w"), ensure_ascii=False, indent=1)
    print({k: round(v, 3) for k, v in summ.items()})
