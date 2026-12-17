"""Olay sırası/zamanı: 'yeşil yüz' (#afdc78) piksel oranı eğrisi, kare 430-504 (SHOT-007..009) ve 1260-1304 (SHOT-022); ilk kare eşiği render vs ref."""
import json, numpy as np
SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
ref=np.load(SP+'ref_180.npy').astype(int); out=np.load(SP+'out_180.npy').astype(int)
G=np.array([175,220,120])
def frac(v,f):
    return float((np.abs(v[f]-G).max(-1)<28).mean())
res={}
for nm,(a,b) in {'SHOT-009':(432,503),'SHOT-022':(1260,1304)}.items():
    fr_=np.array([frac(ref,f) for f in range(a,b+1)]); fo=np.array([frac(out,f) for f in range(a,b+1)])
    th=0.003
    r1=next((a+i for i,x in enumerate(fr_) if x>th),None); o1=next((a+i for i,x in enumerate(fo) if x>th),None)
    res[nm]={'threshold_frac':th,'ref_first_frame':r1,'out_first_frame':o1,'ref_max_frac':round(float(fr_.max()),4),'out_max_frac':round(float(fo.max()),4),'ref_mean_frac':round(float(fr_.mean()),4),'out_mean_frac':round(float(fo.mean()),4)}
print(json.dumps(res,indent=1)); json.dump(res,open(SP+'event_order.json','w'),indent=1)
