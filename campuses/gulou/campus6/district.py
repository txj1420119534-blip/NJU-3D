"""Create an independent library of per-building assets and a fitted inspection scene."""
import argparse
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from kit import Batch, Palette, mesh_check, json_write
from inventory import entries


def geometry(b):
    family = b['family']
    g,t = Batch(),Batch()
    if family in ('meng','management'):
        import towers
        data = getattr(towers,family)(g,t,b)
    elif family=='villa':
        import buck
        data = buck.house(g,t,b)
    elif family=='stacks':
        import stacks
        data = stacks.library(g,t,b)
    else:
        import fabric6
        data = fabric6.envelope(g,t,b)
    return g,t,data


def build(b,scene,palette):
    key = str(b['id'])
    collection = bpy.data.collections.new('G06_'+key)
    collection['name_zh'] = b['name']
    collection['osm_way'] = key
    collection['family'] = b['family']
    collection['evidence'] = b['facade_evidence']
    collection['levels'] = b['levels']
    collection['level_basis'] = b['level_evidence']
    collection['tier'] = b['tier']
    g,t,data = geometry(b)
    zmax = max(v[2] for layer in (g,t) for v in layer.v)
    zmin = min(v[2] for layer in (g,t) for v in layer.v)
    result = {}
    for label,part in (('envelope',g),('details',t)):
        if not part.v:
            continue
        o = part.build('gulou_bld_'+key+'_'+label+'_06',palette,collection)
        o['osm_way'] = key
        o['tier'] = b['tier']
        o['component'] = label
        result[label] = mesh_check(o.data)
    if b['family']=='lecture':
        for i,(x,y,z,w,d,power) in enumerate(((0,1.884,3.82,5.,2.1,129.),(0,8.073,4.14,2.41,2.12,83.),
                        (-10.026,6.627,3.86,6.629,1.6,288.),(-10.026,8.992,3.86,6.629,1.32,202.))):
            light=bpy.data.lights.new('Gulou06 studio '+str(i),'AREA')
            light.energy=power
            light.color=(1,.867,.677)
            light.shape='RECTANGLE'
            light.size=w
            light.size_y=d
            o=bpy.data.objects.new('gulou_lgt_lecture_'+str(i)+'_06',light)
            collection.objects.link(o)
            o.location=(x,y,z)
    if b['family']=='villa':
        # Physical lamp within the six-shade chandelier, and a hall fitting.
        for label,location,power,size in (('parlour',(-.109,-3.981,3.409),101.,.36),
                                           ('vestibule',(2.885,.17,3.581),44.,.211)):
            lamp=bpy.data.lights.new('Gulou06 '+label,'POINT')
            lamp.energy=power
            lamp.color=(1,.696,.423)
            lamp.shadow_soft_size=size
            o=bpy.data.objects.new('gulou_lgt_'+label+'_06',lamp)
            collection.objects.link(o)
            o.location=location
    if b['height'] and abs(float(b['height'])-zmax)>.002:
        raise ValueError((key,'height',zmax,b['height']))
    instance = bpy.data.objects.new('gulou_bld_osm_'+key+'_06',None)
    instance.instance_type = 'COLLECTION'
    instance.instance_collection = collection
    instance.empty_display_size = .6
    x,y,a = b['frame'][:3]
    instance.location = (x,y,b['grade'])
    instance.rotation_euler.z = a
    instance['label'] = b['name']
    instance['osm_way'] = key
    scene.collection.objects.link(instance)
    return dict(way=b['id'],name=b['name'],family=b['family'],tier=b['tier'],
                pose=[x,y,b['grade'],a],collection=collection.name,object=instance.name,
                z_local=[round(zmin,4),round(zmax,4)],triangles=result,
                level_basis=b['level_evidence'],levels=b['levels'],osm_levels=b['osm_levels'],facade=b['facade_evidence'],
                observations=data)


def light(scene,angle=.35):
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.max_bounces=4
    scene.cycles.diffuse_bounces=2
    scene.cycles.use_denoising=True
    scene.cycles.seed=606
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.world=bpy.data.worlds.new('Courtyard sky')
    scene.world.use_nodes=True
    sky=scene.world.node_tree.nodes.get('Background')
    sky.inputs[0].default_value=(.52,.71,1.,1.)
    sky.inputs[1].default_value=.92
    data=bpy.data.lights.new('Late morning','SUN')
    data.energy=4.35
    data.angle=.051
    data.color=(1.,.862,.712)
    sun=bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(sun)
    sun.rotation_euler=Vector((.57,-.77,-.85)).to_track_quat('-Z','Y').to_euler()
    cam=bpy.data.cameras.new('Study')
    cam.clip_end=3600
    cam.clip_start=.02
    cam.sensor_fit='HORIZONTAL'
    scene.camera=bpy.data.objects.new('Study',cam)
    scene.collection.objects.link(scene.camera)
    return sun


def aim(scene,eye,target,lens,ortho=False):
    cam=scene.camera
    cam.location=eye
    cam.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO' if ortho else 'PERSP'
    if ortho:cam.data.ortho_scale=lens
    else:cam.data.lens=lens


def shoot(scene,dest,w,h,samples=4):
    scene.cycles.samples=samples
    scene.render.resolution_percentage=100
    scene.render.resolution_x=w
    scene.render.resolution_y=h
    scene.render.filepath=str(dest)
    scene.render.image_settings.file_format='PNG'
    if dest.exists():raise FileExistsError(dest)
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise RuntimeError('Render failed: '+str(dest))


def preview(scene,report,sun,spec,palette,folder,w,samples):
    key,name,eye,look,lens,aspect,*extras=spec
    b=next(a for a in report if a['family']==key or str(a['way'])==key)
    obj=scene.objects[b['object']]
    for o in scene.objects:
        if o.instance_collection:
            o.hide_render=o!=obj
    scene.frame_set(1)
    matrix=obj.matrix_world.copy()
    target=Vector(look)-Vector(eye)
    target.z=0
    target.normalize()
    lightdir=Vector((target.x*.88-.52*target.y,target.y*.88+.52*target.x,-.88))
    sun.rotation_euler=(matrix.to_3x3()@lightdir).to_track_quat('-Z','Y').to_euler()
    scene.view_settings.exposure={'room':1.55,'lounge':1.34,'foyer':1.51,'class':.77,
                                  'hallway':1.53,'midLanding':1.34}.get(name,0.)
    aim(scene,matrix@Vector(eye),matrix@Vector(look),lens,bool(extras))
    floor=Batch()
    level=-1.428 if key=='lecture' and eye[1]<-9. else -.009
    if key=='lecture' and eye[1]>16:
        level=.905
    floor.box('concrete',0,0,level-.24,340,340,.48)
    stage=floor.build('Temporary inspection ground',palette,scene.collection)
    stage.matrix_world=matrix
    if extras:stage.hide_render=True
    shoot(scene,folder/(name+'.png'),w,round(w/aspect),samples)
    bpy.data.objects.remove(stage,do_unlink=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('metric',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--only',nargs='+',default=[])
    p.add_argument('--views',nargs='+',default=[])
    p.add_argument('--width',type=int,default=620)
    p.add_argument('--samples',type=int,default=4)
    args=p.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    raw=json.loads(args.metric.read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='Gulou 06 | District studies'
    scene.unit_settings.system='METRIC'
    scene['attribution']=raw['report']['attribution']
    scene['edition']='district-06'
    palette=Palette('gulou06_district')
    report=[]
    for b in entries(raw):
        if args.only and not {b['family'],str(b['id'])}.intersection(args.only):
            continue
        rec=build(b,scene,palette)
        report.append(rec)
        print(b['name'],rec['z_local'],rec['triangles'],flush=True)
    if not report:raise ValueError('Nothing selected')
    count=sum(sum(r['triangles'].values()) for r in report)
    sun=light(scene)
    aim(scene,(570,-1360,1285),(-175,-251,24),1260,True)
    bpy.context.view_layer.update()
    main=out/'district.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(main),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(main),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    sun=next(o for o in scene.objects if o.type=='LIGHT')
    for r in report:
        o=scene.objects[r['object']]
        if o.instance_collection.name!=r['collection'] or (o.location-Vector(r['pose'][:3])).length>.0001:
            raise ValueError(r['way'])
        if sum(mesh_check(c.data) for c in o.instance_collection.objects if c.type=='MESH')!=sum(r['triangles'].values()):
            raise ValueError('Reopen count')
    json_write(out/'district.json',dict(buildings=report,triangles=count,edition='06',attribution=scene['attribution']))
    print('Reopened',len(report),'collections with',count,'triangles')
    if args.views:
        poses=json.loads((HERE/'studies.json').read_text())
        palette=Palette('study06')
        for name in args.views:
            row=next(s for s in poses if s[1]==name)
            preview(scene,report,sun,row,palette,out,args.width,args.samples)


if __name__=='__main__':
    main()
