"""Build seven Xianlin campus groups plus an absolute-height shoreline gallery."""
from pathlib import Path
import json
import argparse
import sys
import time

import bpy

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'landmarks'),str(HERE.parent/'garden')]
from kit import Batch, Kit
from facades import FLOORS, fronts, roof
import entrances
from residence import residence
from garden import pond
from red_block import auditorium


def construct(kit,info,rows):
    key=info['key']
    g=kit.begin(info)
    if key=='dorm28':
        for n,row in enumerate(kit.data['towers'],28):
            residence(kit,row,n)
        return
    frame=g.turn(*info['anchor'],info['yaw'])
    for i,row in enumerate(rows):
        part=Batch(kit)
        if row['id']=='w609088088':
            auditorium(part,row)
            ob=part.emit(row['id'])
            ob['osm_id']=row['id']
            continue
        heights=FLOORS[key]
        terrace=False
        if key=='engineering' and i in (1,2):
            heights=[0.,3.92]
            terrace=True
        elif key=='environment' and i==2:
            heights=heights[2:]
        elif key=='atmosphere' and i in (0,4):
            heights=heights[:-1]
        elif key=='chemistry' and i in (2,3,4,5,9):
            heights=heights[2:-1]
        for j,z in enumerate(heights):
            base=z-.23 if z>0. else -2.07
            if terrace:
                if j:
                    part.slab('ashlar',row,-1.09,z)
            else:
                label='ash' if j==len(heights)-1 else 'paver'
                part.slab(label,row,base,z)
        if not terrace:
            fronts(part,row,frame,key,i,heights)
            roof(part,row,heights[-1],key=='chemistry' and i in (0,1))
        ob=part.emit(row['id'])
        ob['osm_id']=row['id']
        # These bounds apply to the two local meshes before terrain offsets.
        # A guard rail with an absolute Z added twice used to float at 43–52 m.
        limits={'r2534398': (33.9,34.1), 'r9602132':(27.63,27.71)}
        if row['id'] in limits:
            low,high=limits[row['id']]
            z=max(p[2]for p in ob.bound_box)
            if not low <= z <= high:
                raise ValueError((row['id'],'Invalid height above local origin',z))
    if key in ('life','medicine'):
        entrances.biology(frame,key=='medicine')
    else:
        getattr(entrances,key)(frame)
    entrances.equipment(frame,key)
    g.emit('portal')


def main(data,path):
    if path.exists():
        raise FileExistsError(path)
    start=time.monotonic()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name='Xianlin 01 | Laboratories, towers and pond'
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='METERS'
    sc['attribution']=data['index']['attribution']
    sc['source_sha256']=data['index']['source_sha256']
    kit=Kit(data)
    for info in data['index']['groups']:
        rows=[] if info['key']=='dorm28' else [data['buildings'][k] for k in info['ids']]
        construct(kit,info,rows)
        print(info['key'],len(kit.collection.objects),round(time.monotonic()-start,2),flush=True)
    frame=kit.begin(dict(key='gallery',collection='xl_science_gallery',ids=[],
                         name='香雪海亭廊（估计）',anchor=(-648.,572.5)))
    pond(frame,-3.15)
    frame.emit('pond')
    if kit.font:
        bpy.data.fonts.remove(kit.font)
    bpy.context.view_layer.update()
    meshes={ob.data for ob in sc.objects}
    print('Unique triangles',sum(len(m.loop_triangles) for m in meshes),
          'Expanded',sum(len(ob.data.loop_triangles) for ob in sc.objects),
          'Meshes',len(meshes),'Objects',len(sc.objects),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()),compress=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('groups',type=Path)
    parser.add_argument('blend',type=Path)
    parser.add_argument('--faculty',type=Path)
    args=parser.parse_args()
    data=json.loads(args.groups.read_text(encoding='utf8'))
    if args.faculty:
        sys.path.insert(0,str(HERE.parent/'inscription'))
        data['faculty']=json.loads(args.faculty.read_text(encoding='utf8'))
    main(data,args.blend)
