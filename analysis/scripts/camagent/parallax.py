import sys,json,numpy as np
sys.path.insert(0,'/home/user/tersinem-hendislik/tools')
from _common import read_gray_frames
from PIL import Image
R='/home/user/tersinem-hendislik/'
W=240
fr,_=read_gray_frames(R+'input/reference.mp4',width=W); fr=fr.astype(np.float32)/255.; H=fr.shape[1]
cx,cy=W/2,H/2
def warp(img,s):
    return np.asarray(Image.fromarray(img).transform((W,H),Image.AFFINE,(1/s,0,cx-cx/s+.5,0,1/s,cy-cy/s+.5),resample=Image.BILINEAR),dtype=np.float32)
def pc(a,b,win):
    A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win)
    Rr=A*np.conj(B);Rr/=np.abs(Rr)+1e-9;r=np.fft.ifft2(Rr).real;return r.max()
def est(i,j,y0,y1):
    h=y1-y0;win=np.outer(np.hanning(h),np.hanning(W))
    best=(0,0)
    for s in np.arange(0.95,1.2,0.002):
        a=warp(fr[i],s)[y0:y1];b=warp(fr[j],1.0)[y0:y1]
        p=pc(b,a,win)
        if p>best[1]:best=(s,p)
    return best
shots={x['id']:x for x in json.load(open(R+'analysis/shots.json'))['shots']}
for sid in sys.argv[1:]:
    a=shots[sid]['start_frame']+1;b=shots[sid]['end_frame']-1
    top=est(a,b,0,int(H*.30)); mid=est(a,b,int(H*.35),int(H*.70)); low=est(a,b,int(H*.75),H)
    print(sid,'top0-30',[round(float(v),3) for v in top],'mid35-70',[round(float(v),3) for v in mid],'low75-100',[round(float(v),3) for v in low],flush=True)
