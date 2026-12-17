import json, wave, numpy as np
R='/home/user/tersinem-hendislik/'
w=wave.open('/tmp/claude-0/s/029102691507/scratchpad/mono16k.wav'); sr=w.getframerate()
x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
t=json.load(open(R+'analysis/transcript.json')); segs=t['segments']; words=t['words']
shots=json.load(open(R+'analysis/shots.json'))['shots']
a=json.load(open(R+'analysis/audio_analysis.json')); onsets=a['onsets']; env=np.array(a['envelope_db_per_frame'])
me=json.load(open(R+'analysis/motion_energy.json')); peaks=me['peaks']
FPS=30
def f0track(s,e):
    seg=x[int(s*sr):int(e*sr)]; N=int(0.04*sr); H=int(0.01*sr); out=[]
    for i in range(0,len(seg)-N,H):
        fr=seg[i:i+N]*np.hanning(N)
        if np.sqrt(np.mean(fr**2))<0.02: continue
        ac=np.correlate(fr,fr,'full')[N-1:]; ac/=ac[0]+1e-9
        lo,hi=int(sr/400),int(sr/70)
        k=lo+np.argmax(ac[lo:hi])
        if ac[k]>0.45: out.append(sr/k)
    return np.array(out)
def centroid(s,e):
    seg=x[int(s*sr):int(e*sr)]
    S=np.abs(np.fft.rfft(seg*np.hanning(len(seg)))); f=np.fft.rfftfreq(len(seg),1/sr)
    return float((S*f).sum()/S.sum())
res={}
# sentence rates
rows=[]
for s in segs:
    ws=[w_ for w_ in words if w_['start_s']>=s['start_s']-0.01 and w_['start_s']<s['end_s']-0.01]
    d=s['end_s']-s['start_s']; n=len(ws)
    syl=sum(sum(c in 'aeıioöuüAEIİOÖUÜ' for c in w_['word']) for w_ in ws)
    f=f0track(s['start_s'],s['end_s'])
    rows.append(dict(start=s['start_s'],end=s['end_s'],text=s['text'],n_words=n,dur=round(d,2),wpm=round(n/d*60,1),syl_per_s=round(syl/d,2),
       f0_med=round(float(np.median(f)),1) if len(f)>5 else None, f0_p10=round(float(np.percentile(f,10)),1) if len(f)>5 else None,f0_p90=round(float(np.percentile(f,90)),1) if len(f)>5 else None,
       voiced_frames=len(f),centroid=round(centroid(s['start_s'],s['end_s'])),
       env_mean_db=round(float(np.mean(env[int(s['start_s']*FPS):int(s['end_s']*FPS)+1])),1)))
res['sentences']=rows
gaps=[round(segs[i+1]['start_s']-segs[i]['end_s'],2) for i in range(len(segs)-1)]
res['gaps']=gaps
wg=[round(words[i+1]['start_s']-words[i]['end_s'],2) for i in range(len(words)-1)]
res['word_gap_stats']=dict(n=len(wg),zero=sum(g<=0.001 for g in wg),gt0_1=sum(g>0.1 for g in wg),max=max(wg))
# gap energy (non-speech intervals) : env dB in gaps
gapE=[]
for i in range(len(segs)-1):
    s,e=segs[i]['end_s'],segs[i+1]['start_s']
    if e-s>=0.1:
        fs,fe=int(round(s*FPS))+1,int(round(e*FPS))
        if fe>fs: gapE.append(dict(s=s,e=e,min_db=float(env[fs:fe].min()),mean_db=round(float(env[fs:fe].mean()),1)))
res['gap_energy']=gapE
# tail after last word
last=words[-1]['end_s']; res['tail']=dict(last_word_end=last,env_tail_mean=round(float(env[int(last*FPS)+2:].mean()),1),env_tail=env[int(last*FPS):].tolist())
# spectral analysis of quietest gaps: tonal content? compute spectrum of concatenated gaps vs speech
def spec(intervals):
    acc=None
    for s,e in intervals:
        seg=x[int(s*sr):int(e*sr)]
        if len(seg)<2048: continue
        for i in range(0,len(seg)-2048,1024):
            S=np.abs(np.fft.rfft(seg[i:i+2048]*np.hanning(2048)))**2
            acc=S if acc is None else acc+S
    return acc
gi=[(g['s']+0.03,g['e']-0.03) for g in gapE if g['e']-g['s']>0.2]
Sg=spec(gi); f=np.fft.rfftfreq(2048,1/sr)
if Sg is not None:
    db=10*np.log10(Sg/Sg.sum()+1e-12)
    bands=[(0,150),(150,500),(500,2000),(2000,4000),(4000,8000)]
    res['gap_band_energy_pct']={f'{a_}-{b}':round(float(Sg[(f>=a_)&(f<b)].sum()/Sg.sum()*100),1) for a_,b in bands}
    # peak sharpness: tonal peaks
    res['gap_top_freqs']=[round(float(f[i])) for i in np.argsort(Sg)[-8:][::-1]]
# RMS dBFS of gaps from waveform
res['gap_rms_dbfs']=[round(20*np.log10(np.sqrt(np.mean(x[int(s*sr):int(e*sr)]**2))+1e-9),1) for s,e in gi]
res['speech_rms_dbfs']=round(20*np.log10(np.sqrt(np.mean(np.concatenate([x[int(s['start_s']*sr):int(s['end_s']*sr)] for s in segs])**2))),1)
# onset coincidences
cuts=[s['start_frame'] for s in shots[1:]]
wstarts=[w_['start_frame'] for w_ in words]
pk=[p['frame'] for p in peaks]
oc=[]
for o in onsets:
    fr=o['frame']
    dc=min(cuts,key=lambda c:abs(c-fr)); dw=min(wstarts,key=lambda c:abs(c-fr)); dp=min(pk,key=lambda c:abs(c-fr))
    oc.append(dict(frame=fr,t=o['time_s'],db=o['db'],cut=dc if abs(dc-fr)<=2 else None,d_cut=fr-dc,word=abs(dw-fr)<=2,d_word=fr-dw,motion_peak=abs(dp-fr)<=2))
res['onset_coinc']=oc
res['counts']=dict(onsets=len(oc),with_cut=sum(o['cut'] is not None for o in oc),with_word=sum(o['word'] for o in oc),with_motion=sum(o['motion_peak'] for o in oc),with_cut_not_word=sum(o['cut'] is not None and not o['word'] for o in oc),neither=sum(o['cut'] is None and not o['word'] for o in oc))
# cuts vs word starts and sentence starts
sstarts=[int(round(s['start_s']*FPS)) for s in segs]
res['cuts_vs_sentence']=[dict(cut=c,d_sent=c-min(sstarts,key=lambda z:abs(z-c)),d_word=c-min(wstarts,key=lambda z:abs(z-c))) for c in cuts]
# chance baseline: fraction of frames within +-2 of a word start
fr_all=np.arange(len(env)); near=np.array([min(abs(f_-np.array(wstarts))) <=2 for f_ in fr_all])
res['chance_word_pm2']=round(float(near.mean()),3)
nearc=np.array([min(abs(f_-np.array(cuts))) <=2 for f_ in fr_all]); res['chance_cut_pm2']=round(float(nearc.mean()),3)
json.dump(res,open('/tmp/claude-0/s/029102691507/scratchpad/aud/res.json','w'),ensure_ascii=False,indent=1,default=float)
for r in rows: print(r['start'],r['end'],r['wpm'],r['syl_per_s'],r['f0_med'],r['f0_p10'],r['f0_p90'],r['centroid'],r['env_mean_db'],r['text'])
for k in ['gaps','word_gap_stats','gap_energy','gap_band_energy_pct','gap_top_freqs','gap_rms_dbfs','speech_rms_dbfs','counts','chance_word_pm2','chance_cut_pm2','cuts_vs_sentence']: print(k,res.get(k))
print('tail',{k:v for k,v in res['tail'].items()})
for o in oc: print(o)
