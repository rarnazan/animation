import sys, json, numpy as np
sys.path.insert(0, '/home/user/tersinem-hendislik/tools')
from _common import read_gray_frames
from PIL import Image
R='/home/user/tersinem-hendislik/'
W=240
fr,vi=read_gray_frames(R+'input/reference.mp4',width=W)
fr=fr.astype(np.float32)/255.
H=fr.shape[1]
win=np.outer(np.hanning(H),np.hanning(W)).astype(np.float32)
cx,cy=W/2,H/2
def warp(img,s):
    im=Image.fromarray(img)
    # out(x)=in((x-cx)/s+cx)
    o=0.5  # half-pixel offset so every candidate (incl. s=1) gets identical resampling blur
    return np.asarray(im.transform((W,H),Image.AFFINE,(1/s,0,cx-cx/s+o,0,1/s,cy-cy/s+o),resample=Image.BILINEAR),dtype=np.float32)
def pc(a,b):
    A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win)
    Rr=A*np.conj(B);Rr/=np.abs(Rr)+1e-9
    r=np.fft.ifft2(Rr).real
    y,x=np.unravel_index(r.argmax(),r.shape)
    pk=r[y,x]
    def sub(v,vm,vp):
        d=vm-2*v+vp
        return 0 if d==0 else 0.5*(vm-vp)/d
    dx=sub(pk,r[y,(x-1)%W],r[y,(x+1)%W]);dy=sub(pk,r[(y-1)%H,x],r[(y+1)%H,x])
    if y>H//2:y-=H
    if x>W//2:x-=W
    return x+dx,y+dy,pk
def est(i,j,lo,hi,st):
    # returns scale s such that frame j ~ frame i scaled by s about center then shifted (tx,ty)
    best=None
    for s in np.arange(lo,hi+1e-9,st):
        a=warp(fr[i],s)
        tx,ty,pk=pc(warp(fr[j],1.0),a)
        if best is None or pk>best[3]: best=(s,tx,ty,pk)
    return best
shots=json.load(open(R+'analysis/shots.json'))['shots']
out=[]
STEP=6
for sh in shots:
    a,b=sh['start_frame']+1,sh['end_frame']-1
    direct=est(a,b,0.8,1.25,0.005)
    # refine
    direct=est(a,b,direct[0]-0.005,direct[0]+0.005,0.001)
    chain=[]
    for k in (1,2,3):
        q=a+round(k*(b-a)/4)
        r=est(a,q,0.85,1.25,0.005); r=est(a,q,r[0]-0.005,r[0]+0.005,0.001)
        chain.append({'frame':q,'frac':k/4,'scale':round(float(r[0]),4),'dx':round(float(r[1]),2),'dy':round(float(r[2]),2),'peak':round(float(r[3]),3)})
    chain.append({'frame':b,'frac':1.0,'scale':round(float(direct[0]),4),'dx':round(float(direct[1]),2),'dy':round(float(direct[2]),2),'peak':round(float(direct[3]),3)})
    out.append({'id':sh['id'],'a':a,'b':b,'direct':{'scale':round(float(direct[0]),4),'dx':round(float(direct[1]),2),'dy':round(float(direct[2]),2),'peak':round(float(direct[3]),3)},
        'curve':chain})
    print(sh['id'],[(c['scale'],c['dx'],c['dy'],c['peak']) for c in chain],flush=True)
json.dump({'analysis_width':W,'analysis_height':H,'step':STEP,'method':'grid-search center-scale + phase correlation peak (Fourier); scale>1 = content grows (push-in/zoom-in)','shots':out},open('/tmp/claude-0/s/029102691507/scratchpad/camagent/cam_motion.json','w'),indent=1)
