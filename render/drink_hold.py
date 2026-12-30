# drink_hold.py DRINK WAG OUT  After drinking the bowl stays while the tail wags, then fades. DRINK: 97 frames, WAG: 48, OUT: 190.
from PIL import Image,ImageDraw
import numpy as np,os,sys
from scipy import ndimage
from scipy.spatial import ConvexHull
dr,wg,out=sys.argv[1:4];L=lambda p:np.array(Image.open(p).convert('RGBA'),float)
pre=lambda a:np.concatenate([a[...,:3]*a[...,3:]/255,a[...,3:]],-1)
def un(a): A=a[...,3:];return np.concatenate([np.where(A>0,a[...,:3]*255/np.maximum(A,1e-3),0),A],-1).round().clip(0,255).astype('uint8')
B=pre(L(f'{dr}/096.png'));W0=pre(L(f'{wg}/000.png'));df=abs(B-W0).max(-1);m=ndimage.gaussian_filter(df,.8)>12;m[:496]=0;m[:,:96]=0;m[:,256:]=0
lb,n=ndimage.label(m);sz=ndimage.sum(m,lb,range(1,n+1));m=np.isin(lb,1+np.where(sz>25)[0]);ys,xs=np.where(m);P_=np.c_[xs,ys];h=P_[ConvexHull(P_).vertices]
im=Image.new('L',(480,600));ImageDraw.Draw(im).polygon([tuple(map(int,p)) for p in h],fill=255);m=ndimage.binary_dilation(np.array(im)>0,iterations=4)
M=ndimage.gaussian_filter(m.astype(float),1.6)[...,None]
os.makedirs(out,exist_ok=True);n=0
def put(a):
    global n
    Image.fromarray(a).save(f'{out}/{n:03d}.png');n+=1
for i in range(96): put(np.array(Image.open(f'{dr}/{i:03d}.png').convert('RGBA')))
rest=W0*(1-M)+B*M
for t in range(12): put(un(rest))
for i in range(48): put(un(pre(L(f'{wg}/{i:03d}.png'))*(1-M)+B*M))
for t in range(12): put(un(rest))
for t in range(22): u=(t+1)/22;u=u*u*(3-2*u);put(un(W0*(1-M*(1-u))+B*M*(1-u)))
