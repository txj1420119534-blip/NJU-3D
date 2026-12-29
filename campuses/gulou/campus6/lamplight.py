"""Freeze the V library rig in VI grid metres. No automatic exposure matching.

Study <tag> instances undo a staging rotation for the quad camera sets. The
single-building files already orient their cameras in the real asset frame.
"""
from pathlib import Path
import argparse,math,json,sys
import bpy
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).parent))
from assemble6 import KEYS,HEROES,load,open_scene
from kit import json_write
from sight import angle


def register(folder,site):
    metric=load(site/'metric.json')
    placement={}
    for b in metric['buildings']:
        if not b['asset']:continue
        k=b['asset']
        x,y,r=b['pose']
        z=b['grade']+(.85 if k=='hall' else 0)
        placement[k]=Matrix.Translation((x,y,z))@Matrix.Rotation(r,4,'Z')
    shots={}
    lamps=[]
    for k in HEROES:
        sc=open_scene(folder/(k+'.blend'))
        bpy.context.view_layer.update()
        for ob in sc.objects:
            if ob.type!='CAMERA':continue
            asset=ob.name.split('_')[0] if k=='quads' else k
            m=ob.matrix_world
            if k=='quads':m=sc.objects['Study '+asset].matrix_world.inverted()@m
            native=m.translation
            forward=m.to_quaternion()@Vector((0,0,-1))
            lens=ob.data.lens*36./ob.data.sensor_width
            def shot(M):return angle(M@native,M@(native+forward*21.617),lens)
            name=ob.name if ob.name.startswith(asset+'_') else asset+'_'+ob.name
            shots[name]=dict(native=shot(Matrix.Identity(4)),grid=shot(placement[asset]),
                building=asset,lens=lens,orthographic=ob.data.type=='ORTHO',
                shift=[ob.data.shift_x,ob.data.shift_y],span=ob.data.ortho_scale)
        for ob in bpy.context.evaluated_depsgraph_get().object_instances:
            o=ob.object
            if o.type!='LIGHT' or o.hide_render or o.data.type=='SUN' or o.data.energy<=0:continue
            if k=='quads':
                if not ob.parent or not ob.parent.original.name.startswith('Study '):continue
                asset=ob.parent.original.name[6:]
                if asset not in placement:continue
                m=ob.parent.matrix_world.inverted()@ob.matrix_world
            else:asset,m=k,ob.matrix_world
            lamp=o.data
            grid=placement[asset]@m
            origin=grid.translation
            axis=grid.to_quaternion()@Vector((0.,0.,-1.))
            lamps.append(dict(name=o.name,building=asset,origin=list(origin),axis=list(axis),
                native=list(m.translation),watts=lamp.energy,rgb=list(lamp.color),type=lamp.type,
                spread=lamp.spot_size if lamp.type=='SPOT' else None,
                size=lamp.size if lamp.type=='AREA' else lamp.shadow_soft_size))
        print(k,'cameras',len(shots),'lights',len(lamps),flush=True)
    if set(a['building'] for a in shots.values())!=set(KEYS):raise ValueError('Missing building')
    return dict(cameras=shots,fixtures=lamps,frames={k:list(map(list,m)) for k,m in placement.items()})


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('libraries',type=Path)
    p.add_argument('site',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    json_write(a.out,register(a.libraries,a.site))
