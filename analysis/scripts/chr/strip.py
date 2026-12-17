import sys
from PIL import Image
out=sys.argv[1]; fr=[int(x) for x in sys.argv[2:]]
W,H=180,320
S=Image.new('RGB',(W*len(fr),H))
for i,n in enumerate(fr):
    n=n-n%3
    im=Image.open(f'/home/user/tersinem-hendislik/analysis/frames/all/f_{n:06d}.png').resize((W,H)); S.paste(im,(i*W,0))
S.save(out)
