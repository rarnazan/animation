"""Kamera dolly büyüme oranı: render vs referans (analysis/scripts/camagent/cam_motion.py yöntemi: merkez-ölçek ızgara araması + faz korelasyonu).
Referans değerleri camagent/cam_motion.json'dan (aynı yöntem, aynı kare indeksleri); render burada aynı kodla ölçülür."""
import sys, json, numpy as np
sys.path.insert(0, '/home/user/tersinem-hendislik/tools')
from _common import read_gray_frames
from PIL import Image
R='/home/user/tersinem-hendislik/'
SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
W=240
fr,vi=read_gray_frames(R+'output/render_silent.mp4',width=W)
fr=fr.astype(np.float32)/255.
H=fr.shape[1]
win=np.outer(np.hanning(H),np.hanning(W)).astype(np.float32)
cx,cy=W/2,H/2
def warp(img,s):
    im=Image.fromarray(img); o=0.5
    return np.asarray(im.transform((W,H),Image.AFFINE,(1/s,0,cx-cx/s+o,0,1/s,cy-cy/s+o),resample=Image.BILINEAR),dtype=np.float32)
def pc(a,b):
    A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win)
    Rr=A*np.conj(B);Rr/=np.abs(Rr)+1e-9
    r=np.fft.ifft2(Rr).real
    y,x=np.unravel_index(r.argmax(),r.shape); pk=r[y,x]
    def sub(v,vm,vp):
        d=vm-2*v+vp
        return 0 if d==0 else 0.5*(vm-vp)/d
    dx=sub(pk,r[y,(x-1)%W],r[y,(x+1)%W]);dy=sub(pk,r[(y-1)%H,x],r[(y+1)%H,x])
    if y>H//2:y-=H
    if x>W//2:x-=W
    return x+dx,y+dy,pk
def est(i,j,lo,hi,st):
    best=None
    for s in np.arange(lo,hi+1e-9,st):
        a=warp(fr[i],s)
        tx,ty,pk=pc(warp(fr[j],1.0),a)
        if best is None or pk>best[3]: best=(s,tx,ty,pk)
    return best
def fit_rate(curve,a):
    t=np.array([c['frame']-a for c in curve],float)/30.0; y=np.log([c['scale'] for c in curve])
    return float(np.sum(t*y)/np.sum(t*t))*100  # %/s (ln-ölçek, orijinden)
ref=json.load(open(R+'analysis/scripts/camagent/cam_motion.json'))['shots']
out=[]
for sh in ref:
    a,b=sh['a'],sh['b']
    d=est(a,b,0.8,1.25,0.005); d=est(a,b,d[0]-0.005,d[0]+0.005,0.001)
    chain=[]
    for c in sh['curve'][:3]:
        q=c['frame']
        r=est(a,q,0.85,1.25,0.005); r=est(a,q,r[0]-0.005,r[0]+0.005,0.001)
        chain.append({'frame':q,'scale':round(float(r[0]),4),'peak':round(float(r[3]),3)})
    chain.append({'frame':b,'scale':round(float(d[0]),4),'peak':round(float(d[3]),3)})
    rc=[{'frame':c['frame'],'scale':c['scale'],'peak':c['peak']} for c in sh['curve']]
    # güvenilir: tüm ara noktalar için peak>=0.1 (iki taraf)
    out.append({'id':sh['id'],'a':a,'b':b,'dur_s':round((b-a)/30,3),
      'ref':{'direct_scale':sh['direct']['scale'],'curve':rc,'rate_pct_s':round(fit_rate(rc,a),2),'min_peak':min(c['peak'] for c in rc)},
      'out':{'direct_scale':round(float(d[0]),4),'curve':chain,'rate_pct_s':round(fit_rate(chain,a),2),'min_peak':min(c['peak'] for c in chain)}})
    print(sh['id'],out[-1]['ref']['rate_pct_s'],out[-1]['out']['rate_pct_s'],out[-1]['ref']['min_peak'],out[-1]['out']['min_peak'],flush=True)
json.dump(out,open(SP+'cam_compare.json','w'),indent=1)
