"""Devon Rex kitten: numpy implicit sculpt + groomed strands, path traced in Cycles.
usage: cat.py VARIANT out.png WIDTH SAMPLES DENSITY [crop|-] [FRAMES] [FPS]
FRAMES is 'a:b' or 'i,j,k' and turns `out` into a directory of transparent PNGs. env: ACT=lick, FIT=1|2|3, REF=photo.png"""
import bpy,sys,time,math
import numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage
from skimage.measure import marching_cubes
from PIL import Image
import os
FIT=os.environ.get('FIT','')
var,out,W,SPP,DEN=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),float(sys.argv[5])
CROP=sys.argv[6] if len(sys.argv)>6 and sys.argv[6]!='-' else ''
FRAMES=sys.argv[7] if len(sys.argv)>7 else ''  # 'i,j,k' or 'a:b' -> transparent animation frames into directory `out`
T0=time.time();rng=np.random.default_rng(7)
VARS={ # eye radius, eye spacing, ear scale, cheeks, muzzle, head scale, curl, head pose (yaw,pitch,roll deg)
 'a':dict(er=.092,ex=.205,ear=1.0,cheek=1.05,muz=1.08,head=1.17,curl=1.0,pose=(-4,-5,6)),
 'b':dict(er=.112,ex=.222,ear=.88,cheek=1.16,muz=1.0,head=1.34,curl=.8,pose=(4,-7,-9)),
 'c':dict(er=.100,ex=.215,ear=1.2,cheek=.92,muz=1.04,head=1.14,curl=1.5,pose=(-10,-2,12)),
}
P=VARS[var];A=lambda *v:np.array(v,float)
ln=lambda v:np.sqrt((v*v).sum(-1))
nz=lambda v:v/np.maximum(ln(v)[...,None],1e-9)
def ell(p,c,r):
    q=p-A(*c);r=A(*r);k0=ln(q/r);k1=ln(q/r**2);return k0*(k0-1)/np.maximum(k1,1e-6)
def cap(p,a,b,ra,rb):
    a=A(*a);u=A(*b)-a;q=p-a;t=np.clip((q@u)/(u@u),0,1);return ln(q-t[...,None]*u)-(ra+(rb-ra)*t)
def smin(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k;return np.minimum(a,b)-h*h*k*.25
smax=lambda a,b,k:-smin(-a,-b,k)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
mix=lambda a,b,t:a+(b-a)*t
# ---------- head (origin between the eyes, +z to viewer, unit = head width)
ER,EX=P['er'],P['ex'];BALL=ER*1.22
EC=[A(s*EX,0,.118-BALL*.62) for s in(-1,1)];EAX=[nz(A(s*.30,.03,1)) for s in(-1,1)]
ES=P['ear'];EL=.50*ES
def ear_frame(s):
    b=A(s*.315,.185,-.17);u=nz(A(s*.44,.80,-.05));w=nz(A(s*.38,.0,.92));w=nz(w-u*(w@u));v=np.cross(u,w)*s;return b,u,v,w   # v>0 : towards the outside
def ear_uvw(p,s):
    b,u,v,w=ear_frame(s);q=p-b;return q@u,q@v,q@w
def ear_hw(t):
    t=np.clip(t/EL,0,1);return .205*ES*np.sqrt(np.clip(1-t**1.75,0,1))*(1-.10*t)
def ear_sdf(p,s):
    u,v,w=ear_uvw(p,s);hw=ear_hw(np.maximum(u,0));c=2.3/ES*v*v-.055+.10*u*u;th=mix(.022,.009,np.clip(u/EL,0,1))
    return smax(smax(np.abs(v)-hw,np.abs(w-c)-th,.012),np.maximum(-u-.10,u-EL),.01)*.7
CK,MZ=P['cheek'],P['muz']
def skull(p):
    m=p.copy();m[...,0]=np.abs(m[...,0])
    d=ell(p,(0,.10,-.27),(.40,.325,.41));d=smin(d,ell(m,(.13,.17,-.10),(.21,.17,.20)),.10)
    d=smin(d,ell(m,(.24,-.085,-.13),(.215*CK,.195,.27)),.14)
    d=smin(d,ell(m,(.080*MZ,-.182,.155),(.118*MZ,.090,.118)),.055)
    d=smin(d,ell(p,(0,-.262,.095),(.088,.062,.10)),.05)
    return smin(d,cap(p,(0,.10,.055),(0,-.085,.215),.062,.05),.09)
MOUTH=[]
def head_sdf(p):
    d=skull(p)
    for s in(-1,1): d=smin(d,ear_sdf(p,s),.05)
    for c,a in zip(EC,EAX):
        q=p-c;d=smin(d,ln(q)-BALL*1.075,.055)
        t=q@a;r=q-t[...,None]*a;ry=r[...,1]*np.where(r[...,1]>0,1.12,1.0);R=np.sqrt(r[...,0]**2+ry**2+r[...,2]**2)
        d=smax(d,-np.maximum(R-ER,-t),.010)
    m=p.copy();m[...,0]=np.abs(m[...,0])
    zf=.262 # seam groove of the mouth
    g=np.minimum(cap(m,(0,-.135,zf),(0,-.205,zf-.006),.004,.004),np.minimum(cap(m,(0,-.205,zf-.006),(.045,-.232,zf-.012),.004,.005),cap(m,(.045,-.232,zf-.012),(.115,-.222,zf-.06),.006,.003)))
    return smax(d,-g,.012)
def nose_sdf(p):
    m=p.copy();m[...,0]=np.abs(m[...,0]);z=.268
    d=smin(ell(m,(.030,-.088,z),(.036,.024,.030)),ell(p,(0,-.108,z+.002),(.028,.030,.028)),.03)
    d=smin(d,ell(p,(0,-.07,z-.02),(.045,.022,.03)),.02)
    d=smax(d,-ell(m,(.034,-.098,z+.030),(.011,.0085,.018)),.008);d=smax(d,-cap(m,(.036,-.1,z+.026),(.056,-.092,z+.012),.0055,.004),.006)
    return smax(d,-cap(p,(0,-.112,z+.036),(0,-.15,z+.028),.0035,.0035),.008)
# ---------- body (same units, seen three-quarter)
def paw(p,c,s=1.,yaw=0.):
    q=p-A(*c);cy,sy=math.cos(yaw),math.sin(yaw);q=np.stack([q[...,0]*cy-q[...,2]*sy,q[...,1],q[...,0]*sy+q[...,2]*cy],-1)/s
    d=ell(q,(0,0,-.02),(.135,.105,.17));t=np.full(d.shape,9.)
    for x,z in((-.093,.085),(-.034,.128),(.034,.128),(.093,.085)): t=smin(t,ell(q,(x,-.018,z),(.043,.068,.07)),.012)
    return smin(d,t,.03)*s
FL,FR,HR,HL=(-.33,-1.93,.16),(.15,-1.95,.26),(.70,-1.93,.02),(-.02,-1.93,-.34)
TAILP=[A(.72,-1.72,-.95),A(1.02,-1.85,-.75),A(1.2,-1.9,-.42),A(1.24,-1.92,-.08)]
def body_sdf(p):
    d=ell(p,(.02,-.62,-.28),(.25,.36,.25));d=smin(d,ell(p,(.03,-.98,-.22),(.37,.44,.36)),.22)
    d=smin(d,ell(p,(.27,-1.25,-.62),(.46,.56,.50)),.30);d=smin(d,ell(p,(.36,-1.55,-.72),(.50,.42,.50)),.2)
    d=smin(d,ell(p,(.60,-1.58,-.42),(.235,.37,.42)),.10);d=smin(d,cap(p,(.70,-1.84,-.35),(.70,-1.88,-.05),.115,.1),.08);d=smin(d,paw(p,HR,.98,.1),.05)
    f=smin(cap(p,(-.17,-1.05,-.10),(-.27,-1.5,.02),.19,.128),cap(p,(-.27,-1.5,.02),(-.33,-1.86,.09),.125,.105),.05);f=smin(f,paw(p,FL,1.06,-.12),.05)
    g=smin(cap(p,(.18,-1.05,-.08),(.17,-1.5,.09),.195,.13),cap(p,(.17,-1.5,.09),(.15,-1.88,.18),.127,.108),.05);g=smin(g,paw(p,FR,1.08,.03),.05)
    d=smin(d,np.minimum(f,g),.09);d=np.minimum(d,paw(p,HL,.95,-.2))
    for i in range(3): d=smin(d,cap(p,TAILP[i],TAILP[i+1],.085-.012*i,.073-.012*i),.05)
    return d
def mesh(f,lo,hi,h):
    ax=[np.arange(l,u,h) for l,u in zip(lo,hi)];S=[len(a) for a in ax];g=np.empty(S,np.float32)
    for i in range(0,S[0],24): g[i:i+24]=f(np.stack(np.meshgrid(ax[0][i:i+24],ax[1],ax[2],indexing='ij'),-1))
    v,t,_,_=marching_cubes(g,0,spacing=(h,)*3);v=v+A(*lo);return v,t[:,::-1]
def grad(f,p,e=.004):
    return nz(np.stack([f(p+e*np.eye(3)[i])-f(p-e*np.eye(3)[i]) for i in range(3)],-1))
hv,ht=mesh(head_sdf,(-.98,-.42,-.75),(.98,.86,.36),.0085);nv,nt=mesh(nose_sdf,(-.1,-.17,.2),(.1,-.03,.33),.0022);bv,bt=mesh(body_sdf,(-.62,-2.08,-1.35),(1.42,-.25,.55),.0165)
print('mesh',len(hv),len(bv),round(time.time()-T0,1))
# ---------- colour: markings come from the reference photo for the front of the face
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
hexc=lambda h:lin(A(*[int(h[i:i+2],16)/255 for i in(1,3,5)]))
WHITE,CREAM,TAUPE,DARK,PINK=map(hexc,('#fffcf6','#dabf9c','#94806a','#54463b','#e8a9a0'))
REF=os.environ.get('REF','')  # optional front-facing photo; without it the face uses the procedural markings only
if REF:
    im=np.asarray(Image.open(REF).convert('RGB'),float)/255;imb=np.stack([ndimage.gaussian_filter(lin(im[...,i]),(5,5)) for i in range(3)],-1)
noise3=lambda p,f,s:sum(np.sin(p@(np.random.default_rng(s+i).normal(size=3)*f)+i*1.7) for i in range(6))/2.45
def head_color(p,n):
    x,y,z=p.T;ax=np.abs(x);wob=.02*noise3(p,16,3)
    c=mix(CREAM,TAUPE,(.35+.35*ss(.0,.3,y))[:,None])
    stripe=ss(.15,.8,np.sin((ax*1.0+.10*np.sin(y*9))*42+wob*30))*ss(.10,.2,y)*ss(.40,.25,ax)
    ck=ss(.2,.9,np.sin((y+.55*ax+wob)*34))*ss(.27,.36,ax)*ss(.12,-.02,y)*ss(-.33,-.2,y)
    c=mix(c,DARK,(.92*np.maximum(stripe,ck))[:,None])
    w=np.where(y>0,mix(.085,.03,ss(0,.26,y)),mix(.085,.27,ss(0,-.13,y)));bl=ss(.025,-.025,ax-w+wob)*ss(-.1,.02,z)*ss(.30,.2,y)
    c=mix(c,WHITE,np.maximum(bl,ss(-.2,-.27,y+wob)*ss(-.35,-.1,z))[:,None])
    BL=(.42*ss(.17,.05,np.hypot(ax-.30,(y+.135)*1.25)))[:,None]*(z>-.15)[:,None] if FIT else 0.
    if not REF: return mix(c,hexc('#f2a3a8'),BL)
    # photo projection (eyes at 350,637 / 615,650 px), landmarks follow the variant's eye spacing
    xs=x*(.2045/EX);a=math.radians(2.8);px=482+650*(xs*math.cos(a)+y*math.sin(a));py=644-650*(y*math.cos(a)-xs*math.sin(a))
    ph=np.stack([ndimage.map_coordinates(imb[...,i],[py,px],order=1,mode='nearest') for i in range(3)],-1)
    ph=np.clip(ph*1.05,0,.93);g=ph.mean(-1,keepdims=True);ph=np.clip(g+(ph-g)*1.2,0,1);ph=ph*(ph.mean(-1,keepdims=True)/.62).clip(.45,1.12)**.6
    k=ss(.12,.45,n[:,2])*ss(-.28,-.12,z)*ss(.33,.24,y)*ss(-.33,-.26,y)*ss(.45,.37,np.abs(xs))
    for e in EC: k=k*ss(ER*1.12,ER*1.5,ln((p-e)[:,:2]))
    k=k*ss(.05,.085,ln((p-A(0,-.1,.27))[:,:2]))*ss(.05,.11,np.hypot(x*.8,y+.2));c=mix(c,ph,(.9*k)[:,None]);return mix(c,hexc('#f2a3a8'),BL)
def body_color(p,n):
    x,y,z=p.T;wob=.05*noise3(p,6,9);c=mix(CREAM,TAUPE,(.25+.3*ss(-.2,.7,noise3(p,5,21)))[:,None])
    white=ss(.12,-.08,x-.12+wob)*ss(-.42,-.24,z)*ss(-1.45,-1.25,y)
    c=mix(c,WHITE,np.clip(white,0,1)[:,None])
    legs=((x<.36)&(z>-.22)&(y<-1.2));band=ss(.0,.75,np.sin(y*27+2.2*x+wob*14))*ss(-1.74,-1.62,y)*ss(-1.12,-1.28,y)
    c=np.where(legs[:,None],mix(mix(CREAM,WHITE,.45),DARK,(.72*band)[:,None]),c)
    hb=ss(.2,.9,np.sin((y*1.2+x*.6)*17+wob*16))*ss(.36,.5,x)*ss(-1.75,-1.6,y);c=mix(c,TAUPE*.8,(.55*hb)[:,None])
    c=mix(c,WHITE,ss(-1.68,-1.76,y+wob*.4)[:,None]*(z>-.6)[:,None])
    t=ss(.9,1.02,x)*ss(-1.6,-1.7,y);return mix(c,mix(CREAM,DARK,(.6*ss(0,.8,np.sin(z*22)))[:,None]),t[:,None])
# ---------- dress: a sheet of cloth wrapped round the torso, rows from collar to hem
DY0,DY1=-.585,-1.40
def dax(y): # axis of the torso at height y
    t=ss(-.75,-1.35,y);return .02+.20*t,-.25-.30*t
def hem(th): return DY1+.10*np.cos(th)*0+.07*np.sin(th)*0
def dress_cover(p):
    return (p[:,1]<DY0+.02)&(p[:,1]>DY1+.07)&(np.abs(p[:,0]-.2)<1.)&(p[:,2]<.45)
def dress_grid(nt=640,ny=150):
    th=np.linspace(0,2*np.pi,nt,endpoint=False);v=np.linspace(0,1,ny);y=DY0+(DY1-DY0)*v;cx,cz=dax(y);Y,TH=np.meshgrid(y,th,indexing='ij');CX,CZ=cx[:,None],cz[:,None]
    r_=np.full(Y.shape,1.5)
    for _ in range(46): r_=np.maximum(r_-.75*(body_sdf(np.stack([CX+r_*np.sin(TH),Y,CZ+r_*np.cos(TH)],-1))-.040),.1)
    r_=ndimage.gaussian_filter(r_,(3,9),mode=('nearest','wrap'));w=ss(.34,1.,v)[:,None]  # gathers open below the waist
    fold=np.sin(TH*23+1.2*np.sin(TH*5))+.45*np.sin(TH*41+2*np.sin(TH*3));r_=r_+.02*np.exp(-((v[:,None]-.36)/.05)**2)*-1+w*.115+w**1.2*.030*fold+(1-w)*.0035*np.sin(TH*37+Y*30)
    Yd=Y+w*.012*np.cos(TH*23)
    return np.stack([CX+r_*np.sin(TH),Yd,CZ+r_*np.cos(TH)],-1),TH,np.broadcast_to(v[:,None],Y.shape)
# ---------- groom
def strands(f,v,t,density,attr,K=8):
    a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]];ar=ln(np.cross(b-a,c-a))/2;cen=(a+b+c)/3
    dn=density(cen)*DEN;w=ar*dn;N=int(w.sum());i=rng.choice(len(t),N,p=w/w.sum());r=rng.random((N,2));fl=r.sum(1)>1;r[fl]=1-r[fl]
    p=a[i]+r[:,:1]*(b-a)[i]+r[:,1:]*(c-a)[i];n=grad(f,p);G=attr(p,n);L=G['len']*rng.uniform(.72,1.12,N)
    T=G['comb'];T=T-n*(T*n).sum(-1,keepdims=True);T=nz(T+1e-6)
    jit=rng.normal(size=(N,3))*.13;T=nz(T+jit);T=nz(T-n*(T*n).sum(-1,keepdims=True))
    keep=L>.003;p,n,T,L=p[keep],n[keep],T[keep],L[keep];G={k:(g[keep] if hasattr(g,'shape') else g) for k,g in G.items()};N=len(p)
    s=np.linspace(0,1,K);lift=np.broadcast_to(G['lift'],N)
    def grow(p,n,T,L,lift,ph,amp,fr):
        d=n[:,None]*(lift[:,None]*(1-.75*s)+.12)[...,None]+T[:,None]*(.35+.8*s)[None,:,None];d=nz(d)
        q=np.zeros((len(p),K,3));q[:,1:]=np.cumsum((d[:,1:]+d[:,:-1])/2,1)*(L/(K-1))[:,None,None]
        B=np.cross(T,n);w=2*np.pi*fr[:,None]*s+ph[:,None];e=(amp[:,None]*np.minimum(s*2.2,1))
        return p[:,None]+q+B[:,None]*(e*(np.sin(w)-np.sin(ph)[:,None]))[...,None]+n[:,None]*(e*.6*(np.cos(w)+.6))[...,None]
    M=max(N//G['csize'],1);ci=rng.choice(N,M,replace=False);_,ow=cKDTree(p[ci]).query(p,workers=-1);ci=ci[ow]
    amp=np.broadcast_to(G['amp'],N);fr=np.broadcast_to(G['freq'],N);phc=rng.uniform(0,6.28,N)
    # neighbouring locks share a slowly varying phase so waves read as fur, not noise
    ph=noise3(p,7,31)*3+phc[ci]*.35
    q=grow(p,n,T,L,lift,ph+rng.normal(size=N)*.25,amp,fr);g=grow(p[ci],n[ci],T[ci],L[ci],lift[ci],ph[ci],amp[ci],fr[ci])
    k=(np.broadcast_to(G['clump'],N)[:,None]*s**.7*rng.uniform(.75,1.,N)[:,None])[...,None]
    off=(p-p[ci])[:,None]*(1-.72*s[None,:,None]);q=mix(q,g+off,k)
    fly=rng.random(N)<.04;q[fly]+=(rng.normal(size=(fly.sum(),1,3))*L[fly,None,None]*.35)*(s**2)[None,:,None]
    return q.astype(np.float32),G['col']*rng.normal(1,.07,(N,1)).clip(.75,1.25),np.broadcast_to(G['rad'],N)
eyed=lambda p:np.min([np.abs(ln(np.cross(p-c,a))) +9*((p-c)@a<0) for c,a in zip(EC,EAX)],0)
def head_attr(p,n):
    x,y,z=p.T;s=np.where(x<0,-1.,1.);col=head_color(p,n);L=np.full(len(p),.050);front=ss(-.25,.02,z)
    L=mix(L,.030,front);L=mix(L,.085,ss(.28,.42,np.abs(x))*ss(.12,-.08,y));L=mix(L,.040,ss(.14,.05,np.abs(np.abs(x)-.09))*ss(-.13,-.2,y)*front);L=mix(L,.05,ss(-.25,-.31,y))
    comb=p-A(0,-.09,.36);comb[:,2]*=.7;comb[:,1]-=.05;lift=np.full(len(p),.38);clump=np.full(len(p),.35);amp=np.full(len(p),.0016);den=None
    e=eyed(p);L=L*mix(.22,1,ss(ER*1.05,ER*1.75,e));col=mix(col,hexc('#3a2c26'),(.85*ss(ER*1.17,ER*1.05,e))[:,None])
    L=L*ss(.034,.060,ln((p-A(0,-.097,.268))*A(.9,1.1,1)))
    gm=np.minimum(np.abs(x)+9*((y>-.13)|(y<-.21)),np.abs(y+.232)+9*(np.abs(x)>.12));L=L*mix(.6,1,ss(.002,.012,gm+9*(z<.12)));col=mix(col,PINK*.8,(.45*ss(.010,.003,gm)*(z>.12))[:,None])
    for sg in(-1,1):
        u,v,w=ear_uvw(p,sg);b,U,Vv,Wn=ear_frame(sg);sk=skull(p);on=(x*sg>0)&(sk>.012)&(u>-.03);k=on*ss(.012,.05,sk);hw=ear_hw(np.maximum(u,0));inn=k*ss(.0,.45,n@Wn)
        edge=np.abs(v)/np.maximum(hw,.02)
        L=mix(L,.030,k);comb=np.where(on[:,None],mix(comb,U+Vv*(v/np.maximum(hw,.05))[:,None]*.35,k[:,None]),comb)
        c=mix(CREAM,TAUPE,.45);col=mix(col,c,(k*(1-inn))[:,None]);col=mix(col,mix(PINK*.92,WHITE,(.12+.62*ss(.35,.95,edge)*1+.25*ss(.1,.45,u))[:,None].clip(0,.8)),(inn)[:,None])
        L=mix(L,mix(.012,.030,ss(.72,.97,edge)),inn);clump=mix(clump,.2,inn)
        tuft=inn*ss(-.15,-.6,v/np.maximum(hw,.05))*ss(.30,.05,u)*(rng.random(len(p))<.75);L=mix(L,.17,tuft);col=mix(col,WHITE,tuft[:,None]);comb=np.where((tuft>.3)[:,None],U*.6+Vv*.9+Wn*.5,comb);lift=mix(lift,.7,tuft)
    return dict(len=L,comb=comb,col=col,lift=lift,clump=clump,amp=amp*P['curl'],freq=1.1,csize=26,rad=.00095)
def head_den(p):
    x,y,z=p.T;d=np.full(len(p),105e3);d=mix(d,45e3,ss(-.2,-.4,z))
    for sg in(-1,1):
        u,v,w=ear_uvw(p,sg);b,U,Vv,Wn=ear_frame(sg);hw=ear_hw(np.maximum(u,0));on=(x*sg>0)&(skull(p)>.03)&(u>0);c=2.3/ES*v*v-.055+.10*u*u
        d=np.where(on&(w>c)&(np.abs(v)<hw*.86),26e3,d)
    return d
def body_attr(p,n):
    x,y,z=p.T;cz=P['curl'];chest=ss(.42,.05,np.abs(x+.0))*ss(-.3,-.1,z)*ss(-1.5,-1.3,y)
    L=mix(.080,.175,chest);low=ss(-1.35,-1.75,y)*(z>-.6);L=mix(L,.042,low);L=mix(L,.030,ss(-1.8,-1.88,y)*(z>-.6))
    comb=np.stack([x*.35,np.full_like(x,-1.),np.where(z>-.2,.15,-.45)],-1);toe=ss(-1.84,-1.9,y);comb=mix(comb,np.stack([x*0,-.25+x*0,1+x*0],-1),toe[:,None])
    side=ss(.35,.6,x);comb[:,2]=mix(comb[:,2],-.6,side*(1-toe))
    amp=mix(.008,.015,chest)*mix(1,.18,low)*cz;fr=mix(1.05,1.25,chest);col=body_color(p,n)
    for c,s_,ya in((FL,1.06,-.12),(FR,1.08,.03),(HR,.98,.1),(HL,.95,-.2)):  # soft creases between the toes
        q=(p-A(*c))/s_;gx=np.min([np.abs(q[:,0]-g) for g in(-.064,0,.064)],0);k=ss(.012,.002,gx)*ss(.05,.10,q[:,2])*(ln(q)<.3)*ss(.05,.0,q[:,1]);col=mix(col,PINK*.75,(.6*k)[:,None]);L=L*mix(1,.45,k)
    if FIT: L=np.where(dress_cover(p),.012,L)
    return dict(len=L,comb=comb,col=col,lift=mix(.62,.4,low),clump=mix(mix(.62,.50,chest),.40,low),amp=amp,freq=fr,csize=80,rad=mix(mix(.0013,.00115,chest),.00105,low))
def body_den(p):
    x,y,z=p.T;ch=ss(.42,.05,np.abs(x))*ss(-.3,-.1,z);d=mix(44e3,80e3,ch);d=mix(d,62e3,ss(-1.5,-1.7,y));d=np.where(z<-.75,12e3,d);return np.where(y>-.42,8e3,d)
hq,hc,hr=strands(head_sdf,hv,ht,head_den,head_attr,8);bq,bc,br=strands(body_sdf,bv,bt,body_den,body_attr,11)
print('strands',len(hq),len(bq),round(time.time()-T0,1))
# ---------- blender scene
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
B2=lambda v:np.stack([v[...,0],-v[...,2],v[...,1]],-1) # y-up -> z-up
def eul(yaw,pit,roll):
    y,p_,r=np.radians([yaw,pit,roll]);c,s=np.cos,np.sin
    return np.array([[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]])@np.array([[1,0,0],[0,c(p_),-s(p_)],[0,s(p_),c(p_)]])@np.array([[c(r),-s(r),0],[s(r),c(r),0],[0,0,1]])
RH=eul(*P['pose']);PV=A(0,-.36,-.2);HS=P['head'];HD=A(0,-.235,.13);posed=lambda v:((v-PV)*HS)@RH.T+PV+HD
def link(o): sc.collection.objects.link(o);return o
def mk(name,v,t,mat,col=None,smooth=True):
    v=B2(v);m=bpy.data.meshes.new(name);m.vertices.add(len(v));m.vertices.foreach_set('co',v.astype(np.float32).ravel());k=t.shape[1];m.loops.add(t.size);m.loops.foreach_set('vertex_index',t.astype(np.int32).ravel());m.polygons.add(len(t));m.polygons.foreach_set('loop_start',np.arange(0,t.size,k,dtype=np.int32));m.update(calc_edges=True)
    if smooth:m.polygons.foreach_set('use_smooth',np.ones(len(t),bool))
    if col is not None: m.color_attributes.new('col','FLOAT_COLOR','POINT').data.foreach_set('color',np.c_[col,np.ones(len(col))].astype(np.float32).ravel())
    m.materials.append(mat);return link(bpy.data.objects.new(name,m))
def curves(name,q,rad,mat,col=None):
    N,K,_=q.shape;c=bpy.data.hair_curves.new(name);c.add_curves([K]*N);c.position_data.foreach_set('vector',B2(q).astype(np.float32).ravel())
    s=np.linspace(0,1,K);r=np.asarray(rad)[:,None]*(1-.86*s**1.6)[None];a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT');a.data.foreach_set('value',r.astype(np.float32).ravel())
    if col is not None: c.attributes.new('col','FLOAT_COLOR','CURVE').data.foreach_set('color',np.c_[np.clip(col,.002,.95),np.ones(N)].astype(np.float32).ravel())
    c.materials.append(mat);return link(bpy.data.objects.new(name,c))
def mat(name,shader='ShaderNodeBsdfPrincipled',attr=None,**kw):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();o=nt.nodes.new('ShaderNodeOutputMaterial');b=nt.nodes.new(shader);nt.links.new(b.outputs[0],o.inputs[0])
    if attr:a=nt.nodes.new('ShaderNodeAttribute');a.attribute_name=attr;nt.links.new(a.outputs['Color'],b.inputs['Base Color' if 'Base Color' in b.inputs else 'Color'])
    for k,v in kw.items():
        k=k.replace('_',' ');b.inputs[k].default_value=(*v,1) if k in('Base Color','Color','Sheen Tint') else v
    return m,nt,b
fur,_,h=mat('fur','ShaderNodeBsdfHairPrincipled','col',Roughness=.42,Radial_Roughness=.7,Coat=.0,Random_Roughness=.2);h.parametrization='COLOR'
skin,_,_=mat('skin',attr='col',Roughness=.7,Subsurface_Weight=.45,Subsurface_Radius=(.03,.012,.008),Subsurface_Scale=1.)
kw=grad(head_sdf,hv);ha=head_attr(hv,kw);mk('head',posed(hv),ht,skin,ha['col']*A(.80,.70,.64));mk('body',bv,bt,skin,(lambda c:c*mix(A(.72,.64,.58),A(1,.96,.92),ss(.5,.85,c.mean(-1))[:,None]))(body_color(bv,grad(body_sdf,bv))))
curves('headfur',posed(hq),hr*HS,fur,hc);curves('bodyfur',bq,br,fur,bc)
nm,_,_=mat('nose',Base_Color=hexc('#e2867f'),Roughness=.42,Subsurface_Weight=.5,Subsurface_Radius=(.03,.01,.008),Subsurface_Scale=.6,Coat_Weight=.25,Coat_Roughness=.25);mk('nose',posed(nv),nt,nm)
# eyes: painted iris under a clear wet coat
em,ent,eb=mat('eye',attr='col',Roughness=.25,Coat_Weight=1.,Coat_Roughness=.015,Coat_IOR=1.45,Specular_IOR_Level=.5)
th,ph=np.meshgrid(np.linspace(0,np.pi*.62,150),np.linspace(0,2*np.pi,257)[:-1],indexing='ij')
D=np.stack([np.sin(th)*np.cos(ph),np.sin(th)*np.sin(ph),np.cos(th)],-1).reshape(-1,3);n1,n2=th.shape
I,J=np.meshgrid(np.arange(n1-1),np.arange(n2),indexing='ij');Q=np.stack([I*n2+J,(I+1)*n2+J,(I+1)*n2+(J+1)%n2,I*n2+(J+1)%n2],-1).reshape(-1,4)
for c,a,sg in zip(EC,EAX,(-1,1)):
    az=nz(A(sg*.13,.045,1));axx=nz(np.cross(A(0,1,0),az));ay=np.cross(az,axx);R=np.stack([axx,ay,az],-1)
    r=np.sin(th).ravel();r=np.where(th.ravel()>np.pi/2,1,r)*BALL/ER;pp=ph.ravel();fib=.5+.5*np.sin(pp*61+3*np.sin(pp*7))*np.sin(pp*23+1)
    ir=mix(hexc('#7f929f'),hexc('#3b4a58'),ss(.68,.95,r)[:,None])*.7*(.72+.5*fib)[:,None]*mix(.35,1.45,ss(.75,-.8,np.sin(pp)))[:,None]
    pu=.73;co=mix(A(.002,.002,.003),ir,ss(pu-.03,pu+.05,r)[:,None]);co=mix(co,hexc('#101216'),ss(.86,.99,r)[:,None])
    bulge=1+.028*ss(.75,0,r);mk('eye',posed(c+(D*bulge[:,None]*BALL)@R.T),Q,em,co)
lipm,_,_=mat('lip',Base_Color=hexc('#a8685d'),Roughness=.6)
def onface(x,y):
    z=np.full(len(x),.5)
    for _ in range(60): z-=skull(np.stack([x,y,z],-1))*.7
    return np.stack([x,y,z+.018],-1)
t=np.linspace(0,1,24);LQ=[onface(t*0,mix(-.15,-.212,t))]
for sg in(-1,1): LQ.append(onface(sg*.105*t,-.212-.030*np.sin(np.pi*np.minimum(t*1.0,1)*.85)))
curves('lip',posed(np.array(LQ)),np.full(3,.0062),lipm)
# lids: furred half spheres hidden under the brow, they turn down (and up) over the eye to blink
LIDS=[]
def cap_sdf(c): return lambda p:ln(p-c)-BALL*1.052
for c,a,sg in zip(EC,EAX,(-1,1)):
    axx=nz(np.cross(A(0,1,0),a));ay=np.cross(a,axx);R=np.stack([axx,ay,a],-1)
    for up in(1,-1):
        t2,p2=np.meshgrid(np.linspace(0,np.pi/2,50),np.linspace(0,2*np.pi,121)[:-1],indexing='ij')
        E=np.stack([np.sin(t2)*np.cos(p2),up*np.cos(t2),np.sin(t2)*np.sin(p2)],-1).reshape(-1,3);v=c+(E*BALL*1.052)@R.T
        i,j=np.meshgrid(np.arange(49),np.arange(120),indexing='ij');q=np.stack([i*120+j,(i+1)*120+j,(i+1)*120+(j+1)%120,i*120+(j+1)%120],-1).reshape(-1,4);q=q if up<0 else q[:,::-1]
        edge=lambda p,ay=ay,c=c:np.abs((p-c)@ay)/BALL
        lc=lambda p:mix(mix(CREAM,TAUPE,.9),hexc('#2c1f1a'),(.96*ss(.26,.10,edge(p)))[:,None])
        def la(p,n,ay=ay,up=up): return dict(len=.024*ss(.22,.5,edge(p))+.006,comb=np.tile(-ay*up*(1 if up>0 else -1)*1.0,(len(p),1))+(p-c)*3*A(1,0,0),col=lc(p),lift=.22,clump=.3,amp=.001,freq=1.,csize=20,rad=.0009)
        tr=np.concatenate([q[:,:3],q[:,[0,2,3]]]);tr=tr[ln(np.cross(v[tr[:,1]]-v[tr[:,0]],v[tr[:,2]]-v[tr[:,0]]))>1e-9]
        lq,lcol,lr=strands(cap_sdf(c),v,tr,lambda p:np.full(len(p),130e3),la,6)
        o1=mk('lid',posed(v),q,skin,lc(v)*A(.85,.75,.7));o2=curves('lidfur',posed(lq),lr*HS,fur,lcol);LIDS.append((o1,o2,posed(c[None])[0],RH@axx,up))
# tongue: a soft strip that slides out over the lower lip; rebuilt for every pose
TR,TC=26,15
TA=float(os.environ.get('TA','24'));TX=float(os.environ.get('TX','.022'))
def tongue_pts(o,lift=0.): # o 0..1 how far out, lift 0..1 curls the tip up towards the paw
    t=np.linspace(0,1,TR);L=.20*o+.012;sl=t*L-.05  # starts inside the mouth
    a=np.radians(mix(TA,TA-26,lift)+np.where(sl>0,1,0)*(sl/.15)*mix(50,-38,lift));st=L/(TR-1)
    z=.232+np.cumsum(np.cos(a))*st-.05;y=-.236-np.cumsum(np.sin(a))*st+.02
    w=.036*np.sqrt(np.clip(1-np.clip((t-.62)/.38,0,1)**2.2,0,1))+.002;u=np.linspace(-1,1,TC)
    P0=np.stack([np.outer(w,u)-(TX*o*t**1.5)[:,None],np.outer(y,np.ones(TC))+.010*(np.abs(u)**2)[None]-.005*np.exp(-(u/.18)**2)[None],np.outer(z,np.ones(TC))],-1);return P0.reshape(-1,3)
i,j=np.meshgrid(np.arange(TR-1),np.arange(TC-1),indexing='ij');tq_=np.stack([i*TC+j,(i+1)*TC+j,(i+1)*TC+j+1,i*TC+j+1],-1).reshape(-1,4)
tgm,_,_=mat('tongue',Base_Color=hexc('#ee8a92'),Roughness=.38,Subsurface_Weight=.5,Subsurface_Radius=(.03,.01,.01),Subsurface_Scale=.6,Coat_Weight=.35,Coat_Roughness=.2)
TG=mk('tongue',posed(tongue_pts(0.)),tq_,tgm);_m=TG.modifiers.new('s','SOLIDIFY');_m.thickness=.014;_m.offset=0;_m=TG.modifiers.new('b','SUBSURF');_m.levels=_m.render_levels=1;TG.hide_render=True
# whiskers
wq=[];wr=[]
for sg in(-1,1):
    for i in range(13):
        ro=A(sg*rng.uniform(.085,.145),rng.uniform(-.215,-.15),.235);l=rng.uniform(.30,.52);d=nz(A(sg*1.,rng.uniform(-.42,.22),rng.uniform(-.05,.35)));s=np.linspace(0,1,12)[:,None]
        wq.append(ro+d*l*s+A(0,-.10,-.16)*l*s*s);wr.append(.0021)
    for i in range(4):
        ro=A(sg*rng.uniform(.17,.23),rng.uniform(.125,.15),.10);l=rng.uniform(.18,.3);d=nz(A(sg*rng.uniform(.1,.7),1,.5));s=np.linspace(0,1,12)[:,None];wq.append(ro+d*l*s+A(sg*.2,-.05,-.3)*l*s*s);wr.append(.0015)
wm,_,_=mat('whisk',Base_Color=(.95,.93,.9),Roughness=.3);curves('whiskers',posed(np.array(wq)),np.array(wr),wm)
# ribbon and clothes
FITS={'1':dict(dress='#f6b7c6',deco='#fff7f4',pat='dot',bow='#f08fa9',lace='#fffaf5',bg='#ffd0d2',head='bow',hc='#f08fa9'),
 '2':dict(dress='#cdbbe8',deco='#f4eefc',pat='check',bow='#a9dcc8',lace='#fffdf8',bg='#c2efdb',head='bow',hc='#a9dcc8',pearl=1),
 '3':dict(dress='#a9cdec',deco='#fffaf0',pat='stripe',bow='#f9dc8c',lace='#fffaf0',bg='#ffeab0',head='beret',hc='#f9dc8c')}
F=FITS.get(FIT);RIBC=hexc(F['bow']) if F else hexc('#b9abc6')
rm,rnt,_=mat('ribbon',Base_Color=RIBC,Roughness=.36,Sheen_Weight=.3,Anisotropic=.7)
def strip(path,wdir,w,th=.006):
    path=np.asarray(path);wd=np.asarray(wdir)*np.asarray(w).reshape(-1,1);m=len(path);cols=9;u=np.linspace(-.5,.5,cols);tg=nz(np.gradient(path,axis=0));no=nz(np.cross(tg,nz(wd)))
    v=path[:,None]+wd[:,None]*u[None,:,None]+no[:,None]*(.010*np.cos(u*np.pi*1.0))[None,:,None];v=v.reshape(-1,3);i,j=np.meshgrid(np.arange(m-1),np.arange(cols-1),indexing='ij');q=np.stack([i*cols+j,(i+1)*cols+j,(i+1)*cols+j+1,i*cols+j+1],-1).reshape(-1,4)
    o=mk('ribbon',v,q,rm);md=o.modifiers.new('s','SOLIDIFY');md.thickness=th;md.offset=0;sb=o.modifiers.new('b','SUBSURF');sb.levels=sb.render_levels=2
NC=A(.01,-.66,-.15);tt=np.linspace(-np.pi,np.pi,72);tilt=.10
band=NC+np.stack([.345*np.sin(tt),-.02+.05*np.cos(tt)*-1+tilt*np.sin(tt)*.5,.345*np.cos(tt)],-1);strip(band,np.tile(A(0,1,.12),(72,1)),np.full(72,.135))
K0=A(-.16,-.72,.215)
def loop(dx,dy,dz,w,s0):
    t=np.linspace(0,1,34);a=t*2*np.pi;p=K0+np.outer(np.sin(a/2)**1.0*1,A(dx,dy,dz))+np.outer(np.sin(a),A(.0,.052,.055)*s0);return p,np.tile(nz(A(-dy*.6,1,.25)),(34,1)),w*(.42+.58*np.sin(a/2)**.8)
for a in((-.25,.055,.02,.165,1),(.265,.03,.03,.165,1)): strip(*loop(*a))
for e,wv in((A(-.34,-.34,.10),.05),(A(.10,-.36,.14),.04)):
    t=np.linspace(0,1,26)[:,None];p=K0+e*t+A(.4,-.1,1)*wv*np.sin(t*5.2)*t;sd=nz(np.cross(e,A(.15,.1,1)));strip(p,np.tile(sd,(26,1)),(.07+.085*ss(0,.5,t)).ravel())
kt=mk('knot',K0+D@np.diag([.052,.062,.045])+A(0,0,.025),Q,rm)
CLOTH=[]
if F:
    G,TH,VV=dress_grid();ny,nt_,_=G.shape;u=TH/(2*np.pi)
    base,deco=hexc(F['dress']),hexc(F['deco'])
    arc=TH*.62;yy=G[...,1]
    if F['pat']=='dot':
        a1,b1=arc/.105,yy/.09;b0=np.floor(b1);a1=a1+.5*(b0%2);k=ss(.21,.16,np.hypot((a1%1)-.5,((b1%1)-.5)*.86))
    elif F['pat']=='check': k=.42*((arc/.11)%1<.5)+.42*((yy/.11)%1<.5)
    else: k=.95*(np.abs(VV-.90)<.018)+.95*(np.abs(VV-.955)<.018)
    k=np.where(np.abs(VV-.36)<.022,1.,k)  # waistband
    dc=mix(base,deco,np.clip(k,0,1)[...,None]).reshape(-1,3)
    i,j=np.meshgrid(np.arange(ny-1),np.arange(nt_),indexing='ij');gq=np.stack([i*nt_+j,(i+1)*nt_+j,(i+1)*nt_+(j+1)%nt_,i*nt_+(j+1)%nt_],-1).reshape(-1,4)
    cm,cnt,cb=mat('cloth',attr='col',Roughness=.85,Sheen_Weight=.45,Sheen_Roughness=.4,Subsurface_Weight=.12,Subsurface_Radius=(.03,.02,.02),Subsurface_Scale=.5)
    nz_=cnt.nodes.new('ShaderNodeTexNoise');nz_.inputs['Scale'].default_value=260;bp=cnt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.18;bp.inputs['Distance'].default_value=.004;cnt.links.new(nz_.outputs[0],bp.inputs['Height']);cnt.links.new(bp.outputs[0],cb.inputs['Normal'])
    o=mk('dress',G.reshape(-1,3),gq,cm,dc);o.modifiers.new('s','SOLIDIFY').thickness=.008;CLOTH.append((o,G.reshape(-1,3)))
    lm,_,_=mat('lace',Base_Color=hexc(F['lace']),Roughness=.8,Sheen_Weight=.4,Subsurface_Weight=.2,Subsurface_Radius=(.03,.03,.03),Subsurface_Scale=.5)
    def ruffle(path,dirs,out_,w,n,amp,tag='lace',m=None,scallop=.18): # gathered strip with a scalloped edge along a closed path
        L=len(path);R=9;t=np.linspace(0,1,R);ph=np.linspace(0,2*np.pi,L,endpoint=False);wv=np.sin(ph*n)+.4*np.sin(ph*n*1.7+1);sc=1+scallop*np.abs(np.sin(ph*n*1.0))
        v=path[None]+dirs[None]*(t[:,None]*w*sc)[...,None]+out_[None]*(t[:,None]**.8*(amp*wv+amp*1.1))[...,None];v=v.reshape(-1,3)
        i,j=np.meshgrid(np.arange(R-1),np.arange(L),indexing='ij');q=np.stack([i*L+j,(i+1)*L+j,(i+1)*L+(j+1)%L,i*L+(j+1)%L],-1).reshape(-1,4)
        o=mk(tag,v,q,m or lm);o.modifiers.new('s','SOLIDIFY').thickness=.005;CLOTH.append((o,v));return o
    thx=np.linspace(0,2*np.pi,nt_,endpoint=False);rad=np.stack([np.sin(thx),0*thx,np.cos(thx)],-1);dn=A(0,-1,0)
    ruffle(G[-2]-rad*.004,np.tile(nz(A(0,-1,0)),(nt_,1))+rad*.25,rad,.085,46,.016)
    nk=G[2].copy();ruffle(nk+A(0,.02,0),nz(rad*1.+dn*.62),nz(rad*.3+A(0,1,0)),.15 if F['pat']!='stripe' else .06,17,.017)
    if F['pat']=='stripe': # sailor collar
        rr=np.linspace(0,1,14);sq=np.clip(1/np.maximum(np.abs(np.sin(thx)),np.abs(np.cos(thx))),1,1.32);yo=[]
        for t in rr:
            wd=.27*t*sq*(1-.55*ss(.35,.05,np.abs(((thx+np.pi)%(2*np.pi))-np.pi)));y=DY0+.03-.62*wd-.004;cx,cz=dax(y);R0=np.linalg.norm((nk-np.stack([dax(DY0)[0]+0*thx,nk[:,1],dax(DY0)[1]+0*thx],-1)),axis=1)
            q=np.stack([dax(DY0)[0]+(R0+wd*.9)*np.sin(thx),y,dax(DY0)[1]+(R0+wd*.9)*np.cos(thx)],-1)
            for _ in range(8): q=q+rad*np.maximum(.066-body_sdf(q),0)[:,None]
            yo.append(q)
        yo=np.array(yo);cc=np.where((np.abs(rr-.78)<.06)[:,None,None],hexc(F['dress'])*.85,hexc(F['lace']));cc=np.broadcast_to(cc,yo.shape).reshape(-1,3);R=len(rr)
        i,j=np.meshgrid(np.arange(R-1),np.arange(nt_),indexing='ij');q=np.stack([i*nt_+j,(i+1)*nt_+j,(i+1)*nt_+(j+1)%nt_,i*nt_+(j+1)%nt_],-1).reshape(-1,4);o=mk('collar',yo.reshape(-1,3),q,cm,cc);o.modifiers.new('s','SOLIDIFY').thickness=.012;CLOTH.append((o,yo.reshape(-1,3)))
    if F.get('pearl'):
        pm,_,_=mat('pearl',Base_Color=(.93,.88,.86),Roughness=.18,Coat_Weight=.6,Coat_Roughness=.1);n=46;pv=[];pq=[]
        sph=D;ns=len(D)
        for k_ in range(n):
            t=2*np.pi*k_/n;c_=NC+A(.352*math.sin(t),.055+.05*0-.05*math.cos(t),.352*math.cos(t));pv.append(c_+D*.0235);pq.append(Q+k_*ns);pv.append(c_-D*.0235);
        pv=np.concatenate([np.concatenate([pv[2*i],pv[2*i+1]]) for i in range(n)]);pq=np.concatenate([np.concatenate([Q+2*i*ns,Q+(2*i+1)*ns]) for i in range(n)]);mk('ribbon_pearl',pv,pq,pm).name='ribbon.p'
    hm,_,_=mat('hat',Base_Color=hexc(F['hc']),Roughness=.36 if F['head']=='bow' else .95,Sheen_Weight=.4,Anisotropic=.6 if F['head']=='bow' else 0.)
    if F['head']=='bow':
        c0=A(.20,.40,.02);ax1=nz(A(.88,-.42,.12));up_=nz(A(.40,.88,.1));fw=np.cross(ax1,up_)
        for sg in(-1,1):
            t=np.linspace(0,1,34);a_=t*2*np.pi;p=c0+np.outer(np.sin(a_/2),ax1*sg*.185+up_*.035)+np.outer(np.sin(a_),fw*.05);w=.135*(.42+.58*np.sin(a_/2)**.8);n0=len(sc.objects)
            strip(posed(p),np.tile(up_@RH.T,(34,1)),w*HS)
            o=sc.objects[-1] if False else max((x for x in sc.objects if x.name.startswith('ribbon')),key=lambda x:x.session_uid);o.data.materials.clear();o.data.materials.append(hm);o.name='hat'
        o=mk('hat',posed(c0+D@np.diag([.036,.040,.034])+fw*.018),Q,hm)
    else:
        c0=A(-.03,.455,-.17);t=np.linspace(0,np.pi,60);p2=np.linspace(0,2*np.pi,161)[:-1];T2,P2=np.meshgrid(t,p2,indexing='ij');rr=np.sin(T2)**.75
        v=np.stack([.295*rr*np.sin(P2)*(1+.02*np.sin(P2*9)*np.sin(T2)),.085*np.cos(T2)*(1+.2*np.cos(P2)),.27*rr*np.cos(P2)],-1).reshape(-1,3)@eul(0,10,12).T+c0
        i,j=np.meshgrid(np.arange(59),np.arange(160),indexing='ij');q=np.stack([i*160+j,(i+1)*160+j,(i+1)*160+(j+1)%160,i*160+(j+1)%160],-1).reshape(-1,4)
        mk('hat',posed(v),q,hm);mk('hat',posed(np.concatenate([D*.045,-D*.045])+c0+A(-.02,.115,.02)),np.concatenate([Q,Q+len(D)]),hm)
# ---------- set, light, camera
fl,_,_=mat('floor',Base_Color=hexc('#d8b79c'),Roughness=.55);bgm,_,_=mat('wall',Base_Color=hexc(F['bg'] if F else '#7f9a94'),Roughness=.95)
g=np.linspace(0,1,40);prof=np.concatenate([np.c_[np.full(20,-2.045),np.linspace(6,-3.5,20)],np.c_[-2.045+2.2*(1-np.cos(g*np.pi/2)),-3.5-2.2*np.sin(g*np.pi/2)],[[9,-5.7]]]);v=np.array([[x,y,z] for y,z in prof for x in(-14,14)]);q=np.array([[2*i,2*i+1,2*i+3,2*i+2] for i in range(len(prof)-1)]);mk('set',v,q,bgm)
def area(loc,tgt,size,power,col):
    l=bpy.data.lights.new('l','AREA');l.shape='RECTANGLE';l.size,l.size_y=size;l.energy=power;l.color=col;o=link(bpy.data.objects.new('l',l));loc,tgt=B2(A(*loc)),B2(A(*tgt));o.location=loc
    from mathutils import Vector;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((-.4,-1.0,4.6),(0,-.8,0),(3,1.6),95,(1,.95,.9));area((-2.8,2.6,3.4),(0,-.6,0),(2.2,2.2),215,(1,.95,.88));area((3.6,.8,2.2),(.2,-.8,0),(2.5,3),55,(.86,.92,1));area((1.8,2.4,-3.2),(0,-.4,0),(2,2),190,(1,.9,.8));area((-3.2,.5,-2.2),(0,-.6,0),(1.5,2.5),70,(1,.86,.8))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bgn=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');bgn.inputs[0].default_value=(1,.95,.90,1);bgn.inputs[1].default_value=.48
from mathutils import Vector
cam=bpy.data.cameras.new('c');co=link(bpy.data.objects.new('c',cam));sc.camera=co;loc,tg=B2(A(-.15,.35,7.6)),B2(A(.25,-.66,-.1));co.location=loc;co.rotation_euler=(Vector(tg)-Vector(loc)).to_track_quat('-Z','Y').to_euler();cam.lens=65;cam.sensor_fit='VERTICAL';cam.sensor_height=28
cam.dof.use_dof=True;cam.dof.focus_distance=7.35;cam.dof.aperture_fstop=.9
sc.render.engine='CYCLES';cy=sc.cycles;cy.samples=SPP;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.02;cy.max_bounces=16;cy.transmission_bounces=14;cy.glossy_bounces=6;cy.diffuse_bounces=3;cy.sample_clamp_indirect=4
try: cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE'
except Exception as e: print('no denoise',e);cy.use_denoising=False
sc.render.resolution_x=W;sc.render.resolution_y=int(W*1.25);sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.03
if CROP: sc.render.use_border=True;sc.render.use_crop_to_border=True;sc.render.border_min_x,sc.render.border_min_y,sc.render.border_max_x,sc.render.border_max_y=map(float,CROP.split(','))
from mathutils import Matrix
C3=np.array([[1,0,0],[0,0,-1],[0,1,0]],float)  # y-up -> z-up as a matrix
def mat4(R,piv): # rotation R (y-up) about a pivot (y-up)
    R=C3@R@C3.T;p=B2(np.asarray(piv));m=np.eye(4);m[:3,:3]=R;m[:3,3]=p-R@p;return Matrix(m.tolist())
def axang(a,d): return np.array(Matrix.Rotation(math.radians(d),3,Vector(a)))
HEAD=[o for o in sc.objects if o.name.split('.')[0] in('head','headfur','nose','eye','lip','whiskers','hat','tongue')];EYES=[o for o in sc.objects if o.name.split('.')[0]=='eye']
BODY=[o for o in sc.objects if o.name.split('.')[0] in('body','bodyfur','ribbon','knot')]
OPEN={1:66,-1:-66};SHUT={1:-26,-1:-24}
def rot(p,piv,ax,deg):  # rotate each point about an axis by its own angle (degrees)
    a=np.radians(deg)[...,None];q=p-piv;ax=nz(A(*ax));c,s_=np.cos(a),np.sin(a);return piv+q*c+np.cross(np.broadcast_to(ax,q.shape),q)*s_+ax*(q@ax)[...,None]*(1-c)
SH,EL_,WR=A(-.17,-1.08,-.10),A(-.27,-1.5,.0),A(-.33,-1.86,.09)
def body_w(p):
    x,y,z=p.T;side=ss(-.035,-.13,x)*ss(-.30,-.20,z);wt={};side=side*ss(.17,.26,ln(p-A(*HL)))
    wt['up']=side*ss(-1.08,-1.36,y);wt['lo']=side*ss(-1.40,-1.60,y);wt['pw']=side*ss(-1.78,-1.90,y)
    on=ss(.17,.12,np.min([cap(p,TAILP[k],TAILP[k+1],0,0) for k in range(3)],0))*ss(.17,.24,ln(p-A(*HR)))
    seg=[]
    for k in range(3):
        u=TAILP[k+1]-TAILP[k];seg.append(np.clip((p-TAILP[k])@u/(u@u),0,1))
    wt['tail']=[on*ss(0,.6,g) for g in seg]
    wt['lean']=ss(-1.95,-.75,y);wt['br']=np.exp(-(((p-A(.05,-1.0,-.1))/A(.45,.45,.5))**2).sum(-1));return wt
def body_def(p,w,a):
    e=lambda v:v if p.ndim==2 else np.broadcast_to(v[:,None],p.shape[:2])
    p=rot(p,WR,(1,0,0),e(w['pw'])*a['pw']);p=rot(p,EL_,(1,0,0),e(w['lo'])*a['lo']);p=rot(p,SH,(1,0,0),e(w['up'])*a['up']);p=rot(p,SH,(0,0,1),e(w['up'])*a['out'])
    for k in(2,1,0): p=rot(p,TAILP[k],(0,1,0),e(w['tail'][k])*a['ty'][k]);p=rot(p,TAILP[k],nz(np.cross(TAILP[k+1]-TAILP[k],A(0,1,0))),e(w['tail'][k])*a['tz'][k])
    p=p+(p-A(.05,-1.0,-.3))*(e(w['br'])*a['br']*.022)[...,None]
    p=crouch(p,a.get('cr',0.))
    return rot(p,LP,(0,0,1),e(w['lean'])*a['lean'])
CN=A(0,-1.0,-.15);CD=A(*map(float,os.environ.get('CD','-.01,-.62,-.14').split(',')));CA=float(os.environ.get('CA','44'));CZ_=float(os.environ.get('CZR','9')) # crouch: neck pivot, shoulder shift, neck angle, sideways
def crouch(p,k): # the chest sinks forward over bent front legs and the neck reaches down
    if k==0: return p
    w=ss(-1.2,-.6,p[...,1])*k;p=rot(p,CN,(1,0,0),w*CA);p=rot(p,CN,(0,0,1),w*CZ_)
    y,z=p[...,1],p[...,2];return p+CD*(k*ss(-1.97,-1.05,y)*ss(-1.0,-.2,z))[...,None]
def crouch4(k): return Matrix.Translation(Vector(B2(CD*k)))@mat4(eul(0,0,CZ_*k)@eul(0,CA*k,0),CN)
LP=A(.1,-2.04,-.3)
def ear_w(p):
    o={}
    for sg in(-1,1):
        u,v,w=ear_uvw(p,sg);o[sg]=(p[:,0]*sg>0)*ss(-.02,.14,u)*(np.abs(v)<.4)*ss(-.03,.04,ear_sd0(p))
    return o
ear_sd0=lambda p:skull(p)+.02
def ear_def(p,w,a):
    for sg in(-1,1):
        if abs(a[sg][0])+abs(a[sg][1])<1e-4: continue
        b,U,Vv,Wn=ear_frame(sg);k=w[sg] if p.ndim==2 else np.broadcast_to(w[sg][:,None],p.shape[:2]);p=rot(p,b,U,k*a[sg][0]*sg);p=rot(p,b,Wn,-k*a[sg][1]*sg)
    return p
WB,WBQ,WE,WEQ=body_w(bv),body_w(bq[:,0]),ear_w(hv),ear_w(hq[:,0]);LASTEAR=[None]
CW=[(o,v,body_w(v)) for o,v in CLOTH]
O={n:sc.objects[n] for n in('head','headfur','body','bodyfur')}
RIB=[o for o in sc.objects if o.name.split('.')[0] in('ribbon','knot')]
def setmesh(o,v): o.data.vertices.foreach_set('co',B2(v).astype(np.float32).ravel());o.data.update()
def setcurve(o,q): o.data.position_data.foreach_set('vector',B2(q).astype(np.float32).ravel());o.data.update_tag()
LS=float(os.environ.get('LS','.1'))
def pose_at(yaw,pit,roll,blink=0.,gx=0.,gy=0.,br=0.,lean=0.,ears=None,paw=(0,0,0,0),ty=(0,0,0),tz=(0,0,0),tongue=(0.,0.),cr=0.):
    TG.hide_render=tongue[0]<.04
    if tongue[0]>=.04: setmesh(TG,posed(tongue_pts(*tongue)))
    a=dict(up=paw[0],lo=paw[1],pw=paw[2],out=paw[3],ty=ty,tz=tz,br=br,lean=lean,cr=cr)
    setmesh(O['body'],body_def(bv,WB,a));setcurve(O['bodyfur'],body_def(bq,WBQ,a))
    for o,v,w in CW: setmesh(o,body_def(v,w,a))
    L4=mat4(eul(0,0,lean),LP);K4=crouch4(cr);D4=L4@K4@Matrix.Translation(Vector(B2(A(0,.007*br,.004*br))))@mat4(eul(yaw,pit,roll)@RH.T,PV+HD)
    if ears!=LASTEAR[0]:
        ez=ears or {-1:(0,0),1:(0,0)};setmesh(O['head'],posed(ear_def(hv,WE,ez)));setcurve(O['headfur'],posed(ear_def(hq,WEQ,ez)));LASTEAR[0]=ears
    for o in HEAD:o.matrix_world=D4
    for o,c in zip(EYES,EC):o.matrix_world=D4@mat4(eul(gx,-gy,0),posed(c[None])[0])
    for o1,o2,c,ax,u in LIDS:
        e=mix(OPEN[u],SHUT[u],blink);M=D4@mat4(axang(ax,-e),c)@Matrix.Scale(1+LS*ss(.55,1,blink),4);o1.matrix_world=M;o2.matrix_world=M
    for o in RIB:o.matrix_world=L4@K4@Matrix.Translation(Vector(B2(A(0,.003*br,.006*br))))
pose_at(*P['pose'])
TL=4.0;FPS=int(sys.argv[8]) if len(sys.argv)>8 else 24;NF=int(TL*FPS)
def track(t,*k): # eased keyframes (time,value)
    T,Y=[a for a,_ in k],[b for _,b in k]
    if t<=T[0]:return Y[0]
    for i in range(len(k)-1):
        if t<=T[i+1]:return float(mix(Y[i],Y[i+1],ss(T[i],T[i+1],t)))
    return Y[-1]
def key(i):
    t=i/FPS;w=2*math.pi*t/TL
    bl=max(track(t,(.22,0),(.30,1),(.34,1),(.46,0)),track(t,(2.72,0),(2.90,1),(3.06,1),(3.28,0)))      # quick blink, then a slow happy one
    gx=track(t,(.30,0),(.40,-9),(1.05,-7),(1.2,0),(3.1,0),(3.6,0));gy=track(t,(.30,0),(.42,3),(1.1,2),(1.3,3),(2.6,3),(3.2,0)) # eyes lead the head
    yaw=track(t,(.42,0),(.80,-9),(1.0,-8),(1.42,5),(2.7,4),(3.5,0));pit=track(t,(.42,0),(.66,3),(.95,-2),(1.12,2.5),(1.45,-4),(2.6,-3),(2.95,3),(3.6,0))
    roll=track(t,(.95,0),(1.12,-2),(1.45,15),(1.68,11.5),(2.7,12.5),(3.2,-1.5),(3.65,0))
    lean=track(t,(1.0,0),(1.5,-3.2),(2.45,-2.8),(3.1,.5),(3.6,0))
    k=track(t,(1.15,0),(1.52,1.08),(1.66,1),(2.42,1),(2.80,0));wv=track(t,(1.6,0),(1.78,1),(1.96,-.5),(2.14,1),(2.32,0))
    paw=(-24*k,-(62*k+14*wv),(38*k-26*wv),-7*k)
    e1=track(t,(.46,0),(.54,1),(.64,-.2),(.72,.7),(.86,0))+track(t,(3.30,0),(3.38,.8),(3.52,0));e2=track(t,(.95,0),(1.4,.35),(2.6,.35),(3.1,0))
    ears={-1:(26*e1+0*e2,-9*e1),1:(12*track(t,(.56,0),(.66,1),(.82,0))-8*e2,-10*e2)}
    env=1+.7*track(t,(.9,0),(1.5,1),(2.5,1),(3.2,0))
    ty=[env*g*math.sin(2*w-f) for g,f in((8,0),(11,.7),(17,1.4))];tz=[env*g*max(0,math.sin(2*w-1.3-f)) for g,f in((4,0),(9,.5),(16,1.0))]
    lim=1-.42*track(t,(54/24,0),(60/24,1),(68/24,1),(74/24,0));ty=[v*lim if v>0 else v for v in ty]  # keep the tail tip inside the frame
    y,p,r_=P['pose'];return dict(yaw=y+yaw,pit=p+pit,roll=r_-3+roll,blink=bl,gx=gx,gy=gy,br=math.sin(2*w),lean=lean,ears={a:tuple(round(x,3) for x in b) for a,b in ears.items()},paw=paw,ty=ty,tz=tz)
def key_lick(i):
    t=i/FPS;w=2*math.pi*t/TL
    k=track(t,(.15,0),(.80,1.03),(.95,1),(3.0,1),(3.62,0))                      # paw up to the mouth and back
    on_=track(t,(.80,0),(.98,1),(2.86,1),(3.02,0));f=(t-.92)/.48;ph=f%1.           # four licks, 0.48 s each
    up=float(ss(0,.62,ph)) if ph<.62 else float(1-ss(.62,1,ph));tg=float(ss(-.02,.14,ph)*ss(.80,.60,ph))*(on_>.5)*(0<=f<4)
    bl=max(track(t,(.10,0),(.18,1),(.22,1),(.34,0)),track(t,(.74,0),(.98,1),(2.84,1),(3.05,.0)),track(t,(3.30,0),(3.38,1),(3.42,1),(3.54,0)))
    pit=track(t,(.15,0),(.35,-2),(.90,17),(2.95,16),(3.55,-1.5),(3.85,0))-on_*(9*up-2)
    yaw=YW*track(t,(.2,0),(.9,1),(2.95,1),(3.6,0));roll=track(t,(.2,0),(.9,7),(2.95,7),(3.6,-1),(3.85,0))+on_*2*up
    lean=track(t,(.15,0),(.85,-2.6),(2.95,-2.4),(3.6,.4),(3.9,0));nud=on_*(1-up)*3
    paw=(-UP*k+nud,-(LO*k)-nud,52*k+on_*6*up,PO*k)
    e=track(t,(1.7,0),(1.78,1),(1.9,0));ears={-1:(18*e-5*on_,-7*e-6*on_),1:(-5*on_,-6*on_)}
    ty=[g*math.sin(2*w-f_) for g,f_ in((8,0),(11,.7),(17,1.4))];tz=[g*max(0,math.sin(2*w-1.3-f_)) for g,f_ in((4,0),(9,.5),(16,1.0))]
    y,p,r_=P['pose'];return dict(yaw=y+yaw,pit=p+pit,roll=r_-3+roll,blink=min(bl,1),gx=0,gy=-3*on_,br=math.sin(2*w),lean=lean,ears={a:tuple(round(x,3) for x in b) for a,b in ears.items()},paw=paw,ty=ty,tz=tz,tongue=(tg,.25+.6*up))
UP=float(os.environ.get('UP','55'));LO=float(os.environ.get('LO','91'));YW=float(os.environ.get('YW','-11'));PO=float(os.environ.get('PO','-9'))
ACT=os.environ.get('ACT','wave')
REST_TAIL=[g*math.sin(-f_) for g,f_ in((8,0),(11,.7),(17,1.4))]
def act(yaw=0,pit=0,roll=0,**k): # pose relative to the rest pose
    y,p,r_=P['pose'];return dict(dict(ty=REST_TAIL),yaw=y+yaw,pit=p+pit,roll=r_-3+roll,**k)
NOD=dict(pit=31,roll=9,yaw=5)
def key_doze(i): # 0..1.5 s: eyes get heavy, one last peek, then the head sinks
    t=i/FPS;k=track(t,(.35,0),(.75,.42),(.95,.30),(1.45,1));e=track(t,(.6,0),(1.4,1))
    return act(**{a:v*k for a,v in NOD.items()},blink=track(t,(0,0),(.40,.75),(.62,.35),(.95,1)),br=math.sin(math.pi*t/1.5)*.8,ears={-1:(-9*e,-5*e),1:(-9*e,-5*e)})
def key_sleep(i): # 4 s loop of slow breathing
    w=2*math.pi*i/FPS/TL;b=math.sin(w);tw=math.exp(-((i/FPS-2.6)/.09)**2)
    return act(yaw=NOD['yaw'],pit=NOD['pit']-1.6*math.sin(w-.5)-1.6*math.sin(.5),roll=NOD['roll'],blink=1,br=1.7*b,ears={-1:(-9,-5),1:(-9+12*tw,-5)})
BX=A(*map(float,os.environ.get('BX','-.15,-2.04,.52').split(',')));BR,BHT=float(os.environ.get('BR','.36')),float(os.environ.get('BHT','.28'))
WATER=[];water_=lambda t,a_:[f(t,a_) for f in WATER]
if ACT=='drink':
    def grid(name,v,m,wrap=True): # rows of points -> surface
        n,k=v.shape[:2];i,j=np.meshgrid(np.arange(n-1),np.arange(k if wrap else k-1),indexing='ij');return mk(name,v.reshape(-1,3),np.stack([i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j],-1).reshape(-1,4),m)
    def ell(c,r_,m,R=np.eye(3)):
        u,w=np.meshgrid(np.linspace(0,np.pi,21),np.linspace(0,2*np.pi,32,endpoint=False),indexing='ij');return grid('bowl',BX+A(*c)+(np.stack([np.sin(u)*np.cos(w),np.cos(u),np.sin(u)*np.sin(w)],-1)*A(*r_))@np.asarray(R).T,m)
    def wire(path,r_,m):
        q=np.asarray(path,float);tn=nz(np.gradient(q,axis=0));a_=nz(np.cross(tn,np.broadcast_to(A(.13,.2,.97),q.shape)));b_=np.cross(tn,a_);th=np.linspace(0,2*np.pi,12,endpoint=False)
        return grid('bowl',BX+q[:,None]+r_*(np.cos(th)[None,:,None]*a_[:,None]+np.sin(th)[None,:,None]*b_[:,None]),m)
    cer=lambda n,c,**k:mat(n,**dict(dict(Base_Color=hexc(c),Roughness=.18,Coat_Weight=.8,Coat_Roughness=.04,Subsurface_Weight=.12,Subsurface_Radius=(.05,.04,.03),Subsurface_Scale=.3),**k))[0]
    BOWL=os.environ.get('BOWL','1');TH=np.linspace(0,2*np.pi,96,endpoint=False)
    out_=lambda h:BR*(.62+.38*np.sin(np.clip(h/BHT,0,1)*np.pi/2)**.8) # outer radius at height h
    def body(m,mi,shape=lambda th:1.+0*th):
        hs=np.linspace(0,1,24)**1.5*BHT;pr=[(.001,0.)]+[(out_(h),h) for h in hs]+[(BR-.012,BHT+.014),(BR-.034,BHT+.006)];pi_=[(BR-.036,BHT+.004)]+[(max(out_(h)-.045,.001),max(h,.05)) for h in hs[::-1]]+[(.001,.05)]
        f=lambda pr:np.stack([np.outer([a for a,_ in pr],shape(TH)*np.sin(TH)),np.repeat(np.array([[b] for _,b in pr]),96,1),np.outer([a for a,_ in pr],shape(TH)*np.cos(TH))],-1)
        grid('bowl',BX+f(pr),m);grid('bowl',BX+f(pi_),mi)
        wm=mat('water',Base_Color=hexc('#bfe4f2'),Roughness=.02,Transmission_Weight=.75,IOR=1.33)[0];hw=BHT-.05;rr=np.linspace(.001,out_(hw)-.047,40)
        wv=lambda y:BX+np.stack([np.outer(rr,shape(TH)*np.sin(TH)),np.repeat((hw+y)[:,None],96,1),np.outer(rr,shape(TH)*np.cos(TH))],-1)
        o=grid('water',wv(0*rr),wm);WATER.append(lambda t,a_:setmesh(o,wv(.0055*a_*np.sin(rr*62-t*26)*np.exp(-rr*5)*(1+0*rr)).reshape(-1,3))) # rings run out from the tongue
    def on(th,h,d=0.): r_=out_(h)+d;return A(r_*np.sin(th),h,r_*np.cos(th)) # a point on the outside, th=0 faces the viewer
    def ear(th,m,mi,s=1.,h0=None):
        h0=BHT-.03 if h0 is None else h0;b=on(th,h0,-.012);U=nz(A(np.sin(th)*.12,1,np.cos(th)*.1));N_=nz(A(np.sin(th*.45),0,np.cos(th*.45)));V=nz(np.cross(U,N_));N_=np.cross(V,U)
        for mm,k,off in((m,1.,0.),(mi,.62,.014)):
            u=np.linspace(0,1,16)[:,None];w=np.linspace(0,2*np.pi,28,endpoint=False)[None];wd=.115*s*k*(1-u)**.75*(1-.12*u)+.004;dp=.030*s*(1-u)**.6*(1 if k==1. else .5)+.003
            grid('bowl',BX+b+U*(u*.19*s*k+(.015*s if k<1 else 0))[...,None]+V*(wd*np.cos(w))[...,None]+N_*(dp*np.sin(w)+off)[...,None],mm)
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'bowls.py')).read()) # BOWL=1 cream with a face, 2 lilac and gold, 3 ginger tabby
    BOWLO=[o for o in sc.objects if o.name.split('.')[0] in('bowl','water')]
def key_drink(i): # 4 s: a bowl pops up, she looks, bends down, laps six times and comes back up; drink_hold.py lets the bowl stay a while
    t=i/FPS;w=2*math.pi*t/TL;kb=track(t,(.04,0),(.28,1.10),(.40,1));b=Vector(B2(BX));M=Matrix.Translation(b)@Matrix.Scale(max(kb,.01),4)@Matrix.Translation(-b)
    for o in BOWLO: o.hide_render=kb<.02;o.matrix_world=M
    P_=.29;t0=1.14;t1=t0+6*P_;on_=t0<=t<t1;ph=((t-t0)/P_)%1.;lap=math.sin(math.pi*ph)*on_
    since=(t-t0)%P_ if on_ else max(t-t1,0) if t>=t1 else 9;water_(since,math.exp(-max(t-t1,0)*3) if t>=t0 else 0.)
    k=track(t,(.42,0),(.56,-.05),(1.12,1),(2.90,1),(3.40,-.03),(3.60,0));look=track(t,(.16,0),(.30,1),(2.95,1),(3.2,0))
    lick=float(ss(3.30,3.38,t)*ss(3.60,3.50,t));bl=max(.2*k,track(t,(.40,0),(.52,1),(.58,1),(.72,0)),track(t,(1.95,0),(2.05,1),(2.10,1),(2.22,0)),track(t,(3.08,0),(3.24,1),(3.52,1),(3.72,0)))
    e=track(t,(2.3,0),(2.38,1),(2.50,0));env=track(t,(0,0),(1.2,1),(2.8,1),(4,0))
    return act(cr=k,pit=1.8*lap+9*look*(1-min(max(k,0),1)),yaw=-15*k-4*look*(1-min(max(k,0),1)),roll=4*k,blink=min(bl,1),gy=-13*look,br=math.sin(w),
        tongue=(max(.98*float(ss(0,.30,ph)*ss(1.,.66,ph))*on_,.6*lick),.05 if on_ else .7),ears={-1:(-5*k,-3*k),1:(-5*k+14*e,-3*k-5*e)},ty=[a+env*g*math.sin(3*w-f_) for a,g,f_ in zip(REST_TAIL,(5,8,12),(0,.7,1.4))])
def key_bat(i): # 2.5 s: spots the toy, reaches up and swats at it twice
    t=i/FPS;w=2*math.pi*t/2.5
    k=track(t,(.12,0),(.50,1.04),(.60,1),(1.70,1),(2.25,0));on_=track(t,(.5,0),(.62,1),(1.55,1),(1.72,0));s_=math.sin(2*math.pi*(t-.6)/.52)*on_
    lk=track(t,(.0,0),(.16,1),(1.85,1),(2.2,0));hd=track(t,(.08,0),(.40,1),(1.8,1),(2.4,0));bl=track(t,(2.02,0),(2.12,1),(2.17,1),(2.32,0))
    return act(yaw=-7*hd+2*s_,pit=-7*hd+2.5*s_,roll=6*hd-2*s_,blink=bl,gx=-7*lk+3*s_,gy=5*lk,br=math.sin(w),lean=-2.2*hd,ears={-1:(9*hd+4*s_,-5*hd),1:(9*hd-4*s_,-5*hd)},
        paw=(-(58+9*s_)*k,-(74-22*s_)*k,(30-34*s_)*k,(-8+13*s_)*k),ty=[a+(1-math.cos(w))/2*g*math.sin(3*w-f_) for a,g,f_ in zip(REST_TAIL,(5,8,10),(0,.7,1.4))])
def key_enjoy(i): # 3 s: closes her eyes and leans into the brush, two slow strokes
    t=i/FPS;w=2*math.pi*t/3;k=track(t,(0,0),(.45,1),(2.5,1),(3,0));s_=math.sin(2*math.pi*(t-.45)/1.03)*track(t,(.4,0),(.65,1),(2.3,1),(2.55,0))
    return act(yaw=4*k+3*s_,pit=-9*k+2*s_,roll=-7*k-4*s_,blink=track(t,(.05,0),(.38,1),(2.55,1),(2.85,0)),br=1.3*math.sin(w),lean=1.6*k+1.2*s_,ears={-1:(-11*k-3*s_,-6*k),1:(-11*k+3*s_,-6*k)},
        ty=[a+(1-math.cos(w))/2*g*math.sin(2*w-f_) for a,g,f_ in zip(REST_TAIL,(4,7,9),(0,.7,1.4))])
def key_idle(i): # 4 s: barely moving, for when you concentrate
    t=i/FPS;w=2*math.pi*t/TL;env=(1-math.cos(w))/2;bl=track(t,(2.45,0),(2.58,1),(2.66,1),(2.84,0));e=track(t,(1.2,0),(1.3,1),(1.45,0))
    return act(yaw=3.2*math.sin(w)*env,pit=1.2*env,roll=-2.4*env,blink=bl,gx=2*math.sin(w)*env,br=math.sin(w),ears={-1:(0,0),1:(9*e,-3*e)},ty=[a+env*g*math.sin(2*w-f_) for a,g,f_ in zip(REST_TAIL,(5,9,13),(0,.7,1.4))])
def key_wag(i): # 2 s: a happy flick of the tail, nothing else
    t=i/FPS;w=math.pi*t;env=(1-math.cos(w))/2
    return act(yaw=1.5*math.sin(w)*env,roll=-1.5*env,br=math.sin(w)*env,ty=[a+env*g*math.sin(3*w-f_) for a,g,f_ in zip(REST_TAIL,(13,20,26),(0,.7,1.4))])
if ACT in('read','take'): # round glasses and an open picture book
    def tube(name,path,r,m,closed): # round wire along a path
        p=np.asarray(path,float);n=len(p);K=14;tn=nz(np.roll(p,-1,0)-np.roll(p,1,0)) if closed else nz(np.gradient(p,axis=0))
        a_=np.cross(tn,np.broadcast_to(A(.13,.97,.2),p.shape));a_=nz(a_);b_=np.cross(tn,a_);th=np.linspace(0,2*np.pi,K,endpoint=False)
        v=(p[:,None]+r*(np.cos(th)[None,:,None]*a_[:,None]+np.sin(th)[None,:,None]*b_[:,None])).reshape(-1,3)
        i,j=np.meshgrid(np.arange(n if closed else n-1),np.arange(K),indexing='ij');i2=(i+1)%n;q=np.stack([i*K+j,i2*K+j,i2*K+(j+1)%K,i*K+(j+1)%K],-1).reshape(-1,4);return mk(name,v,q,m)
    STY=os.environ.get('STY','gold');GRY=float(os.environ.get('GRY','.150'));FW=float(os.environ.get('FW',{'gold':'.0068','rose':'.0068'}.get(STY,'.0135')))
    metal=lambda n,c:mat(n,Base_Color=hexc(c),Roughness=.2,Metallic=1.)[0]
    def acetate(c,c2=None): # translucent plastic, plain or mottled like tortoiseshell
        m,nt,b=mat('frame',Base_Color=hexc(c),Roughness=.12,Coat_Weight=.8,Coat_Roughness=.05,Subsurface_Weight=.35,Subsurface_Radius=(.05,.04,.05),Subsurface_Scale=.4)
        if c2:
            n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=9;n.inputs['Detail'].default_value=3;r=nt.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.42;r.color_ramp.elements[1].position=.58
            r.color_ramp.elements[0].color=(*hexc(c2),1);r.color_ramp.elements[1].color=(*hexc(c),1);nt.links.new(n.outputs[0],r.inputs[0]);nt.links.new(r.outputs[0],b.inputs['Base Color'])
        return m
    gf={'gold':lambda:metal('frame','#e4b050'),'rose':lambda:metal('frame','#d98f7e'),'lilac':lambda:acetate('#b9a2d6'),'shell':lambda:acetate('#b57a45','#5b3320'),'brow':lambda:metal('frame','#d9982f'),'lens':lambda:metal('frame','#d9982f')}[STY]()
    if STY=='brow': FW=.0055;brow=acetate('#22365a')
    GR,GC=float(os.environ.get('GR','.185')),A(float(os.environ.get('GCX','.232')),float(os.environ.get('GGY','-.250')),float(os.environ.get('GCZ','.345')))
    th=np.linspace(0,2*np.pi,72,endpoint=False)
    if STY!='lens':
        for sg in(-1,1):
            c=GC*A(sg,1,1);ex_=nz(A(1,0,-.30*sg));ey_=nz(A(0,1,.10))
            tube('hat',posed(c+GR*(np.cos(th)[:,None]*ex_+GRY/GR*np.sin(th)[:,None]*ey_)),FW*HS,gf,True)
            t=np.linspace(0,1,14)[:,None];p0=c+sg*GR*ex_+A(0,.03,0);p1=A(sg*.475,.05,-.08);tube('hat',posed(p0+(p1-p0)*t+A(sg*.075,0,.03)*np.sin(np.pi*t)),.9*FW*HS,gf,False)
        if STY=='brow': # a navy upper half on a gold wire
            for sg in(-1,1):
                c=GC*A(sg,1,1);h=np.linspace(-.06*np.pi,1.06*np.pi,44);tube('hat',posed(c+GR*(np.cos(h)[:,None]*nz(A(1,0,-.30*sg))+GRY/GR*np.sin(h)[:,None]*nz(A(0,1,.10)))+A(0,.004,.002)),.0145*HS,brow,False)
        t=np.linspace(-1,1,16)[:,None];x0=GC[0]-GR*.94;tube('hat',posed(np.concatenate([x0*t,GC[1]+.045+.022*(1-t*t),GC[2]+.034+.012*(1-t*t)],1)),FW*HS,gf,False)
    CH=os.environ.get('CHAIN','strand' if STY=='gold' else '')
    def chain(): # an eyeglass chain: hangs from the temples in a loop beside each cheek and goes behind the neck
        perl=mat('pearl',Base_Color=hexc('#f4e6da'),Roughness=.22,Metallic=.35,Coat_Weight=1.,Coat_Roughness=.03,Sheen_Weight=.3)[0];S_=float(os.environ.get('CS','1'));CP=[tuple(map(float,p.split(','))) for p in os.environ.get('CP','.490,-.140,.205 .530,-.42,.21 .525,-.74,.20 .44,-.97,.13 .30,-1.0,-.08 .12,-.80,-.36').split()]
        def ball(c,r,m=None):
            u,w=np.meshgrid(np.linspace(0,np.pi,13),np.linspace(0,2*np.pi,20,endpoint=False),indexing='ij');v=posed((A(*c)+r*np.stack([np.sin(u)*np.cos(w),np.cos(u),np.sin(u)*np.sin(w)],-1)).reshape(-1,3));i,j=np.meshgrid(np.arange(12),np.arange(20),indexing='ij')
            mk('hat',v,np.stack([i*20+j,i*20+(j+1)%20,(i+1)*20+(j+1)%20,(i+1)*20+j],-1).reshape(-1,4),m or perl)
        for sg in(-1,1):
            cp=[tuple(map(float,p.split(','))) for p in os.environ.get('CPR','.490,-.140,.205 .550,-.40,.20 .605,-.68,.10 .625,-.90,-.08 .55,-.98,-.34 .36,-.80,-.65').split()] if sg>0 else CP;P=np.array([[sg*x,y,z] for x,y,z in cp]);P=np.concatenate([[2*P[0]-P[1]],P,[2*P[-1]-P[-2]]]);u=np.linspace(0,1,40)[:,None]
            C=np.concatenate([.5*(2*P[k+1]+(P[k+2]-P[k])*u+(2*P[k]-5*P[k+1]+4*P[k+2]-P[k+3])*u**2+(3*P[k+1]-P[k]-3*P[k+2]+P[k+3])*u**3) for k in range(len(P)-3)]) # Catmull-Rom
            L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]);pt=lambda d:np.array([np.interp(d,L,C[:,q]) for q in range(3)]);d,n=0.,0;ln=.040*S_
            if CH in('strand','grad'): # pearls all the way, a tiny gold bead between them, a gold cap where it joins the temple
                PR=float(os.environ.get('PR','.020'));ball(pt(0),.014,gf);d=.011
                while d<L[-1]:
                    r=PR if CH=='strand' else PR*(.8+.6*np.sin(np.pi*min(d/(.62*L[-1])*.5,1))**2)
                    ball(pt(d+r),r);d+=2*r+.004;ball(pt(d),.0085,gf);d+=.004
                pv=B2(posed(pt(0)[None])[0])
                for o in sc.objects:
                    if o.name.startswith('hat') and 'hang' not in o and o.name not in FRAME_: o['hang']=[float(q) for q in pv]
                continue
            while d<L[-1]:
                if CH=='pearl' and n%5==3: ball(pt(d+.021*S_),.027*S_);d+=.043*S_;n+=1;continue
                c=pt(d+ln/2);t_=nz(pt(d+ln)-pt(d));sd=nz(np.cross(t_,A(0,.1,1)));sd=nz(sd+(np.cross(t_,sd)*(.9 if n%2 else -.9)));h=np.linspace(0,2*np.pi,20,endpoint=False)[:,None]
                tube('hat',posed(c+t_*np.cos(h)*ln*.62+sd*np.sin(h)*ln*.38),.0052*S_,gf,True);d+=ln*.86;n+=1
    FRAME_={o.name for o in sc.objects};CH and chain()
    def slab(name,xs,zo,zi,y0,y1,m): # a curved sheet or block, standing up
        n=len(xs);v=np.array([[x,y,z] for y in(y0,y1) for f_ in(zo,zi) for x,z in zip(xs,f_)]);q=[]
        for i in range(n-1): q+=[[i,i+1,2*n+i+1,2*n+i],[n+i+1,n+i,3*n+i,3*n+i+1],[2*n+i,2*n+i+1,3*n+i+1,3*n+i],[i+1,i,n+i,n+i+1]]
        for i in(0,n-1): q.append([i,n+i,3*n+i,2*n+i])
        return v,np.array(q),name,m
    BW,BH=.62,float(os.environ.get('BH','.78'));SLP=.34;cvm,_,_=mat('cover',Base_Color=hexc(os.environ.get('CV','#1f2f4a')),Roughness=.5,Sheen_Weight=.15);pgm,_,_=mat('page',Base_Color=hexc('#f1e3c2'),Roughness=.8);dcm,_,_=mat('gilt',Base_Color=hexc('#d9ab4f'),Roughness=.28,Metallic=.85)
    x=np.linspace(-BW,BW,61);zc=-SLP*np.sqrt(x*x+.05**2)+SLP*.05;parts=[slab('cover',x,zc,zc-.018,0,BH,cvm)]
    for sg in(-1,1):
        u=np.linspace(.012,BW-.03,30);z0=-SLP*np.sqrt(u*u+.05**2)+SLP*.05-.0185;parts.append(slab('page',sg*u,z0,z0-.105*ss(0,.10,u)**.6-.004,.025,BH-.025,pgm))
    def gilt(x0,x1,y0,y1): # a gold bar lying on the cover
        u=np.linspace(x0,x1,max(2,int(abs(x1-x0)/.02)));z=-SLP*np.sqrt(u*u+.05**2)+SLP*.05;parts.append(slab('gilt',u,z+.005,z-.002,y0,y1,dcm))
    for sg in(-1,1):
        X0,X1,Y0,Y1=.115,BW-.045,.05,BH-.05
        for d,w_ in((0,.013),(.030,.006)): # double frame
            a_,b_=sorted((sg*(X0+d),sg*(X1-d)));gilt(a_,b_,Y0+d,Y0+d+w_);gilt(a_,b_,Y1-d-w_,Y1-d);gilt(a_,a_+w_,Y0+d,Y1-d);gilt(b_-w_,b_,Y0+d,Y1-d)
    for y in(.07,.20,.58,.71): gilt(-.045,.045,y*BH/.78,y*BH/.78+.016) # bands on the spine
    cu=bpy.data.curves.new('title','FONT');cu.body=os.environ.get('TT','CLASSICS');cu.font=bpy.data.fonts.load(os.environ['SERIF']) if os.environ.get('SERIF') else cu.font;cu.size=.085;cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=.003;cu.materials.append(dcm);TITLE=link(bpy.data.objects.new('gilt.t',cu))
    ang=math.atan(SLP);cx=(X0+X1)/2;um=nz(A(1,0,-SLP));ORN=D@np.diag([.045,.045,.004])
    gilt(cx-.13,cx+.13,.52*BH/.78,.52*BH/.78+.007);gilt(cx-.13,cx+.13,.36*BH/.78,.36*BH/.78+.007)
    BKR=eul(0,float(os.environ.get('BT','26')),0);BKP=A(-.03,-2.035,float(os.environ.get('BZ','.62')))
    BOOK=[mk(n,v@BKR.T+BKP,q,m) for v,q,n,m in parts]
    fx=BKR@um;fy=BKR@A(0,1,0);fz=np.cross(fx,fy);p=BKR@A(cx,.445*BH/.78,-SLP*(math.hypot(cx,.05)-.05)+.004)+BKP
    TITLE.matrix_world=Matrix(np.vstack([np.c_[C3@np.stack([fx,fy,fz],1),B2(p)],[0,0,0,1]]).tolist())
LENS=[]
def magnifier(): # held up in front of one eye; a real convex lens, so the eye behind it looks bigger
    bpy.context.view_layer.update();e=np.array(EYES[0].matrix_world)@np.r_[np.array([v.co for v in EYES[0].data.vertices]).mean(0),1];back=lambda v:C3.T@np.asarray(v)[:3];eye=back(e)
    a=dict(up=PW[0],lo=PW[1],pw=PW[2],out=PW[3],ty=REST_TAIL,tz=(0,0,0),br=0,lean=0);paw=body_def(bv,WB,a)[WB['pw']>.95].mean(0)
    cam_=A(-.15,.35,7.6);n=nz(cam_-eye);c=eye+n*float(os.environ.get('LD','.34'))+A(*map(float,os.environ.get('LO3','0,-.02,0').split(',')));R_=float(os.environ.get('LR','.225'));print('eye',eye,'paw',paw)
    ex_=nz(np.cross(A(0,1,0),n));ey_=np.cross(n,ex_);th=np.linspace(0,2*np.pi,96,endpoint=False);tube('frame',c+R_*(np.cos(th)[:,None]*ex_+np.sin(th)[:,None]*ey_),.020,gf,True)
    gm,_,_=mat('glass',Base_Color=(1,1,1),Roughness=0.,Transmission_Weight=1.,IOR=1.45);T_=float(os.environ.get('LT','.034'));rc=(R_*R_+T_*T_)/(2*T_);rr=np.linspace(0,R_*.985,26);zf=np.sqrt(rc*rc-rr*rr)-(rc-T_)
    pr=[(q,z) for q,z in zip(rr,zf)]+[(q,-z) for q,z in list(zip(rr,zf))[::-1]];K=96;v=np.array([c+q*(math.cos(t)*ex_+math.sin(t)*ey_)+z*n for q,z in pr for t in th]);m=len(pr)
    i,j=np.meshgrid(np.arange(m-1),np.arange(K),indexing='ij');o=mk('glass',v,np.stack([i*K+j,(i+1)*K+j,(i+1)*K+(j+1)%K,i*K+(j+1)%K],-1).reshape(-1,4),gm);o.visible_shadow=o.visible_diffuse=False;sc.cycles.film_transparent_glass=True
    d=nz(paw+A(*map(float,os.environ.get('GRIP','0,0,.03').split(',')))-c);wood=acetate('#5b3320');p0=c+d*(R_+.02);t=np.linspace(0,1,24)[:,None];tube('frame',p0+d*.09*t,.022,gf,False);L_=np.linalg.norm(paw-p0)+.16;q=p0+d*.08+d*(L_-.08)*t
    tube('frame',q,.034,wood,False);mk('frame',D*.036+q[-1],Q,gf)
def key_read(i): # 6 s loop: quietly reading, the tail stirs a little
    if STY=='lens' and not LENS: pose_at(**read_pose(0));LENS.append(magnifier())
    return read_pose(i)
def read_pose(i):
    t=i/FPS;w=2*math.pi*t/6;bl=track(t,(3.9,0),(4.05,1),(4.14,1),(4.32,0))
    return act(yaw=2+.8*math.sin(w),pit=RP+.7*math.sin(w-.6),roll=2,blink=HL_+(1-HL_)*bl,gx=5*math.sin(2*w),gy=float(os.environ.get('GZE','-20')),paw=PW,br=math.sin(2*w),ears={-1:(0,0),1:(0,0)},ty=[a+g*math.sin(2*w-f_) for a,g,f_ in zip(REST_TAIL,(5,8,12),(0,.7,1.4))])
HL_=float(os.environ.get('HL','.3'));PW=tuple(map(float,os.environ.get('PW','-78,-22,34,6' if os.environ.get('STY')=='lens' else '-62,-14,60,0').split(',')));RP=float(os.environ.get('RP','19'))
def key_take(i): # 1.25 s, from the rest pose to the first frame of the reading loop: paw up, glasses on, the book opens under the paw
    t=i/FPS;a=dict(dict(blink=0,gx=0,gy=0,br=0,paw=(0,0,0,0),ears={-1:(0,0),1:(0,0)}),**act());b=read_pose(0);k=track(t,(.35,0),(1.18,1));bl=track(t,(.30,0),(.42,1),(.50,1),(.68,0))
    o={n:float(mix(a[n],b[n],k)) for n in('yaw','pit','roll','gx','gy','br')};o['blink']=max(bl,b['blink']*k);o['ears']=b['ears'];o['ty']=[float(mix(x,y,k)) for x,y in zip(a['ty'],b['ty'])]
    up=track(t,(.04,0),(.42,1.28),(.62,1.28),(1.0,1));o['paw']=tuple(x*up for x in PW);return o
def props(i): # scale the book and the glasses in
    t=i/FPS;kb=track(t,(.38,0),(.70,1.06),(.86,1));kg=track(t,(.26,0),(.52,1.10),(.64,1));b=Vector(B2(BKP));B_=Matrix.Translation(b)@Matrix.Scale(max(kb,.01),4)@Matrix.Translation(-b)
    for o in BOOK: o.hide_render=kb<.02;o.matrix_world=B_
    TITLE.hide_render=kb<.02;TITLE.matrix_world=B_@TITLE0
    c=Vector(B2(posed(A(0,GC[1],GC[2])[None])[0]));G_=HEAD[0].matrix_world@HEAD0@Matrix.Translation(c)@Matrix.Scale(max(kg,.01),4)@Matrix.Translation(-c) # the glasses were fitted to the reading pose
    for o in sc.objects:
        if o.name.split('.')[0]=='hat':
            o.hide_render=kg<.02;o.matrix_world=G_
            if 'hang' in o: v=Vector(o['hang']);o.matrix_world=Matrix.Translation(G_@v)@Matrix.Scale(max(kg,.01),4)@Matrix.Translation(-v) # the chain hangs straight down however the head is held
if ACT=='take': TITLE0=TITLE.matrix_world.copy();pose_at(**read_pose(0));HEAD0=HEAD[0].matrix_world.inverted()
key={'take':key_take,'read':key_read,'wag':key_wag,'idle':key_idle,'lick':key_lick,'bat':key_bat,'enjoy':key_enjoy,'doze':key_doze,'sleep':key_sleep,'drink':key_drink}.get(ACT,key)
if FRAMES:
    import os;os.makedirs(out,exist_ok=True);bpy.data.objects['set'].hide_render=True
    v=np.array([[x,-2.045,z] for z in(-6,6) for x in(-8,8)],float);pl=mk('ground',v,np.array([[0,1,3,2]]),fl);pl.is_shadow_catcher=True
    sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA';sc.render.use_persistent_data=False;sc.render.image_settings.file_format='PNG'
    fr=[int(x) for x in FRAMES.split(',')] if ':' not in FRAMES else range(*map(int,FRAMES.split(':')))
    for i in fr:
        t1=time.time();pose_at(**key(i));ACT=='take' and props(i);sc.render.filepath=f'{out}/{i:03d}.png';bpy.ops.render.render(write_still=True);print('frame',i,round(time.time()-t1,1),flush=True)
    sys.exit()
sc.render.filepath=out;sc.render.image_settings.file_format='PNG';print('scene',round(time.time()-T0,1));bpy.ops.render.render(write_still=True);print('done',round(time.time()-T0,1))
