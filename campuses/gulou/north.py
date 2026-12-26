"""NJU Gulou North Building · exterior study, generated from dimensional anchors.
Local metres: +X east, +Y north, +Z up. See README for assumptions.
Run only as a fresh --background Blender job. No external assets required.
"""
import argparse, math, random, sys
from pathlib import Path
from math import pi, cos, sin, sqrt
import bpy, bmesh
from mathutils import Vector

if not bpy.app.background:
    raise RuntimeError("Use a separate Blender --background session.")
p = argparse.ArgumentParser()
p.add_argument("--out", type=Path, default=Path("build/gulou"))
p.add_argument("--width", type=int, default=960)
p.add_argument("--samples", type=int, default=6)
p.add_argument("--views", nargs="+", default=["overview", "south", "east", "lawn"])
args = p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
out = args.out.resolve()
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1
mats = {}
for key, value in {
    'brick':'a8a49c', 'stone':'e1d9c8', 'sill':'efe6cf', 'plinth':'a49d90',
    'slate':'455866', 'tile':'637584', 'ridge':'85939a', 'wood':'534744',
    'glass':'3f545a', 'brass':'ba965e', 'red':'ca2930', 'ivory':'f4eee2',
    'grass':'91a566', 'path':'ddd2ba', 'leaf1':'375e47', 'leaf2':'758f50',
    'leaf3':'9d9d55', 'leaf4':'496a51', 'trunk':'67523b'}.items():
    m = bpy.data.materials.new(key)
    color = tuple((v/255)**2.2 for v in bytes.fromhex(value))+(1.0,)
    m.diffuse_color = color
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = color
    bs.inputs['Roughness'].default_value = .36 if key=='glass' else .8
    mats[key] = m

collections = {}
def group(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    collections[name] = c
    return c

def piece(name, col, shade, vert, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vert, [], faces)
    mesh.materials.append(mats[shade])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj

class Batch:
    """Combine repeated components by element and finish to keep object counts low."""
    def __init__(self, name, col):
        self.name, self.col, self.data = name, col, {}
    def add(self, shade, verts, faces):
        vs, fs = self.data.setdefault(shade, ([], []))
        n = len(vs)
        vs.extend(verts)
        fs.extend([tuple(n+i for i in f) for f in faces])
    def box(self, mat, x, y, z, w, d, h):
        self.add(mat, [(x+a*w*.5, y+b*d*.5, z+c*h*.5)
                    for c in [-1,1] for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]],
                 [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def tube(self, mat, path, r, n=6):
        pts = list(map(Vector,path))
        axis = (pts[-1]-pts[0]).normalized()
        ref = Vector((0,0,1)) if abs(axis.z)<.96 else Vector((0,1,0))
        a = axis.cross(ref).normalized()
        vs,fs = [],[]
        for i,x in enumerate(pts):
            v = (pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            b = v.cross(a).normalized()
            a = b.cross(v).normalized()
            vs.extend([x + r*(cos(2*pi*j/n)*a + sin(2*pi*j/n)*b) for j in range(n)])
            if i:
                k = (i-1)*n
                fs.extend([(k+j,k+(j+1)%n,k+(j+1)%n+n,k+j+n) for j in range(n)])
        fs += [tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))]
        self.add(mat,vs,fs)
    def finish(self):
        for mat,(vs,fs) in self.data.items():
            piece(self.name+" · "+mat, self.col, mat, vs, fs)
        self.data.clear()

W, D, T, TY = 64.985, 19.20, 10.485, -6.60
LEVELS = (0,4.565,9.675,18.915,25.205,32.225)
wings = group('01  Main hall')
tower = group('02  Tower')
roof = group('03  Roofs')
site = group('04  Lawn study')
trees = group('05  Trees')
rig = group('06  Cameras & light')
b = Batch('Envelope',wings)
b.box('brick',0,0,5.15,W,D,10.3)
for z,off,h,m in [(.28,.24,.56,'plinth'),(.64,.34,.16,'stone'),(1.51,.15,.15,'sill'),
                  (4.565,.17,.19,'stone'),(6,.12,.10,'stone'),(9.15,.16,.16,'sill'),
                  (9.55,.32,.25,'stone'),(9.85,.62,.22,'wood'),(10.1,1.06,.3,'slate')]:
    b.box(m,0,0,z,W+off,D+off,h)
b.finish()
b = Batch('Belfry',tower)
b.box('brick',0,TY,12.7,T,T,25.4)
for z,off,h,m in [(.4,.38,.8,'plinth'),(.9,.55,.2,'stone'),(9.7,.2,.2,'stone'),
                  (20.85,.26,.22,'sill'),(24.4,.42,.27,'stone'),(24.75,.73,.2,'wood'),
                  (25.0,1.18,.3,'slate'),(25.25,1.7,.25,'ridge')]:
    b.box(m,0,TY,z,T+off,T+off,h)
for i in (-1,1):
    for j in (-1,1):
        b.box('stone',i*(T/2-.65),TY+j*(T/2-.65),12.45,1.40,1.40,23.05)
b.finish()

# A south-facing component replicated in quarter turns about the given centre.
def rot(a, x, y, z, cy=0):
    return ((x,-y,-x,y)[a], cy+(y,x,-y,-x)[a],z)
def wall(a,cy,d,mat,x,offset,z,w,t,h):
    b.box(mat,*rot(a,x,-d-offset,z,cy),*((t,w,h) if a%2 else (w,t,h)))
def window(a,cy,d,x,z,w,h,door=False):
    def pane(m,dx,y,dz,u,t,v):
        wall(a,cy,d,m,x+dx,y,z+dz,u,t,v)
    pane('wood',0,.07,0,w+.22,.14,h+.18)
    pane('glass',0,.15,0,w,.05,h)
    for i in (-1,1):
        pane('stone',0,.16,i*(h/2+.1),w+.49,.34,.16)
        pane('wood',w*i/4,.19,0,.038,.05,h)
    pane('sill',0,.195,0,.055,.046,h)
    for j in range(1,6):
        pane('wood',0,.20,(j/6-.5)*h,w,.04,.075 if j==3 else .034)
    if door:
        pane('wood',0,.21,-h*.28,w,.04,h*.42)
        for i in (-1,1):
            pane('brass',i*.12,.25,-.15,.045,.055,.34)

for a in (0,2):
    b = Batch(['South windows','','North windows'][a],wings)
    for side in (-1,1):
        for x in [6.7,9.1,11.5,13.9,16.3,18.7,21.1,23.5,26.6,28.65,30.7]:
            for z in (3.04,7.56):
                window(a,0,D/2,x*side,z,1.13,2.52)
    if a==2:
        for x in [-3.6,-1.2,1.2,3.6]:
            for z in (3.04,7.56):
                window(a,0,D/2,x,z,1.13,2.52)
    b.finish()
for a in (1,3):
    b = Batch('Side portal '+str(a),wings)
    window(a,0,W/2,0,2.24,1.85,2.14,True)
    window(a,0,W/2,0,6.92,1.85,4.11)
    for j in range(6):
        wall(a,0,W/2,'stone',0,1.4-.22*j,.09+j*.09,3.8,.22,.18*(j+1))
    b.finish()
for a in range(4):
    b = Batch('Tower face '+str(a),tower)
    def front(m,x,o,z,w,t,h):
        wall(a,TY,T/2,m,x,o,z,w,t,h)
    if a!=2:
        window(a,TY,T/2,0,18.84,1.24,2.05)
    if a==0:
        window(a,TY,T/2,0,13.27,1.24,2.35)
        for j in [-1,0,1]:
            window(a,TY,T/2,j*1.71,8,1.46,2.47)
            window(a,TY,T/2,j*1.71,3.05,1.61,3.85,True)
        for j in range(6):
            front('stone',0,2.65-.34*j,.09+.09*j,6.17,.34,.18*(j+1))
        front('stone',0,.38,.54,6.15,.80,1.08)
        for side in [-1,1]:
            front('plinth',3.22*side,1.46,.64,.32,2.93,1.28)
            front('stone',3.22*side,1.46,1.32,.4,3.1,.11)
    for j in [-1,0,1]:
        window(a,TY,T/2,j*1.83,22.8,1.5,2.75)
    for z in ([6.2,21.04] if a==0 else [21.04]):
        front('sill',0,.49,z,5.98,1.12,.25)
        front('sill',0,1,z+.98,5.85,.17,.15)
        for j in range(-11,12):
            front('stone',j*.25,1,z+.5,.15 if j%4 else .23,.16,.91)
    b.finish()

# Swept, concave tiled roof. The upper gable ends at the break of slope.
def strip(b,mat,fun,n,m=1,flip=False):
    vs = [fun(i/n, j/m) for i in range(n+1) for j in range(m+1)]
    fs = []
    for i in range(n):
        for j in range(m):
            k=i*(m+1)+j
            f=(k,k+m+1,k+m+2,k+1)
            fs.append(f[::-1] if flip else f)
    b.add(mat,vs,fs)
def eave(b,fun,n=32):
    pts=[Vector(fun(i/n)) for i in range(n+1)]
    for shift,r,mat in [(0,.105,'ridge'),(-.18,.106,'slate'),(-.34,.089,'wood')]:
        b.tube(mat,[p+Vector((0,0,shift)) for p in pts],r)

def mainroof(x,t):
    lift=max(0,(abs(x)-26)/8.9)
    return 10.79+7.4*(1-t)**1.67+1.07*lift**3*t+.11*t**12
def edge(t):
    return 28.35+6.55*max(0,(t-.61)/.39)
def slope(u,t):
    x=(u*2-1)*edge(t)
    return x,-11.18*t,mainroof(x,t)
for a in (0,2):
    b=Batch('Long roof '+str(a),roof)
    def panel(u,t):
        return rot(a,*slope(u,t))
    strip(b,'slate',panel,60,20,True)
    for k in range(-116,117):
        start=.61+.39*(abs(k*.298)-28.35)/6.55 if abs(k*.298)>28.35 else 0
        ts=[start+(1-start)*j/13 for j in range(14)]
        b.tube('tile',[rot(a,k*.298,-11.18*t,mainroof(k*.298,t)+.015) for t in ts],.061,5)
    eave(b,lambda u:panel(u,1),68)
    for i in [0,1]:
        b.tube('ridge',[panel(i,t/50) for t in range(51)],.165)
    b.finish()
for a in (1,3):
    b=Batch('Gable '+str(a),roof)
    def gable(u,s):
        t=.61+s*.39
        return rot(a,(u*2-1)*11.18*t,-edge(t),mainroof(edge(t),t)-.7*(1-(2*u-1)**2)*s)
    strip(b,'slate',gable,24,9,True)
    for i in range(1,76):
        b.tube('tile',[gable(i/76,s/8) for s in range(9)],.054,5)
    eave(b,lambda u:gable(u,1))
    def triangle(u,v):
        s=.61*(2*u-1)
        return rot(a,11.18*s,-28.31,10.25+(mainroof(28.35,abs(s))-10.25)*v)
    strip(b,'stone',triangle,30)
    for k in range(-5,6):
        wall(a,0,28.32,'wood',k*.62,.02,12.91,.48,.09,.95)
    for k in range(-2,3):
        wall(a,0,28.32,'wood',k*.62,.02,14.13,.48,.09,.95)
    # Deep soffits, mostly hidden at human eye level.
    for j in range(3):
        wall(a,0,W/2,'slate',0,.12,10.35+.46*j,D+.3,.39,.5)
    b.finish()
b=Batch('Long ridge',roof)
b.box('slate',0,0,10.13,66.75,20.87,.42)
# Close the underside without flattening the upward sweep at the corners.
for a in range(4):
    def soffit(u,v):
        lip=(rot(a,*slope(u,1)) if a%2==0 else rot(a,(u*2-1)*11.18,-34.9,mainroof(34.9,1)-.7*(1-(2*u-1)**2)))
        x,y,z=lip
        return x*(1-.079*v),y*(1-.158*v),(z-.27)*(1-v)+9.93*v
    strip(b,'slate',soffit,66,2,True)
b.box('ridge',0,0,18.38,56.86,.5,.44)
b.tube('slate',[(-28.6,0,18.72),(28.6,0,18.72)],.195,10)
for s in [-1,1]:
    b.tube('ridge',[(s*x,0,z) for x,z in [(27.72,18.54),(28.3,18.81),(28.45,19.14),
        (28.42,19.48),(28.1,19.58),(27.99,19.33)]],.165,8)
b.finish()
# The tower cap uses four matching gables and a faceted finial.
for a in range(4):
    b=Batch('Tower roof '+str(a),roof)
    def q(x,d,z):
        return rot(a,x,-d,z,TY)
    def cap(u,t):
        d=6.41*t
        x=(u*2-1)*d
        return q(x,d,25.9+5.07*(1-t)**1.54+.64*(2*u-1)**6*t**3+.1*t**12)
    strip(b,'slate',lambda u,t:cap(u,.001+t*.999),26,16,True)
    for i in range(1,44):
        b.tube('tile',[cap(i/44,j/12) for j in range(2,13)],.055,5)
    eave(b,lambda u:cap(u,1))
    b.tube('ridge',[cap(0,j/18) for j in range(19)],.135)
    b.add('brass',[q(-3.12,4.67,26.48),q(3.12,4.67,26.48),q(0,4.67,29.2)],[(0,1,2)])
    for sign in (-1,1):
        def cross(u,v):
            return q(u*3.23*sign,4.83*v,29.38-2.78*u+.05*v**4)
        strip(b,'slate',cross,5,5,sign==1)
        for k in range(1,17):
            b.tube('tile',[cross(0,k/16),cross(1,k/16)],.072)
        b.tube('ridge',[q(0,4.89,29.56),q(sign*3.45,4.89,26.62)],.19,8)
    b.tube('ridge',[q(0,0,29.63),q(0,4.88,29.63)],.21)
    b.finish()
b=Batch('Finial',roof)
b.box('slate',0,TY,25.53,12.1,12.1,.47)
b.box('slate',0,TY,25.81,12.52,12.52,.18)
for r,z,h in [(.54,30.805,.38),(.30,31.265,.54),(.405,31.71,.35),(.315,32.055,.34)]:
    b.tube('ridge',[(0,TY,z-h/2+r*.05),(0,TY,z+h/2)],r,12)
b.finish()
b=Batch('South star',tower)
pts=[(0,TY-5.02,27.95)]+[(r*sin(i*pi/5),TY-4.72,27.95+r*cos(i*pi/5))
     for i in range(10) for r in [1.235 if i%2==0 else .529]]
b.add('red',pts,[(0,1+(i+1)%10,i+1) for i in range(10)])
b.finish()

# Lawn and planting are illustrative. They are hidden in elevation checks.
b=Batch('Landscape plinth',site)
b.box('ivory',0,-17,-1.06,95,77,1.86)
b.box('path',0,-17,-.073,94.6,76.6,.11)
for x in (-16.95,16.95):
    for y,h in [(-27.6,17.1),(-44.43,11.45)]:
        b.box('grass',x,y,-.005,30.8,h,.04)
    b.box('grass',x,14.1,-.005,30.8,5.35,.04)
for x in (-42,42):
    b.box('grass',x,-17,-.005,9,74,.04)
b.finish()
rng=random.Random(521)
bm=bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
bm.verts.index_update()
seedverts=[v.co.copy() for v in bm.verts]
seedfaces=[tuple(v.index for v in f.verts) for f in bm.faces]
bm.free()
def tree(x,y,h,num):
    b=Batch(f'Tree {num:02d}',trees)
    b.tube('trunk',[(x,y,0),(x,y,h*.69)],.021*h)
    mat=rng.choice(['leaf1','leaf2','leaf3','leaf4'])
    for j in range(7):
        t=j*pi/3
        dx,dy=(.128*h*cos(t),.128*h*sin(t)) if j<6 else (0,0)
        cz=h*(rng.uniform(.53,.69) if j<6 else .79)
        sx=h*rng.uniform(.147,.191)
        vs=[]
        for v in seedverts:
            k=rng.uniform(.87,1.13)
            vs.append((x+dx+sx*v.x*k,y+dy+sx*v.y*k,cz+sx*v.z*k*1.26))
        b.add(mat,vs,seedfaces)
    b.finish()
locs=[]
for s in (-1,1):
    for i in range(8):
        locs.append((s*rng.uniform(40,43),-50+i*9,rng.uniform(7,13)))
    for x in [9.8,15.6,21,26,32.4]:
        locs.append((s*x,-16.7+rng.uniform(-1,1),rng.uniform(5.5,8.35)))
    for x in [9,19,27,34]:
        locs.append((s*x,16,rng.uniform(9,13)))
for i,(x,y,h) in enumerate(locs):
    tree(x,y,h,i)

# A separate render collection keeps the facade readable for comparison.
ivy=group('07  Ivy study')
def tuft(x,y,z,r,mat):
    vs=[(x,y-r*.48,z)]
    for i in range(9):
        t=2*pi*i/9
        scale=r*rng.uniform(.58,1.26)
        vs.append((x+scale*cos(t),y+r*rng.uniform(-.3,.13),z+scale*sin(t)*1.26))
    b.add(mat,vs,[(0,j+1,1+(j+1)%9) for j in range(9)])
b=Batch('Ivy',ivy)
for side in (-1,1):
    for branch in range(24):
        offset=rng.uniform(2.94,5.12)
        height=rng.uniform(16,24.35) if branch>12 else rng.uniform(5,22)
        for step in range(int((height-1.0)*3.2)):
            z=1.05+step*.3125
            offset=max(1.14 if 10<z<20 else 2.92,min(5.15,offset+rng.uniform(-.29,.29)))
            radius=rng.uniform(.17,.44)
            tuft(side*offset,TY-T/2-.11,z,radius,rng.choice(['leaf1','leaf2','leaf4','leaf1']))
    for branch in range(12):
        x=rng.uniform(1.6,4.95)
        for step in range(rng.randint(4,26)):
            x=max(1.16,min(5.13,x+rng.uniform(-.33,.32)))
            tuft(side*x,TY-T/2-.10,20.92-step*.29,rng.uniform(.13,.34),rng.choice(['leaf1','leaf4','leaf2']))
# A few trailing vines run along the sill ends, breaking up the central mass.
for side in (-1,1):
    for index in range(14):
        x=side*rng.uniform(5.5,14.5)
        h=rng.uniform(1.1,4.7)
        for j in range(int(h*4)):
            x+=rng.uniform(-.14,.14)
            tuft(x,-D/2-.24,9.72-j*.25,rng.uniform(.14,.36),rng.choice(['leaf1','leaf4','leaf2']))
b.finish()

world=bpy.data.worlds.new('Warm studio')
scene.world=world
world.use_nodes=True
bg=world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.78,.84,.91,1)
bg.inputs[1].default_value=.78
wn=world.node_tree.nodes
ct=wn.new('ShaderNodeLightPath')
mix=wn.new('ShaderNodeMixRGB')
mix.inputs[1].default_value=(.76,.85,.97,1)
mix.inputs[2].default_value=(1.72,1.71,1.58,1)
world.node_tree.links.new(ct.outputs['Is Camera Ray'],mix.inputs[0])
world.node_tree.links.new(mix.outputs[0],bg.inputs[0])
def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
data=bpy.data.lights.new('Afternoon','SUN')
sun=bpy.data.objects.new('Afternoon',data)
rig.objects.link(sun)
sun.location=(66,-48,59)
aim(sun,(0,0,0))
data.energy=3.5
data.angle=.095
data.color=(1,.90,.76)
cams={}
def camera(name,pos,target,scale=0,focal=45):
    data=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,data)
    rig.objects.link(obj)
    obj.location=pos
    aim(obj,target)
    if scale:
        data.type='ORTHO'
        data.ortho_scale=scale
    data.lens=focal
    data.clip_end=600
    cams[name]=obj
camera('south',(0,-105,15.9),(0,0,15.9),80)
camera('east',(106,-1.4,15.9),(0,-1.4,15.9),45)
camera('overview',(64,-167,83),(0,-19.6,6.1),0,46.25)
camera('lawn',(0,-54,1.6),(0,-6,15.0),0,21.25)
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=args.samples
scene.cycles.max_bounces=3
scene.cycles.use_denoising=False
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.19
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.resolution_percentage=100
def switch(name):
    elev=name in ('east','south')
    trees.hide_render=site.hide_render=ivy.hide_render=elev
    scene.camera=cams[name]
    scene.render.resolution_x=args.width if name!='east' else round(args.width*.66)
    scene.render.resolution_y=round(args.width*dict(east=.60,south=.489,overview=.663,lawn=.563)[name])
    scene.render.filepath=str(out/(name+'.png'))
switch('overview')
scene['Reference']='https://dawww.nju.edu.cn/info/1201/10711.htm'
scene['Scope']='Exterior study. No survey. Landscape is indicative.'
scene.render.filepath='//renders/overview.png'
bpy.context.preferences.filepaths.save_version=0
bpy.context.view_layer.update()
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type=='VIEW_3D':
        view=area.spaces.active
        view.region_3d.view_perspective='CAMERA'
        view.overlay.show_overlays=False
        view.shading.color_type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'north.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(out/'north.glb'),export_format='GLB',export_cameras=False,export_lights=False)
for name in args.views:
    switch(name)
    bpy.ops.render.render(write_still=True)
