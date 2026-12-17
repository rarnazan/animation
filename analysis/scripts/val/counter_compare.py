"""SAPMA sayacı eğrisi (kare 700-760): render pikselinden değer çözümü (şablon IoU, render fontu) vs referans (DNA counter_values.json, referans karelerinden okunmuş).
Çıktı: scratchpad/counter_compare.json"""
import json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
R='/home/user/tersinem-hendislik/'; SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
W,H=720,1280
FONT=ImageFont  # placeholder
fp='/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
a,b=710,776
p=subprocess.run(['ffmpeg','-loglevel','error','-i',R+'output/render_silent.mp4','-vf',f'select=between(n\\,{a}\\,{b})','-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True)
fr=np.frombuffer(p.stdout,np.uint8).reshape(-1,H,W,3)
print(fr.shape)
def tmpl(v,px):
    im=Image.new('L',(int(px*8),int(px*2)),0); d=ImageDraw.Draw(im)
    d.text((int(px*4),int(px)),f'{v} CM',font=ImageFont.truetype(fp,int(round(px))),fill=255,anchor='mm')
    m=np.asarray(im)>128; ys,xs=np.where(m); return m[ys.min():ys.max()+1,xs.min():xs.max()+1]
def mask_text(f):
    x=fr[f-a].astype(int); lum=x.sum(-1)/3
    dark=(lum<30)
    sub0=dark[int(0.2*H):int(0.5*H),:]
    ys,xs=np.where(sub0)
    if len(ys)<2000: return None
    # tahta: koyu piksellerin yoğun bbox'ı (satır/sütun >=15 koyu piksel)
    rows=np.where(sub0.sum(1)>150)[0]; cols=np.where(sub0.sum(0)>100)[0]
    y0,y1,x0,x1=rows.min()+int(0.2*H),rows.max()+int(0.2*H),cols.min(),cols.max()
    xb=x[y0+int(0.35*(y1-y0)):y1-4, x0+8:x1-8]  # SAPMA başlığının altı
    m=(xb.max(-1)>150)&(xb[...,2]<110)&(xb[...,0]>150)
    ys,xs=np.where(m)
    if len(ys)<50: return None
    return m[ys.min():ys.max()+1,xs.min():xs.max()+1]
res=[]
for f in range(a,b+1):
    m=mask_text(f)
    if m is None: res.append({'frame':f,'value':None}); continue
    best=(-1,None)
    for v in range(30,101):
        t=tmpl(v,40)
        tt=np.asarray(Image.fromarray(t.astype(np.uint8)*255).resize((m.shape[1],m.shape[0]),Image.BILINEAR))>110
        iou=(tt&m).sum()/max((tt|m).sum(),1)
        if iou>best[0]: best=(iou,v)
    res.append({'frame':f,'value':best[1],'iou':round(float(best[0]),3)})
ref={x['frame']:x for x in json.load(open(R+'analysis/scripts/mot/data/counter_values.json'))}
for r in res: r['ref']=ref[r['frame']]['value'] if r['frame'] in ref else None; r['ref_color']=ref.get(r['frame'],{}).get('color')
# ölçü: eşleşen kare oranı, ort. mutlak fark, 91 eşiği (kırmızıya geçiş) ve 100'e ulaşma karesi
d=[abs(r['value']-r['ref']) for r in res if r['value'] is not None and r['ref'] is not None]
first=lambda key,th: next((r['frame'] for r in res if r[key] is not None and r[key]>=th),None)
sm={'n':len(d),'mean_abs_diff':round(float(np.mean(d)),2),'max_abs_diff':int(max(d)),'exact_match_frames':int(sum(1 for x in d if x==0)),
    'first_frame_ge_91_ref':first('ref',91),'first_frame_ge_91_out':first('value',91),'first_frame_100_ref':first('ref',100),'first_frame_100_out':first('value',100),
    'first_frame_gt34_ref':next((r['frame'] for r in res if r['ref'] and r['ref']>34),None),'first_frame_gt34_out':next((r['frame'] for r in res if r['value'] and r['value']>34),None),
    'mean_iou':round(float(np.mean([r['iou'] for r in res if r.get('iou')])),3)}
print(sm); print([(r['frame'],r['value'],r['ref']) for r in res if 714<=r['frame']<=762][::3])
json.dump({'summary':sm,'frames':res},open(SP+'counter_compare.json','w'))
