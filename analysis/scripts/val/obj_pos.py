"""Nesne konumu/ölçeği proxy'si: altın küre maskesi (üst %70) alan oranı ve ağırlık merkezi, shot başına orta 40% karelerde ortalama; render vs referans."""
import json, numpy as np
R='/home/user/tersinem-hendislik/'; SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
ref=np.load(SP+'ref_180.npy'); out=np.load(SP+'out_180.npy')
d=json.load(open(R+'analysis/shots.json')); shots=[dict(x) for x in d['shots']]
for c in d.get('corrections',[]):
    if c.get('type')=='false_positive_cut':
        a,b=c['merge']; ia=[i for i,x in enumerate(shots) if x['id']==a][0]; ib=[i for i,x in enumerate(shots) if x['id']==b][0]
        shots[ia]['end_frame']=shots[ib]['end_frame']; del shots[ib]
def gold(v):
    f=v.astype(np.float32)/255; r,g,b=f[...,0],f[...,1],f[...,2]
    mx=f.max(-1); mn=f.min(-1); s=(mx-mn)/np.maximum(mx,1e-6); q=g/np.maximum(r,1e-6)
    m=(r>=g)&(g>b*1.15)&(s>0.45)&(mx>0.30)&(q>0.5)&(q<0.95)
    m[:,int(0.70*m.shape[1]):]=False
    return m
res=[]
for s in shots:
    a,b=s['start_frame'],s['end_frame']; n=b-a; fs=list(range(a+int(0.3*n),a+int(0.7*n)+1,3))
    row={'id':s['id']}
    for nm,v in (('ref',ref),('out',out)):
        ms=np.array([gold(v[f]) for f in fs]); area=ms.mean()
        ys,xs=np.nonzero(ms.mean(0)>0.5)
        row[nm]={'area':round(float(area),4),'cx':round(float(xs.mean()/ms.shape[2]),3) if len(xs)>20 else None,'cy':round(float(ys.mean()/ms.shape[1]),3) if len(ys)>20 else None}
    res.append(row)
    print(row)
vis=[r for r in res if r['ref']['area']>0.03 or r['out']['area']>0.03]
ratio=[r['out']['area']/max(r['ref']['area'],1e-3) for r in vis if r['ref']['area']>0.03]
sm={'n_shots_sphere_visible_in_either':len(vis),'area_ratio_out_over_ref_median':round(float(np.median(ratio)),2),'n_ratio_gt_1.5':int(sum(1 for x in ratio if x>1.5)),'n_ratio':len(ratio),
    'mean_abs_centroid_dx':round(float(np.mean([abs(r['out']['cx']-r['ref']['cx']) for r in vis if r['out']['cx'] is not None and r['ref']['cx'] is not None])),3),
    'mean_abs_centroid_dy':round(float(np.mean([abs(r['out']['cy']-r['ref']['cy']) for r in vis if r['out']['cy'] is not None and r['ref']['cy'] is not None])),3)}
print(sm); json.dump({'summary':sm,'shots':res},open(SP+'obj_pos.json','w'),indent=1)
