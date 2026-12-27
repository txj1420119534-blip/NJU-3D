"""Pass Blender evaluated mesh instances to the offline CPU motion preview."""
import argparse
from pathlib import Path
import struct, json, sys
import numpy as np
import bpy

def export(dest):
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    pool={}
    instances=[]
    for inst in dg.object_instances:
        obj=inst.object
        if obj.type!='MESH' or obj.hide_render or not inst.show_self: continue
        mesh=obj.data
        if not mesh.polygons: continue
        m=inst.matrix_world.copy()
        i=pool.setdefault(mesh,len(pool))
        instances.append((i,m))
    mats={}
    with dest.open('xb') as out:
        def ui(*a):out.write(struct.pack('<'+'I'*len(a),*a))
        ui(len(pool),len(instances))
        for m in pool:
            nv,nt=len(m.vertices),len(m.loop_triangles)
            ui(nv,nt)
            def data(src,field,n,dtype):
                a=np.empty(n,dtype=dtype)
                src.foreach_get(field,a)
                return a
            data(m.vertices,'co',3*nv,'<f4').tofile(out)
            data(m.loop_triangles,'vertices',3*nt,'<i4').tofile(out)
            lookup=np.array([mats.setdefault(k,len(mats)) for k in m.materials] or [mats.setdefault(None,len(mats))],dtype='<i4')
            lookup[data(m.loop_triangles,'material_index',nt,'<i4')].tofile(out)
        for i,m in instances:
            ui(i)
            np.array(m,dtype='<f4')[:3].tofile(out)
            np.array(m.to_3x3().inverted_safe().transposed(),dtype='<f4').tofile(out)
        ui(len(mats))
        for m in mats:
            name=m.name.lower() if m else ''
            color=m.diffuse_color[:3] if m else (.39,.34,.29)
            mode=0
            for i,tags in enumerate(['leaf foliage petal ivy crown grove_leaves','glass pane window sky_ blue_',
                                    'brick','asphalt walk parking','lawn green','gold brass bronze',
                                    'oak wood veneer rosewood','opal lamp lightbulb','stone joint panels lime','tile slate ridge'],1):
                if any(k in name for k in tags.split()):
                    mode=i;break
            if name.endswith('panels_03'):mode=9
            if mode==2 and min(color)>.4:color=(.075,.102,.118)
            out.write(struct.pack('<fffI',*color,mode))
    print('Export',len(pool),'prototypes',len(instances),'instances',len(mats),'materials',dest.stat().st_size,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('blend',type=Path)
    ap.add_argument('dest',type=Path)
    args=ap.parse_args()
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()),load_ui=False,use_scripts=False)
    export(args.dest)
