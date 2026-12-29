"""Edition 06 evaluated mesh stream, compatible with the stage.hpp binary layout.

Based on campus5/export5.py. The sidecar identifies every ray-hit instance,
its source mesh and semantic material, including newly transparent openings.
"""
import json
import struct
from pathlib import Path
import sys
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus5'))
from export5 import wind as legacy_wind


def wind(mesh):
    if 'gulou_veg_court6_tree_' in mesh.name:return 1
    if 'way_island_grasses' in mesh.name:return 2
    return legacy_wind(mesh)


def finish(m):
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

    # "blue_stone" is stone across the plaza, never a mirror. Distinguish
    # joins from panes to prevent plywood and stone panels reflecting the sky.
    if 'clear_glass' in name:mode=19
    elif 'lampglass' in name:mode=8
    elif 'panel' in name and 'glass' not in name:mode=9
    elif 'blue_stone' in name or 'aged_stone' in name or 'wet_granite' in name:mode=21
    elif name.startswith('gulou_civic06_') and any(t in name for t in (
                'patina','tonggu','bronze_shadow','cast_bronze','ding_ring')):mode=20
    elif name.startswith('gulou_mat_patina_') and 'brick' in name:mode=0
    elif name.startswith('gulou_mat_site_blue_'):mode=0
    elif 'window_lace' in name or 'window_milk' in name:mode=0
    elif 'plane_bark_' in name:mode=22
    elif 'plane_turf' in name:mode=18
    elif any(t in name for t in ('hedge_leaf','ferns_leaf','privet_leaf','plane_leaf')):mode=1
    elif any(t in name for t in ('slate','ridge','green_tile','dark_tile')):mode=10
    elif 'chalk_cross' in name or 'kerb_' in name:mode=0
    elif 'walk_apron' in name:mode=4
    elif 'road_asphalt' in name or 'service_asphalt' in name:mode=23
    elif 'wall_course' in name:mode=24
    elif 'polished' in name or 'painted_body' in name:mode=25
    elif 'enamel_star' in name:mode=26
    elif name.startswith('gulou_zifeng06_') and 'curtain_glass' in name:mode=27
    elif name.startswith('gulou_street06_'):
        # A cable clamp contains the substring 'lamp' but never emits.
        if name.endswith(('rim_bright','alloy','silvery','clamp')):mode=25
        if 'pad_' in name:mode=4
    if mode==2 and min(color)>.4:color=(.075,.102,.118)
    return (*color,mode)


def export(dest):
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    pool={}
    shared={}
    instances=[]
    names=[]
    for inst in dg.object_instances:
        obj=inst.object
        if obj.type!='MESH' or obj.hide_render or not inst.show_self: continue
        mesh=obj.data
        # Shared tree/hedge data from the original scene and the avenue
        # and shrub prototypes. The motion renderer applies its own wind to
        # the rest pose, so preserve sharing across save/reopen at frame 1.
        src=obj.original
        if src.data.name.startswith(('gulou_veg_grove5_tree_','gulou_veg_grove5_hedge_',
                                     'gulou_urban_crown_','gulou_veg_court6_tree_')):
            if src.modifiers or (src.data.shape_keys and
                    any(abs(key.value)>1e-7 for key in src.data.shape_keys.key_blocks[1:])):
                raise ValueError('Expected unmodified rest pose at frame 1: '+src.name)
            # Retain evaluated materials. Original IDs would duplicate shared slots.
            mesh=shared.setdefault(src.data,mesh)
        if not mesh.polygons: continue
        m=inst.matrix_world.copy()
        i=pool.setdefault(mesh,len(pool))
        instances.append((i,m))
        top=inst.parent.original.name if inst.parent else src.name
        names.append([top,src.name,i])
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

        for mat in mats:
            out.write(struct.pack('<fffI',*finish(mat)))
    summary=dict(meshes=[dict(name=m.name,vertices=len(m.vertices),faces=len(m.loop_triangles),wind=wind(m)) for m in pool],
                 instances=names,materials=[dict(label=k.name if k else '-',rgb=finish(k)[:3],mode=finish(k)[3]) for k in mats])
    with dest.with_suffix('.parts.json').open('x') as f:
        json.dump(summary,f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    print('Export',len(pool),'prototypes',len(instances),'instances',len(mats),'materials',dest.stat().st_size,flush=True)


if __name__=='__main__':
    blend,dest=map(Path,sys.argv[1:])
    bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()),load_ui=False,use_scripts=False)
    bpy.context.scene.frame_set(1)
    export(dest)
