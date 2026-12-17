"""Karakter oranları: render ve referans karelerinden kafa/gövde/bacak ölçümü (renk segmentasyonu), HU = kafa dış genişliği (blob genişliği + kontur).
usage: char_ratio.py  -> scratchpad/char_ratio.json. Kareler scratchpad/val/f/{o,r}<kare>.png (ffmpeg ile çıkarıldı)."""
import numpy as np, json, sys
from PIL import Image
from collections import deque
SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
FACE=np.array([254,250,234])
def blobs(mask,minarea):
    H,W=mask.shape; lab=np.zeros((H,W),np.int32); out=[]; k=0
    ys,xs=np.nonzero(mask)
    for y0,x0 in zip(ys,xs):
        if lab[y0,x0]: continue
        k+=1; q=deque([(y0,x0)]); lab[y0,x0]=k; pts=[]
        while q:
            y,x=q.popleft(); pts.append((y,x))
            for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                yy,xx=y+dy,x+dx
                if 0<=yy<H and 0<=xx<W and mask[yy,xx] and not lab[yy,xx]: lab[yy,xx]=k; q.append((yy,xx))
        if len(pts)>=minarea:
            p=np.array(pts); out.append((len(pts),p[:,1].min(),p[:,0].min(),p[:,1].max(),p[:,0].max()))
    return out
def analyse(path,role_colors):
    im=np.asarray(Image.open(path).convert('RGB')).astype(int); H,W,_=im.shape
    s=2; sm=im[::s,::s]
    face=(np.abs(sm-FACE).max(-1)<14)
    # delik/ifade: kapanış
    res=[]
    for (a,x0,y0,x1,y1) in blobs(face,700):
        w=(x1-x0+1)*s; h=(y1-y0+1)*s
        if w<60: continue
        cx=(x0+x1)/2*s; cy=(y0+y1)/2*s
        HU=w+12  # kontur
        res.append({'head_box':[int(x0*s),int(y0*s),int(x1*s),int(y1*s)],'head_w_px':int(w),'head_h_px':int(h),'aspect_h_over_w':round(h/w,3),'head_w_frac_W':round(w/W,3),'cx':cx,'bottom':(y1+1)*s})
    return im,res
def body_meas(im,h,colors):
    H,W,_=im.shape; HU=h['head_w_px']+12; cx=h['cx']; yb=int(h['bottom'])
    x0,x1=int(max(0,cx-1.3*HU)),int(min(W,cx+1.3*HU))
    region=im[yb-int(0.1*HU):min(H,yb+int(2.6*HU)),x0:x1]
    best=None
    for c in colors:
        m=(np.abs(region-np.array(c)).max(-1)<45)
        if best is None or m.sum()>best[0].sum(): best=(m,c)
    m=best[0]
    if m.sum()<500: return None
    rows=np.where(m.sum(1)>0.25*HU)[0]
    if len(rows)==0: return None
    ys=rows; bw=np.where(m.sum(0)>0.15*HU)[0]
    body_w=(bw.max()-bw.min()+1)/HU
    body_top=ys.min()-int(0.1*HU)+yb; body_bot=ys.max()+yb-int(0.1*HU)
    chin=h['bottom']
    # ayak: gövde altının altında, x bandında en alçak siyah
    band=im[body_bot:min(H,body_bot+int(2.0*HU)),int(cx-0.9*HU):int(cx+0.9*HU)]
    blk=(band.max(-1)<40)
    lowrows=np.where(blk.sum(1)>0)[0]
    foot=(body_bot+lowrows.max()) if len(lowrows) else None
    clipped = foot is not None and foot>=H-12
    return {'body_w_HU':round(float(body_w),3),'body_visible_h_HU':round((body_bot-chin)/HU,3),'chin_to_body_bottom_px':int(body_bot-chin),
            'chin_to_feet_HU':None if foot is None else round((foot-chin)/HU,3),'feet_clipped_by_frame':bool(clipped),'leg_len_HU':None if foot is None else round((foot-body_bot)/HU,3)}
PAT=[(172,77,233),(150,31,229)]; ENG=[(87,178,249),(40,135,235)]
jobs=[('f40',PAT),('f460',PAT),('f1190',PAT),('f1340',PAT),('f800',PAT),('f250',PAT)]
out={}
for f,cols in jobs:
    n=f[1:]
    for tag,pre in (('out','o'),('ref','r')):
        try: im,hs=analyse(SP+f'f/{pre}{n}.png',cols)
        except FileNotFoundError: continue
        rows=[]
        for h in hs:
            bm=body_meas(im,h,PAT+ENG) if h['head_w_px']>80 else None
            rows.append({**{k:v for k,v in h.items() if k not in ('cx','bottom')},'body':bm})
        out[f'{f}_{tag}']=rows
        print(f,tag,json.dumps(rows))
json.dump(out,open(SP+'char_ratio.json','w'),indent=1)
