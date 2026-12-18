"""İterasyon 2 / DEV-009: kamera sarsıntısı ofsetini kare 407 tabanına göre ölç (faz korelasyonu, 180x320 gri) ve
alternatif-işaretli üstel model  off_k = A*(-1)^k*exp(-k/tau)  (k=f-408) fit et.
usage: shake_fit.py <video> [--json out.json]   (video ref veya render; ffmpeg ile 180x320'ye indirilir)"""
import sys, json, subprocess, numpy as np
vid = sys.argv[1]; outj = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
a, b = 400, 425; W, H = 180, 320
p = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', vid, '-vf', f'select=between(n\\,{a}\\,{b}),scale={W}:{H}:flags=area', '-vsync', '0',
                    '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
fr = np.frombuffer(p.stdout, np.uint8).reshape(-1, H, W, 3)
g = lambda v: (0.299 * v[..., 0] + 0.587 * v[..., 1] + 0.114 * v[..., 2]).astype(np.float32) / 255
win = np.outer(np.hanning(H), np.hanning(W)).astype(np.float32)
def pc(x, y):
    A = np.fft.fft2((x - x.mean()) * win); B = np.fft.fft2((y - y.mean()) * win); R = A * np.conj(B); R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real; yy, xx = np.unravel_index(r.argmax(), r.shape); pk = r[yy, xx]
    def sub(v, vm, vp):
        d = vm - 2 * v + vp; return 0 if d == 0 else 0.5 * (vm - vp) / d
    dx = sub(pk, r[yy, (xx - 1) % W], r[yy, (xx + 1) % W]); dy = sub(pk, r[(yy - 1) % H, xx], r[(yy + 1) % H, xx])
    if yy > H // 2: yy -= H
    if xx > W // 2: xx -= W
    return float(xx + dx), float(yy + dy), float(pk)
base = g(fr[407 - a])
rows = []
for f in range(a, b + 1):
    if f == 408 and False: pass
    dx, dy, pk = pc(g(fr[f - a]), base)
    rows.append({'frame': f, 'dx': round(dx, 3), 'dy': round(dy, 3), 'peak': round(pk, 3)})
ks = np.arange(0, 6); dxs = np.array([rows[408 + k - a]['dx'] for k in ks]); dys = np.array([rows[408 + k - a]['dy'] for k in ks])
def fit(y):
    # y_k = A*(-1)^k*exp(-k/tau): log|y| doğrusal regresyon (yalnız işareti alternatif olan terimler), ağırlıklı
    s = y * (-1.0) ** ks
    best = None
    for tau in np.arange(0.4, 6.0, 0.05):
        basis = (-1.0) ** ks * np.exp(-ks / tau); A = float((basis * y).sum() / (basis ** 2).sum())
        e = float(((y - A * basis) ** 2).sum())
        if best is None or e < best[2]: best = (A, float(tau), e)
    return best
fx, fy = fit(dxs), fit(dys)
res = {'video': vid, 'baseline_frame': 407, 'offsets': [r for r in rows if 405 <= r['frame'] <= 416],
       'fit_dx': {'A_px180': round(fx[0], 3), 'tau': round(fx[1], 2), 'sse': round(fx[2], 3)},
       'fit_dy': {'A_px180': round(fy[0], 3), 'tau': round(fy[1], 2), 'sse': round(fy[2], 3)},
       'peak_abs_dx': round(float(np.abs(dxs).max()), 3), 'peak_abs_dy': round(float(np.abs(dys).max()), 3),
       'settled_frame_lt0.5px': next((r['frame'] for r in rows if r['frame'] > 408 and all(abs(q['dx']) < 0.5 and abs(q['dy']) < 0.5 for q in rows[r['frame'] - a:r['frame'] - a + 4])), None),
       'min_peak_corr': round(min(r['peak'] for r in rows if 408 <= r['frame'] <= 413), 3)}
print(json.dumps(res))
if outj: json.dump(res, open(outj, 'w'), indent=1)
