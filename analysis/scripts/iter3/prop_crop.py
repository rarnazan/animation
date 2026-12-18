#!/usr/bin/env python3
"""DEV-011 ölçümü: gişe shotlarında (SHOT-024, SHOT-026) 'BİLET' tabelası (kırmızı maske, üst bölge) ve
'MERAK ETMEYİN / TOP DÜŞMEZ' plakası (beyaz maske, alt bölge) kadraj kenarına değiyor mu (kırpılma)?
Her 4. kare, 360x640; maske bbox'ı kenara <=1 px ise 'kenarda'. Referans, iter2 ve iter3 aynı yöntemle.
Kullanım: prop_crop.py  -> validation/iter3_prop_crop.json"""
import json, os, subprocess
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
P = json.load(open(os.path.join(ROOT, "reconstruction/scenes/params.json")))
VIDS = {"reference": "input/reference.mp4", "iter2": "output/render_silent.mp4", "iter3": "output/render_three_silent.mp4"}
Wd, Hd = 360, 640


def frames(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, path), "-vf", f"scale={Wd}:{Hd}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, Hd, Wd, 3).astype(np.int16)


def bbox(m, y0):
    ys, xs = np.nonzero(m)
    if len(xs) < 40:
        return None
    # en yoğun bölgeyi al: sütun/satır histogramında %2-98 aralığı (dağınık gürültüye karşı)
    x0, x1 = np.percentile(xs, [1, 99]); ya, yb = np.percentile(ys, [1, 99])
    return [int(x0), int(ya) + y0, int(x1), int(yb) + y0]


def sign_mask(v):  # kırmızı tabela, üst bölge y 0.10-0.42 H, sol yarı
    y0, y1 = int(0.10 * Hd), int(0.42 * Hd)
    s = v[y0:y1, : Wd // 2]
    return (s[..., 0] > 150) & (s[..., 1] < 90) & (s[..., 2] < 100), y0


def plate_mask(v):  # beyaz plaka, alt bölge y >= 0.72 H
    y0 = int(0.72 * Hd)
    s = v[y0:]
    return (s[..., 0] > 225) & (s[..., 1] > 225) & (s[..., 2] > 225), y0


edge = lambda b: b is not None and (b[0] <= 1 or b[2] >= Wd - 2 or b[3] >= Hd - 2)
data = {k: frames(p) for k, p in VIDS.items()}
rows = []
for s in P["shots"]:
    s0 = s["source_shots"][0]
    if s0 not in ("SHOT-024", "SHOT-026"):
        continue
    for f in range(s["start_frame"], s["end_frame"] + 1, 4):
        row = {"frame": f, "shot": s0}
        for k, V in data.items():
            sb = bbox(*sign_mask(V[f])); pb = bbox(*plate_mask(V[f]))
            row[k] = {"sign_bbox": sb, "sign_at_edge": edge(sb), "plate_bbox": pb, "plate_at_edge": edge(pb)}
        rows.append(row)
summ = {}
for k in VIDS:
    for obj in ("sign", "plate"):
        found = [r for r in rows if r[k][f"{obj}_bbox"] is not None]
        summ[f"{k}_{obj}_frames_found"] = len(found)
        summ[f"{k}_{obj}_frames_at_edge"] = sum(1 for r in found if r[k][f"{obj}_at_edge"])
summ["n_frames"] = len(rows)
summ["iter2_any_cropped"] = any(summ[f"iter2_{o}_frames_at_edge"] > 0 for o in ("sign", "plate"))
summ["iter3_all_inside"] = all(summ[f"iter3_{o}_frames_at_edge"] == 0 for o in ("sign", "plate")) and all(summ[f"iter3_{o}_frames_found"] > 0 for o in ("sign", "plate"))
summ["method"] = "360x640, her 4. kare; tabela: R>150,G<90,B<100 (y 0.10-0.42H, sol yarı); plaka: RGB>225 (y>=0.72H); bbox %1-99 yüzdelik; kenar <=1 px"
out = {"generator": "analysis/scripts/iter3/prop_crop.py", "confidence": "measured", "summary": summ, "frames": rows}
json.dump(out, open(os.path.join(ROOT, "validation/iter3_prop_crop.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False, indent=1))
