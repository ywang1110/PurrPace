# Fade the floor shadow to nothing before the frame edge so no box shows on the desktop.
import sys,os,numpy as np
from PIL import Image
src,dst=sys.argv[1:3];os.makedirs(dst,exist_ok=True)
W=Image.open(f'{src}/{sorted(os.listdir(src))[0]}').width # 480, or 640 for the clips that lie down
start=int(sys.argv[3]) if len(sys.argv)>3 else 0 # side margin of the first frame, so that lie begins with the shadow of the rest pose
y,x=np.mgrid[0:600,0:W];fs=sorted(os.listdir(src))
def edge(m):
    d=np.minimum.reduce([x-m,W-1-m-x,599-y]).astype('float32');e=np.clip(d/130,0,1);e=e*e*(3-2*e)
    return np.minimum(e,np.clip((y-250)/90,0,1))
e=edge(0)
for n,f in enumerate(fs):
    if start: t=min(n/(len(fs)-6),1);e=edge(start*(1-t*t*(3-2*t)))
    a=np.array(Image.open(f'{src}/{f}').convert('RGBA'));A=a[...,3].astype('float32')
    s=np.clip(1-a[...,:3].max(-1)/70.,0,1)*np.clip((250-A)/25,0,1)
    a[...,3]=(A*(1-s*(1-e))).round();a[...,3][a[...,3]<3]=0;Image.fromarray(a).save(f'{dst}/{f}',compress_level=1)
