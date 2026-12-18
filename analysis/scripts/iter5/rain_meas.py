#!/usr/bin/env python3
"""İterasyon 5 / AŞAMA 1d: yağmur çizgisi istatistikleri (SHOT-011/012) referansta ve (varsa) çıktıda.
Yöntem: 720x1280 gri; çizgi pikselleri = I - medyan(21) > T; bağlı bileşenler; PCA ile uzunluk/genişlik/açı;
kareler arası ötelenme: çizgi maskelerinin faz korelasyonu tepesi (ve tepe yüksekliği, rastgele tabanla).
Kullanım: python3 rain_meas.py video.mp4 out.json  (örnek kareler: sahne içinde her 4. kare)"""
import cv2, numpy as np, json, subprocess, sys, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
vid, outp = sys.argv[1], sys.argv[2]
shots = {s["id"]: s for s in json.load(open(os.path.join(ROOT, "analysis/shots.json")))["shots"]}
def grab(a, b):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, vid), "-vf", f"select=between(n\\,{a - OFF}\\,{b - OFF}),format=gray", "-vsync", "0", "-f", "rawvideo", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, 1280, 720)
T = 14
OFF = int(sys.argv[3]) if len(sys.argv) > 3 else 0  # mini video: kare numarası = gerçek kare - OFF
CROPS = {"SHOT-011": (0, 230, 100, 700), "SHOT-012": (200, 520, 1000, 1250)}  # x0,x1,y0,y1: yağmurun yapıdan en az kirlendiği bölge (görsel seçim)
res = {}
for sid in ["SHOT-011", "SHOT-012"]:
    s = shots[sid]; a, b = s["start_frame"] + 4, min(s["end_frame"], s["start_frame"] + 44)
    V = grab(a, b); x0, x1, y0, y1 = CROPS[sid]; V = np.ascontiguousarray(V[:, y0:y1, x0:x1]); M = []; rows = []
    for k, I in enumerate(V):
        med = cv2.medianBlur(I, 21); d = I.astype(np.int16) - med
        m = (d > T).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((1, 1), np.uint8))
        M.append(m)
        n, lab, st, cen = cv2.connectedComponentsWithStats(m, connectivity=8)
        L = []; Wd = []; A = []; C = []
        for j in range(1, n):
            if st[j, cv2.CC_STAT_AREA] < 25: continue
            ys, xs = np.nonzero(lab[st[j,1]:st[j,1]+st[j,3], st[j,0]:st[j,0]+st[j,2]] == j)
            if len(xs) < 25: continue
            pts = np.stack([xs, ys], 1).astype(np.float32); pts -= pts.mean(0)
            ev, evec = np.linalg.eigh(np.cov(pts.T)); l = 4 * np.sqrt(ev[1]); w = 4 * np.sqrt(max(ev[0], 1e-6))
            if l / max(w, 1) < 4: continue
            ang = np.degrees(np.arctan2(evec[1, 1], evec[0, 1])); ang = ang if ang > 0 else ang + 180
            L.append(l); Wd.append(w); A.append(ang);
            C.append(float(d[st[j,1]:st[j,1]+st[j,3], st[j,0]:st[j,0]+st[j,2]][lab[st[j,1]:st[j,1]+st[j,3], st[j,0]:st[j,0]+st[j,2]] == j].mean()))
        rows.append({"n": len(L), "len": float(np.median(L)) if L else 0, "width": float(np.median(Wd)) if L else 0, "angle": float(np.median(A)) if L else 0,
                     "contrast": float(np.mean(C)) if C else 0, "cover": float(m.mean())})
    # ötelenme: ardışık maske faz korelasyonu
    sh = []
    for k in range(1, len(M)):
        f1 = M[k - 1].astype(np.float32); f2 = M[k].astype(np.float32)
        (dx, dy), pk = cv2.phaseCorrelate(f1, f2, cv2.createHanningWindow(f1.shape[::-1], f1.shape[::-1]) if False else None); sh.append([dx, dy, pk])
    sh = np.array(sh)
    # rastgele taban: k ile k+7 (ilişkisiz olmalı) 
    base = [cv2.phaseCorrelate(M[k].astype(np.float32), M[k + 7].astype(np.float32))[1] for k in range(0, len(M) - 7)]
    res[sid] = {"frames": [int(a), int(b)], "crop_xyxy": [int(x0), int(y0), int(x1), int(y1)], "streaks_per_frame": float(np.mean([r["n"] for r in rows])), "len_px_median": float(np.median([r["len"] for r in rows if r["n"]])),
                "width_px_median": float(np.median([r["width"] for r in rows if r["n"]])), "angle_deg_median": float(np.median([r["angle"] for r in rows if r["n"]])),
                "contrast_mean": float(np.mean([r["contrast"] for r in rows])), "coverage_mean": float(np.mean([r["cover"] for r in rows])),
                "shift_dx_median": float(np.median(sh[:, 0])), "shift_dy_median": float(np.median(sh[:, 1])), "shift_peak_median": float(np.median(sh[:, 2])), "baseline_peak_k7_median": float(np.median(base))}
    print(sid, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in res[sid].items()})
json.dump(res, open(os.path.join(ROOT, outp), "w"), indent=1)
