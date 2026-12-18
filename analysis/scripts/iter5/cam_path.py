#!/usr/bin/env python3
"""İterasyon 5 / AŞAMA 1a-b: referans videoda kare başına global kamera hareketi (benzerlik dönüşümü) ve paralaks.
Yöntem: 360x640 gri, Farneback yoğun akış (prev->cur), 8 px ızgarada doku ağırlıklı IRLS (Tukey) benzerlik uydurma:
  u = tx + a*(x-cx) - b*(y-cy) ; v = ty + b*(x-cx) + a*(y-cy)   (a = ölçek-1, b = dönme rad)
Bölgeler: ALL, TOP (üst %35), BOT (alt %65), LEFT/RIGHT. Çıktı: analysis/scripts/iter5/data/cam_path.npz (+ özet json).
Kamera-telafili artık enerji: E_comp = mean|cur - warp(prev)|, E_raw = mean|cur - prev| (180x320 değil 360x640 değil: 180x320'ye indirgenmiş).
Kullanım: python3 analysis/scripts/iter5/cam_path.py [video] [out_prefix]"""
import cv2, numpy as np, json, subprocess, sys, os
from multiprocessing import Pool
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
W, H = 360, 640
DATA = os.environ.get("ITER5_CACHE", "/tmp/iter5_cache"); os.makedirs(DATA, exist_ok=True)  # büyük ara dosyalar (npz/npy) repoya girmez

def load(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", f"scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W)

GX, GY = np.meshgrid(np.arange(4, W, 8), np.arange(4, H, 8))
CX, CY = W / 2, H / 2

def fit(u, v, x, y, wt, iters=8, cx=None, cy=None):
    """Ağırlıklı IRLS benzerlik; döner (tx,ty,a,b,inlier_frac,rms)"""
    xc, yc = x - (CX if cx is None else cx), y - (CY if cy is None else cy)
    A = np.zeros((2 * len(x), 4)); A[0::2, 0] = 1; A[0::2, 2] = xc; A[0::2, 3] = -yc; A[1::2, 1] = 1; A[1::2, 2] = yc; A[1::2, 3] = xc
    bvec = np.empty(2 * len(x)); bvec[0::2] = u; bvec[1::2] = v
    w = np.repeat(wt, 2).astype(np.float64)
    p = np.zeros(4)
    for it in range(iters):
        sw = np.sqrt(w)
        p = np.linalg.lstsq(A * sw[:, None], bvec * sw, rcond=None)[0]
        r = bvec - A @ p; rr = np.hypot(r[0::2], r[1::2])
        s = max(1.4826 * np.median(rr[wt > 0]) if (wt > 0).any() else 1, 0.15) * 4.685
        k = np.clip(1 - (rr / s) ** 2, 0, None) ** 2
        w = np.repeat(k * wt, 2)
    inl = float(((rr < 0.8) * (wt > 0)).sum() / max((wt > 0).sum(), 1))
    return p, inl, float(np.sqrt((rr[wt > 0] ** 2).mean())) if (wt > 0).any() else 0.0

MASK = None
def init(mpath, n):
    global MASK
    MASK = np.fromfile(mpath, np.uint8).reshape(n, H, W) if mpath else None

def work(args):
    f, prev, cur = args
    flow = cv2.calcOpticalFlowFarneback(prev, cur, None, 0.5, 4, 21, 4, 7, 1.5, 0)
    gx = cv2.Sobel(cur, cv2.CV_32F, 1, 0); gy = cv2.Sobel(cur, cv2.CV_32F, 0, 1)
    tex = cv2.boxFilter(np.hypot(gx, gy), -1, (9, 9))
    xs, ys = GX.ravel(), GY.ravel()
    u = flow[ys, xs, 0]; v = flow[ys, xs, 1]; wt = (tex[ys, xs] > 25).astype(np.float64)
    if MASK is not None:  # kamera uydurması karakterlerden etkilenmesin: genişletilmiş kadro siluetini dışarıda bırak
        mm = cv2.dilate((MASK[f] > 25).astype(np.uint8), np.ones((25, 25), np.uint8)); wt = wt * (mm[ys, xs] == 0)
    regs = {"ALL": np.ones(len(xs), bool), "TOP": ys < 0.35 * H, "BOT": ys >= 0.35 * H, "LEFT": xs < W / 2, "RIGHT": xs >= W / 2,
            **{f"B{k}": (ys >= k * H / 8) & (ys < (k + 1) * H / 8) for k in range(8)}}
    out = {}
    for k, m in regs.items():
        if (wt[m] > 0).sum() < 20: out[k] = [0, 0, 0, 0, 0, 0]; continue
        p, inl, rms = fit(u[m], v[m], xs[m], ys[m], wt[m])
        out[k] = [*p, inl, rms]
    p = np.array(out["ALL"][:4])
    M = np.array([[1 + p[2], -p[3], p[0] - p[2] * CX + p[3] * CY], [p[3], 1 + p[2], p[1] - p[3] * CX - p[2] * CY]])
    wp = cv2.warpAffine(prev, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    # bant bazlı telafi (derinlik/paralaks): her yatay bant kendi benzerlik dönüşümüyle
    wb = wp.copy()
    for k in range(8):
        q = np.array(out[f"B{k}"][:4])
        if out[f"B{k}"][4] == 0 and not q.any(): continue
        Mb = np.array([[1 + q[2], -q[3], q[0] - q[2] * CX + q[3] * CY], [q[3], 1 + q[2], q[1] - q[3] * CX - q[2] * CY]])
        full = cv2.warpAffine(prev, Mb, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        wb[k * H // 8:(k + 1) * H // 8] = full[k * H // 8:(k + 1) * H // 8]
    d_raw = np.abs(cur.astype(np.float32) - prev); d_cmp = np.abs(cur.astype(np.float32) - wp); d_band = np.abs(cur.astype(np.float32) - wb)
    # karakter bölgesi: rol etiketli maske (rol i -> gri (i+1)*40); her rol için, kamera akışı çıkarılmış artık akışın
    # benzerlik uydurması (rol maskesinin ağırlık merkezinde). Çıktı: [rol, 11]: cx, cy, alan, tx, ty, a, b, inlier, rms, |u|, |v|
    ch = np.full((5, 18), np.nan, np.float32)
    if MASK is not None:
        Lb = np.clip(np.round(cv2.medianBlur(MASK[f], 5).astype(np.float32) / 40), 0, 5).astype(np.uint8)
        for k in range(1, 6):
            m = cv2.dilate((Lb == k).astype(np.uint8), np.ones((15, 15), np.uint8))
            if m.sum() < 400: continue
            sel = m[GY, GX] > 0
            pts_x, pts_y = GX[sel], GY[sel]
            if len(pts_x) < 20: continue
            cxm, cym = pts_x.mean(), pts_y.mean()
            uu = flow[pts_y, pts_x, 0] - (p[0] + p[2] * (pts_x - CX) - p[3] * (pts_y - CY)); vv = flow[pts_y, pts_x, 1] - (p[1] + p[3] * (pts_x - CX) + p[2] * (pts_y - CY))
            w2 = (tex[pts_y, pts_x] > 25).astype(np.float64)
            if w2.sum() > 15:
                pc, inl2, rms2 = fit(uu, vv, pts_x, pts_y, w2, cx=cxm, cy=cym)
                ch[k - 1, :11] = [cxm, cym, m.mean(), *pc, inl2, rms2, np.abs(uu).mean(), np.abs(vv).mean()]
                # kafa (rol maskesinin üst %26'sı): rol-rijit hareketine göre göreli benzerlik uydurması: [tx, ty, a, b, inlier, rms, n]
                yt, yb = pts_y.min(), pts_y.max(); hs = pts_y < yt + 0.26 * (yb - yt)
                if hs.sum() > 12 and (w2[hs] > 0).sum() > 12:
                    hx_, hy_ = pts_x[hs], pts_y[hs]; hc = (hx_.mean(), hy_.mean())
                    ur = uu[hs] - (pc[0] + pc[2] * (hx_ - cxm) - pc[3] * (hy_ - cym)); vr = vv[hs] - (pc[1] + pc[3] * (hx_ - cxm) + pc[2] * (hy_ - cym))
                    ph, inl3, rms3 = fit(ur, vr, hx_, hy_, w2[hs], cx=hc[0], cy=hc[1])
                    ch[k - 1, 11:] = [*ph, inl3, rms3, float(hs.sum())]
    return f, out, d_raw, d_cmp, d_band, ch

if __name__ == "__main__":
    vid = sys.argv[1] if len(sys.argv) > 1 else "input/reference.mp4"
    pref = sys.argv[2] if len(sys.argv) > 2 else "ref"
    V = load(os.path.join(ROOT, vid)); n = len(V)
    shots = json.load(open(os.path.join(ROOT, "analysis/shots.json")))["shots"]
    pairs = []
    for s in shots:
        for f in range(s["start_frame"] + 1, min(s["end_frame"], n - 1) + 1): pairs.append((f, V[f - 1], V[f]))
    regs = ["ALL", "TOP", "BOT", "LEFT", "RIGHT"] + [f"B{k}" for k in range(8)]
    P = np.full((n, len(regs), 6), np.nan, np.float32)
    D_raw = np.full((n, H // 2, W // 2), np.nan, np.float16); D_cmp = D_raw.copy(); D_band = D_raw.copy()
    CH = np.full((n, 5, 18), np.nan, np.float32)
    mpath = os.path.join(DATA, "charmask_360.u8") if os.path.exists(os.path.join(DATA, "charmask_360.u8")) else None
    with Pool(4, initializer=init, initargs=(mpath, n)) as pool:
        for f, out, dr, dc, db, ch in pool.imap(work, pairs, chunksize=8):
            for i, k in enumerate(regs): P[f, i] = out[k]
            rs = lambda d: cv2.resize(d, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
            D_raw[f] = rs(dr); D_cmp[f] = rs(dc); D_band[f] = rs(db)
            CH[f] = ch
    np.savez_compressed(os.path.join(DATA, f"{pref}_cam_path.npz"), P=P, regs=regs)
    np.save(os.path.join(DATA, f"{pref}_draw.npy"), D_raw); np.save(os.path.join(DATA, f"{pref}_dcmp.npy"), D_cmp); np.save(os.path.join(DATA, f"{pref}_dband.npy"), D_band); np.save(os.path.join(DATA, f"{pref}_char.npy"), CH)
    print("tamam", n, "kare", P.shape)
