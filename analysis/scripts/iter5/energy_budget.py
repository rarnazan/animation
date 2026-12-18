#!/usr/bin/env python3
"""İterasyon 5 / AŞAMA 1e: referans hareket enerjisi bütçesi (kare başına ortalama |Δ gri|, 180x320; sahne başı 3 kare atlanır).
  kamera_global = E_raw - E_cmp                     (tek benzerlik dönüşümüyle açıklanan; alt sınır)
  paralaks      = max(E_cmp - E_band, 0)  (karakter dışı) (8 yatay bant, her biri kendi dönüşümüyle: derinlik-bağımlı kamera etkisi)
  karakter      = E_band, genişletilmiş kadro maskesi içinde (hareket + çizgi titremesi)
  yağmur        = E_band, maske dışı, SHOT-011/012 (rain_meas.py: tüm karelerde yoğun, her karede yeniden dağılan çizgiler)
  ortam_listeli = E_band, maske dışı, sahneye özgü hareketli öğe kutuları içinde (kutular GÖZLE seçildi: ısı haritası montajları; enerji ÖLÇÜLDÜ)
  açıklanamayan = geri kalan (doku titremesi/sıkıştırma gürültüsü/3B gölgelendirme değişimi/ışık parlaması)
Kullanım: ITER5_CACHE=... python3 energy_budget.py"""
import numpy as np, json, os, cv2
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CA = os.environ.get("ITER5_CACHE", "/tmp/iter5_cache")
shots = json.load(open(os.path.join(ROOT, "analysis/shots.json")))["shots"]
dr = np.load(f"{CA}/ref_draw.npy").astype(np.float32); dc = np.load(f"{CA}/ref_dcmp.npy").astype(np.float32); db = np.load(f"{CA}/ref_dband.npy").astype(np.float32)
n = len(dr); MK = np.fromfile(f"{CA}/charmask_360.u8", np.uint8).reshape(n, 640, 360)
BOX = {  # x0,y0,x1,y1 (kare kesri); (öğe, kanıt)
 "SHOT-002": [([0.05, 0.0, 0.95, 0.5], "vinç kancası + kaldırılan plaka (kare 93-149 görsel)")],
 "SHOT-003": [([0.0, 0.0, 1.0, 0.7], "halatlarla yükselen plakalar + halat (kare 150-209 görsel)")],
 "SHOT-009": [([0.3, 0.3, 0.7, 0.8], "esnek maket sallanması"), ([0.72, 0.5, 0.97, 0.78], "vantilatör")],
 "SHOT-010": [([0.0, 0.08, 1.0, 0.36], "yıl tabelaları kayması")],
 "SHOT-013": [([0.15, 0.1, 0.75, 0.3], "SAPMA sayacı")],
 "SHOT-014": [([0.05, 0.1, 0.95, 0.5], "kement halatı")], "SHOT-015": [([0.05, 0.1, 0.95, 0.5], "kement halatı")],
 "SHOT-016": [([0.2, 0.5, 1.0, 1.0], "yaprak/şemsiye")],
 "SHOT-023": [([0.55, 0.42, 0.9, 0.7], "fatura")],
}
rows = []
tot = {k: 0.0 for k in ["raw", "cam", "par", "char", "rain", "env", "unx"]}; nt = 0
for s in shots:
    a, b = s["start_frame"] + 3, s["end_frame"] + 1
    if b - a < 6: continue
    sid = s["id"]; acc = {k: 0.0 for k in tot}
    for f in range(a, b):
        m = cv2.dilate((MK[f] > 25).astype(np.uint8), np.ones((25, 25), np.uint8)); m = cv2.resize(m, (180, 320), interpolation=cv2.INTER_AREA) > 0.3
        raw, cmp_, band = dr[f], dc[f], db[f]; N = raw.size
        acc["raw"] += raw.mean(); acc["cam"] += raw.mean() - cmp_.mean()
        acc["par"] += max(cmp_[~m].sum() - band[~m].sum(), 0) / N
        ch = band[m].sum() / N; rest = band[~m]
        acc["char"] += ch
        rsum = rest.sum() / N
        if sid in ("SHOT-011", "SHOT-012"): acc["rain"] += rsum
        else:
            e = 0.0
            for (bx, _w) in BOX.get(sid, []):
                bm = np.zeros((320, 180), bool); bm[int(bx[1] * 320):int(bx[3] * 320), int(bx[0] * 180):int(bx[2] * 180)] = True
                e += band[bm & ~m].sum() / N
            acc["env"] += e; acc["unx"] += rsum - e
        if sid in ("SHOT-011", "SHOT-012"): pass
    k = b - a
    # parallax payı cam'e dâhil değil: cam+par+char+rain+env+unx = raw (kamera_global negatif olabilir)
    row = {"shot": sid, "frames": k, **{kk: float(v / k) for kk, v in acc.items()}}
    row["check_sum"] = row["cam"] + row["par"] + row["char"] + row["rain"] + row["env"] + row["unx"]
    rows.append(row)
    for kk in tot: tot[kk] += acc[kk]
    nt += k
overall = {kk: float(v / nt) for kk, v in tot.items()}
pct = {kk: round(100 * overall[kk] / overall["raw"], 1) for kk in overall if kk != "raw"}
print("genel (kare ağırlıklı):", {k: round(v, 3) for k, v in overall.items()}); print("yüzde:", pct)
for r in rows: print(r["shot"], "raw %.2f cam %.2f par %.2f char %.2f rain %.2f env %.2f unx %.2f" % tuple(r[k] for k in ["raw", "cam", "par", "char", "rain", "env", "unx"]))
res = {"method": __doc__, "overall_mean_abs_diff": overall, "overall_percent_of_raw": pct, "per_shot": rows,
       "env_boxes": {k: [{"box_xyxy_frac": b, "item": w} for b, w in v] for k, v in BOX.items()},
       "caveats": ["kamera_global yalnız tek benzerlik dönüşümünün açıkladığı alt sınırdır; kalan kamera etkisi paralaks satırında",
                   "paralaks = 8 bant telafisiyle ek azalma (yalnız karakter dışı); 3B derinlik etkisi + yerel hareket ayrıştırılamaz",
                   "karakter maskesi OUTPUT renderının kadro silueti (iter4 kamerası) 25 px genişletilmiş; referans kadrosu birebir aynı yerde değil",
                   "ortam kutuları gözle seçildi, içlerindeki enerji ölçüldü; kutu dışı kalan ortam hareketi 'açıklanamayan'a düşer"]}
json.dump(res, open(os.path.join(ROOT, "validation/iter5_energy_budget.json"), "w"), ensure_ascii=False, indent=1)
