#!/usr/bin/env python3
"""İterasyon 5 / AŞAMA 1→2 köprüsü: ölçülen kamera yolu + karakter eğrileri -> reconstruction/threejs/measured_motion.json
(export_timeline.py bu dosyayı timeline.json'a katar). Girdi önbelleği: ITER5_CACHE/{ref,it4}_cam_path.npz, ref_char.npy.
KAMERA (her sahne): ALL bölgesi (kadro maskesi dışarıda) benzerlik artımları (tx,ty,a,b) -> sahne başından kümülatif bileşik
  M_{t+1}=m_t M_t, T_{t+1}=m_t T_t + t_t (m=1+a+ib). Kalite kapısı: inlier>=0.4. Uygulama kuralı: geçerli kare oranı>=0.6 ve geçerli karelerde ort. inlier>=0.7; boşluklar (<=30 kare) doğrusal doldurulur.
  Ölçek: kapalı çevrim kalibrasyon (iter4 renderı üzerinde aynı kestirimci): k=(1-1/Sc_son)/(1-exp(-L_render_son)) (arka plan derinliği / karakter derinliği),
  hedef Sc(t)=1/(1-k(1-exp(-L_ref(t)))); k∈[0.5,3] ve Sc<=1.4 değilse ölçek iter4 modelinde kalır (öteleme/dönme yine uygulanır).
KARAKTER: rol başına (render maskesi etiketli) artık akış benzerlik artımları (kamera çıkarılmış) -> kümülatif konum -> 31 kare hareketli ortalama çıkarılmış (>~1 Hz bant); iter4 eylem pencerelerinde kapalı (çakışmasız)."""
import numpy as np, json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CA = os.environ.get("ITER5_CACHE", "/tmp/iter5_cache")
R = np.load(f"{CA}/ref_cam_path.npz")["P"]; T = np.load(f"{CA}/it4_cam_path.npz")["P"]; RC = np.load(f"{CA}/ref_char.npy")
TL = json.load(open(os.path.join(ROOT, "reconstruction/threejs/timeline.json")))["frames"]
PR = json.load(open(os.path.join(ROOT, "reconstruction/scenes/params.json")))
shots = json.load(open(os.path.join(ROOT, "analysis/shots.json")))["shots"]
W, H = 360.0, 640.0; N = len(TL)

def Lsum(P, a, b):
    L = 0.0
    for f in range(a, b + 1):
        x = P[f, 0]
        if np.isnan(x[0]) or x[4] < 0.4: continue
        L += np.log(np.hypot(1 + x[2], x[3]))
    return L

def fillgaps(inc, ok, maxgap=30):
    """ok False olan karelerde artımları komşu geçerlilerden doğrusal doldur (boşluk<=maxgap); aksi 0."""
    n = len(inc); out = np.where(ok[:, None], inc, 0.0)
    idx = np.nonzero(ok)[0]
    if len(idx) == 0: return out
    for i in range(n):
        if ok[i]: continue
        lo = idx[idx < i]; hi = idx[idx > i]
        if len(lo) and len(hi) and hi[0] - lo[-1] <= maxgap + 1:
            w = (i - lo[-1]) / (hi[0] - lo[-1]); out[i] = (1 - w) * inc[lo[-1]] + w * inc[hi[0]]
        elif len(lo) and i - lo[-1] <= maxgap: out[i] = inc[lo[-1]]
        elif len(hi) and hi[0] - i <= maxgap: out[i] = inc[hi[0]]
    return out

cam = [None] * N; shot_info = {}
for s, ps in zip([x for x in shots if x["id"] != "SHOT-008"], []): pass
# params.json sahneleri (007+008 birleşik) değil shots.json sahneleri üzerinden ölç; timeline si indeksiyle eşle
for s in shots:
    a, b = s["start_frame"], s["end_frame"]
    fr = np.arange(a + 1, b + 1)
    P = R[fr, 0, :]; inc = P[:, :4].astype(np.float64); inl = P[:, 4]
    ok = (~np.isnan(inc[:, 0])) & (inl >= 0.4) & (P[:, 5] < 2.5)
    vfrac = float(ok.mean()); minl = float(inl[ok].mean()) if ok.any() else 0.0
    applied = vfrac >= 0.6 and minl >= 0.7
    info = {"valid_frac": round(vfrac, 3), "mean_inlier_valid": round(minl, 3), "camera_applied": bool(applied)}
    if not applied:
        info["reason"] = "ölçüm güvenilmez (kare geçerlilik/inlier eşiği): baskın hareketli nesne/yağmur/bulanık doku; iter4 kamera modeli korundu"; shot_info[s["id"]] = info; continue
    inc = fillgaps(inc, ok)
    M = 1 + 0j; Tt = 0 + 0j; path = [(0.0, 0.0, 0.0, 0.0)]  # (lnS, rot, X, Y)
    for i in range(len(fr)):
        tx, ty, aa, bb = inc[i]; m = (1 + aa) + 1j * bb; t = tx + 1j * ty
        M = m * M; Tt = m * Tt + t
        path.append((float(np.log(abs(M))), float(np.angle(M)), float(Tt.real / W), float(Tt.imag / H)))
    path = np.array(path)
    Lref_end = path[-1, 0]
    Lrend = Lsum(T, a + 1, b); Sc_end = TL[b]["S"]
    k = (1 - 1 / Sc_end) / (1 - np.exp(-Lrend)) if abs(Lrend) > 0.005 and Sc_end > 1.0005 else float("nan")
    info.update({"L_ref_end": round(float(Lref_end), 4), "L_render_iter4_end": round(float(Lrend), 4), "k_depth_ratio": None if np.isnan(k) else round(float(k), 3), "iter4_Sc_end": round(Sc_end, 3), "rot_end_deg": round(float(np.degrees(path[-1, 1])), 3), "X_end_pctW": round(float(100 * path[-1, 2]), 2), "Y_end_pctH": round(float(100 * path[-1, 3]), 2)})
    Sc = None
    if not np.isnan(k) and 0.5 <= k <= 3.0:
        den = 1 - k * (1 - np.exp(-path[:, 0]))
        Sc = np.where(den > 0.3, 1 / np.maximum(den, 1e-6), np.nan)
        if np.isnan(Sc).any() or Sc.max() > 1.4 or Sc.min() < 0.7: Sc = None
    info["scale_applied"] = Sc is not None
    if Sc is None: info["scale_note"] = "k kalibrasyonu aralık dışı/Sc>1.4: ölçek iter4 modelinde"
    # öteleme/dönme ölçeğe bağımlı (FOE kayması, perspektif kıvrımı): ölçek uygulanamadıysa yalnız küçük-hareketli sahnede (|L_ref|<0.06) uygulanır
    if Sc is None and abs(Lref_end) >= 0.06:
        info.update({"camera_applied": False, "reason": "ölçek uygulanamadı (render derinlik düzeni referanstan çok farklı) ve ölçek-bağımlı öteleme/dönme tek başına uygulanırsa kompozisyon bozuluyor (SHOT-024 palet/SSIM denemesi): iter4 kamera modeli korundu"})
        shot_info[s["id"]] = info; continue
    # dönme: güçlü dolly'de (|L_ref|>=0.08) dönme eğilimi çıkarılır (perspektifin görünür kıvrımı: 3B kamera zaten üretir; çift sayım olmasın);
    # zayıf dolly'de ham dönme korunur (SHOT-022: ORB özellik eşleşmesiyle bağımsız doğrulandı, +5.5 derece tepe sonra geri dönüş)
    if abs(Lref_end) >= 0.08:
        tt = np.arange(len(path)); lin = np.polyval(np.polyfit(tt, path[:, 1], 1), tt)
        info["rot_trend_removed_deg_end"] = round(float(np.degrees(lin[-1] - lin[0])), 3); path[:, 1] = path[:, 1] - lin + lin[0]
    info["rot_end_deg"] = round(float(np.degrees(path[-1, 1])), 3); info["rot_peak_abs_deg"] = round(float(np.degrees(np.abs(path[:, 1]).max())), 3)
    shot_info[s["id"]] = info
    for i, f in enumerate(range(a, b + 1)):
        cam[f] = {"S": None if Sc is None else round(float(Sc[i]), 5), "rot": round(float(path[i, 1]), 6), "dx": round(float(path[i, 2]), 6), "dy": round(float(path[i, 3]), 6)}

# ---- karakter eğrileri
ACT = {"patron": ["cyc", "chin", "step", "push", "lean"], "muhendis": ["push"]}
chars = [None] * N; char_info = {}
for si_, s in enumerate(shots):
    a, b = s["start_frame"], s["end_frame"]
    # kadro: params.json sahnesi (iç içe) -> timeline[f]['si'] ile
    ps = PR["shots"][TL[a]["si"]]; cast = ps["cast"]
    if not cast: continue
    per_role = {}
    for ri, role in enumerate(cast[:5]):
        fr = np.arange(a + 1, b + 1); c = RC[fr, ri, :]
        inc = c[:, [3, 4, 5, 6]].astype(np.float64); ok = (~np.isnan(inc[:, 0])) & (c[:, 7] >= 0.5)
        inc = np.where(ok[:, None], inc, 0.0)
        pos = np.vstack([[0, 0, 0, 0], np.cumsum(inc, axis=0)])  # tx,ty (px@360x640), ln-ish scale, rot rad
        pos[:, 0] /= W; pos[:, 1] /= H
        k = 31; ker = np.ones(k) / k
        pad = lambda x: np.pad(x, (k // 2, k // 2), mode="edge")
        hp = np.stack([pos[:, j] - np.convolve(pad(pos[:, j]), ker, mode="valid") for j in range(4)], 1)
        # eylem penceresi kapısı
        gate = np.ones(len(hp))
        for i, f in enumerate(range(a, b + 1)):
            m = TL[f].get("mot") or {}
            if any(m.get(x) for x in ACT.get(role.split("_")[0] if role.startswith("turist") else role, [])): gate[i] = 0.0
        gate = np.convolve(np.pad(gate, (3, 3), mode="edge"), np.ones(7) / 7, mode="valid")
        hp *= gate[:, None]
        per_role[role] = hp
        char_info.setdefault(s["id"], {})[role] = {"valid_frac": round(float(ok.mean()), 3), "gate_open_frac": round(float((gate > 0.5).mean()), 3),
            "hp_std_dx_pctW": round(float(100 * hp[:, 0].std()), 3), "hp_std_dy_pctH": round(float(100 * hp[:, 1].std()), 3), "hp_std_rot_deg": round(float(np.degrees(hp[:, 3]).std()), 3), "hp_std_scale_pct": round(float(100 * hp[:, 2].std()), 3)}
    for i, f in enumerate(range(a, b + 1)):
        d = {}
        for ri, role in enumerate(cast[:5]):
            h = per_role[role][i]; c0 = RC[f, ri, :]
            cxy = None if np.isnan(c0[0]) else [round(float(c0[0] * 2), 1), round(float(c0[1] * 2), 1)]
            d[role] = [round(float(h[0]), 6), round(float(h[1]), 6), round(float(np.degrees(h[3])), 4), round(float(h[2]), 5), cxy]
        chars[f] = d
# ---- şimşek ışık eğrisi (SHOT-011): referans kare parlaklığının (90x160 gri ort.) 15 kare medyanından sapması (oran); yalnız sahne içi hf std>2 ise
Lr = np.load(f"{CA}/luma_ref.npy"); flash = [0.0] * N
def med(x, k=15):
    p_ = np.pad(x, (k // 2, k // 2), mode="edge"); return np.array([np.median(p_[i:i + k]) for i in range(len(x))])
flash_info = {}
for s in shots:
    a, b = s["start_frame"], s["end_frame"] + 1; x = Lr[a:b]; base = med(x); d = x - base
    if d.std() > 2.0:
        r_ = np.clip(d / base, -0.5, 1.0)
        for i, f in enumerate(range(a, b)): flash[f] = round(float(r_[i]), 4)
        flash_info[s["id"]] = {"hf_std_luma": round(float(d.std()), 2), "max_ratio": round(float(r_.max()), 3), "min_ratio": round(float(r_.min()), 3), "frames": [a, b - 1]}
# ---- yağmur parametreleri (rain_meas.py + rain_acf.py; sayı/alfa render ölçümüyle kalibre: rain_calib.py)
rain = json.load(open(os.path.join(ROOT, "validation/iter5_rain_params.json"))) if os.path.exists(os.path.join(ROOT, "validation/iter5_rain_params.json")) else None
out = {"generator": "analysis/scripts/iter5/build_measured_motion.py", "method": __doc__, "camera_shots": shot_info, "char_shots": char_info, "camera": cam, "chars": chars, "flash": flash, "flash_info": flash_info, "rain": rain}
json.dump(out, open(os.path.join(ROOT, "reconstruction/threejs/measured_motion.json"), "w"), ensure_ascii=False, separators=(",", ":"))
json.dump({"camera_shots": shot_info, "char_shots": char_info}, open(os.path.join(ROOT, "validation/iter5_measured_motion_summary.json"), "w"), ensure_ascii=False, indent=1)
for sid, i in shot_info.items(): print(sid, i)
