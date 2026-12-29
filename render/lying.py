"""Lying on the back, playing with a yarn ball. Same cat as cat.py, with a second body sculpt; cat.py itself is not changed.
usage: like cat.py, e.g. REF=photo.png python lying.py a outdir 480 14 .6 - 0:120 24"""
import os,sys
SIT=os.environ.get('SIT')=='1'  # ACT=flop is sitting -> lying: frames up to the swap use the sitting body (SIT=1), later ones the lying body
HERE=os.path.dirname(os.path.abspath(__file__));src=open(os.path.join(HERE,'cat.py')).read()
def after(anchor,code):
    global src;assert src.count(anchor)==1,(src.count(anchor),anchor);src=src.replace(anchor,anchor+code)
def swap(a,b):
    global src;assert src.count(a)==1,(src.count(a),a);src=src.replace(a,b)
# ---------------------------------------------------------------- body: spine along -y, belly +z, all four legs in the air
GEO='''FLOOR=-2.045;CEN=A(0,-1.35,-.3);RP0=(.54,-1.77,-.30)
def basis(up,fw): up=nz(A(*up));fw=A(*fw);fw=nz(fw-up*(up@fw));return np.stack([np.cross(up,fw),up,fw],1)
ROOT0=basis((-.90,.10,.40),(.10,.74,.67))
'''
BODY1=r'''
def frame(f,sole): # paw axes as columns: toes +z, sole -y
    f=nz(A(*f));y=-A(*sole);y=nz(y-f*(y@f));return np.stack([np.cross(y,f),y,f],1)
LIMBS=[]
for s in(-1,1): LIMBS.append(dict(k='F',s=s,S=A(s*.23,-.93,-.04),E=A(s*.40,-1.20,.20),W=A(s*.35,-1.10,.58),r=(.165,.125,.102),R=frame((-s*.10,.12,1),(-s*1,-.1,.15)),ps=1.04))
for s in(-1,1): LIMBS.append(dict(k='H',s=s,S=A(s*.24,-1.68,-.12),E=A(s*.45,-1.44,.24),W=A(s*.36,-1.83,.47),r=(.235,.150,.100),R=frame((-s*.12,.80,.60),(-s*.10,-.60,.80)),ps=1.0))
for l in LIMBS: l['C']=l['W']+l['R']@A(0,-.02,.10 if l['k']=='F' else .07);l['l1'],l['l2']=np.linalg.norm(l['E']-l['S']),np.linalg.norm(l['W']-l['E'])
_b=(A(0,-1.93,-.42)-CEN)@ROOT0.T+A(*RP0)  # the tail lies on the floor and curls round to the front
TAILP=[(q-A(*RP0))@ROOT0+CEN for q in(_b,A(_b[0]+.24,FLOOR+.14,_b[2]+.16),A(_b[0]+.50,FLOOR+.16,_b[2]+.42),A(_b[0]+.60,FLOOR+.42,_b[2]+.58))]
def torso(p):
    d=ell(p,(0,-.62,-.28),(.25,.36,.25));d=smin(d,ell(p,(0,-1.0,-.26),(.355,.44,.33)),.22)
    d=smin(d,ell(p,(0,-1.40,-.31),(.40,.46,.375)),.2);return smin(d,ell(p,(0,-1.70,-.36),(.385,.33,.34)),.15)
def paw_l(p,l): return paw((p-l['C'])@l['R'],(0,0,0),l['ps'])
def limb(p,l):
    r=l['r'];d=smin(cap(p,l['S'],l['E'],r[0],r[1]),cap(p,l['E'],l['W'],r[1]*.98,r[2]),.05);return smin(d,paw_l(p,l),.05)
def tail_d(p):
    d=np.full(p.shape[:-1],9.)
    for i in range(3): d=smin(d,cap(p,TAILP[i],TAILP[i+1],.105-.009*i,.096-.009*i),.03)
    return d
def body_sdf(p):
    d=torso(p)
    for l in LIMBS: d=smin(d,limb(p,l),.10)
    return smin(d,tail_d(p),.06)
def limbinfo(p): # nearest limb, coordinate along it (0 hip, 1 knee, 2 ankle, 3 paw), weight against the torso
    D_=[];S_=[]
    for l in LIMBS:
        a,b=l['E']-l['S'],l['W']-l['E'];t1=np.clip((p-l['S'])@a/(a@a),0,1);t2=np.clip((p-l['E'])@b/(b@b),0,1)
        d1,d2,d3=cap(p,l['S'],l['E'],*l['r'][:2]),cap(p,l['E'],l['W'],*l['r'][1:]),paw_l(p,l)
        D_.append(np.minimum(np.minimum(d1,d2),d3));S_.append(np.where(d3<np.minimum(d1,d2)-.004,2.5,np.where(d2<d1,1+t2,t1)))
    D_=np.array(D_);i=D_.argmin(0);j=np.arange(len(p));return i,np.array(S_)[i,j],D_[i,j],D_
def beans(l): # pads in the paw's own frame: (centre, radii)
    return [((0,-.078,-.005),(.066,.034,.050))]+[((x,-.066,z),(.025,.026,.031)) for x,z in((-.090,.098),(-.034,.146),(.034,.146),(.090,.098))]
'''
after("    for i in range(3): d=smin(d,cap(p,TAILP[i],TAILP[i+1],.085-.012*i,.073-.012*i),.05)\n    return d\n",GEO+("LIMBS=[]\n" if SIT else BODY1))
if not SIT: swap("mesh(body_sdf,(-.62,-2.08,-1.35),(1.42,-.25,.55),.0165)","mesh(body_sdf,(-1.25,-2.95,-1.15),(1.05,-.2,1.0),.0155)")
if not SIT: after("t=ss(.9,1.02,x)*ss(-1.6,-1.7,y);return mix(c,mix(CREAM,DARK,(.6*ss(0,.8,np.sin(z*22)))[:,None]),t[:,None])\n",r'''
def body_color(p,n):
    x,y,z=p.T;wob=.05*noise3(p,6,9);i,s,dl,_=limbinfo(p);dt=torso(p);on=ss(.0,.09,dt)
    c=mix(CREAM,TAUPE,(.25+.3*ss(-.2,.7,noise3(p,5,21)))[:,None])
    st=ss(.2,.9,np.sin(y*15+wob*16))*ss(-.12,-.28,z);c=mix(c,TAUPE*.8,(.6*st)[:,None])
    c=mix(c,WHITE,(ss(-.30,-.14,z+wob)*ss(.40,.27,np.abs(x)+wob*.5))[:,None])
    band=ss(.0,.75,np.sin(s*11+wob*12))*ss(1.7,1.5,s)*ss(.25,.45,s);lc=mix(mix(CREAM,WHITE,.35),DARK,(.62*band)[:,None]);lc=mix(lc,WHITE,ss(1.40,1.62,s+wob*.8)[:,None])
    c=mix(c,lc,on[:,None])
    tl=ss(.05,.0,tail_d(p))*ss(.03,.10,dt)*(dl>.03);u=y*9-x*14;return mix(c,mix(CREAM,DARK,(.6*ss(0,.8,np.sin(u*1.3)))[:,None]),tl[:,None])
''')
if not SIT: after("return np.where(y>-.42,8e3,d)\n",r'''
def body_attr(p,n):
    x,y,z=p.T;cz=P['curl'];i,s,dl,_=limbinfo(p);dt=torso(p);on=ss(.0,.10,dt)*(dl<.06);belly=ss(-.32,-.05,z)*ss(.40,.2,np.abs(x))*(1-on)
    L=mix(.080,.150,belly);LL=np.interp(s,[0,.6,1.2,2,2.5],[.085,.075,.055,.040,.030]);L=mix(L,LL,on)
    up=np.array([l['E']-l['S'] for l in LIMBS]);lo=np.array([l['W']-l['E'] for l in LIMBS]);toe=np.array([l['R'][:,2] for l in LIMBS])
    k1=ss(.85,1.15,s)[:,None];k2=ss(1.85,2.1,s)[:,None];lcmb=mix(mix(nz(up)[i],nz(lo)[i],k1),toe[i],k2)
    comb=nz(np.stack([x*.6,np.full_like(x,-1.),np.where(z>-.25,.25,-.2)],-1));comb=mix(comb,lcmb,on[:,None])
    tl=ss(.05,.0,tail_d(p))*ss(.03,.10,dt)*(dl>.03);td=np.array([nz(TAILP[k+1]-TAILP[k]) for k in range(3)]);ti=np.array([cap(p,TAILP[k],TAILP[k+1],0,0) for k in range(3)]).argmin(0);comb=mix(comb,td[ti],tl[:,None]);L=mix(L,.075,tl)
    amp=mix(.008,.014,belly)*mix(1,.22,on)*cz;col=body_color(p,n)
    for l in LIMBS:
        q=(p-l['C'])@l['R']/l['ps'];gx=np.min([np.abs(q[:,0]-g) for g in(-.064,0,.064)],0);k=ss(.012,.002,gx)*ss(.05,.10,q[:,2])*(ln(q)<.3)*ss(.05,.0,q[:,1])
        col=mix(col,PINK*.75,(.6*k)[:,None]);L=L*mix(1,.45,k)
        b=np.min([ell(q,c,r) for c,r in beans(l)],0);L=L*mix(.12,1,ss(.0,.022,b));L=np.where(b<.002,0,L)
    return dict(len=L,comb=comb,col=col,lift=mix(.60,.38,on),clump=mix(mix(.62,.52,belly),.40,on),amp=amp,freq=mix(1.05,1.25,belly),csize=80,rad=mix(mix(.0013,.00115,belly),.00105,on))
def body_den(p):
    x,y,z=p.T;d=mix(46e3,78e3,ss(-.32,-.05,z));return np.where(y>-.42,8e3,d)
''')
# softer closed eyes: longer lid fur in the coat colour hides the rim of the socket
swap("lc=lambda p:mix(mix(CREAM,TAUPE,.9),hexc('#2c1f1a')","lc=lambda p:mix(mix(CREAM,TAUPE,.42),hexc('#2c1f1a')")
swap("dict(len=.024*ss(.22,.5,edge(p))+.006,","dict(len=.050*ss(.16,.5,edge(p))+.006,")
# ---------------------------------------------------------------- scene: toe beans, yarn ball, pose, animation
after("ACT=os.environ.get('ACT','wave')\n",r'''
BR=.255
HEAD0=basis((-.60,.78,.05),(.13,.08,1.))
RPOS=A(.54,-1.76986,-.30)  # torso centre in the world
def m44(R,t): m=np.eye(4);m[:3,:3]=C3@R@C3.T;m[:3,3]=B2(t);return Matrix(m.tolist())
pm,_,_=mat('pads',Base_Color=hexc('#ec9a98'),Roughness=.5,Subsurface_Weight=.5,Subsurface_Radius=(.03,.012,.01),Subsurface_Scale=.6,Coat_Weight=.12,Coat_Roughness=.35)
def pads_sdf(q): 
    d=np.full(q.shape[:-1],9.)
    for c,r in beans(None): d=np.minimum(d,ell(q,c,A(*r)*1.10))
    m=q.copy();m[...,0]=np.abs(m[...,0]);return smin(d,ell(m,(.036,-.076,-.026),(.036,.034,.032)),.02)
PADS=[]
if not SIT: pv,pt=mesh(pads_sdf,(-.15,-.14,-.12),(.15,0.,.21),.0045)
for l in ([] if SIT else LIMBS): PADS.append(mk('pads',pv*l['ps'],pt,pm))
# yarn ball: wound bundles of thread over a core
yr=np.random.default_rng(4);YC=hexc('#f4a9bd');ym,_,_=mat('yarn',attr='col',Roughness=.9,Sheen_Weight=.7,Sheen_Roughness=.4,Subsurface_Weight=.2,Subsurface_Radius=(.03,.015,.015),Subsurface_Scale=.5)
yc,_,_=mat('yarncore',Base_Color=YC*.55,Roughness=1.)
yq=[];ycol=[];K_=64
for b in range(17):
    ax_=nz(yr.normal(size=3));e1=nz(np.cross(ax_,nz(yr.normal(size=3))));e2=np.cross(ax_,e1);a=np.linspace(0,2*np.pi,K_)
    for j in range(6):
        h=(j-2.5)*.037+yr.normal()*.003;R_=BR-.030+.034*(b/17);c_=np.sqrt(max(R_*R_-h*h,1e-4))
        yq.append(ax_*h+c_*(np.outer(np.cos(a),e1)+np.outer(np.sin(a),e2)));ycol.append((YC if b%4 else hexc('#fbd9c9'))*yr.normal(1,.05))
yq=np.array(yq)
def yarn(name,q,rad,col): # two-ply twist so it reads as wool
    out_=[];cl=[];n=q.shape[1]*4;u=np.linspace(0,q.shape[1]-1,n);i0=np.minimum(u.astype(int),q.shape[1]-2);f=(u-i0)[None,:,None];d=q[:,i0]*(1-f)+q[:,i0+1]*f
    tg=nz(np.gradient(d,axis=1));no=nz(d);bi=np.cross(tg,no);ph=np.linspace(0,1,n)*2*np.pi*TW
    for k in(0,np.pi): out_.append(d+rad*.62*(no*np.cos(ph+k)[None,:,None]+bi*np.sin(ph+k)[None,:,None]));cl.append(col)
    q2=np.concatenate(out_);o=curves(name,q2,np.full(len(q2),rad*.78),ym,np.concatenate(cl));r=np.full(q2.shape[:2],rad*.78,np.float32);o.data.attributes['radius'].data.foreach_set('value',r.ravel());return o
TW=20;BALLO=[yarn('yarn',yq,.0195,np.array(ycol)),mk('core',D*(BR-.045),Q,yc),mk('core',-D*(BR-.045),Q,yc)]
# skinning: torso + (upper, lower, paw) per leg + three tail joints
def weights(p):
    if SIT: return None
    i,s,dl,D_=limbinfo(p);dt=torso(p);W_=[]
    share=np.exp(-np.clip(D_,-.2,1)/.018);share/=share.sum(0);on=ss(-.02,.13,dt)
    for j,l in enumerate(LIMBS):
        a,b=l['E']-l['S'],l['W']-l['E'];ta=(p-l['E'])@nz(nz(a)+nz(b));tb=(p-l['W'])@nz(b);kl=ss(-.09,.09,ta);kp=ss(-.05,.05,tb);m=share[j]*on*(dl<.12)
        W_+=[m*(1-kl)*(1-kp),m*kl*(1-kp),m*kp]
    tl=ss(.06,.0,tail_d(p))*ss(.0,.08,dt)*(dl>.03);g=[]
    for k in range(3):
        u=TAILP[k+1]-TAILP[k];g.append(ss(0,.7,np.clip((p-TAILP[k])@u/(u@u),0,1)))
    W_+=[tl*g[0],tl*g[1],tl*g[2]];return [w.astype(np.float32) for w in W_]
def legrot(a,b,n): a=nz(b-a);n=nz(n-a*(n@a));return np.stack([a,n,np.cross(a,n)],1)
def solve(l,T,Rp): # two-bone IK towards wrist T, elbow stays on its own side
    S=l['S'];d=T-S;L_=np.linalg.norm(d);m=(l['l1']+l['l2'])*.985
    if L_>m: d=d*m/L_;L_=m
    L_=max(L_,abs(l['l1']-l['l2'])+.05);T=S+nz(d)*L_;u=nz(d);x_=(l['l1']**2-l['l2']**2+L_**2)/(2*L_);h=math.sqrt(max(l['l1']**2-x_**2,1e-6))
    p0=l['E']-S;u0=nz(l['W']-S);pole=nz(p0-u0*(p0@u0));v=nz(pole-u*(pole@u));E=S+u*x_+v*h
    n0=np.cross(u0,pole);n1=np.cross(u,v);r1=legrot(S,E,n1)@legrot(S,l['E'],n0).T;r2=legrot(E,T,n1)@legrot(l['E'],l['W'],n0).T
    return [(r1,S,S),(r2,l['E'],E),(Rp,l['W'],T)]
WB_,WBQ_=weights(bv),weights(bq[:,0])
def skin_def(p,W_,B_,br):
    e=lambda v:v if p.ndim==2 else np.broadcast_to(v[:,None],p.shape[:2])
    r=np.zeros_like(p)
    for w,(R,a,b) in zip(W_[:12],B_):
        k=np.nonzero(w>1e-3)[0];q=p[k];wk=w[k][:,None] if p.ndim==2 else w[k][:,None,None];r[k]+=wk*((q-a)@R.T+b-q)
    p=p+r
    return p
def tail_def(p,W_,ty,tz):
    e=lambda v:v if p.ndim==2 else np.broadcast_to(v[:,None],p.shape[:2])
    for k in(2,1,0): p=rot(p,TAILP[k],(.66,0,.75),e(W_[12+k])*ty[k]);p=rot(p,TAILP[k],(-.75,0,.66),e(W_[12+k])*tz[k])
    return p
def squash(v): # rest on the floor instead of going through it
    y=v[...,1];f=FLOOR+.006;k=.09;v[...,1]=np.where(y<f+k,f+k*np.exp(np.minimum((y-f-k)/k,0)),y);return v
for o in TG,: o.hide_render=True
def pose_play(ball,brot,paws,prot,size=1.,rock=0.,lift=0.,root=None,Rh=None,neck=(0,-.56,-.12),sit=None,hy=0.,hp=0.,hr=0.,hoff=(0,0,0),blink=0.,ears=None,br=0.,ty=(0,0,0),tz=(0,0,0),gaze=1.):
    RT,RP=root or (ROOT0@eul(rock,0,0),RPOS)
    # rock turns about the spine (local y)
    w=lambda v:(v-CEN)@RT.T+RP+A(0,lift,0);iw=lambda v:(v-RP-A(0,lift,0))@RT+CEN
    bl=iw(A(*ball));B_=[]
    for l,t,r in ([] if SIT else zip(LIMBS,paws,prot)):
        track_,off=t;T=mix(l['W'],bl+(l['W']-BALL0),track_)+A(*off);R=l['R']@eul(*r)@l['R'].T;B_+=solve(l,T,R)
    def f(p,W_):
        q=tail_def(skin_def(p,W_,B_,br),W_,ty,tz);d=q-CEN;g=np.exp(-((d/A(.6,.6,.6))**2).sum(-1));return squash(w(q+d*(g*br*.022)[...,None]))
    if SIT: f=lambda p,W_:(lambda v:mix(v,squash(v.copy()),sit['sq']))(w(body_def(p,W_,sit)))
    setmesh(O['body'],f(bv,WB if SIT else WB_));setcurve(O['bodyfur'],f(bq,WBQ if SIT else WBQ_))
    for j,(l,o) in enumerate(zip(LIMBS,PADS)):
        R,a,b=B_[3*j+2];o.matrix_world=m44(RT@R@l['R'],w((l['C']-a)@R.T+b))
    for o in RIB:o.matrix_world=m44(RT,w(np.zeros(3)))
    for o in BALLO:o.matrix_world=m44(brot,A(*ball))@Matrix.Scale(max(size,.01),4);o.hide_render=size<.03
    Nw=w(A(*neck))+A(*hoff);Rh=(HEAD0 if Rh is None else Rh)@eul(hy,hp,hr);M=Rh@RH.T;D4=m44(M,Nw-M@(PV+HD))
    ez=ears or {-1:(0,0),1:(0,0)};setmesh(O['head'],posed(ear_def(hv,WE,ez)));setcurve(O['headfur'],posed(ear_def(hq,WEQ,ez)))
    for o in HEAD:o.matrix_world=D4
    g=nz((A(*ball)-Nw-Rh@A(0,.3,.1))@Rh);gx=float(np.clip(math.degrees(math.atan2(g[0],g[2])),-13,13))*gaze;gy=float(np.clip(math.degrees(math.asin(g[1])),-10,10))*gaze
    for o,c in zip(EYES,EC):o.matrix_world=D4@mat4(eul(gx,-gy,0),posed(c[None])[0])
    for o1,o2,c,ax,u in LIDS:
        e=mix(OPEN[u],SHUT[u],blink);M_=D4@mat4(axang(ax,-e),c)@Matrix.Scale(1+LS*ss(.55,1,blink),4);o1.matrix_world=M_;o2.matrix_world=M_;o2.hide_render=blink<.03
BALL0=A(0,-1.24,.84);BW=(BALL0-CEN)@ROOT0.T+RPOS;print('ball rest',BW)
PT=5.0
def spin(ax,d): return axang(tuple(B2(nz(A(*ax)))),d)
def yrot(ax,d): return C3.T@axang(tuple(B2(nz(A(*ax)))),d)@C3
def slerp(Ra,Rb,k):
    q=Matrix((Rb@Ra.T).tolist()).to_quaternion();a,ang=q.to_axis_angle()
    if ang>math.pi: a,ang=-a,ang-2*math.pi
    return np.array(Matrix.Rotation(ang*k,3,a))@Ra
def key_flop(i): # 1.75 s, 42 frames: a ball appears, she looks, tips over onto her back and catches it; ends on frame 0 of the play loop
    t=i/FPS;d=key_play(0);y,p_,r_=P['pose']
    look=track(t,(.16,0),(.40,1));k=track(t,(.50,0),(.62,-.045),(1.10,1.03),(1.24,1));kh=track(t,(.52,0),(.66,-.03),(1.16,1.04),(1.32,1))
    root=(slerp(np.eye(3),ROOT0,k),mix(CEN,RPOS,k)-A(0,.13*math.sin(math.pi*min(max(k,0),1)),0))
    Rh=slerp(eul(y,p_,r_-3),HEAD0,kh);fade=1-min(max(kh,0),1)
    # the ball pops up on the floor, a paw flips it up while she rolls over, it lands between the paws
    G=A(.86,FLOOR+BR-.01,.62);size=track(t,(.04,0),(.20,1.1),(.28,1));u=min(max((t-.86)/(1.46-.86),0),1);land=track(t,(1.44,0),(1.52,1),(1.68,0))
    ball=mix(G,BW,u)+A(0,4*.62*u*(1-u)-.05*land,0)+A(0,.10*abs(math.sin(math.pi*(t-.06)/.22))*(.06<t<.28),0)
    brot=yrot((.2,.1,1),360*(1-u));g=track(t,(.62,0),(1.12,1));ct=track(t,(1.30,0),(1.46,1))
    paws=[];wait=lambda s:(s*.12,.05,.03)
    for j,(tr,off) in enumerate(d['paws']):
        s=-1 if j%2==0 else 1;st=A(-s*.03,-.42,-.22) if j<2 else A(s*.10,-.10,-.10)
        paws.append((ct if j<2 else 0.,mix(st,A(*off)+(1-ct)*A(*wait(s))*(j<2),g)))
    e=track(t,(.10,0),(.22,1),(.5,.6),(1.2,0));bl=track(t,(.70,0),(.84,1),(.98,1),(1.14,0))
    up=track(t,(.55,0),(.85,1));sit=dict(sq=min(max(4*k,0),1),up=-45*up,lo=-50*up,pw=25*up,out=-6*up,ty=REST_TAIL,tz=(0,0,0),br=0.,lean=0.)
    return dict(ball=ball,size=size,brot=brot,paws=paws,prot=[tuple(g*x for x in q) for q in d['prot']],root=root,Rh=Rh,neck=mix(PV+HD,A(0,-.56,-.12),min(max(k,0),1)),sit=sit,
        hy=7*look*fade+d['hy']*g,hp=9*look*fade-5*g*(1-ct)+d['hp'],hr=5*look*fade+d['hr'],blink=bl,br=0.,ears={-1:(9*e,0),1:(9*e,0)},ty=d['ty'],tz=d['tz'],gaze=look)
def key_play(i):
    t=i/FPS;w=2*math.pi*t/PT
    # 1 pats it from paw to paw, 2 tosses it up, 3 hugs it and kicks with the hind feet
    pat=track(t,(0,0),(.25,1),(1.0,1),(1.25,0));sw=math.sin(2*math.pi*t/.62)*pat
    t0,t1=1.50,2.34;fl=t0<=t<t1;h=(4*.64*((t-t0)/(t1-t0))*(1-(t-t0)/(t1-t0))) if fl else 0
    dip=track(t,(1.18,0),(1.38,1),(1.50,0))+track(t,(2.34,0),(2.45,1),(2.66,0));hug=track(t,(2.55,0),(2.88,1),(4.15,1),(4.65,0))
    air=track(t,(1.50,0),(1.66,1),(2.14,1),(2.34,0))
    kick=track(t,(2.80,0),(2.95,1),(4.0,1),(4.2,0));kk=math.sin(2*math.pi*(t-2.85)/.34)*kick
    ball=BW+A(.085*sw-.17*hug,h-.08*dip-.09*hug+.015*abs(sw),.05*hug)
    tw=360*track(t,(1.45,0),(2.35,1))+22*sw;brot=yrot((.2,.1,1),-tw)@yrot((1,0,0),10*kk)
    tr=1-air
    f=lambda s:(tr,(s*(.10*air+.030*max(-s*sw,0)-.035*hug),.02*sw*s,.10*air*0+.05*air-.04*hug+.05*max(s*sw,0)))
    hk=lambda s:(0.,(-s*.05*hug,.10*hug+s*.10*kk+.03*air,.05*hug+s*.115*kk+.03*math.sin(2*w+s)*(1-hug)-.0*air))
    paws=[f(-1),f(1),hk(-1),hk(1)]
    prot=[(0,-16*air+10*sw,0),(0,-16*air-10*sw,0),(0,-14*kk+6*math.sin(2*w),0),(0,14*kk+6*math.sin(2*w+1.5),0)]
    bl=max(track(t,(.55,0),(.63,1),(.67,1),(.79,0)),track(t,(2.62,0),(2.88,1),(4.05,1),(4.35,0)))
    e=track(t,(1.3,0),(1.5,1),(2.2,1),(2.5,0));tk=track(t,(4.55,0),(4.63,1),(4.75,0))
    return dict(ball=ball,brot=brot,paws=paws,prot=prot,rock=3.5*sw*.6+3*math.sin(w)*0-3*hug+1.5*kk,lift=.0,hy=3*sw+4*air-2*hug,hp=-7*air+9*hug+2*kk*.6,hr=-3*sw-3*air+6*hug,
        blink=min(bl,1),br=math.sin(2*w),ears={-1:(10*e-9*hug+14*tk,-5*hug),1:(10*e-9*hug,-5*hug)},ty=[g*math.sin(2*w-f_)+g*.4*kk*0 for g,f_ in((8,0),(12,.7),(18,1.4))],tz=[g*max(0,math.sin(2*w-1.3-f_)) for g,f_ in((3,0),(6,.5),(10,1.))])
''')
swap("sc.render.resolution_y=int(W*1.25)","sc.render.resolution_y=W;cam.sensor_height=28*640/600")
swap("pose_at(**key(i));sc.render.filepath","pose_play(**(key_flop if ACT=='flop' else key_play)(i));sc.render.filepath")
if not os.environ.get('REF'): print('NOTE: no REF photo, face markings will not match the shipped clips')
exec(compile(src,'play_cat.py','exec'),dict(globals(),__name__='__main__'))
