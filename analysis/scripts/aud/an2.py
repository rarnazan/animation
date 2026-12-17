import json, wave, numpy as np
R='/home/user/tersinem-hendislik/'
w=wave.open('/tmp/claude-0/s/029102691507/scratchpad/mono16k.wav'); sr=w.getframerate()
x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr)
hp=np.fft.irfft(X*((f>180)&(f<3500)),len(x)).astype(np.float32)
low=np.fft.irfft(X*(f<150),len(x)).astype(np.float32)
t=json.load(open(R+'analysis/transcript.json')); segs=t['segments']; words=t['words']
shots=json.load(open(R+'analysis/shots.json'))['shots']
def f0(s,e,sig):
    seg=sig[int(s*sr):int(e*sr)]; N=int(0.04*sr); H=int(0.01*sr); out=[]
    thr=0.5*np.sqrt(np.mean(seg**2))
    for i in range(0,len(seg)-N,H):
        fr=seg[i:i+N]*np.hanning(N)
        if np.sqrt(np.mean(fr**2))<thr: continue
        ac=np.correlate(fr,fr,'full')[N-1:]; ac/=ac[0]+1e-9
        lo,hi=int(sr/350),int(sr/70); k=lo+np.argmax(ac[lo:hi])
        if ac[k]>0.5: out.append(sr/k)
    return np.array(out)
dlg={3:'patron',5:'muhendis',15:'patron',17:'muhendis',24:'patron',25:'muhendis',26:'muhendis',27:'patron',30:'biri',32:'patron'}
# segment 0 contains narration + 'Ya düşerse?' -> split by words
grp={'narr':[],'patron':[],'muhendis':[],'biri':[]}
rows=[]
for i,s in enumerate(segs):
    g=dlg.get(i,'narr'); fa=f0(s['start_s'],s['end_s'],hp)
    rows.append((i,g,round(float(np.median(fa)),1) if len(fa)>3 else None,len(fa),s['text']))
    if i!=0: grp[g].append(fa)
# split seg0
for w_ in words[:8]: print(w_)
for r in rows: print(r)
for g,v in grp.items():
    a=np.concatenate(v); print(g,len(a),'median',round(float(np.median(a)),1),'p25',round(float(np.percentile(a,25)),1),'p75',round(float(np.percentile(a,75)),1))
# per-sentence medians distribution narration
nm=[r[2] for r in rows if r[1]=='narr' and r[2] and r[0]!=0]; dm=[r[2] for r in rows if r[1]!='narr' and r[2]]
print('narr sentence medians',sorted(nm)); print('dlg sentence medians',sorted(dm))
# cuts inside gaps?
FPS=30
gaps=[(segs[i]['end_s'],segs[i+1]['start_s']) for i in range(len(segs)-1)]
for sh in shots[1:]:
    c=sh['start_s']; ing=[g for g in gaps if g[0]-1/FPS-1e-6<=c<=g[1]+1/FPS+1e-6]
    print('cut',sh['start_frame'],c,'in_gap' if ing else 'mid', ing)
# low band envelope tempo
H=int(sr/100); E=np.array([np.sqrt(np.mean(low[i:i+H]**2)) for i in range(0,len(low)-H,H)])
d=np.maximum(np.diff(E),0); d-=d.mean(); ac=np.correlate(d,d,'full')[len(d)-1:]; ac/=ac[0]
lags=np.arange(len(ac))/100.; m=(lags>0.3)&(lags<2.0); k=np.argmax(ac[m]); L=lags[m][k]
print('low-band onset autocorr peak lag',L,'bpm',60/L,'strength',ac[m][k])
top=np.argsort(ac[m])[-6:][::-1]; print([(round(lags[m][j],2),round(ac[m][j],3)) for j in top])
# full-band onset autocorr
Ef=np.array([np.sqrt(np.mean(x[i:i+H]**2)) for i in range(0,len(x)-H,H)])
print('low band rms dbfs overall',20*np.log10(np.sqrt(np.mean(low**2))),'full',20*np.log10(np.sqrt(np.mean(x**2))))
# tail 53.5-55.0 spectrum peaks
seg=x[int(53.6*sr):int(55.0*sr)]; S=np.abs(np.fft.rfft(seg*np.hanning(len(seg)))); ff=np.fft.rfftfreq(len(seg),1/sr)
idx=np.argsort(S)[-12:][::-1]; print('tail peaks',sorted(set(int(ff[i]) for i in idx)))
# low-band level per second
print('low per sec dBFS',[round(20*np.log10(np.sqrt(np.mean(low[i*sr:(i+1)*sr]**2))+1e-9),1) for i in range(int(len(low)/sr))])
