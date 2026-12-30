"""Portable seasonal Blender companions. Write beside campus.blend in a new name.

The campus assembly and its ten linked building libraries remain immutable.
Each optional shot file stores an editable lighting rig, independent camera,
new placement objects, local material overrides and only the extra meshes.
Run from the project's Blender Python interpreter.
"""
import argparse,sys,json,math
from pathlib import Path
from collections import Counter
import bpy
from mathutils import Vector
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rig6 import cameras,saved_view,setup,camera_name,book,sha,rd
from geometry6 import Stage
import summeredit6
import windowlight6

RATE=24
CREDIT='© OpenStreetMap contributors · https://www.openstreetmap.org/copyright · ODbL 1.0'
# These are a second interpretation of the plate. Source lighting is defined
# in the .cpp film shaders, independent of Cycles' working colour transform.


def group(parent,name):
    g=bpy.data.collections.new(name)
    parent.children.link(g)
    return g


def local_palette(stage,mode):
    table={t['label']:t['mode'] for t in stage.palette}
    replacements={}
    collections={}
    stats=Counter()
    def copy_material(old):
        key=table.get(old.name)
        leaf=key in (1,18,5) or any(x in old.name for x in ['_leaf_','_leaf6_', 'ivy_leaf'])
        if mode=='summer':
            if not leaf:return
        elif key not in (4,11,13,21,23):return
        if old in replacements:return replacements[old]
        m=old.copy()
        m.name=('Summer ' if mode=='summer' else 'Rain ')+old.name
        m.use_nodes=True
        tree=m.node_tree
        bsdf=next((k for k in tree.nodes if k.type=='BSDF_PRINCIPLED'),None)
        if not bsdf:
            replacements[old]=None
            return
        if mode=='summer':
            rgb=np.array(m.diffuse_color[:3])
            y=float(rgb@[.297,.61,.093])
            pigment=(.47,.89,.154) if key!=5 else (.491,.832,.263)
            value=min(.294,.026+.95*y)
            m.diffuse_color=(*(value*np.array(pigment)),1.)
            base=bsdf.inputs['Base Color']
            if base.is_linked:
                src=base.links[0].from_socket
                g=tree.nodes.new('ShaderNodeRGBToBW')
                g.location=(bsdf.location.x-427,bsdf.location.y+361)
                color=tree.nodes.new('ShaderNodeMixRGB')
                color.blend_type='MULTIPLY'
                color.location=(bsdf.location.x-210,bsdf.location.y+424)
                color.inputs[0].default_value=1.
                color.inputs[2].default_value=(*pigment,1.)
                tree.links.new(src,g.inputs[0])
                tree.links.new(g.outputs[0],color.inputs[1])
                tree.links.new(color.outputs[0],base)
            else:base.default_value=m.diffuse_color
        else:
            # Clear coat and a fine irregular normal. The original stone,
            # brick joints, edges and base texture remain linked.
            noise=tree.nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value=8.1
            noise.inputs['Detail'].default_value=3.
            noise.inputs['Roughness'].default_value=.632
            noise.location=(bsdf.location.x-496,bsdf.location.y-559)
            tex=tree.nodes.new('ShaderNodeNewGeometry')
            tex.location=(noise.location.x-198,noise.location.y)
            tree.links.new(tex.outputs['Position'],noise.inputs['Vector'])
            bump=tree.nodes.new('ShaderNodeBump')
            bump.inputs['Strength'].default_value=.254
            bump.inputs['Distance'].default_value=.00245
            bump.location=(bsdf.location.x-209,bsdf.location.y-593)
            tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
            bsdf.inputs['Coat Weight'].default_value=.743
            bsdf.inputs['Coat Roughness'].default_value=.076
            bsdf.inputs['Coat IOR'].default_value=1.333
            tree.links.new(bump.outputs['Normal'],bsdf.inputs['Coat Normal'])
        replacements[old]=m
        stats['local_materials']+=1
        return m
    def finish(ob,depth=0):
        instance=ob.instance_collection
        if instance:
            # Duplicate only collections with a relevant material. Keep
            # distant library buildings as direct collection instances.
            if instance not in collections:
                if (depth>1 or len(instance.children) or len(instance.objects)>50
                        or any(o.parent for o in instance.objects)):
                    collections[instance]=instance
                else:
                    pairs=[]
                    for q in instance.objects:
                        for j,k in enumerate(q.material_slots):
                            if k.material and (m:=copy_material(k.material)):
                                pairs.append((q,j,m))
                    if not pairs:collections[instance]=instance
                    else:
                        g=bpy.data.collections.new(mode.capitalize()+' | '+instance.name)
                        g.instance_offset=instance.instance_offset
                        for q in instance.objects:
                            l=q.copy()
                            for src,i,m in pairs:
                                if src==q:
                                    l.material_slots[i].link='OBJECT'
                                    l.material_slots[i].material=m
                            g.objects.link(l)
                        collections[instance]=g
                        stats['local_prototypes']+=1
            ob.instance_collection=collections[instance]
        elif ob.type=='MESH':
            for k in ob.material_slots:
                if k.material and (m:=copy_material(k.material)):
                    k.link='OBJECT'
                    k.material=m
                    stats['local_slots']+=1
        return stats
    return finish


def inherit(path,stage,kind,moves):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='Gulou VI | '+kind.capitalize()
    campus=path.with_name('campus.blend')
    with bpy.data.libraries.load(str(campus),link=True) as (available,links):
        links.scenes=available.scenes
    base,=links.scenes
    if base.get('edition')!='campus-06' or base.get('draft'):raise ValueError('Base revision')
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.
    scene.render.engine='CYCLES'
    scene.render.use_overwrite=False
    scene.render.use_persistent_data=False
    scene.render.resolution_percentage=100
    scene.cycles.device='CPU'
    scene.cycles.samples=24
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=5
    scene.cycles.use_camera_cull=False
    finish=local_palette(stage,kind) if kind!='courtyard' else lambda _:Counter()
    old=book(scene,'00 | Campus · linked geometry')
    sites={}
    before=0
    table={t['name']:t for t in moves}
    for src in base.objects:
        if src.type not in {'EMPTY','MESH'} or src.hide_render:continue
        if src.parent:raise ValueError(('Top-level object parent',src.name))
        # Collection instances keep a single copy of the linked mesh data.
        ob=src.copy()
        ob.name=src.name
        ob['source_object']=src.name
        tag=src.users_collection[0].name
        if tag not in sites:sites[tag]=group(old,tag)
        sites[tag].objects.link(ob)
        if src.name in table:
            m=table.pop(src.name)
            prev=np.array(m['before'])[:,3]
            if np.linalg.norm(np.array(src.location)-prev)>.1 or src.animation_data:
                raise ValueError(('Unexpected tree',src.name))
            ob['prior_location']=list(src.location)
            ob.location+=Vector(np.array(m['matrix'])[:,3]-prev)
            summeredit6.plant_size(ob,m)
        stats=finish(ob)
        before+=1
    if table:raise ValueError(('Missing tree',list(table)))
    bpy.data.scenes.remove(base)
    print('Local objects',before,'material variants',stats,flush=True)
    scene['campus_objects']=before
    scene['campus_geometry']=sha(stage.src/'survey.geo')
    scene['material_log']=json.dumps(dict(stats))
    scene['source']='NJU-3D  /  Gulou VI'
    return scene


def summer(scene,layer,meta,light):
    items=book(scene,'01 | North lawn · Summer')
    summeredit6.make(items,layer,meta)
    scene.camera=summeredit6.camera(items,meta['pose'])
    summeredit6.lighting(items,scene,light)
    scene.frame_start=scene.frame_end=1
    scene.render.resolution_x=1920
    scene.render.resolution_y=1440
    scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1.
    scene.render.filepath='//proof/summer_'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.exposure=.027
    scene['study']='W47. Johnson0323 (Wikimedia Commons). Five roof observations. Illustrative summer.'
    scene['tree_moves']=json.dumps(meta['trees'])
    scene['shoe_contacts']=json.dumps(meta['contacts'])
    scene['paving']=json.dumps(meta['pavement'])
    scene['exposure']=json.dumps(light)
    scene['summer_source']=meta['layer']
    scene['reference_hash']=meta['reference']
    return ('北大楼南草坪 · 夏末\n'
            '摄影机方向取自 W47 的五个屋顶控制点，星形的观测留作校验。\n'
            '松枝、草坪、路面、光线和八位虚构行人属于单一视点的推定场景。\n'
            '本文件另存树位和局部高程，不能据此调整原校区地形或通行路线。\n'
            '参考为 Johnson0323 拍摄的 2017 年 9 月照片。未包含照片或人物贴图。\n')


def lamps(parent,stage,plan):
    exterior=np.loadtxt(plan/'lamps.txt')
    rooms=np.loadtxt(stage.src/'front.light')
    data=np.vstack([exterior,rooms])
    if data.shape[1]!=11:raise ValueError('Light records')
    groups=[group(parent,key) for key in ['01 | 路灯与门廊','02 | 建筑补光','03 | 室内']]
    fills=rd(plan/'source.json')['fill']
    for i,row in enumerate(data):
        power=row[3:6].max()
        if power<=0:raise ValueError('Non-positive lamp')
        cone=row[10]
        pos=Vector(row[:3])
        name='Dusk %04d'%(i+1)
        data_light=bpy.data.lights.new(name,'SPOT' if cone>0 else 'POINT')
        data_light.energy=29.4*power
        data_light.color=tuple(row[3:6]/power)
        data_light.shadow_soft_size=.189 if i<len(exterior) else .24
        data_light.use_custom_distance=True
        data_light.cutoff_distance=row[6]
        n=0 if i<len(exterior)-fills else (1 if i<len(exterior) else 2)
        ob=summeredit6.create(groups[n],name,data_light)
        ob.location=pos
        ob['radiance']=list(row[3:6])
        ob['cone_cosine']=float(cone)
        if cone>0:
            data_light.spot_size=2*math.acos(cone)
            data_light.spot_blend=.776
            ob.rotation_euler=Vector(row[7:10]).to_track_quat('-Z','Y').to_euler()
    return data


def sky(scene,parent,hour):
    scene.world=bpy.data.worlds.new('After rain | Blue hour')
    scene.world.use_nodes=True
    w=scene.world.node_tree
    bg=w.nodes.get('Background')
    tex=w.nodes.new('ShaderNodeTexCoord')
    tex.location=(-963,187)
    split=w.nodes.new('ShaderNodeSeparateXYZ')
    split.location=(-765,187)
    ramp=w.nodes.new('ShaderNodeValToRGB')
    ramp.location=(-531,187)
    card=ramp.color_ramp
    card.elements[0].color=(.296,.349,.536,1.)
    card.elements[1].color=(.016,.035,.081,1.)
    card.elements.new(.235).color=(.079,.142,.281,1.)
    w.links.new(tex.outputs['Normal'],split.inputs['Vector'])
    w.links.new(split.outputs['Z'],ramp.inputs['Fac'])
    w.links.new(ramp.outputs['Color'],bg.inputs['Color'])
    bg.inputs['Strength'].default_value=.517*2.**(-hour)
    source=bpy.data.lights.new('Western cloud | last light','SUN')
    source.energy=.351*2.**(-hour)
    source.color=(1.,.446,.198)
    source.angle=math.radians(9.)
    ob=summeredit6.create(parent,'Dusk | Western cloud',source)
    ob.location=(-103.,-211.,43.)
    ob.rotation_euler=Vector((.956,.333,-.153)).to_track_quat('-Z','Y').to_euler()


def rain(scene,stage,plan,edit,rows,hour):
    setup(scene,edit)
    scene.name='Gulou VI | Rain'
    scene.render.filepath='//proof/rain_'
    scene.cycles.samples=32
    scene.cycles.max_bounces=4
    scene.view_settings.view_transform='AgX'
    scene['lighting']='Illustrative light plot, coloured window overlays and clear coat in Cycles.'
    scene['light_hash']=sha(plan/'lamps.txt')
    scene['panes_hash']=sha(plan/'panes.bin')
    scene['hour']=hour
    cameras(scene,edit,rows)
    practical=book(scene,'02 | Lamp plot')
    lights=lamps(practical,stage,plan)
    sky(scene,practical,hour)
    glass=book(scene,'03 | Rooms · Emission')
    stats=windowlight6.build(glass,stage,plan/'panes.bin',hour)
    scene['windows']=json.dumps(stats)
    scene['fixture_count']=len(lights)
    print('Twilight',len(lights),stats,flush=True)
    return ('雨歇 · 九镜短片\n'
            '摄影机和焦点保留每一帧的位置。时间轴的第 1 帧为负片第 0 帧。\n'
            '灯位、窗内明暗和天气是情境设计。点光和聚光分属三个子集合。\n'
            '湿地用涂层与不规则法线模拟。窗光单独分组，可整体关闭。\n'
            '水波、窗帘、视差、薄雾和夜空以电影摄影程序为准。\n\n'+
            ''.join(f'{s["first"]+1:03d} – {s["stop"]:03d}    {s["title"]}\n' for s in edit['shots']))


def check_libraries(parent):
    libs={}
    for lib in bpy.data.libraries:
        if not lib.filepath.startswith('//'):raise ValueError('Absolute reference '+lib.filepath)
        src=parent/Path(lib.filepath).name
        if not src.exists() or lib.is_missing:raise ValueError('Broken library '+lib.name)
        libs[src.name]=src.stat().st_size
    missing=[]
    for pool in [bpy.data.meshes,bpy.data.images,bpy.data.materials,bpy.data.objects,bpy.data.collections]:
        missing.extend(v.name for v in pool if v.is_missing)
    if missing or len(libs)!=11:raise ValueError(('Missing assets',len(libs),missing[:11]))
    if any(t.use_module for t in bpy.data.texts):raise ValueError('Unexpected executable text')
    return libs


def validate_cuts(scene,cuts,rows,light):
    if (scene.frame_start!=1 or scene.frame_end!=len(rows) or scene.render.fps!=RATE
        or scene.render.fps_base!=1 or len(scene.timeline_markers)!=len(cuts['shots'])):
        raise ValueError('Cut length')
    lamps=[scene.objects[f'Dusk {i+1:04d}'] for i in range(len(light))]
    if len(lamps)!=scene['fixture_count']:raise ValueError('Fixture index')
    xyz=np.array([a.location[:] for a in lamps])
    energy=np.array([np.array(a.data.color[:])*a.data.energy/29.4 for a in lamps])
    pos=np.max(abs(xyz-light[:,:3]))
    diff=np.max(abs(energy-light[:,3:6]))
    if pos>4.e-5 or diff>4.e-5:raise ValueError(('Lamp placement',pos,diff))
    err=np.zeros(9)
    by_time={m.frame:m.camera for m in scene.timeline_markers}
    for i,s in enumerate(cuts['shots']):
        ob=by_time[s['first']+1]
        if ob.name!=camera_name(i,s):raise ValueError('Camera name')
        cam=ob.data
        # Evaluate F-curves directly. Do not require 864 copies of the
        # whole campus dependency graph merely to check camera channels.
        from rig6 import values
        ids=np.arange(s['first'],s['stop'])+1
        cols=[values(ob,'location',j,ids) for j in range(3)]
        cols.extend(values(ob,'rotation_euler',j,ids) for j in range(3))
        for key in ['lens','dof.focus_distance','dof.aperture_fstop']:
            cols.append(values(cam,key,0,ids))
        q=np.column_stack(cols)
        y=rows[ids-1]
        want=np.column_stack([y[:,:3],np.radians(90+y[:,4]),np.zeros(len(ids)),
                              np.unwrap(np.radians(y[:,3])),y[:,5:8]])
        err=np.maximum(err,np.max(np.abs(q-want),axis=0))
    if np.max(err)>.00006:raise ValueError(('Camera drift',err))
    return dict(shot_count=len(cuts['shots']),frames=len(rows),channel_max=err.tolist(),
                lights=len(lamps),light_xyz=float(pos),light_rgb=float(diff),glass=json.loads(scene['windows']))


def build(o):
    path=o.out.resolve()
    parent=path.parent
    log=path.with_suffix('.audit.json')
    if (path.suffix!='.blend' or path.exists() or log.exists() or
            not (parent/'campus.blend').is_file()):raise ValueError('New filename beside extracted campus.blend')
    source=Stage(o.stage)
    layer=None
    if o.kind=='summer':
        layer=Stage(o.data)
        meta=rd(o.data/'summer.json')
        shot=rd(o.capture)
        if (meta['source']!=sha(o.stage/'survey.geo') or meta['layer']!=sha(o.data/'survey.geo')
                or meta['index']!=sha(o.data/'survey.parts.json') or
                shot['scene']['inputs']!=sha(o.data/'summer.json') or shot['scene']['layer']!=meta['layer']
                or shot['view'].split()[:8]!=meta['pose'].split()[:8] or
                (not o.test and (shot['proof'] or not meta['full']))):raise ValueError('Summer capture mismatch')
        moves=meta['trees']
    else:
        spec=rd(o.data/'source.json')
        cuts=rd(o.take/'edit.json')
        check=rd(o.take/'sweep.json')
        rows=np.loadtxt(o.take/'camera.txt')
        if (spec['source']!=sha(o.stage/'survey.geo') or spec['materials']!=sha(o.stage/'survey.parts.json')
              or spec['fixtures']!=sha(o.data/'lamps.txt') or spec['panes']!=sha(o.data/'panes.bin')
              or cuts['rig']!=sha(o.stage/'rig.json') or cuts['hash']!=sha(o.take/'camera.txt')
              or cuts['hash']!=check['poses_sha256'] or check['failures'] or
              spec['source']!=check['geometry_sha256'] or check['measurements_sha256']!=sha(o.take/'rays.csv')
              or rows.shape!=(864,16) or cuts['fps']!=24 or cuts['frames']!=864):
            raise ValueError('Evening sources')
        moves=[]
    scene=inherit(path,source,o.kind,moves)
    if layer:
        import bed6
        bed6.apply(scene,o.data,meta)
        caption=summer(scene,layer,meta,shot['lights'])
    else:caption=rain(scene,source,o.data,cuts,rows,o.hour)
    scene.frame_set(1)
    doc=bpy.data.texts.new('00 | 说明')
    doc.write('南京大学鼓楼校区 · 三维重建第六稿\n\n'+caption+
              '\n与解压后的 campus.blend 放在同一目录。主场景与其他灯光版本不受本文件影响。\n'
              '布局视图默认使用摄影机。按数字键盘 0 切换到自由视图。\n'
              'Cycles 独立着色，与成片的光照、色彩和景深有所差异。\n\n'+CREDIT+'\n')
    for lib in bpy.data.libraries:
        name=Path(lib.filepath).name
        if not (parent/name).exists():raise ValueError('Unknown '+name)
        if lib.parent is None:lib.filepath='//'+name
    saved_view(scene)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False,check_existing=True,copy=True)
    print('Saved',path,path.stat().st_size,flush=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    scene=bpy.context.scene
    libraries=check_libraries(parent)
    if (scene.library or scene.name!='Gulou VI | '+o.kind.capitalize() or len(bpy.data.scenes)!=1 or
            scene.get('campus_geometry')!=sha(o.stage/'survey.geo')):raise ValueError('Reopen')
    if len([v for v in scene.objects if 'source_object' in v])!=scene['campus_objects']:
        raise ValueError('Base object count')
    if layer:
        rec=summeredit6.audit(scene,layer,meta,True)
        rec['underlay']=bed6.audit(scene,o.data,meta)
        rec.update(full=meta['full'],light=shot['lights'],proof=shot['proof'])
    else:
        light=np.vstack([np.loadtxt(o.data/'lamps.txt'),np.loadtxt(o.stage/'front.light')])
        rec=validate_cuts(scene,cuts,rows,light)
        rec.update(trajectory=cuts['hash'],geometry=scene['campus_geometry'])
    rec.update(libraries=libraries,campus=scene['campus_objects'],scene_objects=len(scene.objects),
               material_variants=json.loads(scene['material_log']),file_sha256=sha(path),
               file=path.name,bytes=path.stat().st_size)
    with log.open('x',encoding='utf8') as f:json.dump(rec,f,ensure_ascii=False,indent=2,allow_nan=False)
    print('Reopened',rec,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('kind',choices=['summer','rain'])
    for name in ['stage','data','out']:p.add_argument(name,type=Path)
    p.add_argument('--take',type=Path)
    p.add_argument('--capture',type=Path)
    p.add_argument('--hour',type=float,default=.255)
    p.add_argument('--test',action='store_true',help='accept a low-pass summer capture')
    args=p.parse_args()
    if (args.kind=='rain' and not args.take) or (args.kind=='summer' and not args.capture):
        p.error('Provide --take for rain or --capture for summer')
    build(args)
