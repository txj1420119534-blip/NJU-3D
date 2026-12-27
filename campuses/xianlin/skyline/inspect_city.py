"""Check studio loading, face areas, UVs, grade-independent urban study views."""
from pathlib import Path
from math import radians
import json
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE.parent/'landmarks')]
from studio import new_mesh
from surfaces import Surfaces
import review

VIEWS={
    'south':((25,-274,79),(116,-694,19),29),
    'retail':((44,-504,17),(162,-622,8),36),
    'courts':((98,-470,184),(162,-781,3),33),
    'east':((1164,727,115),(2782,945,46),45),
    'north':((-129,686,184),(51,1431,8),38),
    'oval':((263,401,123),(517,197,12),46),
}


def load(directory,terrain=None):
    source=json.loads(directory.with_suffix('.audit.json').read_text())
    rows=source['items']
    if len({item['id'] for item in rows})!=source['outlines'] or any(r['id']=='w187486133' for r in rows):
        raise ValueError('Invalid district footprint set')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    paint=Surfaces()
    count=0
    for info in sorted(directory.glob('*.json')):
        meta=json.loads(info.read_text())
        with np.load(info.with_suffix('.npz'),allow_pickle=False) as packed:
            ob=new_mesh(meta['name'],packed,paint,meta)
        scene.collection.objects.link(ob)
        mesh=ob.data
        uv=mesh.uv_layers['Surface']
        for field,rows,size in [('co',mesh.vertices,3),('area',mesh.loop_triangles,1),('uv',uv.data,2)]:
            arr=np.empty(len(rows)*size,dtype=np.float32)
            rows.foreach_get(field,arr)
            if not np.isfinite(arr).all() or (field=='area' and arr.min()<=0):
                raise ValueError((meta['name'],field,float(arr.min())))
        count+=len(mesh.loop_triangles)
    target=sum(source['triangle_counts'][k] for k in ('District','Far'))
    if target!=count or count>=900000:
        raise ValueError((target,count))
    print('district',source['district'],'total',source['outlines'],'batches',len(scene.objects),
          'materials',len(paint.materials),'triangles',count,flush=True)
    if terrain is not None:
        for info in terrain.glob('*.json'):
            meta=json.loads(info.read_text())
            if meta.get('group') not in ('Horizon','District','DistrictWater','Lake','Ground'):
                continue
            with np.load(info.with_suffix('.npz'),allow_pickle=False) as packed:
                ob=new_mesh(meta['name'],packed,paint,meta)
            scene.collection.objects.link(ob)
    return scene


if __name__=='__main__':
    args=sys.argv[1:]
    surface=Path(args.pop()) if len(args)>2 and args[-2]=='--site' else None
    if surface is not None:
        args.pop()
    scene=load(Path(args[0]),surface)
    if len(args)>1:
        dest=Path(args[1])
        dest.mkdir(parents=True,exist_ok=False)
        eye,sun=review.studio(scene)
        bpy.context.object.hide_render=surface is not None
        bpy.context.object.location.z=-1.2
        scene.render.threads=1
        eye.data.clip_end=9400.
        scene.render.resolution_x=556
        scene.render.resolution_y=300
        scene.cycles.samples=2
        for name in args[2:] or VIEWS:
            origin,target,lens=VIEWS[name]
            eye.location=origin
            v=Vector(target)-eye.location
            eye.rotation_euler=v.to_track_quat('-Z','Y').to_euler()
            eye.data.lens=lens
            sun.rotation_euler=Vector((.39*v.x+.91*v.y,.39*v.y-.91*v.x,-.87*v.length)).to_track_quat('-Z','Y').to_euler()
            scene.render.filepath=str((dest/(name+'.png')).resolve())
            bpy.ops.render.render(write_still=True)
