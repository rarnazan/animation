#!/usr/bin/env python3
"""AŞAMA 1c: karakter istatistikleri (referans vs iter4 renderı): kare tekrarı (ones/twos), poz değişimi (ani enerji sıçraması) sıklığı,
rijit hareket std'leri (kamera telafili, rol başına), rijit olmayan artık akış rms'i (çizgi titremesi/ifade-poz değişimi göstergesi).
Girdi: ITER5_CACHE/{ref,it4}_char.npy, ref_draw.npy, ref_dband.npy, charmask_360.u8. Çıktı: validation/iter5_char_stats.json"""
import numpy as np, json, os, cv2
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CA = os.environ.get("ITER5_CACHE", "/tmp/iter5_cache")
shots = json.load(open(os.path.join(ROOT, "analysis/shots.json")))["shots"]
RC, TC = np.load(f"{CA}/ref_char.npy"), np.load(f"{CA}/it4_char.npy")
dr = np.load(f"{CA}/ref_draw.npy").astype(np.float32); db = np.load(f"{CA}/ref_dband.npy").astype(np.float32); n = len(dr)
MK = np.fromfile(f"{CA}/charmask_360.u8", np.uint8).reshape(n, 640, 360)
Eraw = np.nanmean(dr, axis=(1, 2))
rows = []; allE = []
for s in shots:
    a, b = s["start_frame"] + 3, s["end_frame"] + 1
    if b - a < 6: continue
    e = Eraw[a:b]; dup = float((e < 0.35).mean())
    ec = []
    for f in range(a, b):
        m = cv2.resize(cv2.dilate((MK[f] > 25).astype(np.uint8), np.ones((25, 25), np.uint8)), (180, 320), interpolation=cv2.INTER_AREA) > 0.3
        ec.append(db[f][m].mean() if m.sum() > 50 else np.nan)
    ec = np.array(ec); has = not np.isnan(ec).all()
    r = {"shot": s["id"], "frames": b - a, "dup_frame_frac_fullframe(E<0.35)": round(dup, 3)}
    if has:
        v = ec[~np.isnan(ec)]; med = np.median(v)
        r.update({"char_E_median": round(float(med), 2), "char_E_held_frac(<0.4*median)": round(float((v < 0.4 * med).mean()), 3),
                  "pose_change_spikes_per_s(>median+2.5*MAD)": round(float((v > med + 2.5 * 1.4826 * np.median(np.abs(v - med))).sum() / len(v) * 30), 2)})
        c, t = RC[a:b], TC[a:b]
        r.update({"ref_nonrigid_resid_rms_px360": round(float(np.nanmean(c[:, :, 8])), 3), "iter4_nonrigid_resid_rms_px360": round(float(np.nanmean(t[:, :, 8])), 3),
                  "ref_rigid_vel_std_tx_ty_px360": [round(float(np.nanstd(c[:, :, 3])), 3), round(float(np.nanstd(c[:, :, 4])), 3)],
                  "iter4_rigid_vel_std_tx_ty_px360": [round(float(np.nanstd(t[:, :, 3])), 3), round(float(np.nanstd(t[:, :, 4])), 3)],
                  "ref_rot_vel_std_deg_per_frame": round(float(np.degrees(np.nanstd(c[:, :, 6]))), 3), "ref_scale_vel_std_pct_per_frame": round(float(100 * np.nanstd(c[:, :, 5])), 3)})
    rows.append(r)
allE = Eraw[np.array([f for s in shots for f in range(s["start_frame"] + 3, s["end_frame"] + 1)])]
summ = {"frames_with_E<0.35_frac": round(float((allE < 0.35).mean()), 4), "interpretation_dup": "referansta tam kare tekrarı yok denecek kadar az -> on ones (MOT-RULE-001 ile tutarlı)"}
json.dump({"method": __doc__, "summary": summ, "per_shot": rows}, open(os.path.join(ROOT, "validation/iter5_char_stats.json"), "w"), ensure_ascii=False, indent=1)
print(summ)
for r in rows: print({k: v for k, v in r.items() if k in ("shot", "dup_frame_frac_fullframe(E<0.35)", "char_E_held_frac(<0.4*median)", "pose_change_spikes_per_s(>median+2.5*MAD)", "ref_nonrigid_resid_rms_px360", "iter4_nonrigid_resid_rms_px360")})
