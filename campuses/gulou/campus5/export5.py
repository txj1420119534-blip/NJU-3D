"""Pass Blender evaluated mesh instances to the offline CPU motion preview."""
import argparse
from pathlib import Path
import struct, json, sys
import numpy as np
import bpy

def wind(mesh):
    tag=mesh.name.lower()
    if 'grove5_tree_' in tag:return 1
    if 'grove5_hedge_' in tag:return 3
    if 'grove4_' in tag and 'fallen' not in tag:
        if 'turf' in tag or 'grass' in tag or 'lawn' in tag or 'sward' in tag:return 2
        if 'hedge' in tag:return 3
        return 1
    return 0

def export(dest):
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    pool={}
    shared={}
    instances=[]
    for inst in dg.object_instances:
        obj=inst.object
        if obj.type!='MESH' or obj.hide_render or not inst.show_self: continue
        mesh=obj.data
        # Blender makes 741 separate evaluated meshes for 39 animated tree
        # and shrub prototypes. The motion renderer applies its own wind to
        # the rest pose, so preserve sharing across save/reopen at frame 1.
        src=obj.original
        if src.data.name.startswith(('gulou_veg_grove5_tree_','gulou_veg_grove5_hedge_')):
            if src.modifiers or (src.data.shape_keys and
                    any(abs(key.value)>1e-7 for key in src.data.shape_keys.key_blocks[1:])):
                raise ValueError('Expected unmodified rest pose at frame 1: '+src.name)
            # Retain evaluated materials. Original IDs would duplicate shared slots.
            mesh=shared.setdefault(src.data,mesh)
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
            ui(nv,nt,wind(m))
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
            for i,tags in enumerate(['leaf foliage petal ivy crown grove_leaves grove4_leaf grove4_fallen grove5_fallen grove4_grass sprig','glass pane window sky_ blue_',
                                    'brick','asphalt walk parking','lawn green','gold brass bronze',
                                    'oak wood veneer rosewood','opal lamp lightbulb','stone joint panels lime','tile slate ridge'],1):
                if any(k in name for k in tags.split()):
                    mode=i;break
            if 'apron_wet' in name or 'site_walk' in name:mode=11
            if 'wall_weathered' in name:mode=12
            if 'asphalt' in name:mode=13
            if 'far_city_' in name:mode=14
            if 'gate_lamp' in name:mode=8
            if 'gate_gold' in name:mode=15
            if 'gate_red' in name:mode=16
            if 'bark' in name or 'trunk' in name:mode=17
            if 'grove4_grass' in name:mode=18
            if mode==2 and min(color)>.4:color=(.075,.102,.118)
            out.write(struct.pack('<fffI',*color,mode))
    print('Export',len(pool),'prototypes',len(instances),'instances',len(mats),'materials',dest.stat().st_size,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('blend',type=Path)
    ap.add_argument('dest',type=Path)
    args=ap.parse_args()
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()),load_ui=False,use_scripts=False)
    bpy.context.scene.frame_set(1)
    export(args.dest)
