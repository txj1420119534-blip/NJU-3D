"""Blender 4.5 LTS. Independent collections on twelve original footprints."""
from pathlib import Path
import sys
import json
import bpy

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'landmarks')]
from kit import Kit
import fronts


def build(data,dest):
    if dest.exists():
        raise FileExistsError(dest)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name='Xianlin 01 | West gate and upland terraces'
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='METERS'
    for k in ('attribution','source_sha256'):
        sc[k]=data['index'][k]
    kit=Kit(data)
    for info in data['index']['groups']:
        key=info['key']
        row=data['plates'][key]
        group=kit.begin(info)
        if key in ('dispatch','hospital','relations','glasshouse'):
            getattr(fronts,key)(group,row)
        else:
            fronts.studies(group,row,key)
        ob=group.emit(row['id'])
        ob['osm_id']=row['id']
        ob['area_m2']=row['area_m2']
        ob['inner_courts']=len(row['loops'])-1
        ob['study']='楼层及材料待实测'
        print(key,len(ob.data.loop_triangles),flush=True)
    if kit.font:
        bpy.data.fonts.remove(kit.font)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()),compress=True)


if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:])
    build(json.loads(src.read_text(encoding='utf8')),dest)
