#!/usr/bin/env python3
"""Lip-sync + idle analizi: mouth_dark ile ses RMS (kare başına) arasında gecikmeli Pearson korelasyonu,
kelime içi/dışı ağız açıklığı, kareler arası ağız değişim istatistiği, kafa konumu (lineer trend = dolly çıkarılmış) artık salınımı.
usage lipsync.py d/sXX_mouth.json [...]"""
import sys,json,numpy as np
rms=np.array(json.load(open('/tmp/claude-0/s/029102691507/scratchpad/mot/d/audio_rms_per_frame.json')))
W=json.load(open('/home/user/tersinem-hendislik/analysis/transcript.json'))['words']
res={}
for fn in sys.argv[1:]:
    d=[r for r in json.load(open(fn)) if 'mouth_dark' in r]
    fr=np.array([r['frame'] for r in d]); m=np.array([r['mouth_dark'] for r in d])
    a=rms[fr]
    lags={}
    for L in range(-6,7):  # L>0: ağız sesi L kare sonra takip eder
        idx=fr-L; ok=(idx>=0)&(idx<len(rms))
        lags[L]=float(np.corrcoef(m[ok],rms[idx[ok]])[0,1])
    bestL=max(lags,key=lags.get)
    inword=np.array([any(w['start_s']*30<=f<w['end_s']*30 for w in W) for f in fr])
    dm=np.abs(np.diff(m)); still=(dm<0.01).mean()
    # açık/kapalı ikili: eşik = medyan + 0.5*std
    thr=np.percentile(m,25)+0.06; op=m>thr
    runs=[]; c=1
    for i in range(1,len(op)):
        if op[i]==op[i-1]: c+=1
        else: runs.append(c); c=1
    runs.append(c)
    out={'frames':[int(fr[0]),int(fr[-1])],'n':len(fr),'lag_corr':{str(k):round(v,3) for k,v in lags.items()},
         'best_lag_frames':int(bestL),'best_corr':round(lags[bestL],3),
         'mouth_mean_in_word':round(float(m[inword].mean()),4) if inword.any() else None,
         'mouth_mean_out_word':round(float(m[~inword].mean()),4) if (~inword).any() else None,
         'frac_in_word':round(float(inword.mean()),3),
         'frac_frames_mouth_unchanged':round(float(still),3),'mouth_open_threshold':round(float(thr),3),
         'open_closed_run_median_frames':float(np.median(runs)),'open_closed_run_mean_frames':round(float(np.mean(runs)),2),
         'mouth_changes_per_s':round(30*(len(runs)-1)/len(fr),2)}
    for k in ['head_x','head_y']:
        v=np.array([r[k] for r in d]); t=fr-fr[0]; c=np.polyfit(t,v,1); res_=v-np.polyval(c,t)
        hw=np.median([r['head_w'] for r in d])
        out[k+'_trend_per_s']=round(float(c[0]*30),5)
        out[k+'_resid_std_headwidths']=round(float(res_.std()/hw),4)
        F=np.abs(np.fft.rfft(res_*np.hanning(len(res_)))); fq=np.fft.rfftfreq(len(res_),1/30)
        if len(F)>2: out[k+'_resid_peak_hz']=round(float(fq[1:][F[1:].argmax()]),2)
    res[fn.split('/')[-1]]=out
print(json.dumps(res,indent=1))
