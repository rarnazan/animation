"""DEV-005: shot başına altın küre varlığı/bbox'ı (referans, altın renk maskesi; obj_pos.py ile aynı eşikler).
usage: sphere_meas.py <npy 180x320 video önbelleği> <çıktı.json> [--shots-from params.json]
Her REC shot için 5 kare (%20..%80), mask yoğunluğu >0.5 -> en büyük 4-komşu bileşen; bbox, alan, çember uyumu (x-genişlik tabanlı r).
Karakter örtmesi alt kısmı keser; bu yüzden merkez/yarıçap üst-sol-sağ kenarlardan: r=(x1-x0)/2, cy=y0+r (kadraj kenarına değen taraf varsa geçersiz sayılır)."""
import json, sys, numpy as np
from collections import deque
if __name__ != "__main__": sys.argv = ["x", "", ""]
arr = np.load(sys.argv[1], mmap_mode="r") if __name__ == "__main__" else None; outp = sys.argv[2]
P = json.load(open("/home/user/tersinem-hendislik/reconstruction/scenes/params.json"))
Hh, Ww = (arr.shape[1:3] if arr is not None else (320, 180))
def gold(v):
    f = v.astype(np.float32) / 255; r, g, b = f[..., 0], f[..., 1], f[..., 2]
    mx = f.max(-1); mn = f.min(-1); s = (mx - mn) / np.maximum(mx, 1e-6); q = g / np.maximum(r, 1e-6)
    m = (r >= g) & (g > b * 1.15) & (s > 0.45) & (mx > 0.30) & (q > 0.5) & (q < 0.95)
    m[int(0.70 * Hh):, :] = False
    return m
def largest(mask):
    lab = np.zeros(mask.shape, np.int32); best = None; k = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]: continue
        k += 1; q = deque([(y0, x0)]); lab[y0, x0] = k; pts = []
        while q:
            y, x = q.popleft(); pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and mask[yy, xx] and not lab[yy, xx]: lab[yy, xx] = k; q.append((yy, xx))
        if best is None or len(pts) > len(best): best = pts
    return best
if __name__ == "__main__":
    res = {}
    for s in P["shots"]:
        a, b = s["start_frame"], s["end_frame"]; n = b - a; rows = []
        for q in (0.2, 0.35, 0.5, 0.65, 0.8):
            f = a + int(q * n)
            m = np.asarray([gold(arr[f])])[0]
            # 3x3 kapanış yerine basit: bileşen
            pts = largest(m)
            if pts is None or len(pts) < 30: rows.append({"frame": f, "area_frac": 0.0, "present": False}); continue
            p = np.array(pts); x0, x1, y0, y1 = p[:, 1].min(), p[:, 1].max() + 1, p[:, 0].min(), p[:, 0].max() + 1
            rows.append({"frame": f, "area_frac": round(len(pts) / (Hh * Ww), 4), "bbox_frac": [round(x0 / Ww, 4), round(y0 / Hh, 4), round(x1 / Ww, 4), round(y1 / Hh, 4)],
                         "clipped_edge": bool(x0 <= 0 or x1 >= Ww or y0 <= 0), "present": len(pts) / (Hh * Ww) >= 0.02})
        res[s["id"]] = {"source_shots": s["source_shots"], "proxy_kind": s["proxy_kind"], "frames": rows}
    json.dump(res, open(outp, "w"), indent=1)
    for k, v in res.items(): print(k, v["source_shots"][0], [(r["frame"], r["area_frac"], r.get("bbox_frac"), r.get("clipped_edge")) for r in v["frames"]][::2])
