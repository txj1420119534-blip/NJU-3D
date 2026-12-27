"""Independent gate photography test. Local wet pavement and lower afternoon light."""
import sys
from pathlib import Path
import math
import random

import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus2'),str(HERE.parent/'campus')]
from morning import wet
from shoot import load,render
from fabric import Parts

def damp(source,wall=False):
    m=source.copy()
    m.name=source.name+'_after_rain'
    n=m.node_tree.nodes
    link=m.node_tree.links.new
    shader=n['Principled BSDF']
    vec=n.new('ShaderNodeTexCoord').outputs['Object']
    def noise(scale,detail=5):
        node=n.new('ShaderNodeTexNoise')
        link(vec,node.inputs['Vector'])
        node.inputs['Scale'].default_value=scale
        node.inputs['Detail'].default_value=detail
        return node.outputs['Fac']
    large=noise(2.3);fine=noise(76)
    t=n.new('ShaderNodeTexBrick')
    t.offset=.5
    t.offset_frequency=2
    link(vec,t.inputs['Vector'])
    c=source.diffuse_color
    for j,f in [(1,.65),(2,1.1),(3,.14)]:
        t.inputs[j].default_value=tuple(v*f for v in c[:3])+(1.,)
    for k,value in zip(('Scale','Mortar Size','Mortar Smooth','Brick Width','Row Height'),(1.,.003,.002,.69,.375)):
        t.inputs[k].default_value=value
    ramp=n.new('ShaderNodeValToRGB')
    a,b=ramp.color_ramp.elements
    a.position,b.position=.29,.71
    a.color,b.color=(.37,.32,.31,1.),(1.06,1.05,1.02,1)
    link(large,ramp.inputs[0])
    mix=n.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=.65
    link(ramp.outputs[0],mix.inputs[2])
    if wall:mix.inputs[1].default_value=c
    else:link(t.outputs[0],mix.inputs[1])
    link(mix.outputs[0],shader.inputs['Base Color'])
    bump=n.new('ShaderNodeBump')
    link(fine,bump.inputs['Height'])
    bump.inputs['Strength'].default_value=.39
    bump.inputs['Distance'].default_value=.006 if not wall else .0024
    if not wall:
        joint=n.new('ShaderNodeBump')
        joint.inputs['Distance'].default_value=.002
        joint.inputs['Strength'].default_value=.59
        joint.invert=True
        link(t.outputs['Fac'],joint.inputs['Height'])
        link(bump.outputs['Normal'],joint.inputs['Normal'])
        link(joint.outputs['Normal'],shader.inputs['Normal'])
        wet(m)
    else:
        link(bump.outputs['Normal'],shader.inputs['Normal'])
    return m

def shot(project,dest,w,samples):
    scene=load(project)
    gate=scene.objects['gulou_gate_hankou_03']
    raw=gate.data
    for j,m in enumerate(list(raw.materials)):
        if '_band_' in m.name or '_stone_' in m.name or '_asphalt_' in m.name:
            new=damp(m)
            raw.materials.append(new)
            ind=len(raw.materials)-1
            for poly in raw.polygons:
                if poly.material_index==j and -.7<poly.center.z<.23 and poly.normal.z>.92:
                    poly.material_index=ind
        if 'panels_03' in m.name:
            raw.materials[j]=damp(m,True)
            # The lettering read white on white in the first light test.
            stone=raw.materials[j].copy()
            stone.name='gulou_gate_lintel_in_shadow_03'
            for node in stone.node_tree.nodes:
                if node.type=='MIX_RGB':
                    node.inputs[1].default_value=(.186,.172,.155,1)
            raw.materials.append(stone)
            for face in raw.polygons:
                if face.material_index==j and abs(face.center.z-6.716)<.005:
                    face.material_index=len(raw.materials)-1
    from mathutils.bvhtree import BVHTree
    bvh=BVHTree.FromPolygons([v.co for v in raw.vertices],[p.vertices for p in raw.polygons])
    rng=random.Random(2021)
    lp={}
    for j,col in enumerate(((.74,.24,.018),(.38,.051,.012),(.8,.47,.066),(.36,.20,.052))):
        m=bpy.data.materials.new('ginkgo_03_'+str(j))
        m.use_nodes=True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*col,1)
        lp[j]=m
    g=Parts()
    for i in range(3600):
        u=rng.uniform(-9.34,9.34);v=rng.uniform(-16,-1.2)
        if rng.random()>.08 and abs(abs(u)-4.19)>1.43*rng.random() and abs(v+2.2)>.93*rng.random(): continue
        p=bvh.ray_cast((u,v,.344),(0,0,-1),.98)[0]
        if p is None:continue
        p.z+=.005
        angle=rng.random()*math.tau
        size=rng.uniform(.055,.145)
        mid=p+Vector((0,0,.008))
        points=[]
        for k,r in enumerate((1,.51,.75,.48,.76,.41,.61,.69,.61,.41,.76,.48,.75,.51)):
            a=angle+k*math.tau/14
            points.append(p+Vector((math.cos(a)*r,math.sin(a)*r,rng.uniform(.035,.23)))*size)
        tint=rng.randrange(4)
        for k in range(14):g.face(tint,[mid,points[k-1],points[k]])
    leaves=g.emit('Gulou 03 | gate scatter',lp)
    leaves.matrix_world=gate.matrix_world
    sun=scene.objects['Morning sun']
    sun.rotation_euler=Vector((-.81,.89,-.493)).to_track_quat('-Z','Y').to_euler()
    sun.data.energy=5.4
    sun.data.angle=.035
    sun.data.color=(1,.68,.375)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.58
    c=scene.objects['hankou']
    c.name='hankou_after'
    c.data.lens=25.
    eye=gate.matrix_world@Vector((-6.8,-19.8,.88))
    target=gate.matrix_world@Vector((-.65,0,3.81))
    c.location=eye
    c.rotation_euler=(target-eye).to_track_quat('-Z','Y').to_euler()
    c['aspect']=1.8
    c.data.dof.use_dof=True
    c.data.dof.focus_distance=(eye-target).length
    c.data.dof.aperture_fstop=2.1
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    dest.mkdir(exist_ok=True,parents=True)
    render(scene,dest,'hankou_after',w,samples)
if __name__=='__main__':
    shot(Path(sys.argv[1]),Path(sys.argv[2]).resolve(),int(sys.argv[3]),int(sys.argv[4]))
