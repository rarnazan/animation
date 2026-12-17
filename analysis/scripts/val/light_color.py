"""Shot başına ortalama luma / doygunluk / kontrast / RGB farkı (render - referans). Çıktı: scratchpad/light_color.json"""
import json, numpy as np, colorsys
R='/home/user/tersinem-hendislik/'; SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
ref=np.load(SP+'ref_180.npy').astype(np.float32)/255; out=np.load(SP+'out_180.npy').astype(np.float32)/255
d=json.load(open(R+'analysis/shots.json')); shots=[dict(x) for x in d['shots']]
for c in d.get('corrections',[]):
    if c.get('type')=='false_positive_cut':
        a,b=c['merge']; ia=[i for i,x in enumerate(shots) if x['id']==a][0]; ib=[i for i,x in enumerate(shots) if x['id']==b][0]
        shots[ia]['end_frame']=shots[ib]['end_frame']; del shots[ib]
def stats(v):
    Y=0.299*v[...,0]+0.587*v[...,1]+0.114*v[...,2]
    mx=v.max(-1); mn=v.min(-1); S=np.where(mx>1e-6,(mx-mn)/np.maximum(mx,1e-6),0)
    return Y.mean(), S.mean(), Y.std(axis=(1,2)).mean(), v.mean(axis=(0,1,2))
res=[]
for s in shots:
    a,b=s['start_frame'],s['end_frame']+1
    # kesim sınırlarındaki 2 kareyi at
    a2,b2=a+2,b-1
    r=stats(ref[a2:b2]); o=stats(out[a2:b2])
    res.append({'id':s['id'],'frames':[a,b-1],
      'ref':{'luma':round(float(r[0]),4),'sat':round(float(r[1]),4),'contrast':round(float(r[2]),4),'rgb':[round(float(x)*255,1) for x in r[3]]},
      'out':{'luma':round(float(o[0]),4),'sat':round(float(o[1]),4),'contrast':round(float(o[2]),4),'rgb':[round(float(x)*255,1) for x in o[3]]},
      'd_luma':round(float(o[0]-r[0]),4),'d_sat':round(float(o[1]-r[1]),4),'d_contrast':round(float(o[2]-r[2]),4),
      'd_rgb_mean_abs':round(float(np.abs(np.array(o[3])-np.array(r[3])).mean()*255),1)})
    print(res[-1]['id'],res[-1]['d_luma'],res[-1]['d_sat'],res[-1]['d_contrast'],res[-1]['d_rgb_mean_abs'])
dl=np.array([x['d_luma'] for x in res]); ds=np.array([x['d_sat'] for x in res]); dc=np.array([x['d_contrast'] for x in res]); dr=np.array([x['d_rgb_mean_abs'] for x in res])
summ={'n_shots':len(res),'d_luma_mean':round(float(dl.mean()),4),'d_luma_mean_abs':round(float(np.abs(dl).mean()),4),'d_luma_max_abs':round(float(np.abs(dl).max()),4),
 'd_sat_mean':round(float(ds.mean()),4),'d_sat_mean_abs':round(float(np.abs(ds).mean()),4),'d_contrast_mean':round(float(dc.mean()),4),'d_rgb_mean_abs_mean':round(float(dr.mean()),2),
 'ref_sat_mean':round(float(np.mean([x['ref']['sat'] for x in res])),4),'out_sat_mean':round(float(np.mean([x['out']['sat'] for x in res])),4)}
print(summ)
json.dump({'summary':summ,'shots':res},open(SP+'light_color.json','w'),indent=1)
