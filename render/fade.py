# Fade the floor shadow to nothing before the frame edge so no box shows on the desktop.
import sys,os,numpy as np
from PIL import Image
src,dst=sys.argv[1:3];os.makedirs(dst,exist_ok=True)
y,x=np.mgrid[0:600,0:480];d=np.minimum.reduce([x,479-x,599-y]).astype('float32')
e=np.clip(d/130,0,1);e=e*e*(3-2*e);e=np.minimum(e,np.clip((y-250)/90,0,1))
for f in sorted(os.listdir(src)):
    a=np.array(Image.open(f'{src}/{f}').convert('RGBA'));A=a[...,3].astype('float32')
    s=np.clip(1-a[...,:3].max(-1)/70.,0,1)*np.clip((250-A)/25,0,1)
    a[...,3]=(A*(1-s*(1-e))).round();a[...,3][a[...,3]<3]=0;Image.fromarray(a).save(f'{dst}/{f}',compress_level=1)
