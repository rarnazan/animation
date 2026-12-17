"""Top salınımı (SHOT-013..015, kare 710-897): altın küre maskesi x-ağırlık merkezi, render vs referans.
Ortak periyotlu sinüs uyumu (shot başına c, a, b). Çıktı: scratchpad/osc_compare.json"""
import json, numpy as np
R='/home/user/tersinem-hendislik/'; SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
ref=np.load(SP+'ref_180.npy'); out=np.load(SP+'out_180.npy')
def gold_x(v):
    f=v.astype(np.float32)/255; r,g,b=f[...,0],f[...,1],f[...,2]
    mx=f.max(-1); mn=f.min(-1); s=(mx-mn)/np.maximum(mx,1e-6)
    m=(r>=g)&(g>b*1.15)&(s>0.45)&(mx>0.35)&((g/np.maximum(r,1e-6))>0.5)&((g/np.maximum(r,1e-6))<0.95)
    m[int(0.62*m.shape[0]):]=False   # alt kısım (zemin yazıları, sarı kasklar vs.)
    xs=np.where(m.sum(0)>0)[0]
    if m.sum()<200: return np.nan,m.sum()
    cols=np.arange(m.shape[1]); cx=(m.sum(0)*cols).sum()/m.sum()
    return cx/m.shape[1],int(m.sum())
shots={'SHOT-013':(711,775),'SHOT-014':(778,828),'SHOT-015':(831,897)}
ser={}
for nm,v in (('ref',ref),('out',out)):
    for k,(a,b) in shots.items():
        ser[(nm,k)]=np.array([gold_x(v[f])[0] for f in range(a,b+1)]); 
dna=json.load(open(R+'analysis/scripts/mot/data/s13_ball.json'))
# DNA ball_x ile korelasyon (referans maske doğrulaması)
dx=np.array([s['ball_x'] for s in dna if 711<=s['frame']<=775])
chk=float(np.corrcoef(dx[~np.isnan(ser[('ref','SHOT-013')])],ser[('ref','SHOT-013')][~np.isnan(ser[('ref','SHOT-013')])])[0,1])
print('DNA ball_x vs maske(ref) corr SHOT-013:',round(chk,3))
def fit(nm):
    best=None
    for P in np.arange(60,121,0.25):
        w=2*np.pi/P; sse=0; par={}
        for k,(a,b) in shots.items():
            y=ser[(nm,k)]; t=np.arange(a,b+1,dtype=float); ok=~np.isnan(y)
            M=np.stack([np.ones(ok.sum()),np.cos(w*t[ok]),np.sin(w*t[ok])],1)
            c,_,_,_=np.linalg.lstsq(M,y[ok],rcond=None); sse+=((M@c-y[ok])**2).sum(); par[k]=c
        if best is None or sse<best[0]: best=(sse,P,par)
    sse,P,par=best; w=2*np.pi/P; res={'period_frames':float(P),'period_s':round(P/30,3),'shots':{}}
    ntot=sum(len(v) for kk,v in ser.items() if kk[0]==nm)
    res['rmse']=round(float(np.sqrt(sse/ntot)),5)
    for k,c in par.items():
        A=float(np.hypot(c[1],c[2])); ph=np.arctan2(c[2],c[1]); t0=(ph/w)%P  # cos(w(t-t0)) tepe
        a,b=shots[k]; pk=[round(float(t0+n*P),1) for n in range(0,10) if a-1<=t0+n*P<=b+1]
        # r2
        y=ser[(nm,k)]; t=np.arange(a,b+1,dtype=float); ok=~np.isnan(y)
        M=np.stack([np.ones(ok.sum()),np.cos(w*t[ok]),np.sin(w*t[ok])],1); r=y[ok]-M@c
        res['shots'][k]={'amp_frame_w':round(A,4),'center':round(float(c[0]),4),'first_peak_mod_P':round(float(t0),1),'peaks_in_shot':pk,'r2':round(float(1-r.var()/max(y[ok].var(),1e-9)),3),'n_valid':int(ok.sum())}
    return res
fr=fit('ref'); fo=fit('out')
# çapraz korelasyon (detrend): shot başına, gecikme taraması
cc={}
for k in shots:
    a=ser[('ref',k)]; b=ser[('out',k)]; ok=~np.isnan(a)&~np.isnan(b)
    aa=a[ok]-a[ok].mean(); bb=b[ok]-b[ok].mean()
    cc[k]=round(float(np.corrcoef(aa,bb)[0,1]),3) if aa.std()>0 and bb.std()>0 else None
ex={'ref_fit':fr,'out_fit':fo,'detrended_corr_ref_vs_out':cc,'dna_mask_check_corr':round(chk,3),'dna_period_frames':88.4,'dna_extrema':[716.3,758.5,800.7,846.7,893.1]}
print(json.dumps(ex,indent=1))
json.dump(ex,open(SP+'osc_compare.json','w'),indent=1)
json.dump({k[0]+'_'+k[1]:[None if np.isnan(x) else round(float(x),4) for x in v] for k,v in ser.items()},open(SP+'osc_series.json','w'))
