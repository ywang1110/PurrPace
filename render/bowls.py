# Water bowls, run inside cat.py with its helpers.
ink=cer('ink','#6b4a3f',Roughness=.35)
def smile(cer_ink,h=.19,s=1.,m=.004): # closed happy eyes, a nose, a small w-shaped mouth and whiskers
    for sg in(-1,1):
        t=np.linspace(-1,1,16);wire([on(sg*.42*s+.115*s*q,h+.030*(1-q*q)*s,.004) for q in t],.0085,ink)
        wire([on(sg*.055*s+.055*s*q,h-.052-.018*(1-q*q)*s,m) for q in t],.0062,ink)
        for a,b in((.0,.012),(-.034,-.012)): wire([on(sg*(.74+.24*q)*s,h-.035+a+b*q,.004) for q in np.linspace(0,1,8)],.0045,ink)
if BOWL=='1':
    c=cer('cream','#fbf3e6');k=cer('pink','#f3a9b4');body(c,cer('inner','#fffaf2'))
    for sg in(-1,1): ear(sg*.72,c,k); q=on(sg*.66,.135,.0);ell(q,(.042,.026,.012),k,eul(math.degrees(sg*.66),0,0))
    smile(ink);ell(on(0,.150,.002),(.020,.014,.012),k)

if BOWL=='2': # seen from above it is a cat's head: the rim itself runs out into two ears; lilac with a gold rim and a paw print
    c=cer('lilac','#c6b3e3');gm=mat('gilt',Base_Color=hexc('#e4b050'),Roughness=.2,Metallic=1.)[0];w_=cer('white','#fffaf2')
    body(c,w_)
    wire([BX*0+on(t,BHT+.012,-.016) for t in np.linspace(0,2*np.pi,97)],.010,gm)
    for sg in(-1,1): ear(sg*.70,c,w_,1.05);b_=on(sg*.70,BHT-.03,-.012);U=nz(A(np.sin(sg*.7)*.12,1,.0765));N_=nz(A(np.sin(sg*.315),0,np.cos(.315)));V=nz(np.cross(U,N_));u=np.linspace(-1,1,41);a_=np.abs(u);wire([b_+U*(.1995*(1-q))+V*(np.sign(z_)*.1208*q**.75*(1-.12*(1-q))) for z_,q in zip(u,a_)],.0085,gm)
    ell(on(0,.135,-.004),(.052,.040,.014),w_)
    for a,b in((-.20,.185),(-.07,.215),(.07,.215),(.20,.185)): ell(on(a,b,-.003),(.021,.026,.011),w_,eul(math.degrees(a),0,0))
if BOWL=='3': # a round little tabby: the bowl is the body, with a head-side face, feet and a tail for a handle
    c=cer('ginger','#f0b77c');d=cer('stripe','#d98d4e');w_=cer('white','#fff7ea');k=cer('pink','#f3a9b4');body(c,w_)
    for sg in(-1,1): ear(sg*.72,c,k); ell(A(sg*.125,.026,BR*.66),(.050,.028,.055),w_)
    for q in(-.13,0,.13): wire([on(q*(1+.0*h),h,.002) for h in np.linspace(BHT*(.99),BHT*(.99)-(.075 if q==0 else .055),8)],.0105,d)
    for sg in(-1,1):
        for h in(.20,.150): wire([on(sg*t,h+.012*(t-1.25),.002) for t in np.linspace(1.12,1.55,10)],.0105,d)
    t=np.linspace(0,1,30);wire(np.stack([BR*.86+.17*np.sin(t*2.6),.10+.33*t,-.05+0*t],-1)-A(0,0,0),.032,c);ell(A(BR*.86+.17*np.sin(2.6),.43,-.05),(.034,.036,.034),w_)
    ell(on(0,.118,-.012),(.080,.044,.026),w_);smile(ink,.168,1.,.017);ell(on(0,.140,.014),(.018,.013,.012),k)
