#!/usr/bin/env python3
"""İterasyon 5 başlangıç ölçümü: sahne başına arka plan / karakter bölgesi hareket enerjisi, çıktı/referans.
Kaba ölçüm: 180x320 gri; arka plan = üst %35 satır, karakter bölgesi = %35-85 satır; her sahnenin ilk 3 karesi atlanır.
Kullanım: python3 analysis/scripts/iter5/motion_ratio.py output/render_three_silent.mp4 [out.json]"""
import subprocess, sys, json, os, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
W, H = 180, 320
def frames(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W).astype(np.float32)
out_path = sys.argv[1] if len(sys.argv) > 1 else "output/render_three_silent.mp4"
R = frames(os.path.join(ROOT, "input/reference.mp4")); T = frames(os.path.join(ROOT, out_path)); n = min(len(R), len(T))
bg, ch = slice(0, int(H * .35)), slice(int(H * .35), int(H * .85))
rows = []
for s in json.load(open(os.path.join(ROOT, "analysis/shots.json")))["shots"]:
    a, b = s["start_frame"] + 3, min(s["end_frame"], n - 1)
    if b - a < 6: continue
    dr, dt = np.abs(np.diff(R[a:b], axis=0)), np.abs(np.diff(T[a:b], axis=0))
    rows.append({"shot": s["id"], "frames": b - a,
                 "bg_ref": float(dr[:, bg].mean()), "bg_out": float(dt[:, bg].mean()),
                 "char_ref": float(dr[:, ch].mean()), "char_out": float(dt[:, ch].mean()),
                 "movpx_ref": float((dr > 6).mean()), "movpx_out": float((dt > 6).mean())})
m = lambda k: float(np.mean([r[k] for r in rows]))
summ = {"bg_ratio": m("bg_out") / m("bg_ref"), "char_ratio": m("char_out") / m("char_ref"), "movpx_ratio": m("movpx_out") / m("movpx_ref"),
        "bg_ref": m("bg_ref"), "bg_out": m("bg_out"), "char_ref": m("char_ref"), "char_out": m("char_out")}
res = {"output": out_path, "method": "kaba: 180x320 gri, kare farkı ortalaması, sahne ortalamalarının ortalaması", "summary": summ, "per_shot": rows}
json.dump(res, open(os.path.join(ROOT, sys.argv[2] if len(sys.argv) > 2 else "validation/iter5_baseline_motion.json"), "w"), ensure_ascii=False, indent=1)
print({k: round(v, 3) for k, v in summ.items()})
