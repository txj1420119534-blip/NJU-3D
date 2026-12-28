"""Approximate the red seasonal garden visible in the older SouthVR panorama.

Load the complete campus. Change only the active Blender session. The stored
scene, calibration and current planting are untouched. Run inside bpy.
"""

from pathlib import Path
import argparse
import json
import time
import random
from collections import defaultdict
from math import sin,cos,pi,tau
import sys

import numpy as np
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import light
import studio
from surfaces import Surfaces


def planting():
    # Native gate frame. Estimate centres and widths from the established
    # camera, projecting the bottom of each bed to the +0.13 m lawn.
    # Heights come from the projected upper edges under the same assumption.
    bed=defaultdict(list)
    angle=9.88*pi/180
    rng=random.Random(7123)
    def band(family,near,far,lo,hi,step,scale,ht,wave=0.,slants=(0.,0.)):
        for i,y in enumerate(np.arange(near,far,step)):
            t=(y-near)/(far-near)-.5
            for x in np.arange(lo+t*slants[0]+step*.5*(i%2),hi+t*slants[1],step):
                a=x+rng.uniform(-.34,.34)*step
                b=y+rng.uniform(-.34,.34)*step+wave*sin(.45*x)
                r=scale*rng.uniform(.85,1.19)
                z=ht*rng.uniform(.84,1.16)
                kind=rng.choice(family)
                east=71.03+cos(angle)*a-sin(angle)*b
                north=-429.55+sin(angle)*a+cos(angle)*b
                bed[kind].append((east,north,-4.43+.131,0.,0.,tau*rng.random()+angle,r,r,z))
    red=('salvia',)*10+('scarlet',)
    # Foreground pool with a white centre. At the middle of the image
    # pixels 340 and 319 cover almost five metres of lawn.
    band(red,-10.66,-8.99,-5.32,-2.02,.133,.799,.627,.071,(-.61,-.37))
    band(red,-10.66,-9.01,1.02,4.69,.133,.795,.629,.048,(.29,.69))
    band(['hedge'],-10.64,-9.07,-2.13,1.14,.201,.414,.39,.047,(-.35,.32))
    band(['silver'],-10.69,-9.14,-2.12,1.071,.294,.348,.761,.025)
    # Two diverging ribbons in front of the granite stones.
    for x0,x1 in [(-10.86,-4.71),(3.86,10.091)]:
        band(red,-3.45,-1.64,x0,x1,.158,.816,.765,.188,(-1.9,1.3))
    band(['hedge_copper'],-3.731,-1.588,-3.169,2.18,.354,.562,.794,.052,(1.1,-.75))
    band(['hedge_ruby','hedge_copper'],-2.43,-.45,-13.51,-11.25,.425,.502,.418,.073)
    band(['hedge_ruby','hedge_copper'],-2.34,-.38,10.14,13.31,.414,.537,.376,.082)
    for x0,x1 in [(-5.1,-2.81),(2.38,4.64)]:
        band(['marigold'],-3.04,-1.55,x0,x1,.184,.763,.797,.129)
    return bed


def salvia():
    # A prototype with low opposite foliage and whorls of narrow scarlet
    # calyces. The panorama supports colour and coverage, not a species ID.
    seed=random.Random(65)
    vs=[]
    fs=[]
    mids=[]
    def ribbon(k,p,q,side,bulge):
        base=len(vs)
        x=p+(q-p)*.43
        vs.extend([p,x-side,x+side,x+bulge,q])
        for a,b,c in [(0,3,1),(0,2,3),(1,3,4),(3,2,4)]:
            fs.append([base+a,base+b,base+c])
            mids.append(k)
    for j in range(10):
        a=j*2.39996
        r=np.array([cos(a),sin(a),0.])
        e=np.array([-sin(a),cos(a),0.])
        z=np.array([0.,0.,1.])
        root=seed.uniform(.008,.067)*r
        top=r*seed.uniform(.068,.114)+z*seed.uniform(.338,.419)
        ribbon(1,root-z*.047,top,.0023*r,.0019*e)
        for b in range(8):
            p=root+(top-root)*(.101+.046*b)
            u=seed.uniform(-.49,.49)+float(b%2)*pi
            direction=cos(u)*r+sin(u)*e
            side=cos(u)*e-sin(u)*r
            ribbon(seed.choice([0,0,1,2]),p,p+direction*seed.uniform(.052,.081)+z*.034,side*.019,z*.021)
        for b in range(7):
            centre=root+(top-root)*(.51+.072*b)
            for i in range(4):
                u=pi/2*i+.721*b
                v=cos(u)*r+sin(u)*e
                side=cos(u)*e-sin(u)*r
                p=centre+z*seed.uniform(-.007,.007)
                ribbon(seed.choice([3,4,4,5,5,5,6]),p,
                       p+v*seed.uniform(.013,.029)*(1.-.061*b)+z*seed.uniform(.019,.033),side*.0085,v*.009)
    tags=['leaf_294919','leaf_476822','leaf_639032','petal_640410','petal_850116','petal_ae0219','petal_e4092c']
    props=dict(v=np.asarray(vs,'f'),f=np.asarray(fs,'i'),mids=np.asarray(mids,'i'),
               smooth=np.ones(len(fs),dtype=bool))
    mats=Surfaces()
    def choose(tag):
        return bpy.data.materials.get('xl_mat_'+tag) or mats(tag)
    return studio.new_mesh('xl_GardenSpike',props,choose,dict(materials=tags))


def plant(scene,apply=True):
    if 'XL_South_Annual' in scene.collection.children:
        crimson=scene.collection.children['XL_South_Annual']
        violet=scene.collection.children['XL_South_Viola']
        violet.hide_render=violet.hide_viewport=apply
        crimson.hide_render=crimson.hide_viewport=not apply
        return crimson,violet
    bed=planting()
    primary=bpy.data.collections['XL_South']
    originals=[]
    for ob in primary.objects:
        if ob.name=='xl_EntranceBorders' or ob.name.startswith('xl_array_South_'):
            originals.append(ob)
    if not originals:
        raise ValueError('Expected the winter planting layer at South Gate')
    crimson=bpy.data.collections.new('XL_South_Annual')
    scene.collection.children.link(crimson)
    violet=bpy.data.collections.new('XL_South_Viola')
    scene.collection.children.link(violet)
    for ob in originals:
        violet.objects.link(ob)
        primary.objects.unlink(ob)
    # Keep the flowers on the road pots, irrespective of foreground season.
    for ob in originals:
        if not ob.name.startswith('xl_array_South_'):
            continue
        mesh=ob.data
        pos=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',pos.ravel())
        cols=[pos]
        for key in ('rotation_euler','scale_xyz'):
            a=np.empty_like(pos)
            mesh.attributes[key].data.foreach_get('vector',a.ravel())
            cols.append(a)
        family=ob.name[len('xl_array_South_'):]
        field=np.concatenate(cols,axis=1)
        select=field[:,1]<-439.
        if select.any():
            bed[family].extend(field[select].tolist())
    for kind,rows in bed.items():
        proto=salvia() if kind=='salvia' else bpy.data.objects.get('xl_'+kind)
        if not proto:
            raise ValueError('Required prototype '+kind)
        studio.node_instance('xl_array_Annual_'+kind,proto,np.asarray(rows,dtype='f'),crimson)
    violet.hide_render=violet.hide_viewport=apply
    crimson.hide_render=crimson.hide_viewport=not apply
    return crimson,violet


def earlier(scene):
    # The early panorama is shot in bright slanting sun. Reduce the
    # weathering of the screen wall only in this historical comparison.
    mat=bpy.data.materials['xl_mat_gate_wall']
    for node in mat.node_tree.nodes:
        if node.type=='MATH' and node.operation=='MULTIPLY' and not node.inputs[1].is_linked:
            if min(abs(node.inputs[1].default_value-r) for r in (9.65,5.41))<.002:
                node.inputs[1].default_value=1.82
    scene.camera=bpy.data.objects['xl_view_SouthVR']
    light.select(scene,'gold',1.62)
    sun=bpy.data.objects['xl_sun']
    sun.animation_data_clear()
    from mathutils import Vector
    az,el=np.deg2rad([90.-124.,19.2])
    sun.rotation_euler=Vector((cos(az)*cos(el),sin(az)*cos(el),sin(el))).to_track_quat('Z','Y').to_euler()
    sun.data.energy=3.37
    sun.data.color=(1.,.837,.535)


def test(a):
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    plant(sc)
    earlier(sc)
    sc.render.threads_mode='FIXED'
    sc.render.threads=a.threads
    sc.render.resolution_x=a.width
    sc.render.resolution_y=round(a.width/sc.camera['aspect'])
    sc.render.resolution_percentage=100
    sc.cycles.samples=a.samples
    sc.cycles.max_bounces=5
    sc.cycles.use_denoising=True
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    receipt=a.dest.with_suffix('.json')
    if a.dest.exists() or receipt.exists():
        raise FileExistsError('Choose a new image and camera record')
    if a.dest.suffix.lower()!='.png':
        raise ValueError('Use .png for the study image')
    sc.render.filepath=str(a.dest.resolve())
    print('Annual display',len(sc.objects))
    start=time.monotonic()
    bpy.ops.render.render(write_still=True)
    camera=sc.camera
    stats=dict(view='SouthVR',eye=list(camera.location),aim=list(camera['aim']),
               aspect=camera['aspect'],lens=camera.data.lens,width=sc.render.resolution_x,
               height=sc.render.resolution_y,mood='historic',ev=sc.view_settings.exposure,
               seconds=round(time.monotonic()-start,3),samples=a.samples,denoise=True,
               frame=sc.frame_current,fountain=False)
    with receipt.open('x',encoding='utf8') as f:
        json.dump(stats,f,indent=2)



if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('blend',type=Path)
    cli.add_argument('dest',type=Path)
    cli.add_argument('--samples',type=int,default=8)
    cli.add_argument('--width',type=int,default=1230)
    cli.add_argument('--threads',type=int,default=4)
    try:
        test(cli.parse_args())
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
