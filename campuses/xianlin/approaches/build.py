"""Build three independently linkable Xianlin 01 approach collections."""
from pathlib import Path
import json
import sys

import bpy

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'landmarks')]
from kit import Kit
from experiment import labs
from metro import metro
from passage import passage


def main(data,dest):
    if dest.exists():
        raise FileExistsError(dest)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name='Xianlin 01 | Southwest laboratories and transit approaches'
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='METERS'
    sc['source_sha256']=data['index']['source_sha256']
    sc['ground_sha256']=data['ground_sha256']
    sc['attribution']=data['index']['attribution']
    kit=Kit(data)
    for construct in (labs,metro,passage):
        construct(kit,data)
        print(kit.collection.name,len(kit.collection.objects),flush=True)
    if kit.font:
        bpy.data.fonts.remove(kit.font)
    bpy.context.view_layer.update()
    meshes={ob.data for ob in sc.objects}
    print('Unique triangles',sum(len(m.loop_triangles) for m in meshes),
          'expanded',sum(len(ob.data.loop_triangles) for ob in sc.objects),
          'meshes',len(meshes),'objects',len(sc.objects),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()),compress=True)


if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:])
    main(json.loads(src.read_text(encoding='utf8')),dest)
