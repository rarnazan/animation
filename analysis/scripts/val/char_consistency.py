"""Karakter tutarlılığı: patron mor gövde maskesi (R100-200,G<90,B>170 @180x320) ortalama RGB, shot başına; render vs referans ve shotlar arası sapma."""
import json, numpy as np
R='/home/user/tersinem-hendislik/'; SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
ref=np.load(SP+'ref_180.npy').astype(int); out=np.load(SP+'out_180.npy').astype(int)
d=json.load(open(R+'analysis/shots.json')); shots=[dict(x) for x in d['shots']]
for c in d.get('corrections',[]):
    if c.get('type')=='false_positive_cut':
        a,b=c['merge']; ia=[i for i,x in enumerate(shots) if x['id']==a][0]; ib=[i for i,x in enumerate(shots) if x['id']==b][0]
        shots[ia]['end_frame']=shots[ib]['end_frame']; del shots[ib]
def meanpur(v,fs):
    acc=[];n=0
    for f in fs:
        x=v[f]; m=(x[...,0]>100)&(x[...,0]<200)&(x[...,1]<90)&(x[...,2]>170)
        if m.sum()>150: acc.append(x[m].mean(0)); n+=int(m.sum())
    return (np.mean(acc,0).tolist(),n) if acc else (None,0)
rows=[]
for s in shots:
    a,b=s['start_frame'],s['end_frame']; fs=range(a+3,b-1,4)
    r,nr=meanpur(ref,fs); o,no=meanpur(out,fs)
    if r and o: rows.append({'id':s['id'],'ref_rgb':[round(x,1) for x in r],'out_rgb':[round(x,1) for x in o],'dist':round(float(np.linalg.norm(np.array(r)-np.array(o))),1)})
rr=np.array([x['ref_rgb'] for x in rows]); oo=np.array([x['out_rgb'] for x in rows])
sm={'n_shots_with_patron_body':len(rows),'mean_dist_out_vs_ref_rgb':round(float(np.mean([x['dist'] for x in rows])),1),'across_shot_std_ref_rgb':[round(float(x),1) for x in rr.std(0)],'across_shot_std_out_rgb':[round(float(x),1) for x in oo.std(0)],
    'ref_mean_rgb':[round(float(x),1) for x in rr.mean(0)],'out_mean_rgb':[round(float(x),1) for x in oo.mean(0)]}
print(sm); json.dump({'summary':sm,'shots':rows},open(SP+'char_consistency.json','w'),indent=1)
