#!/usr/bin/env python3
"""PRC: SHOT-010 (k504-604) patron saç rengi zaman serisi.
Kullanım: python3 hair_grey.py <kare_klasörü (f_%06d.png, k504-604)> <çıktı.json>
Kareler ffmpeg select=between(n,504,604) -vsync 0 -start_number 504 ile çıkarılır.
Saç bölgesi: x230-420, y470-540 (720x1280; kafa üstü, arka plan turuncu küre).
Düşük doygunluklu (sat<0.25), 15<L<215 pikseller saç+kontur kabul edilir;
metrik: bu piksellerin üst-yarı (p75) parlaklığı -> siyah saç ~60-90, gri saç ~150+."""
import sys, json, os
from PIL import Image
import numpy as np
D, out = sys.argv[1], sys.argv[2]
res = []
for n in range(504, 605):
    a = np.asarray(Image.open(os.path.join(D, f"f_{n:06d}.png")).convert("RGB").crop((230, 470, 420, 540))).astype(float)
    mx, mn = a.max(2), a.min(2)
    sat = (mx - mn) / np.maximum(mx, 1)
    L = a.mean(2)
    m = (sat < 0.25) & (L > 15) & (L < 215)
    v = L[m]
    res.append({"frame": n, "n_px": int(m.sum()),
                "L_p50": round(float(np.percentile(v, 50)), 1) if v.size else None,
                "L_p75": round(float(np.percentile(v, 75)), 1) if v.size else None})
json.dump(res, open(out, "w"), indent=1)
for r in res[::2]: print(r)
