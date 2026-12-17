"""Altyazı kelime-kare zamanlaması: referans vs render. capscan.py yöntemi (60,800,600x160 kırpma, beyaz maske min>225, kare-kare XOR);
onset = XOR patlamasının ilk karesi (önceki kare XOR<0.01). Referans capscan.json'dan (analysis/scripts/sh/capscan.py çıktısı), render burada aynı yöntemle."""
import subprocess, json, numpy as np
R='/home/user/tersinem-hendislik/'; SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
W,H=600,160; X,Y=60,800
def scan(v):
    cmd=['ffmpeg','-loglevel','error','-i',R+v,'-vf',f'crop={W}:{H}:{X}:{Y}','-f','rawvideo','-pix_fmt','rgb24','-']
    p=subprocess.run(cmd,capture_output=True); a=np.frombuffer(p.stdout,np.uint8).reshape(-1,H,W,3)
    m=(a.min(axis=3)>225); xor=np.zeros(len(m)); xor[1:]=(m[1:]^m[:-1]).mean(axis=(1,2))
    cols=[ (np.where(mm.sum(0)>2)[0]) for mm in m]; wid=np.array([ (c[-1]-c[0]) if len(c) else 0 for c in cols]); scan.wid=wid
    return xor,m.sum(axis=(1,2))
xr=np.array([r[1] for r in json.load(open(R+'analysis/scripts/sh/capscan.json'))]); cr=np.array([r[4] for r in json.load(open(R+'analysis/scripts/sh/capscan.json'))])
xo,co=scan('output/render_silent.mp4'); wo=scan.wid.copy()
# referansı yeniden hesaplamadan önce yöntem tutarlılığı: capscan.json ile ffmpeg kırpmayı kendimiz de hesaplayalım (doğrulama)
xr2,cr2=scan('input/reference.mp4'); wr=scan.wid.copy()
print('capscan.json vs yeniden hesap, max|dxor|',float(np.abs(xr-xr2).max()))
def onsets(x,th=0.02,quiet=0.01):
    o=[]
    for n in range(1,len(x)):
        if x[n]>th and x[n-1]<quiet: o.append(n)
    return o
orf=onsets(xr2); oou=onsets(xo)
print(len(orf),len(oou))
# eşleştirme: en yakın, |fark|<=4
pairs=[];used=set()
for f in orf:
    c=[(abs(f-g),g) for g in oou if g not in used and abs(f-g)<=4]
    if c: d,g=min(c); used.add(g); pairs.append((f,g,g-f))
offs=np.array([p[2] for p in pairs])
words=json.load(open(R+'reconstruction/scenes/params.json'))['captions']['track']
res={'n_ref_onsets':len(orf),'n_out_onsets':len(oou),'n_matched_pm4':len(pairs),
 'offset_frames_out_minus_ref':{'median':float(np.median(offs)),'mean':round(float(offs.mean()),2),'p90_abs':float(np.percentile(np.abs(offs),90)),'max_abs':int(np.abs(offs).max()),
   'hist':{int(k):int((offs==k).sum()) for k in sorted(set(offs.tolist()))}},
 'n_words_track':len(words),'ref_only_onsets':[f for f in orf if f not in [p[0] for p in pairs]][:40],'out_only_onsets':[g for g in oou if g not in used][:40],
 'caption_width_px_median_ref':None}
# kelime/render hizası: track başlangıç karelerine karşı (render kelimeyi track'e kilitler)
trk=np.array([w[1] for w in words]); 
def offs_to_track(on):
    return [int(min(on,key=lambda g:abs(g-s))-s) if on else None for s in trk]
ot=np.array(offs_to_track(oou)); rt=np.array(offs_to_track(orf))
res['render_onset_minus_track_start']={'median':float(np.median(ot)),'hist_top':{int(k):int((ot==k).sum()) for k in sorted(set(ot.tolist()))}}
res['ref_onset_minus_track_start']={'median':float(np.median(rt)),'hist_top':{int(k):int((rt==k).sum()) for k in sorted(set(rt.tolist()))}}
# eşleşen karelerde beyaz piksel sayısı oranı (yazı boyutu proxy): kelime başı +6 karede ortalama
rat=[]
for f,g,_ in pairs:
    a=cr2[f+6:f+9].mean(); b=co[g+6:g+9].mean()
    if a>300 and b>300: rat.append(b/a)
res['white_pixel_ratio_out_over_ref_median']=round(float(np.median(rat)),3); res['white_pixel_ratio_p25_p75']=[round(float(np.percentile(rat,25)),3),round(float(np.percentile(rat,75)),3)]
wrat=[wo[g+8]/wr[f+8] for f,g,_ in pairs if 60<wr[f+8]<520 and 60<wo[g+8]<520]
res['text_width_ratio_out_over_ref_median']=round(float(np.median(wrat)),3); res['text_width_ratio_p25_p75']=[round(float(np.percentile(wrat,25)),3),round(float(np.percentile(wrat,75)),3)]; res['n_width_pairs']=len(wrat)
print(json.dumps(res,indent=1))
json.dump({'summary':res,'pairs':pairs,'ref_onsets':orf,'out_onsets':oou},open(SP+'cap_compare.json','w'))
