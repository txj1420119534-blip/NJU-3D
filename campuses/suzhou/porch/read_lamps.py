"""Reopen n8 lighting, move asset roots in memory and measure actual strip corners."""
import argparse
import json
from math import cos,sin
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
from exchange8 import settings
from fixtures import AXIS,BLOCKS,DETAILS,RIG,catalog,check,digest
from verify import campus_views,place_root


def world_vertices(obj):
    block=obj.data.vertices
    buf=np.empty((len(block),3),np.float32)
    block.foreach_get('co',buf.ravel())
    M=np.asarray(obj.matrix_world)
    return buf@M[:3,:3].T+M[:3,3]


def inspect_light(obj,row,vertices):
    label=row['name']
    light=obj.data
    check(light.type=='AREA' and light.shape=='RECTANGLE' and
          not obj.hide_render and not any(c.hide_render for c in obj.users_collection),label)
    check(obj.get('mount')==row['origin'] and obj.get('strip_index')==row['index']
          and obj.get('light_kind')==row['kind'] and obj.get('estimated_photometry'),label)
    expected_color=(.951,.982,1.) if row['sky'] else (1.,.876,.737)
    check(np.max(np.abs(np.subtract(light.color,expected_color)))<1e-6 and
          abs(light.energy-row['watts'])<.001,('power or tint',label))
    w,d=light.size,light.size_y
    dim=float(abs(np.subtract([w,d],row['span'])).max())
    M=np.asarray(obj.matrix_world)
    expected=[[cos(AXIS),-sin(AXIS),0],[sin(AXIS),cos(AXIS),0],[0,0,1]]
    rot=float(abs(M[:3,:3]-expected).max())
    gap=float(np.linalg.norm(M[:3,3]-row['world_m']))
    check(dim<.000005 and rot<.000002 and gap<.00005,('transform',label,dim,rot,gap))
    misses=[]
    if row['kind']=='strip':
        # Expand the measured emitting area to its casing dimensions. Test
        # all four lower corners against actual reopened vertices, also
        # after a GLB round trip where ordering and duplication can differ.
        coords=vertices[row['origin']]
        for u in (-1.,1.):
            for v in (-1.,1.):
                q=(M@[u*w/(2*.97),v*d/(2*.97),.018,1.])[:3]
                misses.append(float(np.sqrt(np.min(((coords-q)**2).sum(axis=1)))))
        check(max(misses)<.0001,('mount',label,misses))
    return dict(fixture=label,error_m=gap,basis_max=rot,size_error_m=dim,corner_errors_m=misses)


def reopen(folder,owner,groups,data,rooms):
    asset=groups.get(owner) if owner!='campus' else None
    keys=[owner] if asset else list(RIG)
    file=folder/((asset['id'] if asset else 'Suzhou')+'.blend')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    status=bpy.ops.wm.open_mainfile(filepath=str(file.resolve()),load_ui=False,use_scripts=False)
    check('FINISHED' in status,('open',file))
    scene=bpy.context.scene
    if asset:
        root=scene.objects['root_'+asset['id']]
        check(root.get('asset_id')==asset['id'] and
              np.max(np.abs(np.asarray(root.matrix_world)-np.eye(4)))<1.e-6,'asset frame')
        place_root(root,asset['anchor'])
    else:
        root=scene.objects.get('suzhou_01_nanyong')
        if root is None:root=scene.objects['root_suzhou_bld_campus_01']
    bpy.context.view_layer.update()
    result={}
    for k in keys:
        targets=rooms[k]
        cams={}
        for name in DETAILS[k].split():
            local=('Detail_' if asset else '')+name
            if asset:check(scene.objects[local].parent==root,local)
            cams[local]=data['cameras'][name]
        poses=campus_views(scene,dict(cameras=cams))
        lights=[o for o in scene.objects if o.type=='LIGHT' and o.get('interior_rig')==RIG[k]]
        expected={r['name']:r for r in targets}
        check(len(lights)==len(targets) and set(expected)=={o.get('fixture') for o in lights},
              ('fixtures',k))
        vertices={}
        for part in data['parts']:
            tag=part['key']
            if tag in BLOCKS and BLOCKS[tag][0]==k:
                match,=[o for o in scene.objects if o.type=='MESH' and
                        o.get('asset_id')==part['asset_id']]
                vertices[tag]=world_vertices(match)
        rows=[]
        for obj in lights:
            check(obj.parent==root and RIG[k] in [c.name for c in obj.users_collection],
                  ('group',obj.name))
            rows.append(inspect_light(obj,expected[obj['fixture']],vertices))
        corners=[v for t in rows for v in t['corner_errors_m']]
        check(len(corners)==4*sum(n for name,n in BLOCKS.values() if name==k),'corner count')
        result[k]=dict(checks=rows,poses=poses,count=len(rows),corners=len(corners),
                       max_error_m=max(t['error_m'] for t in rows),max_corner_m=max(corners))
        print(owner,k,len(rows),len(corners),max(corners),poses['max_eye_m'],flush=True)
    return dict(file=file.name,sha256=digest(file),rigs=result)


def run(site,folder,out,keys):
    check(len(set(keys))==len(keys),'repeated scene')
    if out.exists():raise FileExistsError(out)
    with settings(site,use_bpy=True) as (data,read,rooms):
        groups=catalog.bundles(data,read) if set(keys)!= {'campus'} else {}
        report=dict(model=digest(site/'mesh.bin'),catalogue=digest(site/'campus.json'),
                    blender=bpy.app.version_string,
                    scenes=[reopen(folder,k,groups,data,rooms) for k in keys])
        with out.open('x') as f:
            json.dump(report,f,ensure_ascii=False,indent=1,allow_nan=False)
            f.write('\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('site','folder','out'):p.add_argument(k,type=Path)
    p.add_argument('--keys',nargs='+',choices=[*RIG,'campus'],default=[*RIG,'campus'])
    run(**vars(p.parse_args()))
