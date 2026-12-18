"""DEV-005: küre çemberi (cx,cy,r) — altın maskesi sınır noktalarına RANSAC çember uydurma + render/ref maske IoU.
usage: sphere_fit.py fit  <npy> <sph_ref.json> <çıktı.json>      (referans: 5 kare %20..%80)
       sphere_fit.py eval <ref.npy> <out.npy> <sph_ref.json> <çıktı.json> (kare oranları %10,%30,%50,%70,%90: held-out)
Maske: obj_pos.py altın maskesi + 3x3 kapanış; kadraj kenarı / y>=%70 kesimindeki sınır noktaları dışlanır; r in [0.15W, 2.5W].
Birimler: cx/W, cy/H, r/W (180x320 kare), DOLLY SONRASI (görünen)."""
import json, sys, numpy as np
sys.path.insert(0, "/home/user/tersinem-hendislik/analysis/scripts/iter2")
_a = list(sys.argv)
from sphere_meas import gold
sys.argv = _a
P = json.load(open("/home/user/tersinem-hendislik/reconstruction/scenes/params.json"))
Hh, Ww = 320, 180
def close(m):
    d = m.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): d |= np.roll(np.roll(m, dy, 0), dx, 1)
    e = d.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): e &= np.roll(np.roll(d, dy, 0), dx, 1)
    return e
def boundary(m):
    inner = m.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): inner &= np.roll(np.roll(m, dy, 0), dx, 1)
    b = m & ~inner
    b[:2, :] = False; b[:, :2] = False; b[:, -2:] = False; b[int(0.70 * Hh) - 2:, :] = False
    return np.argwhere(b)[:, ::-1].astype(float)  # (x,y)
def ransac(pts, rng, it=600, tol=1.3):
    best = None
    if len(pts) < 20: return None
    for _ in range(it):
        a, b, c = pts[rng.choice(len(pts), 3, replace=False)]
        A = 2 * np.array([[b[0] - a[0], b[1] - a[1]], [c[0] - a[0], c[1] - a[1]]]); rhs = np.array([b @ b - a @ a, c @ c - a @ a])
        if abs(np.linalg.det(A)) < 1e-6: continue
        cx, cy = np.linalg.solve(A, rhs); r = np.hypot(a[0] - cx, a[1] - cy)
        if not (0.15 * Ww <= r <= 2.5 * Ww): continue
        inl = np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r) < tol
        if best is None or inl.sum() > best[0]: best = (int(inl.sum()), cx, cy, r, inl)
    if best is None: return None
    n, cx, cy, r, inl = best
    q = pts[inl]; A = np.c_[2 * q[:, 0], 2 * q[:, 1], np.ones(len(q))]; sol = np.linalg.lstsq(A, (q ** 2).sum(1), rcond=None)[0]
    cx, cy = sol[0], sol[1]; r = np.sqrt(sol[2] + cx ** 2 + cy ** 2)
    return {"cx": round(float(cx / Ww), 4), "cy": round(float(cy / Hh), 4), "r": round(float(r / Ww), 4), "inliers": n, "n_boundary": int(len(pts))}
def fit_frame(v, rng): return ransac(boundary(close(gold(v))), rng)
if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "fit":
        arr = np.load(sys.argv[2], mmap_mode="r"); pres = json.load(open(sys.argv[3])); out = {}; rng = np.random.default_rng(7)
        for sid, v in pres.items():
            rows = []
            for r in v["frames"]:
                if r["present"]:
                    f = fit_frame(arr[r["frame"]], rng)
                    rows.append({"frame": r["frame"], "area_frac": r["area_frac"], "fit": f})
                else: rows.append({"frame": r["frame"], "area_frac": r["area_frac"], "fit": None})
            out[sid] = rows; print(sid, [(x["frame"], x["fit"] and (x["fit"]["cx"], x["fit"]["cy"], x["fit"]["r"], x["fit"]["inliers"])) for x in rows])
        json.dump(out, open(sys.argv[4], "w"), indent=1)
    else:
        ref = np.load(sys.argv[2], mmap_mode="r"); outv = np.load(sys.argv[3], mmap_mode="r"); res = {}
        for s in P["shots"]:
            a, b = s["start_frame"], s["end_frame"]; n = b - a; ious = []; ar = []; pa = []
            for q in (0.1, 0.3, 0.5, 0.7, 0.9):
                f = a + int(q * n); mr, mo = gold(ref[f]), gold(outv[f]); u = (mr | mo).sum()
                ious.append(float((mr & mo).sum() / u) if u > 20 else None); ar.append((float(mr.mean()), float(mo.mean())))
            res[s["id"]] = {"iou": ious, "area_ref_out": ar}
        v = [x for r in res.values() for x in r["iou"] if x is not None]
        pres_ok = sum(1 for r in res.values() if (np.mean([x[0] for x in r["area_ref_out"]]) >= 0.02) == (np.mean([x[1] for x in r["area_ref_out"]]) >= 0.02))
        summ = {"mean_iou_all": round(float(np.mean(v)), 4), "n": len(v), "presence_agree_shots": f"{pres_ok}/{len(res)}",
                "mean_abs_area_err": round(float(np.mean([abs(x[0] - x[1]) for r in res.values() for x in r['area_ref_out']])), 4)}
        print(summ); json.dump({"summary": summ, "per_shot": res}, open(sys.argv[5], "w"), indent=1)
