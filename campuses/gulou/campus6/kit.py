"""Gulou VI construction kit. Local +x follows an edge, outside is on the right."""
import sys
from math import sin, cos, pi, tau, atan2, hypot
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / name) for name in ('campus', 'study')]
from fabric import Parts
from model import uv0

# Diffuse colours are also the fallback for the portable preview renderer.
COLOURS = dict(
    granite='978e7f', basalt='585553', coal='28292b', joint='605d55', lightstone='cfbfaa',
    limestone='d1c8b5', brick='857b70', graybrick='706a65', dunbrick='98877b',
    redbrick='a45c45', ochrebrick='ba8465', ochre='dec16e', white='e2dfd4', porcelain='ddd8c7',
    plaster='c5bfb2', weather='aaa595', sand='ceaf8a', taupe='988779',
    concrete='918f86', zinc='827e73', tin='999a95', steel='576064', silvery='acb1af',
    glass='465761', pane='293944', sky_glass='6e8591', lampglass='e8c382',
    rail='40484c', shutter='472e28', wood='574030', varnish='713d2a',
    redwood='802e24', jade='406255', green_tile='2e5458', slate='404349',
    ridge='262c32', cobalt='305575', teal='427078', terracotta='944531',
    brass='b59853', gold='dfb954', bronze='644723', enamel='efeee8',
    amber='d98934', ink='222024', moss='586138', olive='74814a', canvas='bbbaad',
    signal='b03628', petrol='29484d', peach='c99472', rubber='242427', paper='f4e8d0',
    clear_glass='f5faff', fabric='b19274', mahogany='4b2419', birch='d2b89b',
    walnut='563325', oak='583624', satin='633b27', coffee='462719', chestnut='965b3e', cream='f1ddc3', book='433f53', linen='e7cda7',
    leaf='567337', russet_leaf='9c5333', lime_leaf='93a845', bark='6a523d',
    dorm_sand='d7d1b1', gray_blue='8d979b', window_lace='bbb5a6', window_milk='919899',
    red_sash='853b37', fence='9b9b95', sunblind='bba78d', chalk='e6e4de',
    ivy='35482b', ivy_ochre='9f7931', ivy_carmine='99402d', ivy_bronze='82603b')


def material(k, hexcolour, prefix='gulou06'):
    m = bpy.data.materials.new(prefix+'_'+k)
    m.use_nodes = True
    rgb = tuple((b/255)**2.2 for b in bytes.fromhex(hexcolour))
    m.diffuse_color = (*rgb, 1)
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    p = nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = m.diffuse_color
    glazing = 'glass' in k or 'pane' in k
    metal = k in ('silvery','bronze','brass','gold','rail','steel','zinc','tin')
    p.inputs['Metallic'].default_value = .55 if metal else .32 if glazing else .0
    p.inputs['Roughness'].default_value = .16 if glazing else .37 if metal else .71
    if k == 'clear_glass':
        glass=nodes.new('ShaderNodeBsdfTransparent')
        glass.inputs[0].default_value=(.949,.969,.991,1)
        link(glass.outputs[0],nodes.get('Material Output').inputs['Surface'])
        m.diffuse_color=(*rgb,.08)
    if k == 'lampglass':
        p.inputs['Emission Color'].default_value = (*rgb, 1)
        p.inputs['Emission Strength'].default_value = 2.55
    patinated=k.startswith(('patina','cast_bronze','wall_course','ashlar','aged_stone','limestone_old','wet_granite','blue_stone'))
    if k in ('patina','cast_bronze','tonggu','patina_edge'):
        p.inputs['Metallic'].default_value=.42
        p.inputs['Roughness'].default_value=.52
    peel=k.startswith('plane_bark')
    if not glazing and (peel or patinated or k.endswith(('brick','asphalt')) or k in ('plaster','white','concrete','bark',
            'slate','weather','basalt','granite','lightstone','limestone','wood','shutter','taupe','walnut','oak','satin','coffee')):
        def node(typ,x,y):
            n = nodes.new('ShaderNode'+typ)
            n.location = x,y
            return n
        uv = node('TexCoord',-1100,80)
        noise = node('TexNoise',-800,90)
        link(uv.outputs['Object'],noise.inputs['Vector'])
        noise.inputs['Scale'].default_value = 6.44 if peel else 7.85 if patinated else 34 if k.endswith('asphalt') else 2.7
        noise.inputs['Detail'].default_value = 5.4
        ramp = node('ValToRGB',-540,160)
        bounds=(.529,1.316) if patinated else (.70,1.19)
        if k in ('wet_granite','ashlar','limestone_old','blue_stone'):
            bounds=(.79,1.105)
        if peel:bounds=(.608,1.372) if not k.endswith(('white','wash')) else (.785,1.088)
        for el,pos,s in zip(ramp.color_ramp.elements,(.439,.506) if peel else (.27,.73),bounds):
            el.position = pos
            el.color = (*[min(1,s*c) for c in rgb],1)
        link(noise.outputs['Fac'],ramp.inputs[0])
        bump = node('Bump',-240,-260)
        if k.endswith('brick'):
            # UV0 uses a 2.88 m box projection. V is always vertical on walls.
            brick = node('TexBrick',-525,-240)
            link(uv.outputs['UV'],brick.inputs['Vector'])
            link(ramp.outputs[0],brick.inputs['Color1'])
            brick.inputs['Color2'].default_value = (*[c*.83 for c in rgb],1)
            brick.inputs['Mortar'].default_value = (.31,.282,.234,1)
            for key,val in [('Scale',2.88),('Brick Width',.276),('Row Height',.083),('Mortar Size',.004)]:
                brick.inputs[key].default_value = val
            link(brick.outputs['Color'],p.inputs['Base Color'])
            link(brick.outputs['Fac'],bump.inputs['Height'])
            bump.invert = True
        else:
            link(ramp.outputs[0],p.inputs['Base Color'])
            link(noise.outputs['Fac'],bump.inputs['Height'])
        bump.inputs['Strength'].default_value = .38
        bump.inputs['Distance'].default_value = .007 if patinated else .012
        link(bump.outputs[0],p.inputs['Normal'])
    if k.startswith('plane_leaf') or (k.startswith('leaf_') and prefix=='gulou_heritage06'):
        diffusion=nodes.new('ShaderNodeBsdfTranslucent')
        diffusion.inputs['Color'].default_value=(*[min(1,c*1.39) for c in rgb],1)
        mix=nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value=.365
        link(p.outputs[0],mix.inputs[1])
        link(diffusion.outputs[0],mix.inputs[2])
        link(mix.outputs[0],nodes.get('Material Output').inputs['Surface'])
    return m


class Palette(dict):
    def __init__(self, prefix='gulou06'):
        super().__init__()
        self.prefix = prefix

    def __missing__(self,k):
        self[k] = material(k,COLOURS[k],self.prefix)
        return self[k]


class Batch(Parts):
    def ball(self, k, x,y,z, rx,ry,rz, n=10, rings=6, angle=0):
        verts = [(x,y,z-rz)]
        for j in range(1,rings):
            phi = pi*(j/rings-.5)
            for i in range(n):
                u,v = rx*cos(tau*i/n)*cos(phi), ry*sin(tau*i/n)*cos(phi)
                verts.append((x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle),z+rz*sin(phi)))
        verts.append((x,y,z+rz))
        faces = []
        for i in range(n):
            j = (i+1)%n
            faces.append((0,j+1,i+1))
            for row in range(rings-2):
                a,b = row*n+i+1,row*n+j+1
                faces.append((a,b,b+n,a+n))
            faces.append(((rings-2)*n+i+1,(rings-2)*n+j+1,len(verts)-1))
        self.add(k,verts,faces)

    def ring(self,k,p,r,t,n=20,axis=(0,0,1),sides=5):
        """Tube with a circular centreline, oriented to a supplied normal."""
        d = Vector(axis).normalized()
        u = d.cross(Vector((0,0,1)) if abs(d.z)<.8 else Vector((0,1,0))).normalized()
        v = d.cross(u)
        verts,faces = [],[]
        for i in range(n):
            a = i*tau/n
            q = u*cos(a)+v*sin(a)
            for j in range(sides):
                b = tau*j/sides
                verts.append(tuple(Vector(p)+q*(r+cos(b)*t)+d*(sin(b)*t)))
                k0,k1 = i*sides,(i+1)%n*sides
                l = (j+1)%sides
                faces.append((k0+j,k1+j,k1+l,k0+l))
        self.add(k,verts,faces)

    def frustum(self,k,x,y,base,w,d,up,tw,td,offset=(0,0)):
        pts = [(cx+i*a/2,cy+j*b/2,z) for cx,cy,z,a,b in
               ((x,y,base,w,d),(x+offset[0],y+offset[1],up,tw,td))
               for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.add(k,pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])

    def append(self,g,x=0,y=0,z=0,a=0):
        c,s = cos(a),sin(a)
        base = len(self.v)
        self.v.extend((x+c*u-s*v,y+s*u+c*v,z+h) for u,v,h in g.v)
        self.f.extend(tuple(i+base for i in f) for f in g.f)
        self.m.extend(g.m)

    def build(self,name,palette,collection,transform=None,uv=True):
        if not self.v:
            raise ValueError('No geometry for '+name)
        mesh = self.mesh(name,palette)
        if transform is not None:
            mesh.transform(transform)
            mesh.update()
        if uv:
            uv0(mesh)
        ob = bpy.data.objects.new(name,mesh)
        collection.objects.link(ob)
        return ob


class Edge:
    """Horizontal abscissa is measured from the left as seen from outside."""
    def __init__(self, batch, p, q):
        self.g = batch
        self.x,self.y = p
        dx,dy = q[0]-self.x, q[1]-self.y
        self.length = hypot(dx,dy)
        self.a = atan2(dy,dx)
        self.c,self.s = dx/self.length,dy/self.length

    def pos(self,x,out,z):
        return self.x+x*self.c+out*self.s, self.y+x*self.s-out*self.c, z

    def box(self,k,x,out,z,w,d,h):
        if min(w,h,d)<.00001:
            raise ValueError((k,x,out,z,w,d,h))
        self.g.box(k,*self.pos(x,out,z),w,d,h,self.a)

    def face(self,k,x,out,z,w,h):
        self.g.face(k,[self.pos(x+i*w,out,z+j*h) for i,j in
                       ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))])

    def rod(self,k,p,q,r,taper=1,n=7):
        self.g.rod(k,self.pos(*p),self.pos(*q),r,taper,n)

    def arch(self,k,x,y,z,r,t,d,segments=16,start=0,angle=pi):
        pts=[]
        for i in range(segments+1):
            a = start+i/segments*angle
            pts.extend(self.pos(x+b*cos(a),v,z+b*sin(a))
                       for v,b in ((y-d/2,r),(y+d/2,r),(y+d/2,r+t),(y-d/2,r+t)))
        faces = [(0,1,2,3)]
        for i in range(segments):
            for j in range(4):
                a = 4*i+j
                b = 4*i+(j+1)%4
                faces.append((a,a+4,b+4,b))
        a = 4*segments
        faces.append((a+3,a+2,a+1,a))
        self.g.add(k,pts,faces)


def edges(g,ring):
    return [Edge(g,a,b) for a,b in zip(ring,ring[1:]+ring[:1]) if hypot(a[0]-b[0],a[1]-b[1])>.001]


def rectangle(w,d,x=0,y=0):
    return [(x+i*w*.5,y+j*d*.5) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]


def local(e):
    x,y,a,w,d = e['frame']
    return [((u-x)*cos(a)+(v-y)*sin(a),(v-y)*cos(a)-(u-x)*sin(a)) for u,v in e['ring']]


def json_write(dst,obj):
    import json
    with dst.open('x',encoding='utf-8') as f:
        json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')


def mesh_check(mesh):
    if not mesh.uv_layers.get('UV0'):
        raise ValueError('UV0 missing on '+mesh.name)
    areas = np.empty(len(mesh.loop_triangles),'f')
    mesh.loop_triangles.foreach_get('area',areas)
    if not np.all(np.isfinite(areas)) or not len(areas) or areas.min()<=1.e-11:
        raise ValueError((mesh.name,'small triangles',int((areas<=1.e-11).sum())))
    return len(areas)


def letters(edge,text,start,h,out,size,pitch,k='gold',vertical=False,stretch=1.):
    """Typeset and freeze fresh lettering. No font or picture required on reopen."""
    font = Path('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc')
    if not font.is_file():
        raise FileNotFoundError('Noto Serif CJK Bold required for typesetting')
    for i,ch in enumerate(text):
        curve = bpy.data.curves.new('06 lettering',type='FONT')
        curve.font = bpy.data.fonts.load(str(font),check_existing=True)
        curve.body = ch
        curve.align_x = curve.align_y = 'CENTER'
        curve.extrude = .012
        curve.resolution_u = 4
        temp = bpy.data.objects.new('06 character',curve)
        bpy.context.scene.collection.objects.link(temp)
        dg = bpy.context.evaluated_depsgraph_get()
        evaluated = temp.evaluated_get(dg)
        mesh = evaluated.to_mesh()
        if len(mesh.vertices)<4: raise ValueError('Empty letter: '+ch)
        x,y,z = np.array([v.co[:] for v in mesh.vertices]).T
        a = (i-.5*(len(text)-1))*pitch
        u,v = (start,h-a) if vertical else (start+a,h)
        scale = size/max(np.ptp(x),np.ptp(y))
        xx = (x-(max(x)+min(x))*.5)*(scale*stretch)+u
        zz = (y-(max(y)+min(y))*.5)*scale+v
        verts = [edge.pos(s,out+d,t) for s,d,t in zip(xx,z*scale,zz)]
        faces = [tuple(t.vertices) for t in mesh.loop_triangles if t.area*scale**2>5.e-10]
        edge.g.add(k,verts,faces)
        evaluated.to_mesh_clear()
        bpy.data.objects.remove(temp,do_unlink=True)
        bpy.data.curves.remove(curve)
