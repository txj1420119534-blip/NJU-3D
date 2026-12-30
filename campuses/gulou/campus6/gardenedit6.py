"""Create the resurveyed porch, house, garden and camera take beside campus.blend.

Original libraries remain unchanged. Local frames 1 to 90 correspond to
negative frames 1920 through 2009; frame 41 is the centre of the 360 study.
Run with the Blender Python interpreter. Output filenames must be fresh.
"""
import argparse,sys,json,math
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from weatheredit6 import inherit,check_libraries,CREDIT
from rig6 import setup,book,cameras,saved_view,rd,sha,curves
from summeredit6 import make,create,audit
from geometry6 import Stage
from develop6 import garden

NAME='gulou_bld_osm_156229064_06'


def illumination(scene):
    group=book(scene,'03 | 斜阳与室内反光')
    sky=bpy.data.worlds.new('Gulou | Autumn sky')
    sky.use_nodes=True
    bg=sky.node_tree.nodes.get('Background')
    bg.inputs['Strength'].default_value=.79
    bg.inputs['Color'].default_value=(.594,.718,1.,1.)
    scene.world=sky
    sun=bpy.data.lights.new('Gulou | Afternoon','SUN')
    sun.color=(1.,.841,.643)
    sun.energy=8.056
    sun.angle=math.radians(.75)
    source=create(group,'Gulou | Afternoon',sun)
    source.location=(218.,-724.,19.)
    source.rotation_euler=Vector((.54,.828,-.505)).to_track_quat('-Z','Y').to_euler()


def surface(layer):
    for k,v in enumerate(layer.palette):
        m=bpy.data.materials[v['label']]
        shader=m.node_tree.nodes.get('Principled BSDF')
        mode=v['mode']
        if mode in (6,15):
            shader.inputs['Metallic'].default_value=.52
            shader.inputs['Roughness'].default_value=.46
        elif mode==2:
            shader.inputs['Transmission Weight'].default_value=.67
            shader.inputs['Roughness'].default_value=.104
            shader.inputs['IOR'].default_value=1.403
        elif mode in (9,3,17):
            # A three-dimensional grain prevents visible UV stretching
            # along the narrow masonry, window reveals and porch sockets.
            graph=m.node_tree
            coord=graph.nodes.new('ShaderNodeTexCoord')
            noise=graph.nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value={9:37.,3:19.,17:43.}[mode]
            noise.inputs['Detail'].default_value=4.
            graph.links.new(coord.outputs['Object'],noise.inputs['Vector'])
            bump=graph.nodes.new('ShaderNodeBump')
            bump.inputs['Strength'].default_value=.18
            bump.inputs['Distance'].default_value=.017
            graph.links.new(noise.outputs['Fac'],bump.inputs['Height'])
            graph.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
            coord.location=(-1140,-89);noise.location=(-928,-89);bump.location=(-646,-89)


def check_cameras(scene,rows):
    if (len(scene.timeline_markers)!=1 or scene.frame_start!=1 or scene.frame_end!=90
            or scene.render.fps!=24 or scene.render.fps_base!=1):raise ValueError('Camera range')
    cam=scene.camera
    # A Blender 4.5 Action can hold different slots for Object transforms
    # and Camera optics. Its legacy fcurves property exposes only one slot.
    t,c=curves(cam),curves(cam.data)
    terms=('lens','dof.focus_distance','dof.aperture_fstop')
    optics=[c.find(k,index=0) for k in terms]
    if any(x is None for x in optics):raise ValueError('Optical channels')
    vals=[]
    for i,row in enumerate(rows,1):
        # Read the keyed curves independently. Evaluating linked campus
        # modifiers at all 90 times would not check the stored focal values.
        loc=[t.find('location',index=k).evaluate(i) for k in range(3)]
        rot=[t.find('rotation_euler',index=k).evaluate(i) for k in range(3)]
        xyz=np.max(abs(row[:3]-loc))
        lens=[channel.evaluate(i) for channel in optics]
        err=max(np.max(abs(row[5:8]-lens)),xyz,np.max(abs(np.deg2rad([90.+row[4],0.,row[3]])-rot)))
        vals.append(float(err))
    if max(vals)>6.e-5:raise ValueError(('Camera values',max(vals)))
    for ii in [0,40,89]:
        scene.frame_set(ii+1)
        lens=[cam.data.path_resolve(k) for k in terms]
        if np.max(abs(rows[ii,5:8]-lens))>6.e-5:raise ValueError('Evaluated optics')
        y,p=np.deg2rad(rows[ii,3:5])
        f=Vector((-math.sin(y)*math.cos(p),math.cos(y)*math.cos(p),math.sin(p)))
        if ((cam.matrix_world.translation-Vector(rows[ii,:3])).length>1.e-4 or
            (cam.matrix_world.to_quaternion()@Vector((0,0,-1))-f).length>2.e-6):
            raise ValueError('Evaluated camera')
    return max(vals)


def build(o):
    path=o.out.resolve()
    log=path.with_suffix('.audit.json')
    if (not (path.parent/'campus.blend').is_file() or log.exists()
            or (path.exists() if not o.check else not path.is_file())
            or path.suffix!='.blend'):raise FileExistsError('Choose a fresh name beside campus.blend')
    meta=rd(o.garden/'courtyard.json')
    edit=rd(o.take/'edit.json')
    base=sha(o.stage/'survey.geo')
    track=sha(o.take/'camera.txt')
    garden_id=garden(o.garden,base,track)
    lines=(o.take/'camera.txt').read_text().splitlines()
    shot=edit['shots'][19]
    if (not meta['replacement'] or edit['hash']!=track or edit['fps']!=24 or
            shot['first']!=1920 or shot['stop']!=2010 or shot['name']!='rabe'):
        raise ValueError('Not the Rabe take')
    meta['pose']=lines[1920]
    rows=np.array([r.split() for r in lines[1920:2010]],float)
    if rows.shape!=(90,16) or not np.all(rows[:,-1]==19):raise ValueError('Pose file')
    cut=dict(hash=track,fps=24,frames=90,shots=[dict(shot,first=0,stop=90)])
    source=Stage(o.stage)
    layer=Stage(o.garden)
    if o.check:
        return reopen(path,log,base,track,garden_id,layer,meta,rows)
    scene=inherit(path,source,'courtyard',[])
    old=[ob for ob in scene.objects if ob.get('source_object')==NAME]
    if len(old)!=1 or not old[0].instance_collection:raise ValueError('Base Rabe group')
    old[0].hide_render=True
    old[0].hide_viewport=True
    old[0]['replaced_by']='02 | VR08 · 院落与住宅'
    setup(scene,cut)
    scene.name='Gulou VI | Rabe'
    scene['frame_origin']='1 → 1920, 41 → 1960, 90 → 2009'
    scene['overlay']=garden_id
    scene['original_house']=NAME
    scene.render.filepath='//proof/rabe_'
    scene.cycles.samples=24
    collection=book(scene,old[0]['replaced_by'])
    root=make(collection,layer,meta,'Rabe | Metres')
    root['original_source']='JJC4 50b, 51a / VR08'
    root['footprint']='OSM way 156229064; local wall offsets from plan proportions'
    surface(layer)
    cameras(scene,cut,rows)
    illumination(scene)
    scene.frame_set(41)
    note=bpy.data.texts.new('00 | 使用说明')
    note.write('鼓楼校区 · 拉贝故居\n\n'
        '和解压后的 campus.blend 放在一起，所有库按相对路径链接。原宅仍在建筑分区集合中，已关闭显示与渲染。\n'
        '02 集合是此版本的独立房屋与庭院。摄影机第 1 至 90 帧对应正片素材的第 1920 至 2009 帧。\n'
        '尺度由既有地图正面宽度传递。门廊、南窗、楼梯及屋顶以基建处图录和校方全景为依据。\n'
        '院界、植被、雕塑轮廓和内装为近似。展板内容为原创几何线稿。\n'
        '灯光供 Cycles 复拍使用，与原生电影渲染器的成像有差异。\n\n'+CREDIT+'\n')
    for lib in bpy.data.libraries:
        if not lib.parent:lib.filepath='//'+Path(lib.filepath).name
    saved_view(scene)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),copy=True,relative_remap=False,compress=True,check_existing=True)
    print('Written',path,path.stat().st_size,flush=True)
    reopen(path,log,base,track,garden_id,layer,meta,rows)


def reopen(path,log,base,track,garden_id,layer,meta,rows):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    scene=bpy.context.scene
    libs=check_libraries(path.parent)
    hidden=[ob for ob in scene.objects if ob.get('source_object')==NAME]
    if (len(hidden)!=1 or not hidden[0].hide_render or not hidden[0].hide_viewport or
        scene['overlay']!=garden_id or scene['campus_geometry']!=base):raise ValueError('Visibility')
    report=audit(scene,layer,meta,True,location_tolerance=6.e-5)
    err=check_cameras(scene,rows)
    report.update(frames=90,max_key_error=err,libraries=libs,garden=garden_id,camera_file=track,
                  file=path.name,bytes=path.stat().st_size,file_sha256=sha(path))
    with log.open('x') as f:json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    print('Reopened and checked',len(layer.objects),'objects, frames 1–90',err,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('stage','take','garden','out'):p.add_argument(k,type=Path)
    p.add_argument('--check',action='store_true',help='audit an existing file with no report yet')
    build(p.parse_args())
