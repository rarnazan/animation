#!/usr/bin/env python3
"""Küre (altın maske) üzerindeki parlaklık yönü: maske içinde x ve y konumu ile luma arasındaki korelasyon.
corr_x > 0 -> küre sağ tarafı daha parlak (ışık ekran-sağından); corr_y < 0 -> üst taraf daha parlak.
LGT-KEY-001 (k93-503, dış mekân çatı) 'sağ-üst' yön metnini ve iç mekân için ölçülmemiş yönü ölçümle sınar.
Kullanım: light_dir.py VIDEO [VIDEO ...]  -> validation/iter3_light_direction.json"""
import json, os, subprocess, sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
P = json.load(open(os.path.join(ROOT, "reconstruction/scenes/params.json")))


def frames(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=180:320:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, 320, 180, 3)


def gold(v):  # analysis/scripts/val/obj_pos.py eşikleri; kırpma satır ekseninde (alt %30 hariç: altyazı/zemin yazısı)
    f = v.astype(np.float32) / 255
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    mx = f.max(-1); mn = f.min(-1); s = (mx - mn) / np.maximum(mx, 1e-6); q = g / np.maximum(r, 1e-6)
    m = (r >= g) & (g > b * 1.15) & (s > 0.45) & (mx > 0.30) & (q > 0.5) & (q < 0.95)
    m[int(0.70 * m.shape[0]):, :] = False
    return m


def corr(a, b):
    a = a - a.mean(); b = b - b.mean()
    d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d > 0 else 0.0


def shot_dir(V, a, b):
    n = b - a
    cx, cy, ar = [], [], []
    for f in range(a + int(0.3 * n), a + int(0.7 * n) + 1, 3):
        m = gold(V[f])
        if m.mean() < 0.03:
            continue
        ys, xs = np.nonzero(m)
        Y = (V[f][..., 0] * 0.299 + V[f][..., 1] * 0.587 + V[f][..., 2] * 0.114)[ys, xs].astype(np.float64)
        cx.append(corr(xs.astype(np.float64), Y)); cy.append(corr(ys.astype(np.float64), Y)); ar.append(m.mean())
    if not cx:
        return None
    return {"corr_x": round(float(np.mean(cx)), 3), "corr_y": round(float(np.mean(cy)), 3), "gold_area": round(float(np.mean(ar)), 3), "n": len(cx)}


vids = sys.argv[1:]
ref = frames(os.path.join(ROOT, "input/reference.mp4"))
outs = {v: frames(os.path.join(ROOT, v)) for v in vids}
rows = []
for s in P["shots"]:
    a, b = s["start_frame"], s["end_frame"]
    row = {"id": s["id"], "source_shots": s["source_shots"], "proxy_kind": s["proxy_kind"], "frames": [a, b],
           "group": "rooftop_LGT-KEY-001" if b <= 503 and a >= 93 else ("interior" if s["proxy_kind"].startswith("interior") else "other_exterior"),
           "reference": shot_dir(ref, a, b)}
    for v, V in outs.items():
        row[v] = shot_dir(V, a, b)
    rows.append(row)
summary = {}
for grp in ("rooftop_LGT-KEY-001", "interior", "other_exterior"):
    sel = [r for r in rows if r["group"] == grp and r["reference"]]
    g = {"n_shots": len(sel)}
    for k in ["reference"] + vids:
        xs = [r[k]["corr_x"] for r in sel if r.get(k)]; ys = [r[k]["corr_y"] for r in sel if r.get(k)]
        g[k] = {"corr_x_mean": round(float(np.mean(xs)), 3) if xs else None, "corr_y_mean": round(float(np.mean(ys)), 3) if ys else None,
                "n_right_brighter": int(sum(1 for x in xs if x > 0)), "n": len(xs)}
    summary[grp] = g
out = {"generator": "analysis/scripts/iter3/light_dir.py", "confidence": "measured",
       "method": "180x320, shot orta %40 kareleri (adım 3), altın maske alanı >= %3; maske içinde corr(x, luma), corr(y, luma). corr_x>0: sağ parlak; corr_y<0: üst parlak",
       "summary": summary, "shots": rows}
json.dump(out, open(os.path.join(ROOT, "validation/iter3_light_direction.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False, indent=1))
for r in rows:
    print(r["id"], r["group"], "ref", r["reference"], *[(v.split("/")[-1], r[v]) for v in vids])
