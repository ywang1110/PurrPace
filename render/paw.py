"""The fluffy paw with the timer on it (app/paw.png): python paw.py OUT.png [PX] [SAMPLES]. The app has it at 320 px, made from 480."""
import bpy,sys,os,math,random
import numpy as np
from mathutils import Vector,Matrix
OUT,PX,SM=sys.argv[1],int((sys.argv[2:] or [480])[0]),int((sys.argv[3:] or [32])[0]);random.seed(3);rng=np.random.default_rng(3)
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=SM;s.cycles.use_denoising=True;s.render.film_transparent=True;s.render.image_settings.color_mode='RGBA'
s.view_settings.view_transform='Standard';s.view_settings.exposure=.02
w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(1,.95,.92,1);bg.inputs[1].default_value=.50
def area(loc,e,sz,col=(1,.96,.92)):
    l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=sz;l.color=col;o=bpy.data.objects.new('l',l);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((-3.6,-3,5),300,2.0);area((4,-3,1.5),45,4,(.92,.92,1));area((2,4,4),160,2)
cam=bpy.data.cameras.new('c');cam.type='ORTHO';cam.ortho_scale=3.05;co=bpy.data.objects.new('c',cam);s.collection.objects.link(co);s.camera=co;el=math.radians(9);co.location=(0,-10*math.cos(el),10*math.sin(el));co.rotation_euler=(math.pi/2-el,0,0)
s.render.resolution_x=s.render.resolution_y=PX
lin=lambda c:[((x/255+.055)/1.055)**2.4 if x>10 else x/3294 for x in c]
def mat(c,rough=.35,sss=0,sheen=0,coat=0,metal=0,**k):
    m=bpy.data.materials.new('m');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    for n,v in(('Base Color',(*lin(c),1)),('Roughness',rough),('Subsurface Weight',sss),('Subsurface Scale',.15),('Sheen Weight',sheen),('Coat Weight',coat),('Coat Roughness',.12),('Metallic',metal)): b.inputs[n].default_value=v
    return m
def hmat(c):
    m=bpy.data.materials.new('h');m.use_nodes=True;t=m.node_tree;t.nodes.clear();h=t.nodes.new('ShaderNodeBsdfHairPrincipled');h.parametrization='COLOR';h.inputs['Color'].default_value=(*lin(c),1);h.inputs['Roughness'].default_value=.42;h.inputs['Radial Roughness'].default_value=.7;o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(h.outputs[0],o.inputs[0]);return m
def mesh(v,f,m,sub=0):
    me=bpy.data.meshes.new('m');me.from_pydata([tuple(p) for p in v],[],f);me.update();o=bpy.data.objects.new('o',me);s.collection.objects.link(o);me.materials.append(m)
    for p in me.polygons:p.use_smooth=True
    if sub: d=o.modifiers.new('s','SUBSURF');d.levels=d.render_levels=sub
    return o
def sq(loc,r,e=(1,1),m=None,fn=None,n=96,k=48): # superquadric: e<1 is boxier. e[0] in the xz outline, e[1] front to back
    V=[];F=[];pw=lambda a,p:math.copysign(abs(a)**p,a)
    for i in range(k+1):
        ph=-math.pi/2+math.pi*i/k
        for j in range(n):
            t=2*math.pi*j/n;c=pw(math.cos(ph),e[1]);p=Vector((c*pw(math.cos(t),e[0])*r[0],pw(math.sin(ph),e[1])*r[1],c*pw(math.sin(t),e[0])*r[2]))
            if fn:p=fn(p)
            V.append(p+Vector(loc))
    for i in range(k):
        for j in range(n):a=i*n+j;b=i*n+(j+1)%n;F.append((a,b,b+n,a+n))
    return mesh(V,F,m)
def blob(parts,m,vox=.03,smooth=12):
    os=[sq(p,r,(1,1),m,n=64,k=32) for p,r in parts];bpy.ops.object.select_all(action='DESELECT')
    for o in os:o.select_set(True)
    bpy.context.view_layer.objects.active=os[0]
    for o in os:
        o.data.transform(Matrix.Translation(o.location));o.location=(0,0,0)
    bpy.ops.object.join();o=os[0];r=o.modifiers.new('r','REMESH');r.mode='VOXEL';r.voxel_size=vox;r.use_smooth_shade=True;q=o.modifiers.new('q','SMOOTH');q.factor=.5;q.iterations=smooth;return o
def hair(obj,n,L,cols,r=.0045,droop=.25,skip=None,pick=None):
    dg=bpy.context.evaluated_depsgraph_get();me=obj.evaluated_get(dg).to_mesh();me.calc_loop_triangles();vs=np.array([v.co for v in me.vertices]);vn=np.array([v.normal for v in me.vertices]);T=np.array([t.vertices[:] for t in me.loop_triangles])
    A=np.linalg.norm(np.cross(vs[T[:,1]]-vs[T[:,0]],vs[T[:,2]]-vs[T[:,0]]),axis=1);i=rng.choice(len(T),n,p=A/A.sum());a,b=rng.random((2,n));q=a+b>1;a[q]=1-a[q];b[q]=1-b[q];w=np.stack([1-a-b,a,b],1)[...,None]
    P=(vs[T[i]]*w).sum(1);N=(vn[T[i]]*w).sum(1);N/=np.linalg.norm(N,axis=1,keepdims=True)
    N*=np.where(((P-vs.mean(0))*N).sum(1,keepdims=True)<0,-1,1)
    if skip is not None:k=~skip(P);P,N=P[k],N[k]
    n=len(P);clump=np.sin(P@np.array([[9,4,2],[3,7,8],[5,2,11]]).T*1.7);l=L*rng.uniform(.7,1.15,(n,1));pts=[]
    for t in(0,.34,.67,1): pts.append(P+N*l*t+(clump*.22+rng.normal(0,.12,(n,3))+np.array([0,0,-droop]))*l*t*t)
    which=pick(P) if pick else None
    for c,col in enumerate(cols):
        idx=np.arange(c,n,len(cols)) if pick is None else np.nonzero(which==c)[0]
        if not len(idx):continue
        Y=np.stack(pts,1)[idx].reshape(-1,3);h=bpy.data.hair_curves.new('h');h.add_curves([4]*len(idx));h.position_data.foreach_set('vector',Y.astype(np.float32).ravel());ra=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT');ra.data.foreach_set('value',np.tile([r,r*.9,r*.6,r*.15],len(idx)).astype(np.float32))
        o=bpy.data.objects.new('h',h);s.collection.objects.link(o);h.materials.append(col);o.matrix_world=obj.matrix_world
def paw(T,pal,pads,padpos,jel,tj,base,cols,L,pick=None,dens=1,extra=(),hs=1):
    """T: toes (x,z,a,b); pal: palm (x,z,a,b); pads: ellipses (x,z,a,b) that melt into the big pad"""
    bods=[sq((pal[0],.12,pal[1]),(pal[2],.50,pal[3]),(.94,.9),base)]+[sq((x,.10,z),(a*1.2,.42,b*1.14),(1,1),base) for x,z,a,b in T]+list(extra)
    blob([((x,-.36,z),(a,.24,b)) for x,z,a,b in pads],jel,smooth=16)
    for (x,z,a,b),m in zip(T,tj): sq((x,-.34,z),(a*.88,.18,b*.86),(1,.85),m)
    def skip(P):
        k=np.zeros(len(P),bool)
        for x,z,a,b in pads:k|=((P[:,0]-x)/(a*.97))**2+((P[:,2]-z)/(b*.97))**2<1
        for x,z,a,b in T:k|=((P[:,0]-x)/(a*.86))**2+((P[:,2]-z)/(b*.84))**2<1
        return k&(P[:,1]<0)
    for i,o in enumerate(bods): hair(o,int((30000 if i==0 else 8000)*dens),L,cols,r=.0052*hs,skip=skip,pick=pick)
cols=[hmat(c) for c in((226,208,244),(214,194,238),(238,226,250))];cr=mat((255,222,214),.36,.45,coat=.35)
paw([(-.74,.46,.34,.37),(0,.80,.36,.38),(.74,.46,.34,.37)],(0,-.16,1.14,.98),[(0,-.16,.60,.40),(-.38,-.40,.50,.37),(.38,-.40,.50,.37),(0,-.46,.62,.36)],0,cr,[cr]*3,mat((214,200,232),.7,.2),cols,.19,dens=1.3)
s.render.filepath=os.path.abspath(OUT);bpy.ops.render.render(write_still=True)
