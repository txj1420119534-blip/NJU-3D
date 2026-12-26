"""Assemble a relocatable Blender campus from a metric survey and three assets."""
import argparse
import json
from math import degrees,cos,sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'court')]
from build import group, illuminate
from fabric import block, swatches
from landscape import ground

# Set orthographic views by width in m, perspective views by focal length in mm.
VIEWS={
    'site':((355,-1510,1490),(-168,-241,8),1200,1.10,True),
    'plan':((-192,-273,1450),(-192,-273,0),984,.91,True),
    'courts':((148,-229,159),(-21,-48,6),48,1.6,False),
    'axis':((40,-182,98),(-4,-44,7),41,1.6,False),
    'track':((-356,-283,206),(-146,2,0),42,1.6,False),
    'south':((345,-974,255),(18,-501,7),51,1.6,False),
    'library':((211,-85,149),(17,-270,8),46,1.6,False),
    'lawn':((8.4,-53.32,1.71),(0,0,14.),22.,1.78,False)
}
EXCLUDE={'north':('Landscape','Cameras and daylight','North | Inside cameras'),
         'hall':('04 Courtyard','05 Light and cameras'),
         'west':('04 West garden','05 West rig')}


def link_asset(folder,entry):
    key=entry['asset']
    path=folder/(key+'.blend')
    if not path.is_file():
        raise FileNotFoundError(path)
    parent=bpy.data.collections.new('Source '+key)
    with bpy.data.libraries.load(str(path),link=True) as (src,dst):
        dst.collections=[c for c in src.collections if c not in EXCLUDE[key]]
        if key=='north':
            dst.objects=[o for o in src.objects if o.startswith(('Garden_Ivy_','Garden_Vine'))]
    for col in dst.collections:
        parent.children.link(col)
    if key=='north':
        for ob in dst.objects:
            if ob.type=='MESH' and not ob.hide_render:
                parent.objects.link(ob)
    ref=bpy.data.objects.new('gulou_bld_'+key+'_01',None)
    ref.instance_type='COLLECTION'
    ref.instance_collection=parent
    bpy.context.collection.objects.link(ref)
    x,y,r,w,d=entry['frame']
    # The plan centre of West includes a 2.66 m rear projection.
    shift=1.33 if key=='west' else 0.
    ref.location=(x+shift*cos(r),y+shift*sin(r),.85 if key=='hall' else 0.)
    ref.rotation_euler.z=r
    ref['osm_way']=str(entry['id'])
    ref['label']=entry['label']
    ref['yaw_grid_deg']=degrees(r)
    ref['source_plan_size_m']=[w,d]
    if not len(parent.all_objects):
        raise ValueError('Empty source: '+key)
    return ref


def build(raw,folder,draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='Gulou | Campus study'
    scene.unit_settings.system='METRIC'
    scene['study']='campus'
    scene['attribution']=raw['report']['attribution']
    scene['origin_UTM50N']=raw['report']['origin']
    scene['z']='Relative to North Building grade. Not surveyed.'
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.max_bounces=4
    scene.cycles.diffuse_bounces=2
    scene.cycles.samples=12
    scene.cycles.seed=1902
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1480
    scene.render.resolution_y=1244
    p=swatches()
    group('01 | Buildings in context')
    for o in raw['buildings']:
        if draft or not o['asset']:
            block(o,p)
    group('02 | Public realm')
    ground(raw,p)
    # Metric projection on context meshes is for look development, not a lightmap.
    import model
    for mesh in {o.data for o in scene.objects if o.type=='MESH'}:
        model.uv0(mesh)
    group('03 | Linked buildings')
    if not draft:
        for item in raw['buildings']:
            if item['asset']:
                link_asset(folder,item)
    group('04 | Viewpoints')
    illuminate(scene)
    for name,(eye,aim,lens,aspect,orthographic) in VIEWS.items():
        data=bpy.data.cameras.new(name)
        data.sensor_fit='HORIZONTAL'
        data.clip_start=.1
        data.clip_end=5000
        if orthographic:
            data.type='ORTHO'
            data.ortho_scale=lens
        else:
            data.lens=lens
        cam=bpy.data.objects.new(name,data)
        bpy.context.collection.objects.link(cam)
        cam.location=eye
        cam.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        cam['aspect']=aspect
    scene.camera=scene.objects['site']
    bpy.context.view_layer.update()
    for lib in bpy.data.libraries:
        lib.filepath='//'+Path(lib.filepath).name
    return scene


def approaches(scene):
    """Raycast through collection instances and the terrain in campus metres."""
    graph=bpy.context.evaluated_depsgraph_get()
    # Local entry-axis station, expected sampled world height. Allow joints.
    profiles={
        'north':[(-19,-.006),(-16,-.006),(-15,-.006),(-14.5,.153),(-13.3,.762),
                 (-12.6,1.065),(-11.4,1.065),(-10.8,1.065)],
        'hall':[(23,-.006),(21,-.006),(19.5,-.006),(19,.142),(18,.567),(17,.85),(15,.85)],
        'west':[(15,-.006),(14,-.006),(13,-.006),(12,.053),(11.6,.053),(11,.078),
                (9,.12),(6,.12),(5.23,.279),(4.5,.755),(2,1.548)]
    }
    result={}
    for name,points in profiles.items():
        ref=scene.objects['gulou_bld_'+name+'_01']
        result[name]=[]
        for i,(station,height) in enumerate(points):
            local=(0,station,0) if name=='north' else (station,0,0)
            position=ref.matrix_world @ Vector(local)
            position.z=height+.21
            hit,p,_,face,ob,_=scene.ray_cast(graph,position,(0,0,-1),distance=.5)
            if not hit or abs(p.z-height)>.011:
                raise ValueError(f'{name} entrance at {station} m: expected {height}, found {p.z if hit else None}')
            if i<3:
                if ob.name!='gulou_terrain_site_01' or face<0 or not ob.data.materials[
                    ob.data.polygons[face].material_index].name.startswith('gulou_mat_site_walk_'):
                    raise ValueError(f'Missing paving at {name}, {station}')
            elif not ob.library or ob.library.filepath!='//'+name+'.blend':
                raise ValueError(f'Unexpected object {ob.name} on approach to {name}')
            result[name].append([station,round(p.z,4)])
    return result


def confirm(file,report):
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    links={}
    for k in EXCLUDE:
        ref=scene.objects['gulou_bld_'+k+'_01']
        obs=[o for o in ref.instance_collection.all_objects if o.type=='MESH']
        if not obs or any(o.is_missing or o.data.is_missing for o in obs):
            raise ValueError(f'Missing linked objects in {k}')
        if any(abs(s-1)>1e-6 for s in ref.scale):
            raise ValueError('Unexpected rescaling')
        links[k]=dict(location_m=list(ref.location),yaw_degrees=ref['yaw_grid_deg'],
                      mesh_objects=len(obs),base_triangles=sum(len(ob.data.loop_triangles) for ob in obs))
    files=[lib.filepath for lib in bpy.data.libraries]
    if set(files)!={'//'+key+'.blend' for key in EXCLUDE} or any(l.is_missing for l in bpy.data.libraries):
        raise ValueError(files)
    context=bpy.data.collections['01 | Buildings in context'].objects
    total=len(context)+len(links)
    if total!=report['bodies'] or len(set(o['osm_way'] for o in context))!=len(context):
        raise ValueError('Incorrect building inventory')
    if report['overlap_m2'] or report['paved_building_overlap_m2']>.001:
        raise ValueError('Unexpected planar overlap')
    grade=scene.objects['gulou_terrain_site_01']['max_grade_error_m']
    if grade>.001 or report['water_paving_overlap_m2'] or report['sports_parking_overlap_m2']:
        raise ValueError('Terrain projection or land use overlap')
    return dict(**report,grade_max_at_centroids_m=grade,linked=links,approach_station_and_z_m=approaches(scene),
                buildings_in_context=len(context),
                ground_objects=len(bpy.data.collections['02 | Public realm'].objects),
                storage_bytes=file.stat().st_size,blender=bpy.app.version_string)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('survey',type=Path)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--draft',action='store_true',help='Preview map layout before individual buildings exist')
    parser.add_argument('--verify-only',action='store_true')
    parser.add_argument('--report',type=Path,help='New path for the inspection JSON')
    args=parser.parse_args()
    raw=json.loads(args.survey.read_text())
    folder=args.folder.resolve()
    folder.mkdir(exist_ok=True,parents=True)
    path=folder/('layout.blend' if args.draft else 'campus.blend')
    if not args.verify_only:
        if path.exists():
            raise FileExistsError(path)
        build(raw,folder,args.draft)
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    if not args.draft:
        stats=confirm(path,raw['report'])
        if args.report or not args.verify_only:
            with (args.report or folder/'campus.json').open('x') as stream:
                json.dump(stats,stream,ensure_ascii=False,indent=2)
                stream.write('\n')
        print(stats,flush=True)
