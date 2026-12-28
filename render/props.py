"""Renders the pointer toys as transparent sprites: python props.py OUTDIR  -> comb.png, pom.png"""
import bpy,sys,math,random
from mathutils import Vector
out=sys.argv[1];random.seed(4)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=48;s.cycles.use_denoising=True;s.render.film_transparent=True;s.render.image_settings.color_mode='RGBA';s.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(1,.97,.98,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55
    for loc,e,sz in(((-3,-4,5),260,3),((4,-3,2),90,4)):
        l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=sz;o=bpy.data.objects.new('l',l);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    c=bpy.data.cameras.new('c');c.type='ORTHO';o=bpy.data.objects.new('c',c);s.collection.objects.link(o);s.camera=o;o.location=(0,-8,0);o.rotation_euler=(math.pi/2,0,0);return s,c
def mat(c,rough=.35,sss=0,sheen=0,coat=0):
    m=bpy.data.materials.new('m');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];l=[((x/255+.055)/1.055)**2.4 if x>10 else x/3294 for x in c]
    for k,v in(('Base Color',(*l,1)),('Roughness',rough),('Subsurface Weight',sss),('Sheen Weight',sheen),('Coat Weight',coat)): b.inputs[k].default_value=v
    return m
def add(o,m,smooth=True):
    o.data.materials.append(m)
    if smooth and hasattr(o.data,'polygons'):
        for p in o.data.polygons:p.use_smooth=True
    return o
def box(loc,size,r,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.scale=size;bpy.ops.object.transform_apply(scale=True);b=o.modifiers.new('b','BEVEL');b.width=r;b.segments=8;return add(o,m)
def ball(loc,r,m,sc=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=loc,segments=48,ring_count=24);o=bpy.context.object;o.scale=sc;return add(o,m)
def curve(pts,r,m):
    c=bpy.data.curves.new('c','CURVE');c.dimensions='3D';c.bevel_depth=1;c.bevel_resolution=4;s=c.splines.new('NURBS');s.points.add(len(pts)-1);s.use_endpoint_u=True;s.order_u=3
    for p,q,k in zip(s.points,pts,r): p.co=(*q,1);p.radius=k
    o=bpy.data.objects.new('c',c);bpy.context.scene.collection.objects.link(o);c.materials.append(m);return o
def shoot(s,c,w,h,scale,name):
    s.render.resolution_x,s.render.resolution_y=w,h;c.ortho_scale=scale;s.render.filepath=f'{out}/{name}.png';bpy.ops.render.render(write_still=True)
# comb: lavender back with cream teeth, a small paw print
s,c=reset();lav,cream,pink=mat((196,170,226),.28,.15,coat=.5),mat((255,244,232),.35,.2),mat((248,170,190),.3,.1)
box((0,0,.42),(2.7,.34,.62),.16,lav)
for i in range(15): x=-1.17+i*2.34/14;curve([(x,0,.2),(x,0,-.3),(x,0,-.78)],[.055,.05,.028],cream)
ball((0,-.17,.36),.13,pink,(1.15,.35,.9))
for a in(-50,-17,17,50): ball((.2*math.sin(math.radians(a)),-.17,.40+.17*math.cos(math.radians(a))),.055,pink,(1,.5,1.1))
s.render.resolution_percentage=100;shoot(s,c,320,220,3.1,'comb')
# pom: a fluffy ball with feathers and a tiny bell; it hangs from its top centre
s,c=reset();gold=mat((240,200,110),.18,coat=.6);gold.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.85
fur=[mat(k,.6,.3,.6) for k in((255,190,208),(255,214,224),(214,190,240))]
for i in range(900):
    z=1-2*(i+.5)/900;a=i*2.39996;q=math.sqrt(1-z*z);d=Vector((q*math.cos(a),q*math.sin(a),z));L=.52*random.uniform(.85,1.08);j=Vector([random.gauss(0,.07) for _ in range(3)])
    curve([d*.05+Vector((0,0,.55)),d*L*.6+Vector((0,0,.55)),(d+j)*L+Vector((0,0,.53))],[.022,.017,.006],random.choice(fur))
for a,L,k in((-24,1.45,0),(3,1.7,2),(27,1.4,1)):
    t=math.radians(a);u=Vector((math.sin(t),0,-math.cos(t)));n=Vector((u.z,0,-u.x));b=Vector((0,.05*(a/20),.35));bend=lambda f:b+u*L*f+n*.12*math.sin(f*2.2)*(1 if a>=0 else -1)
    curve([bend(f/6) for f in range(7)],[.02-.0025*f for f in range(7)],mat((255,250,245),.4))
    for f in range(12,60):
        q=f/60;w=.30*math.sin(math.pi*min((q-.15)/.9,1))**.7+.02
        for sg in(-1,1): p=bend(q);curve([p,p+n*sg*w*.6+u*.10,p+n*sg*w+u*.26+Vector((0,random.uniform(-.03,.03),0))],[.012,.011,.004],fur[k])
ball((0,-.02,1.12),.12,gold);shoot(s,c,260,440,3.75,'pom')
