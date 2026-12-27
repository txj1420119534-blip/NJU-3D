"""Reopen the production library and render repeatable, temporary study views."""
from pathlib import Path
import json
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'landmarks'))
import review

VIEWS={
    'environment': ((0,-92,2.3),(-4,-17,9.9),34),
    'chemistry': ((88,-98,2.15),(87,-58,10.3),26),
    'life': ((-98,-35,2.7),(-43,-36,8.1),26),
    'atmosphere': ((-78,4,2.01),(-29,-3,9.),22),
    'medicine': ((-67,0,2.33),(-22,0,9.19),31),
    'engineering': ((-104,-10,2.67),(-55,2,7.51),25),
    'dorm28': ((119,-201,68),(-5,0,23),32),
    'courts': ((135,-171,119),(40,2,7),31),
    'west': ((-195,-111,98),(0,0,6),34),
}


def inspect(src,index,dest):
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    data=json.loads(index.read_text(encoding='utf8'))
    if data['source_sha256']!=sc['source_sha256']:
        raise ValueError('Vector version')
    names={o['collection'] for o in data['groups']} | {'xl_science_gallery'}
    if names!=set(sc.collection.children.keys()) or bpy.data.libraries:
        raise ValueError('Invalid asset links')
    groups=[]
    ids=set()
    for row in data['groups']:
        col=sc.collection.children[row['collection']]
        if col['ids'].split(',')!=row['ids'] or ids.intersection(row['ids']):
            raise ValueError(col.name)
        ids.update(row['ids'])
        pts=np.array([ob.matrix_world@Vector(p) for ob in col.objects for p in ob.bound_box])
        if pts[:,2].min()>-.1 or not 15<pts[:,2].max()<70:
            raise ValueError(('Unphysical extent',col.name))
        groups.append(dict(name=col.name,lo=pts.min(0).tolist(),hi=pts.max(0).tolist(),objects=len(col.objects)))
    if any(ob.type!='MESH' or ob.parent or min(ob.scale)<=0 for ob in sc.objects):
        raise ValueError('Unexpected object, parent or scale')
    meshes={ob.data for ob in sc.objects}
    for mesh in meshes:
        uv=mesh.uv_layers['UV0']
        for prop,items,size in [('co',mesh.vertices,3),('uv',uv.data,2),('area',mesh.loop_triangles,1)]:
            values=np.empty(size*len(items),'f')
            items.foreach_get(prop,values)
            if not np.isfinite(values).all() or (prop=='area' and values.min()<=0):
                raise ValueError((mesh.name,prop,float(values.min())))
    report=dict(groups=groups,consumed_ids=len(ids),objects=len(sc.objects),meshes=len(meshes),
                triangles=sum(len(m.loop_triangles) for m in meshes),
                expanded=sum(len(o.data.loop_triangles) for o in sc.objects),
                vertices=sum(len(m.vertices) for m in meshes),materials=len(bpy.data.materials))
    print(report,flush=True)
    with (dest/'audit.json').open('x') as f:
        json.dump(report,f,indent=2)


if __name__=='__main__':
    src,index,dest=map(Path,sys.argv[1:4])
    dest.mkdir(parents=True,exist_ok=False)
    inspect(src,index,dest)
    if len(sys.argv)>4:
        for key,args in VIEWS.items():
            parent={'courts':'chemistry','west':'engineering'}.get(key,key)
            review.CAMERAS[key]=(parent,*args)
        width,samples,*views=sys.argv[4:]
        review.run(src,index,dest,int(width),int(samples),views or list(VIEWS))
