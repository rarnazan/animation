#!/usr/bin/env python3
"""Altyazı pop eğrisi: y 0.64-0.75 bandında beyaz (min RGB>235) piksellerin x-yayılımı (genişlik) ve yüksekliği.
Kelime değişim kareleri: genişlik/piksel sayısı sıçramaları; her değişim için sonraki 8 karede genişliğin nihai değere oranı.
usage cappop.py -> JSON"""
import json,numpy as np
from PIL import Image
D='/tmp/claude-0/s/029102691507/scratchpad/mot/f/'
rows=[]
for f in range(0,1610):
    im=np.asarray(Image.open(D+'%05d.jpg'%f).convert('RGB'))[int(0.64*1280):int(0.75*1280)].astype(int)
    m=im.min(axis=2)>235; ys,xs=np.nonzero(m)
    if len(xs)<80: rows.append((f,0,0,0)); continue
    rows.append((f,float(np.percentile(xs,99.5)-np.percentile(xs,0.5)),float(np.percentile(ys,99.5)-np.percentile(ys,0.5)),len(xs)))
json.dump(rows,open('/tmp/claude-0/s/029102691507/scratchpad/mot/d/caption_bbox.json','w'))
W=json.load(open('/home/user/tersinem-hendislik/analysis/transcript.json'))['words']
R={r[0]:r for r in rows}; curves=[];hcurves=[]
for w in W:
    s=int(round(w['start_s']*30)); e=int(round(w['end_s']*30))
    # değişim karesi: s-4..s+2 içinde piksel sayısı farkı en büyük
    cand=[f for f in range(s-4,s+3) if f-1 in R and f in R]
    if not cand: continue
    c=max(cand,key=lambda f:abs(R[f][3]-R[f-1][3]))
    if c+9 not in R: continue
    fin=np.median([R[c+k][1] for k in (7,8,9)]); finh=np.median([R[c+k][2] for k in (7,8,9)])
    if fin<40: continue
    seq=[R[c+k][1]/fin for k in range(0,10)]; hs=[R[c+k][2]/finh for k in range(0,10)]
    # sonraki kelime 10 kare içinde başlıyorsa atla
    if any(abs(R[c+k][3]-R[c+k-1][3])>0.35*R[c+9][3] for k in range(5,10)): continue
    curves.append(seq); hcurves.append(hs)
C=np.array(curves); Hc=np.array(hcurves)
print(json.dumps({'n_words':len(C),'median_width_ratio_by_frame':[round(float(v),3) for v in np.median(C,0)],
 'p25':[round(float(v),3) for v in np.percentile(C,25,0)],'p75':[round(float(v),3) for v in np.percentile(C,75,0)],
 'median_height_ratio_by_frame':[round(float(v),3) for v in np.median(Hc,0)]},indent=1))
