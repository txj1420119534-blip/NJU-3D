"""Hankou Road: edition 3. Photo proportions, not surveyed dimensions."""
from math import cos, sin, pi
import bpy
from fabric import Parts, at
from east_common import label
from model import uv0


def build(raw):
    old=bpy.data.objects['gulou_gate_汉口路门']
    old.hide_render=True
    old.hide_set(True)
    _,x,y=next(t for t in raw['report']['gates'] if t[0]=='汉口路门')
    angle=.112
    origin=(x,y,angle)
    level=old.location.z
    p={m.name[15:-3]:m for m in bpy.data.materials if not m.library and m.name.startswith('gulou_mat_site_')}
    for key,rgb,metal in (('gate_gold',(.87,.493,.083),.67),('gate_red',(.51,.014,.023),.22),
                           ('blossom',(.74,.014,.083),.03),('fuchsia',(.83,.038,.29),.02),('ochre',(.64,.472,.153),.01),('panels',(.67,.651,.592),.06),('joint',(.285,.266,.249),.01)):
        m=p[key]=bpy.data.materials.new('gulou_mat_'+key+'_03')
        m.use_nodes=True
        m.diffuse_color=(*rgb,1)
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=m.diffuse_color
        bs.inputs['Metallic'].default_value=metal
        bs.inputs['Roughness'].default_value=.32 if metal>.2 else .56
    g=Parts()
    def box(mat,u,v,z,w,d,h):
        g.box(mat,u,v,z,w,d,h)
    def text(chars,u,z,scale,color,y):
        label(p,chars,u,y,z,scale,1,color)
        ob=bpy.context.view_layer.objects.active
        ob.name='gulou_hankou_letter_'+chars
        ob.location=(*at(origin,u,y),z+level)
        ob.rotation_euler.z=angle
        uv0(ob.data)
    bpy.ops.object.select_all(action='DESELECT')
    for side,line in [(-1,'严肃活泼'),(1,'团结紧张')]:
        u=5.18*side
        for pos,w,h,d,n in [(u,1.88,7.38,3.14,10),(10.05*side,2.5,5.04,2.22,7)]:
            box('joint',pos,0,h/2,w-.014,d-.014,h)
            for i in range(n):
                box('panels',pos,0,(i+.5)*h/n,w,d,h/n-.012)
            box('stone',pos,0,.66,w+.11,d+.11,1.59)
            box('cap',pos,0,1.48,w+.165,d+.165,.074)
        for i,t in enumerate(line):
            text(t,u,5.85-1.167*i,.927,'gate_red',-1.592)
        box('panels',side*8.72,0,4.795,5.21,2.2,.997)
        box('light',side*8.72,0,5.351,5.25,2.41,.134)
        box('panels',side*8.92,0,5.66,5.65,3.16,.511)
        box('white',side*8.92,0,5.99,5.78,3.29,.16)
        # Recessed folding gate, guides and rollers on either side of the opening
        for j in range(12):
            xx=side*(3.9-.125*j)
            box('zinc',xx,2,1.21,.05,.46,2.05)
            for a in (-1,1):
                g.rod('band',(xx,1.76,1.18+a*.68),(xx-side*.31,1.76,1.18-a*.68),.026,n=5)
            g.rod('black',(xx,1.72,.16),(xx,1.86,.16),.148,n=10)
        box('blue',side*2.324,2,1.19,.41,.73,2.31)
        box('light',side*2.324,1.613,1.5,.322,.04,1.06)
        box('panels',side*6.41,6.3,1.7,4.12,5.68,3.66)
        box('stone',side*6.41,6.3,3.65,4.64,5.96,.21)
        box('pane',side*4.306,6.3,1.99,.08,4.91,1.64)
        for j in range(7):
            box('zinc',side*4.248,3.84+j*.82,2,.04,.048,1.72)
    # Conform the apron to the surveyed trend without flattening the road behind.
    ground=bpy.data.objects['gulou_terrain_site_02']
    def slab(u,v,dz=.012):
        hit,pt,*_=ground.ray_cast((*at(origin,u,v),80),(0,0,-1))
        if not hit:
            raise ValueError((u,v))
        return u,v,pt.z-level+dz
    for i in range(-12,12):
        for j in range(-25,10):
            if abs(i+.5)>11.5+.085*min(0,j):continue
            ps=[slab(i+du,j+dv) for du,dv in ((0,0),(1,0),(1,1),(0,1))]
            k=('asphalt' if j>4 and abs(i+.5)<4 else 'band' if abs(i+.5)<4 else 'stone')
            for tri in ((0,1,2),(0,2,3)):
                g.face(k,[ps[ix] for ix in tri])
    from random import Random
    rng=Random(1912)
    for side in (-1,1):
        for j in range(-18,0):
            u=side*4
            g.face('ochre',[slab(u+dx,j+dy,.027) for dx,dy in ((-.058,0),(.058,0),(.058,1),(-.058,1))])
        for j in range(3):
            for i in range(6-j):
                u=side*(8.75+i*.52+j*.26)
                v=-2.79+j*.52
                z=.035+j*.215
                if j:box('stone',u,v,z/2,.52,.52,z)
                g.rod('cream',(u,v,z),(u,v,z+.287),.147,1.46,n=12)
                g.rod('cap',(u,v,z+.25),(u,v,z+.305),.223,n=12)
                for k in range(24):
                    a=rng.uniform(0,6.283)
                    r=rng.uniform(.055,.231)
                    q=(u+cos(a)*r,v+sin(a)*r,z+.625-r*.69+rng.uniform(-.04,.019))
                    g.rod('leaf1_1',(u,v,z+.298),q,.026,1.91,n=4)
                    g.rod('blossom' if k%3 else 'fuchsia',q,(*q[:2],q[2]+.071),.059,.71,n=5)
        for v in (-3,-4.62,-6.24,-7.86,-9.48):
            u=side*4.35
            g.rod('black',(u,v,-.14),(u,v,.745),.071,n=10)
            for z in (.53,.64):g.rod('ochre',(u,v,z),(u,v,z+.046),.074,n=10)
    for z,w,d,h,c in ((6.716,8.48,3.064,1.455,'panels'),(7.42,14.56,5.06,.67,'panels'),
                      (7.774,14.72,5.22,.082,'band'),(7.947,14.8,5.26,.287,'white'),
                      (8.328,4.36,1.35,.62,'cap')):
        box(c,0,0,z,w,d,h)
    for j,k in enumerate('南京大学'):
        text(k,(j-1.5)*1.45,6.56,.929,'gate_gold',-1.559)
    for i in range(-3,4):
        for v in (-1,1):
            g.rod('black',(i*1.21,v*.78,5.965),(i*1.21,v*.78,6.006),.085,n=12)
            g.rod('cream',(i*1.21,v*.78,5.96),(i*1.21,v*.78,5.965),.067,n=12)
    g.rod('zinc',(0,0,8.51),(0,0,15.31),.072,.49,n=12)
    g.rod('brass',(0,0,15.31),(0,0,15.42),.089,n=12)
    o=g.emit('gulou_gate_hankou_03',p)
    o.location=(x,y,level)
    o.rotation_euler.z=angle
    uv0(o.data)
    o['basis']='2012 oblique and south elevation. Inscription set in Noto. Dimensions estimated.'
    return dict(x=x,y=y,z=level,yaw=angle,clear_span_m=8.48,clear_height_m=5.9885)
