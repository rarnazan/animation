"""Shot başına hareket enerjisi (ortalama |Δgri|, 180x320) ve korelasyon, render vs referans (kesim kareleri hariç)."""
import json, numpy as np
R='/home/user/tersinem-hendislik/'; SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
ref=np.load(SP+'ref_180.npy').astype(np.float32)/255; out=np.load(SP+'out_180.npy').astype(np.float32)/255
g=lambda v:0.299*v[...,0]+0.587*v[...,1]+0.114*v[...,2]
er=np.r_[0,np.abs(np.diff(g(ref),axis=0)).mean((1,2))]; eo=np.r_[0,np.abs(np.diff(g(out),axis=0)).mean((1,2))]
d=json.load(open(R+'analysis/shots.json')); shots=[dict(x) for x in d['shots']]
for c in d.get('corrections',[]):
    if c.get('type')=='false_positive_cut':
        a,b=c['merge']; ia=[i for i,x in enumerate(shots) if x['id']==a][0]; ib=[i for i,x in enumerate(shots) if x['id']==b][0]
        shots[ia]['end_frame']=shots[ib]['end_frame']; del shots[ib]
rows=[]
for s in shots:
    a,b=s['start_frame']+1,s['end_frame']
    x,y=er[a:b+1],eo[a:b+1]
    c=float(np.corrcoef(x,y)[0,1]) if x.std()>0 and y.std()>0 else None
    rows.append({'id':s['id'],'ref_mean':round(float(x.mean()),5),'out_mean':round(float(y.mean()),5),'ratio':round(float(y.mean()/max(x.mean(),1e-9)),2),'corr':None if c is None else round(c,3)})
cs=[r['corr'] for r in rows if r['corr'] is not None]
sm={'median_ratio_out_over_ref':round(float(np.median([r['ratio'] for r in rows])),2),'median_shot_corr':round(float(np.median(cs)),3),'mean_shot_corr':round(float(np.mean(cs)),3),
    'n_shots_ratio_lt_0.5':sum(1 for r in rows if r['ratio']<0.5),'n_shots_ratio_gt_1.5':sum(1 for r in rows if r['ratio']>1.5)}
print(sm); print([(r['id'],r['ratio'],r['corr']) for r in rows])
json.dump({'summary':sm,'shots':rows},open(SP+'me_compare.json','w'),indent=1)

# kesim kareleri (±1) hariç global korelasyon ve enerji oranı
cuts=[93,150,210,285,336,381,432,504,605,653,710,777,830,899,962,1047,1104,1170,1220,1260,1305,1383,1488,1535]
m=np.ones(len(er),bool)
for c in cuts: m[max(0,c-1):c+2]=False
nc={'corr_all':round(float(np.corrcoef(er,eo)[0,1]),4),'corr_excluding_cut_frames':round(float(np.corrcoef(er[m],eo[m])[0,1]),4),
    'mean_energy_ref_excl_cuts':round(float(er[m].mean()),5),'mean_energy_out_excl_cuts':round(float(eo[m].mean()),5),'energy_ratio_out_over_ref_excl_cuts':round(float(eo[m].mean()/er[m].mean()),3)}
print(nc); json.dump({'summary':sm,'no_cut':nc,'shots':rows},open(SP+'me_compare.json','w'),indent=1)
