"""Optional early light and post-rain look. All changes stay in memory."""
import argparse
from math import sin, cos, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from shoot import load, render
from fabric import Parts


def wet(m):
    """Broken clearcoat on the paving. The building stone stays dry."""
    n=m.node_tree.nodes
    link=m.node_tree.links.new
    shader=n['Principled BSDF']
    coord=n.new('ShaderNodeTexCoord')
    noise=n.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=1.37
    noise.inputs['Detail'].default_value=7
    link(coord.outputs['Object'],noise.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB')
    a,b=ramp.color_ramp.elements
    a.position,b.position=.39,.59
    a.color,b.color=(.13,.13,.13,1),(.85,.85,.85,1)
    link(noise.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],shader.inputs['Coat Weight'])
    shader.inputs['Coat Roughness'].default_value=.12
    shader.inputs['Roughness'].default_value=.4
    mul=n.new('ShaderNodeMixRGB')
    mul.blend_type='MULTIPLY'
    shade=shader.inputs['Base Color']
    if shade.is_linked:
        link(shade.links[0].from_socket,mul.inputs[1])
    else:
        mul.inputs[1].default_value=shade.default_value
    mul.inputs[0].default_value=.82
    mul.inputs[2].default_value=(.23,.207,.19,1)
    link(mul.outputs[0],shade)


def autumn(scene):
    rng=Random(191511)
    ground=scene.objects['gulou_bld_west_court']
    for mat in bpy.data.materials:
        if '_hedge_' in mat.name and mat.use_nodes:
            color=mat.node_tree.nodes['Principled BSDF'].inputs['Base Color']
            if not color.is_linked:
                color.default_value=(.013,.031,.006,1.)
    for slot in ground.material_slots:
        slot.material=slot.material.copy()
        wet(slot.material)
    palette={}
    for i,c in enumerate(('d68b2b','b6411b','80331c','d0a031','78482d','966820')):
        m=bpy.data.materials.new('autumn_'+str(i))
        m.use_nodes=True
        node=m.node_tree.nodes['Principled BSDF']
        node.inputs['Base Color'].default_value=tuple((x/255)**2.2 for x in bytes.fromhex(c))+(1.,)
        node.inputs['Roughness'].default_value=.49
        palette[i]=m
    leaves=Parts()
    # Sycamore litter, slightly curled on three lobes around a spine.
    for i in range(1460):
        x=rng.uniform(10.85,18.22)
        y=rng.choice((-1,1))*rng.uniform(.2,1)**.48*2.34
        if i%4==0:
            x=rng.uniform(15.25,18.22)
            y=rng.uniform(-8,7)
        if i%9==0:
            y=rng.uniform(-2.2,2.2)
        hit,p,_,_=ground.ray_cast((x,y,1.3),(0,0,-1))
        if not hit or p.z>.1:
            continue
        a=rng.random()*tau
        size=rng.uniform(.032,.081)
        u,v=Vector((cos(a),sin(a),0))*size,Vector((-sin(a),cos(a),0))*size
        normal=Vector((0,0,size))
        m=rng.randrange(6)
        outline=[(-.47,.0),(-.69,-.68),(-.26,-.54),(-.05,-.99),(.21,-.55),
                 (.66,-.72),(.49,-.28),(1.12,0),(.42,.234),(.68,.73),
                 (.14,.54),(-.04,.91),(-.3,.49),(-.67,.58)]
        centre=p+normal*.034
        ring=[centre+u*b+v*c+normal*rng.uniform(.012,.246) for b,c in outline]
        for j,q in enumerate(ring):
            leaves.face(m,[centre,ring[j-1],q])
        leaves.rod(4,centre,centre-u*1.12+normal*.135,.0016,n=4)
    leaves.emit('Wet sycamore litter',palette)


def shot(project,dest,width,samples):
    scene=load(project)
    autumn(scene)
    sun=scene.objects['Morning sun']
    sun.rotation_euler=Vector((-1.,.72,-.489)).to_track_quat('-Z','Y').to_euler()
    sun.data.angle=.042
    sun.data.energy=5.45
    sun.data.color=(1.,.694,.399)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.70
    scene.render.threads_mode='FIXED'
    scene.render.threads=3
    eye,aim=Vector((21.85,-2.81,.74)),Vector((10.15,.59,2.38))
    camera=bpy.data.cameras.new('west_morning')
    camera.sensor_fit='HORIZONTAL'
    camera.lens=30.
    camera.dof.use_dof=True
    camera.dof.focus_distance=(eye-aim).length
    camera.dof.aperture_fstop=2.35
    camera.dof.aperture_blades=9
    ob=bpy.data.objects.new(camera.name,camera)
    scene.collection.objects.link(ob)
    ob.location=eye
    ob.rotation_euler=(aim-eye).to_track_quat('-Z','Y').to_euler()
    ob['aspect']=1.85
    dest.mkdir(exist_ok=True,parents=True)
    render(scene,dest,'west_morning',width,samples)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('project',type=Path)
    ap.add_argument('dest',type=Path)
    ap.add_argument('--width',type=int,default=1480)
    ap.add_argument('--samples',type=int,default=12)
    args=ap.parse_args()
    shot(args.project,args.dest,args.width,args.samples)
