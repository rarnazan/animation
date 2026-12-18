"""İterasyon 2 / DEV-004: kafa (yüz dolgusu) blob genişliğini kare YÜKSEKLİĞİNE oranla ölç.
usage: head_meas.py <png_dizini> <ön_ek r|o> <frames.json> <çıktı.json>
Yöntem (v2, ışık varyasyonuna dayanıklı): yüz maskesi = krem/beyaz (min kanal>200, kanal yayılımı<=34) VEYA açık yeşil yüz (g>r+25, g>b+50, g>170);
2x alt örnekleme, 4-komşu bağlı bileşen; alan>=700 (alt örneklenmiş px), genişlik>=60 px, elips benzeri (h/w 0.35-1.5, bbox doluluk 0.35-0.92) -> kafa blob'u. head_w_frac_H = blob genişliği(px) / kare yüksekliği (1280).
Referans ve render AYNI yöntemle ölçülür (char_ratio.py ile aynı eşikler)."""
import sys, json, numpy as np
from collections import deque
from PIL import Image
d, pre, fj, outj = sys.argv[1:5]
frames = json.load(open(fj))
FACE = np.array([254, 250, 234])
GREEN = np.array(json.loads(sys.argv[5])) if len(sys.argv) > 5 else None
def blobs(mask, minarea):
    H, W = mask.shape; lab = np.zeros((H, W), np.int32); out = []; k = 0
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if lab[y0, x0]: continue
        k += 1; q = deque([(y0, x0)]); lab[y0, x0] = k; pts = []
        while q:
            y, x = q.popleft(); pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not lab[yy, xx]: lab[yy, xx] = k; q.append((yy, xx))
        if len(pts) >= minarea:
            p = np.array(pts); out.append((len(pts), p[:, 1].min(), p[:, 0].min(), p[:, 1].max(), p[:, 0].max()))
    return out
res = {}
for i, f in enumerate(frames):
    im = np.asarray(Image.open(f"{d}/{pre}_{i:03d}.png").convert("RGB")).astype(int); H, W, _ = im.shape
    s = 2; sm = im[::s, ::s]
    m = (sm.min(-1) > 200) & ((sm.max(-1) - sm.min(-1)) <= 34)
    m |= (sm[..., 1] > sm[..., 0] + 25) & (sm[..., 1] > sm[..., 2] + 50) & (sm[..., 1] > 170)
    rows = []
    for (a, x0, y0, x1, y1) in blobs(m, 700):
        w = (x1 - x0 + 1) * s
        h_ = (y1 - y0 + 1) * s
        if w < 60 or not (0.35 <= h_ / w <= 1.5) or not (0.35 <= a / ((x1 - x0 + 1) * (y1 - y0 + 1)) <= 0.92): continue
        rows.append({"w_px": int(w), "head_w_frac_H": round(w / H, 4), "head_w_frac_W": round(w / W, 4), "cx_frac_W": round((x0 + x1 + 1) / 2 * s / W, 4),
                     "top_frac_H": round(y0 * s / H, 4), "cy_frac_H": round((y0 + y1 + 1) / 2 * s / H, 4), "bottom_frac_H": round((y1 + 1) * s / H, 4)})
    rows.sort(key=lambda r: -r["w_px"])
    res[str(f)] = rows
json.dump(res, open(outj, "w"), indent=1)
print("ok", len(res), sum(len(v) for v in res.values()))
