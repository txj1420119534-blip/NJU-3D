"""Assemble the new supports and relative .blend libraries. No GIS Python in bpy."""
import argparse
import json
from math import cos, sin, pi, tau, degrees
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE.parent/'court')]
import assemble
from build import group, illuminate
from fabric import Parts, swatches, block
from landscape import sports_field, gate, crown
from model import uv0

QUADS = ('jia','bing','wu','xin','se','sw')
SOURCES = ('north','hall','west','east','museum','quads')
EXTRAS = {
    'east_quad':((-26,-77,53),(60,-38,7),45,1.6,False),
    'west_quad':((-68,-269,94),(-205,-201,6),45,1.6,False),
    'south_quad':((-29,-222,93),(90,-154,6),43,1.6,False),
    'residence':((-3,-106,102),(-94,-25,4),40,1.6,False),
    'archive':((-10,-183,50),(39,-259,3),51,1.6,False),
    'terraces':((-36,-250,78),(-72,-33,6),54,1.6,False),
}


def cameras(views):
    for name,(eye,aim,lens,aspect,ortho) in views.items():
        data=bpy.data.cameras.new(name)
        data.sensor_fit='HORIZONTAL'
        data.clip_start=.1
        data.clip_end=5000
        if ortho:
            data.type='ORTHO'
            data.ortho_scale=lens
        else:
            data.lens=lens
        cam=bpy.data.objects.new(name,data)
        bpy.context.collection.objects.link(cam)
        cam.location=eye
        cam.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        cam['aspect']=aspect


def landscape(raw,p):
    topo=raw['surface']
    g=Parts()
    g.v,g.f=topo['vertices'],topo['faces']
    g.m=[topo['materials'][i] for i in topo['index']]
    ground=g.emit('gulou_terrain_site_02',p)
    ground['source']=raw['report']['terrain']['source']
    bottom=raw['report']['terrain']['z_min_m']-3.
    g=Parts()
    for i,j in topo['rim']:
        a,b=topo['vertices'][i],topo['vertices'][j]
        g.face('earth',[a,[*a[:2],bottom],[*b[:2],bottom],b])
    g.box('stone',-198,-300,bottom-.072,4600,4600,.16)
    g.emit('gulou_terrain_skirt_02',p)
    for line in raw['sports']:
        if line[1]=='athletics':
            continue
        g=Parts()
        sports_field(g,*line)
        if g.v:
            g.emit('gulou_sports_'+str(line[0]),p).location.z=raw['field_z'][str(line[0])]
    for (name,x,y),z in zip((k for k in raw['report']['gates'] if k[0]),raw['gate_z'],strict=True):
        g=Parts()
        gate(g,x,y,.112 if name not in ('天津路门','西门') else 1.7,name=='汉口路门')
        g.emit('gulou_gate_'+name,p).location.z=z
    g=Parts()
    x,y=raw['pond'][:2]
    g.rod('stone',(x,y,0),(x,y,.65),3.42,n=32)
    for i in range(36):
        a=i*tau/36
        g.box('cap',x+9.63*cos(a),y+9.63*sin(a),.24,1.69,.48,.52,a+pi*.5)
        if not i%3:
            g.rod('sky',(x+2*cos(a),y+2*sin(a),.6),(x,y,2.27),.077,.47)
    g.emit('gulou_fountain',p).location.z=raw['fountain_z']
    bpy.context.view_layer.update()
    def at(x,y):
        hit,pos,_,_=ground.ray_cast((x,y,100),(0,0,-1))
        if not hit:
            raise ValueError(('no grade',x,y))
        return pos.z
    g=Parts()
    for x,y in raw['lamps']:
        h=at(x,y)
        g.rod('black',(x,y,h-.15),(x,y,h+4.3),.078,.58)
        g.rod('cream',(x,y,h+4.22),(x,y,h+4.55),.175,1.2,8)
        g.rod('black',(x,y,h+4.55),(x,y,h+4.78),.28,.07,8)
    g.emit('gulou_lamps_02',p)
    crowns=[crown(i,p) for i in range(6)]
    positions=[at(x,y) for x,y,_,_ in raw['trees']]
    for i,((x,y,var,scale),z) in enumerate(zip(raw['trees'],positions)):
        ob=bpy.data.objects.new('gulou_veg_tree_%04d'%i,crowns[var])
        bpy.context.collection.objects.link(ob)
        ob.location=(x,y,z)
        ob.scale=(scale,scale,scale*(1+.17*sin(i*2.94)))
        ob.rotation_euler.z=i*2.39


def link(folder,entries):
    assets={}
    for file in SOURCES[2:]:
        keys=QUADS if file=='quads' else (file,)
        with bpy.data.libraries.load(str(folder/(file+'.blend')),link=True) as (src,dst):
            dst.collections=['Asset '+k for k in keys]
        for k,c in zip(keys,dst.collections,strict=True):
            if not c or c.name!='Asset '+k:
                raise ValueError(k)
            assets[k]=c
    for e in entries:
        key=e['asset']
        if not key:
            continue
        if key in ('north','hall'):
            ref=assemble.link_asset(folder,e)
        else:
            ref=bpy.data.objects.new(key,None)
            ref.instance_type='COLLECTION'
            ref.instance_collection=assets[key]
            bpy.context.collection.objects.link(ref)
        x,y,r=e['pose']
        ref.name='gulou_bld_'+key+'_02'
        ref.location=(x,y,e['grade']+(.85 if key=='hall' else 0.))
        ref.rotation_euler.z=r
        ref['label']=e['label']
        ref['osm_way']=str(e['id'])
        ref['entry_grade']=e['grade']
        ref['yaw_grid_deg']=degrees(r)
    for lib in bpy.data.libraries:
        lib.filepath='//'+Path(lib.filepath).name


def build(raw,folder,draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='Gulou | Campus 02'
    scene.unit_settings.system='METRIC'
    scene['study']='campus'
    scene['edition']='campus-02'
    scene['attribution']=raw['report']['attribution']
    scene['origin_UTM50N']=raw['report']['origin']
    scene['z']='Relative to North grade. DSM trend plus model constraints. No surveyed levels.'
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
    scene.render.resolution_x=1474
    scene.render.resolution_y=1340
    p=swatches()
    group('01 | Context')
    for entry in raw['buildings']:
        if draft or not entry['asset']:
            block(entry,p).location.z=entry['grade']
    group('02 | Land')
    landscape(raw,p)
    for mesh in {o.data for o in scene.objects if o.type=='MESH'}:
        uv0(mesh)
    group('03 | Studies')
    if not draft:
        link(folder,raw['buildings'])
    group('04 | Viewpoints')
    illuminate(scene)
    cameras({**assemble.VIEWS,**EXTRAS})
    scene.camera=scene.objects['site']
    bpy.context.view_layer.update()


def confirm(folder,raw):
    path=folder/'campus.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    libs=bpy.data.libraries
    if {lib.filepath for lib in libs}!={'//'+k+'.blend' for k in SOURCES} or any(lib.is_missing for lib in libs):
        raise ValueError([lib.filepath for lib in libs])
    ctx=bpy.data.collections['01 | Context'].objects
    tags=[a['osm_way'] for a in ctx]
    terrain=scene.objects['gulou_terrain_site_02']
    if len(terrain.data.polygons)!=raw['report']['terrain']['triangles']:
        raise ValueError('Terrain inventory')
    graph=bpy.context.evaluated_depsgraph_get()
    links={}
    for item in raw['buildings']:
        k=item['asset']
        if not k:
            continue
        ref=scene.objects['gulou_bld_'+k+'_02']
        tags.append(ref['osm_way'])
        meshes=[o for o in ref.instance_collection.all_objects if o.type=='MESH']
        if not meshes or any(o.is_missing or o.data.is_missing for o in meshes):
            raise ValueError(('missing source',k))
        if any(abs(v-1)>1e-6 for v in ref.scale) or any(o.library.filepath!='//'+
                ('quads' if k in QUADS else k)+'.blend' for o in meshes):
            raise ValueError(('library or units',k))
        probes=[]
        for x,y in item['checks']:
            point=ref.matrix_world@Vector((x,y,0))
            point.z=item['grade']+.12
            hit,pos,_,idx,ob,_=scene.ray_cast(graph,point,(0,0,-1),distance=.45)
            if not hit or ob!=terrain or abs(pos.z-item['grade']+.006)>.002 or not (
                    terrain.data.materials[terrain.data.polygons[idx].material_index].name.startswith('gulou_mat_site_walk')):
                raise ValueError(('pavement',k,x,y,round(pos.z,3),item['grade'],ob,idx))
            probes.append([x,y,round(pos.z,4)])
        # An approach can pass even when the ground cuts a basement. Inspect
        # the actual terrain mesh inside the walls independently of scene props.
        voids=[]
        if k in ('east','wu','xin'):
            for y in range(-20,21,2):
                for x in (-4,0,4):
                    pt=ref.matrix_world@Vector((x,y,0))
                    pt.z+=3
                    if terrain.ray_cast(pt,(0,0,-1))[0]:
                        raise ValueError(('basement terrain intersection',k,x,y))
                    voids.append((x,y))
        links[k]=dict(basement_clear_probes=len(voids),name=item['label'],position=list(ref.location),yaw_deg=ref['yaw_grid_deg'],
                      meshes=len(meshes),triangles=sum(len(o.data.loop_triangles) for o in meshes),
                      approach_local_xy_world_z=probes)
    report=raw['report']
    if len(links)!=11 or sorted(tags)!=sorted(str(o['id']) for o in raw['buildings']):
        raise ValueError('Incorrect buildings')
    if report['overlap_m2'] or report['paved_building_overlap_m2']>.01:
        raise ValueError('Footprints overlap')
    return dict(**report,buildings_in_context=len(ctx),linked=links,blender=bpy.app.version_string,
                campus_bytes=path.stat().st_size,relative_libraries=sorted(l.filepath for l in libs))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('--draft',action='store_true')
    ap.add_argument('--verify-only',action='store_true')
    args=ap.parse_args()
    folder=args.folder.resolve()
    data=json.loads((folder/'metric.json').read_text())
    if not args.verify_only:
        path=folder/('layout.blend' if args.draft else 'campus.blend')
        if path.exists():
            raise FileExistsError(path)
        build(data,folder,args.draft)
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    if not args.draft:
        details=confirm(folder,data)
        print('Linked',list(details['linked']),flush=True)
        if not args.verify_only:
            with (folder/'campus.json').open('x') as f:
                json.dump(details,f,ensure_ascii=False,indent=2)
                f.write('\n')
