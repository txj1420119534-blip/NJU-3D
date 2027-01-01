"""Walk from a live 1:1 camera into a physical 1:200 Cycles set.

The last twelve exposures of North are repeated at exactly the same
projection. Keep the lamps local, link the six museum collections. In
Blender frames 229-384 are numbered from 1. No backgrounds or movie textures.
"""
import sys,json,math,argparse,time
import os
from pathlib import Path
from itertools import product
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from casefilm6 import COLS,sha,rss,paint
from cabinet6 import CENTRE,RATIO

START,LAST,CUT=229,384,240
# Stage instance 3273. World-ENU coordinates back to the miniature's axes.
R=np.asarray([[.98743039,.15805443,0.],[-.15805443,.98743039,0.],[0.,0.,1.]])
AIM=np.array([.002,-.008,.067])
FINAL=np.array([.089,-.404,.217])
PI=math.pi


def clamp(x):return min(1.,max(0.,x))


def smooth(x):
    t=clamp(x)
    return t*t*(3.-2.*t)


def previous(row):
    yaw,alt=np.radians(row[3:5])
    eye=R@np.array(row[:3])/RATIO+CENTRE
    w=R@np.asarray([-math.sin(yaw)*math.cos(alt),math.cos(yaw)*math.cos(alt),math.sin(alt)])
    # A point at the star's approximate depth. Its direction is exact.
    return np.r_[eye,eye+w*.2975,row[5]]


def framing(n,d):
    p=d['poses']
    u=(n-CUT)/(LAST-CUT)
    if n<=CUT:
        q=previous(p[n-1])
    else:
        a=previous(p[-1])
        # Carry the measured velocity into the insert before changing scale.
        v=a-previous(p[-2])
        q=a+v*(n-CUT)*math.exp(-10*u)
        q[:3]+=smooth(u*1.046)*(FINAL-a[:3])
        q[3:6]+=smooth((u-.025)*1.13)*(AIM-a[3:6])
        q[0]-=.011*math.sin(PI*u)**2
        q[1]-=.019*math.sin(PI*u)**2
        q[2]+=.016*math.sin(PI*u)**2
        q[6]+=(25.35-a[6])*smooth(1.085*u)
    x=Vector(q[:3])
    ray=Vector(q[3:6])-x
    star=R@np.asarray(d['star'])/RATIO+CENTRE
    f=smooth((u-.242)*1.69)
    focus=Vector((1.-f)*star+f*np.array([0.,-.052,.071]))
    return x,ray.to_track_quat('-Z','Y'),q[6],(focus-x).dot(ray.normalized()),11.7+9.6*smooth((u-.09)*1.53)


def point(cam,xyz):
    p=cam.matrix_world.inverted()@Vector(xyz)
    if -p.z<=cam.data.clip_start or -p.z>=cam.data.clip_end:raise ValueError('Frustum depth')
    s=cam.data.lens/(-36.*p.z)
    return [.5+p.x*s,.5-p.y*(4./3.)*s]


def outdoor(row,pt):
    a,b=np.radians(row[3:5])
    right=np.asarray([math.cos(a),math.sin(a),0.])
    front=np.asarray([-math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b)])
    top=np.cross(right,front)
    v=np.asarray(pt)-row[:3]
    gain=row[5]/(front@v)
    return [.5+(right@v)*gain/36.,.5-(top@v)*gain/27.]


def measure(sc,doc,frames):
    cam=sc.camera
    if (len(bpy.data.libraries)!=1 or len(sc.timeline_markers) or
            len([q for q in sc.objects if q.type=='CAMERA'])!=1 or
            len([q for q in sc.objects if q.type=='LIGHT'])!=19 or
            len([q for q in sc.objects if q.get('stage_component')])!=8 or
            sc.frame_start!=START or sc.frame_end!=LAST or sc.render.fps!=24):
        raise ValueError('Changed lighting, timing or missing collection')
    errors=[]
    matched=[]
    path=[]
    footprint=list(product([-.20135,.20135],[-.14235,.14235],[-.0015,.019]))
    roof=list(product([-.028,.028],[-.041,.018],[.167,.184125]))
    star=R@np.asarray(doc['star'])/RATIO+CENTRE
    for n in frames:
        sc.frame_set(n)
        x,w,l,f,a=framing(n,doc)
        r=cam.matrix_world.to_quaternion()
        errors.append([(cam.matrix_world.translation-x).length,
            ((r@Vector((0,0,-1)))-(w@Vector((0,0,-1)))).length,
            abs(l-cam.data.lens),abs(f-cam.data.dof.focus_distance),abs(a-cam.data.dof.aperture_fstop)])
        if not (-.431<x.y<-.251 and .023<x.z<.25 and abs(x.x)<.163):
            raise ValueError(('Eye outside cabinet',n,list(x)))
        t=point(cam,star)
        if n<=CUT:
            row=doc['poses'][n-1]
            shifts=[np.subtract(t,outdoor(row,doc['star']))]
            for p in roof:
                actual=R.T@(np.asarray(p)-CENTRE)*RATIO
                shifts.append(np.subtract(point(cam,p),outdoor(row,actual)))
            matched.append(shifts)
        edge=np.array([point(cam,h) for h in footprint+roof])
        margin=float(min(edge.min(),1.-edge.max()))
        path.append(dict(frame=n,star=t,eye=list(cam.matrix_world.translation),orientation=list(r),
                         focus=cam.data.dof.focus_distance,lens=cam.data.lens,
                         stop=cam.data.dof.aperture_fstop,margin=margin))
    delta=np.max(np.asarray(errors),axis=0)
    if (np.any(delta>[.00001,.00001,.00002,.00001,.00001]) or
            not np.isfinite(delta).all()):raise ValueError(delta)
    err=float(np.max(np.abs(np.asarray(matched)*[1920,1440])))
    if err>.01 or path[-1]['margin']<.034:raise ValueError(('Alignment or end margin',err,path[-1]))
    centers=np.asarray([row['eye'] for row in path])
    sc.frame_set(START)
    return dict(alignment_px=err,matched=len(matched),path=path,errors=delta.tolist(),
        length=float(np.linalg.norm(np.diff(centers,axis=0),axis=1).sum()),peak_mib=rss())


def setup(o,d):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name='同一颗星   /   同机位缩尺'
    sc.unit_settings.system='METRIC'
    sc.frame_start=START
    sc.frame_end=LAST
    sc['camera_sha256']=d['camera']
    sc['source_star']=d['star']
    sc['ratio']=RATIO
    sc['register']=R.tolist()
    with bpy.data.libraries.load(str(o.cabinet),link=True) as (s,t):
        t.collections=[COLS[k] for k in ['box','north','garden','case','gallery','shell']]
    for group in t.collections:
        if not group:raise ValueError('Museum wing')
        sc.collection.children.link(group)
    with bpy.data.libraries.load(str(o.cabinet),link=False) as (s,t):
        t.collections=[COLS['lamp']]
        t.worlds=['馆内天光']
    sc.world=t.worlds[0]
    lights=t.collections[0]
    sc.collection.children.link(lights)
    for ob in lights.objects:
        lamp=ob.data
        hot=lamp.energy*(.613 if '展厅' in ob.name or '洗墙' in ob.name else 1.)
        # As the lens pulls clear of the tower the warm gallery takes over.
        gain=.11 if '藏品' in ob.name or '补光' in ob.name else .19 if '轮廓' not in ob.name else 1.09
        for n in range(START,CUT+45):
            lamp.energy=hot*(gain+(1.-gain)*smooth((n-234)/46))
            lamp.keyframe_insert('energy',frame=n)
    # Small directional practicals. The second strip is reflected in the
    # three glazed openings below the eaves, not painted on the windows.
    for name,p,target,width,hue,watts in [
        ('展柜星光',(.0013,-.048,.171),(.0,-.023,.162),(.014,.0044),(1.,.588,.333),o.star),
        ('塔窗反光',(-.0017,-.0403,.1436),(0.,-.0338,.1412),(.018,.0029),(1.,.659,.332),o.sill)]:
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.color=hue
        lamp.shape='RECTANGLE'
        lamp.size,lamp.size_y=width
        ob=bpy.data.objects.new(name,lamp)
        ob.location=p
        ob.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
        lights.objects.link(ob)
        for n in range(START,325):
            lamp.energy=watts*(1.-.86*smooth((n-246)/75))
            lamp.keyframe_insert('energy',frame=n)
    data=bpy.data.cameras.new('星   /   36 × 27 mm')
    ob=bpy.data.objects.new('北园到展柜   /   200',data)
    sc.collection.objects.link(ob)
    sc.camera=ob
    ob.rotation_mode='QUATERNION'
    data.sensor_fit='HORIZONTAL'
    data.sensor_width=36.
    data.sensor_height=27.
    data.clip_start=.001
    data.clip_end=90.
    data.dof.use_dof=True
    data.dof.aperture_blades=9
    data.dof.aperture_rotation=.238
    data.passepartout_alpha=1.
    for n in range(START,LAST+1):
        pos,q,lens,focus,stop=framing(n,d)
        if n>START:q.make_compatible(ob.rotation_quaternion)
        ob.location=pos
        ob.rotation_quaternion=q
        data.lens=lens
        data.dof.focus_distance=focus
        data.dof.aperture_fstop=stop
        for actor,keys in [(ob,('location','rotation_quaternion')),
                           (data,('lens','dof.focus_distance','dof.aperture_fstop'))]:
            for k in keys:actor.keyframe_insert(k,frame=n)
    for a in [ob,data]+[q.data for q in lights.objects]:
        for curve in a.animation_data.action.fcurves:
            for key in curve.keyframe_points:key.interpolation='LINEAR'
    note=bpy.data.texts.new('00    同一颗星')
    note.write('北大楼，从草坪到展柜。三维摄影与虚构的微缩展品。\n'
        '将 Gulou-Cabinet.blend 放在本文件旁。米制，Z 朝上。第一帧编号为 1。\n'
        '229–240 与北园初灯同构图，241–384 在展柜内拉远。全画幅 4∶3，一秒 24 帧。\n'
        '展厅内灯光独立可调。此文件没有室外片源，不含自动执行代码。\n'
        +d['credit']+'\n')
    return sc


def settings(sc,o):
    paint(sc,o)
    sc.render.resolution_y=o.width*3//4
    sc.render.filepath='//exposure/maquette_'
    sc.render.use_persistent_data=True


def main(o):
    if o.out.exists():raise FileExistsError(o.out)
    buffers={}
    if o.buffers:
        if o.save or not o.load or len(o.buffers)!=len(o.frames) or len(set(o.buffers))!=len(o.frames):
            raise ValueError('One empty buffer per frame in an existing shot')
        for n,fd in zip(o.frames,o.buffers):
            target=Path('/proc/self/fd')/str(fd)
            if (fd<3 or os.readlink(target)!=f'/memfd:Gulou-frame-{n} (deleted)' or
                    target.stat().st_size or n in buffers):
                raise ValueError('Only new anonymous image buffers are accepted')
            buffers[n]=target
    d=json.loads(o.cue.read_text())
    if (d['aspect']!=[4,3] or d['frames']!=CUT or d['fps']!=24 or
            d['film_gate_mm']!=[36,27] or d['star']!=[1.51,-9.5,27.99]):raise ValueError('Exterior')
    a=json.loads(o.cabinet.with_suffix('.json').read_text())
    if sha(o.cabinet)!=a['sha256']:raise ValueError('Cabinet identity')
    o.out.mkdir(parents=True)
    if o.load:
        bpy.ops.wm.open_mainfile(filepath=str(o.load),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
    else:sc=setup(o,d)
    settings(sc,o)
    if o.save:
        if (o.save.exists() or o.save.suffix!='.blend' or o.save.parent!=o.cabinet.parent):
            raise ValueError('Save by the museum')
        sc.frame_set(330)
        sc.render.resolution_x=1920
        sc.render.resolution_y=1440
        sc.render.threads_mode='AUTO'
        sc.cycles.samples=48
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':
                    view=area.spaces.active
                    view.region_3d.view_perspective='CAMERA'
                    view.region_3d.view_camera_zoom=7.
                    view.clip_start=.001
                    view.clip_end=99.
                    view.overlay.show_overlays=False
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(o.save),relative_remap=True,compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(o.save),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        settings(sc,o)
    if o.load or o.save:
        lib=bpy.data.libraries[0]
        if lib.filepath!='//'+o.cabinet.name or not Path(bpy.path.abspath(lib.filepath)).samefile(o.cabinet):
            raise ValueError(('Use the same relative file',lib.filepath))
    stats=measure(sc,d,range(START,LAST+1))
    print('Alignment',stats['alignment_px'],'Margin',stats['path'][-1]['margin'],
          'Distance',stats['length'],'Peak',rss(),flush=True)
    records=[]
    if buffers:
        sc.render.use_file_extension=False
        sc.render.use_overwrite=True
    for n in o.frames:
        if not START<=n<=LAST:raise ValueError('Frame')
        sc.frame_set(n)
        path=buffers[n] if buffers else o.out/('F%04d.png'%n)
        sc.render.filepath=str(path)
        start=time.monotonic()
        bpy.ops.render.render(write_still=True)
        records.append(dict(frame=n,sha256=sha(path),seconds=round(time.monotonic()-start,3),peak_mib=rss()))
        print('Exposure',records[-1],flush=True)
    stats.update(sha256=sha(o.load or o.save) if o.load or o.save else None,links={o.cabinet.name:a['sha256']},
        cue=sha(o.cue),records=records,width=o.width,samples=o.spp,shutter=o.shutter,ev=o.ev,version=bpy.app.version_string)
    if buffers:stats['buffer']='PNG / anonymous memory'
    with (o.out/'take.json').open('x') as f:json.dump(stats,f,ensure_ascii=False,indent=2,allow_nan=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['cabinet','cue','out']:p.add_argument(k,type=lambda s:Path(s).resolve())
    for k in ['load','save']:p.add_argument('--'+k,type=lambda s:Path(s).resolve())
    p.add_argument('--frames',nargs='+',type=int,default=[])
    p.add_argument('--buffers',nargs='+',type=int,help='Linux only. Supplied by matchstock6.py.')
    p.add_argument('--width',type=int,default=640)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--spp',type=int,default=4)
    p.add_argument('--star',type=float,default=.021)
    p.add_argument('--sill',type=float,default=.00046)
    p.add_argument('--ev',type=float,default=-.73)
    p.add_argument('--shutter',type=float,default=132/360.)
    o=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if o.width%8 or o.width<64 or o.threads<1 or o.spp<1 or (o.load and o.save):
        p.error('Use 4:3 and one camera source')
    main(o)
