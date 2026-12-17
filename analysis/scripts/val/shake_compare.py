"""Kamera sarsıntısı (MEC-FXS-001, kare 400-440): kare-kare global öteleme (faz korelasyonu, 180x320 gri), render vs referans."""
import json, numpy as np
SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
ref=np.load(SP+'ref_180.npy'); out=np.load(SP+'out_180.npy')
g=lambda v:(0.299*v[...,0]+0.587*v[...,1]+0.114*v[...,2]).astype(np.float32)/255
H,W=320,180; win=np.outer(np.hanning(H),np.hanning(W)).astype(np.float32)
def pc(a,b):
    A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win); Rr=A*np.conj(B); Rr/=np.abs(Rr)+1e-9
    r=np.fft.ifft2(Rr).real; y,x=np.unravel_index(r.argmax(),r.shape); pk=r[y,x]
    def sub(v,vm,vp):
        d=vm-2*v+vp; return 0 if d==0 else 0.5*(vm-vp)/d
    dx=sub(pk,r[y,(x-1)%W],r[y,(x+1)%W]); dy=sub(pk,r[(y-1)%H,x],r[(y+1)%H,x])
    if y>H//2:y-=H
    if x>W//2:x-=W
    return float(x+dx),float(y+dy),float(pk)
res={}
for nm,v in (('ref',ref),('out',out)):
    base=g(v[402]); res[nm]=[(f,)+pc(g(v[f]),base) for f in range(402,441)]
d=lambda nm:np.array([[r[1],r[2]] for r in res[nm]])
r_=d('ref'); o_=d('out')
amp=lambda x:float(np.abs(x-np.median(x,0)).max())
summ={'ref_max_abs_dev_px_180w':{'dx':round(float(np.abs(r_[:,0]-np.median(r_[:,0])).max()),2),'dy':round(float(np.abs(r_[:,1]-np.median(r_[:,1])).max()),2)},
      'out_max_abs_dev_px_180w':{'dx':round(float(np.abs(o_[:,0]-np.median(o_[:,0])).max()),2),'dy':round(float(np.abs(o_[:,1]-np.median(o_[:,1])).max()),2)},
      'ref_peak_pc_min':round(float(min(r[3] for r in res['ref'])),3),'out_peak_pc_min':round(float(min(r[3] for r in res['out'])),3),
      'corr_dx':round(float(np.corrcoef(r_[:,0],o_[:,0])[0,1]),3),'corr_dy':round(float(np.corrcoef(r_[:,1],o_[:,1])[0,1]),3),
      'series_ref_dx':[round(x,1) for x in r_[:,0][::2]],'series_out_dx':[round(x,1) for x in o_[:,0][::2]]}
print(json.dumps(summ)); json.dump({'summary':summ,'raw':res},open(SP+'shake_compare.json','w'))
