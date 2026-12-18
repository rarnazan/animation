#!/usr/bin/env python3
"""Karakter rijit hareket sadakati: rol başına kare başı artımların (kamera çıkarılmış tx, ty, dönme) referansla Pearson korelasyonu, iter4 vs iter5 render (aynı kestirimci, aynı rol maskesi).
Not: maske iter4 renderından üretildi; iter5 render konumları birkaç px farklı olabilir (maske 15 px genişletilmiş). Çıktı: validation/iter5_char_fidelity.json"""
import numpy as np, json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CA = os.environ.get("ITER5_CACHE", "/tmp/iter5_cache")
RC, T4, T5 = (np.load(f"{CA}/{k}_char.npy") for k in ("ref", "it4", "it5"))
shots = json.load(open(os.path.join(ROOT, "analysis/shots.json")))["shots"]
def cr(x, y):
    ok = ~np.isnan(x) & ~np.isnan(y)
    return float(np.corrcoef(x[ok], y[ok])[0, 1]) if ok.sum() > 8 and x[ok].std() > 1e-9 and y[ok].std() > 1e-9 else None
rows = {}
for s in shots:
    a, b = s["start_frame"] + 3, s["end_frame"]
    if np.isnan(RC[a:b, :, 3]).all(): continue
    o = {}
    for nm, T in (("iter4", T4), ("iter5", T5)):
        v = []
        for r in range(5):
            for j in (3, 4, 6):
                c = cr(RC[a:b, r, j], T[a:b, r, j])
                if c is not None: v.append(c)
        o[nm] = round(float(np.mean(v)), 3) if v else None
    rows[s["id"]] = o
m = lambda k: round(float(np.mean([v[k] for v in rows.values() if v[k] is not None])), 3)
summ = {"iter4": m("iter4"), "iter5": m("iter5")}
json.dump({"method": __doc__, "mean_corr_tx_ty_rot_over_roles_shots": summ, "per_shot": rows}, open(os.path.join(ROOT, "validation/iter5_char_fidelity.json"), "w"), indent=1); print(summ)
