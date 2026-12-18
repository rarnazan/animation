#!/usr/bin/env python3
"""Kamera yolu sadakati: referans ve (iter4 / iter5) render aynı kestirimciyle (cam_path.py) ölçülür; uygulanan sahnelerde kare başı artımların (tx,ty,a,b) Pearson korelasyonu ve sahne sonu kümülatif ölçek.
Girdi: ITER5_CACHE/{ref,it4,it5}_cam_path.npz, validation/iter5_measured_motion_summary.json. Çıktı: validation/iter5_camera_fidelity.json"""
import numpy as np, json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CA = os.environ.get("ITER5_CACHE", "/tmp/iter5_cache")
R, T4, T5 = (np.load(f"{CA}/{k}_cam_path.npz")["P"] for k in ("ref", "it4", "it5"))
M = json.load(open(os.path.join(ROOT, "validation/iter5_measured_motion_summary.json")))["camera_shots"]
shots = json.load(open(os.path.join(ROOT, "analysis/shots.json")))["shots"]
cr = lambda x, y: float(np.corrcoef(x, y)[0, 1]) if x.std() > 1e-9 and y.std() > 1e-9 else None
cum = lambda P, a, b: float(np.nansum(P[a:b, 0, 2]) * 100)
rows = {}
for s in shots:
    sid = s["id"]; a, b = s["start_frame"] + 1, s["end_frame"] + 1
    if not M[sid]["camera_applied"]: continue
    rr = lambda f: [None if v is None else round(v, 2) for v in f]
    rows[sid] = {"corr_increments_tx_ty_a_b_iter4": rr([cr(R[a:b, 0, j], T4[a:b, 0, j]) for j in range(4)]), "corr_increments_tx_ty_a_b_iter5": rr([cr(R[a:b, 0, j], T5[a:b, 0, j]) for j in range(4)]),
                 "cum_scale_pct_ref_iter4_iter5": [round(cum(P, a, b), 2) for P in (R, T4, T5)]}
mean = lambda k, j: float(np.nanmean([v[k][j] for v in rows.values() if v[k][j] is not None]))
summ = {k: [round(mean(k, j), 3) for j in range(4)] for k in ("corr_increments_tx_ty_a_b_iter4", "corr_increments_tx_ty_a_b_iter5")}
json.dump({"method": __doc__, "summary_mean_corr_over_applied_shots": summ, "per_shot": rows}, open(os.path.join(ROOT, "validation/iter5_camera_fidelity.json"), "w"), indent=1)
print(summ)
