import sys,os
from PIL import Image,ImageDraw
src='/home/user/tersinem-hendislik/analysis/frames/all'
def grid(frames,out,cols=6,w=180):
    ims=[]
    for f in frames:
        f=f-f%3
        im=Image.open(f'{src}/f_{f:06d}.png').resize((w,int(w*16/9)))
        d=ImageDraw.Draw(im); d.rectangle([0,0,60,14],fill='black'); d.text((2,1),str(f),fill='yellow')
        ims.append(im)
    rows=(len(ims)+cols-1)//cols
    G=Image.new('RGB',(cols*w,rows*ims[0].height))
    for i,im in enumerate(ims): G.paste(im,((i%cols)*w,(i//cols)*im.height))
    G.save(out)
if __name__=="__main__":
  a,b,n,out=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
  step=(b-a)/(n-1)
  grid([int(a+i*step) for i in range(n)],out)
