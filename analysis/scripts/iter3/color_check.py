#!/usr/bin/env python3
"""Renk dağılımı ölçümü (shot başına): ortalama doygunluk (HSV S), 'mavi' piksel oranı (B>R+20 ve B>=G),
'altın' piksel oranı (R>B+50 ve G>B+20, S>0.35), ortalama luma; referans vs verilen videolar.
Kullanım: color_check.py out1.mp4 [out2.mp4 ...]  -> validation/iter3_color_check.json (+ konsol)
Kaynak (sample) modu: --frames f1,f2,... --png DIR (DIR/t_NNNNNN.png) yalnız o kareler.
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
P = json.load(open(os.path.join(ROOT, "reconstruction/scenes/params.json")))
args = sys.argv[1:]
png = args[args.index("--png") + 1] if "--png" in args else None
vids = [a for a in args if a.endswith(".mp4")]

def frames(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=90:160", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, 160, 90, 3).astype(np.float32)

def stats(x):
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    mx, mn = x.max(-1), x.min(-1)
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    blue = ((b > r + 20) & (b >= g)).mean()
    gold = ((r > b + 50) & (g > b + 20) & (s > 0.35)).mean()
    return {"sat": float(s.mean()), "blue_frac": float(blue), "gold_frac": float(gold), "luma": float((0.299 * r + 0.587 * g + 0.114 * b).mean())}

ref = frames(os.path.join(ROOT, "input/reference.mp4"))
srcs = {os.path.basename(v): frames(os.path.join(ROOT, v)) for v in vids}
if png:
    fl = sorted(int(f[2:8]) for f in os.listdir(png) if f.startswith("t_"))
    arr = np.zeros_like(ref)
    for f in fl:
        arr[f] = np.asarray(Image.open(os.path.join(png, f"t_{f:06d}.png")).convert("RGB").resize((90, 160), Image.BILINEAR), np.float32)
    srcs["png:" + os.path.basename(png.rstrip('/'))] = arr
else:
    fl = None
out = []
for s in P["shots"]:
    fs = [f for f in range(s["start_frame"], s["end_frame"] + 1) if fl is None or f in fl]
    if not fs:
        continue
    row = {"id": s["id"], "kind": s["proxy_kind"], "ref": stats(ref[fs])}
    for k, v in srcs.items():
        row[k] = stats(v[fs])
    out.append(row)
json.dump({"generator": "analysis/scripts/iter3/color_check.py", "confidence": "measured", "per_shot": out},
          open(os.path.join(ROOT, "validation/iter3_color_check.json"), "w"), ensure_ascii=False, indent=1)
keys = list(srcs)
print("shot kind | sat ref/" + "/".join(keys) + " | blue ref/... | gold ref/...")
for r in out:
    f = lambda m: "/".join(f"{r[k][m]:.2f}" for k in ["ref"] + keys)
    print(r["id"], r["kind"][:14], "| sat", f("sat"), "| blue", f("blue_frac"), "| gold", f("gold_frac"))
for m in ("sat", "blue_frac", "gold_frac"):
    print("ORT", m, " ".join(f"{k}={np.mean([r[k][m] for r in out]):.3f}" for k in ["ref"] + keys))
