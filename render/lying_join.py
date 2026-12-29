"""lying_join.py FLOP_SIT FLOP_LIE LOOP OUT  Writes OUT/lie (42 frames, sitting to lying) and OUT/play (120-frame loop), 640x600, 24 fps.
The usual 480x600 frame is x 80..560 of these. Getting up is lie backwards."""
import sys,os,numpy as np
from PIL import Image
sit,lie,loop,dst=sys.argv[1:5];os.makedirs(dst,exist_ok=True)
rd=lambda d,i:np.array(Image.open(f'{d}/{i:03d}.png').convert('RGBA')).astype('float32')[20:620]
def mix(a,b,t): # cross-fade with premultiplied alpha
    A=a[...,3:]*(1-t)+b[...,3:]*t;return np.concatenate([(a[...,:3]*a[...,3:]*(1-t)+b[...,:3]*b[...,3:]*t)/np.maximum(A,1e-3),A],-1)
SW={19:0,20:.4,21:.8} # both bodies overlap for two quick frames
def out(name,fr):
    os.makedirs(f'{dst}/{name}',exist_ok=True)
    for i,a in enumerate(fr): Image.fromarray(a.round().clip(0,255).astype('uint8')).save(f'{dst}/{name}/{i:03d}.png')
out('lie',[rd(sit,i) if i<19 else rd(lie,i) if i>21 else mix(rd(sit,i),rd(lie,i),SW[i]) for i in range(42)])
out('play',[rd(loop,i) for i in range(120)])
