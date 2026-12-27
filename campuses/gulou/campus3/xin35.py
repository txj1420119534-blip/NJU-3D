"""Independent Xin–Ren hypothesis: 10 x 3.5 m bays, two stairs, three floors.

Build with bpy 4.5 from the repo root. No input .blend, imagery or survey
tile required. All original libraries stay untouched. This alternate model
is never auto-linked to the master and is not a verified plan.
"""
from argparse import ArgumentParser
from pathlib import Path
from math import pi
from random import Random
import hashlib
import json
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus2')]
import quads as q
from quad_roofs import roof
from quad_check import dorm_clearance
from craft import finish_all, curtains, swatches
from fabric import Parts

TITLE='Hypothesis | Xin-Ren | 35 m'
LENGTH=35.
HALF=LENGTH/2
D=6.24
LEVELS=(-1,0,1)
FLOORS=[q.BASE+j*q.DORM for j in (*LEVELS,2)]
WINDOWS=q.axis(10,LENGTH)
ENTRIES=[WINDOWS[2],WINDOWS[7]]
WELLS=[x+.434 for x in ENTRIES]


def plates(g,z):
    cur=-HALF+.39
    if z!=FLOORS[0]:
        for centre in WELLS:
            left,right=centre-1.04,centre+1.04
            q.floor(g,z,cur,left,-D+.39,D-.39)
            q.floor(g,z,left,right,-D+.39,-4.53)
            q.floor(g,z,left,right,-1.025,D-.39)
            cur=right
    q.floor(g,z,cur,HALF-.39,-D+.39,D-.39)


def dormitory(p):
    # Reuse the east-facing construction axes of edition 02 but explicitly
    # rebuild the slab penetrations, stair axes, room partitions and roof.
    block=q.Block('xin',p)
    block.key='xin35'
    block.collection.name=TITLE
    bpy.context.scene.collection.children.link(block.collection)
    for side in (-1,1):
        face=block.face(0,side*D,0,side)
        q.facade(face,-HALF,HALF,WINDOWS,LEVELS,
                 doors=[(x,0) for x in ENTRIES] if side<0 else [])
        face=block.face(side*HALF,0,side,0)
        q.facade(face,-D+.39,D-.39,q.axis(3,2*D-1.72),LEVELS)
    block.finish('envelope')
    g=Parts()
    furniture=Parts()
    rng=Random(1936)
    for z in FLOORS:
        plates(g,z)
        if z==FLOORS[-1]:
            for x in WELLS:
                for side in (-1,1):
                    f=block.face(x+side*1.04,0,1,0)
                    f.prism('cream',[(-4.532,z),(-1.022,z),(-1.022,z+1),
                                     (-4.532,z+.692)],-.049,.049)
            for x in ENTRIES:
                block.light(x,0,z+2.96,120,1.52)
            continue
        for x in WELLS:
            q.dorm_stair(g,x,z)
        for side in (-1,1):
            f=block.face(0,side*.97,0,-side)
            for i,x in enumerate(WINDOWS):
                if side<0 and i in (2,7):
                    continue
                q.partition(f,side*x,1.75,z,q.DORM,i%3==1)
                if side>0:
                    curtains(furniture,x,D-.51,z+.741,2.323,.61,rng)
                    furniture.box('wood',x-.81,3.14,z+.228,1.01,2.17,.455)
                    furniture.box('paper',x-.81,3.14,z+.522,.98,2.12,.134)
                    furniture.box('linen',x-.81,2.91,z+.62,.962,1.481,.066)
                    furniture.box('cream',x-.81,3.88,z+.654,.74,.434,.123)
                    furniture.box('wood',x+.76,4.485,z+.768,1.215,.667,.085)
                    for sign in (-1,1):
                        for k in (-1,1):
                            furniture.box('walnut',x+.76+.482*k,4.485+.246*sign,
                                          z+.377,.054,.061,.754)
                    furniture.box('paper',x+.767,4.465,z+.834,.321,.269,.051,.093)
                else:
                    q.workstation(furniture,x,-3.68,z,False)
            for x in q.axis(9,LENGTH-3.5):
                g.box('lime',x,side*(D+.73)/2,z+(q.DORM-.237)/2,
                      .136,D-1.51,q.DORM-.237)
        for x in WINDOWS[::2]:
            q.lantern(g,x,0,z+q.DORM,False)
        for x in (-13.9,-4.,4.,13.9):
            block.light(x,0,z+q.DORM-.411,133,2.52)
    block.finish('interior',g)
    block.finish('joinery',furniture)
    g=Parts()
    roof(g,0,0,HALF,D,FLOORS[-1],4.45,dorm=True,vents=[0])
    block.finish('roof',g)


def frame(scene,tag,eye,aim,lens,ortho=False):
    data=bpy.data.cameras.new(tag)
    data.sensor_fit='HORIZONTAL'
    if ortho:
        data.type='ORTHO'
        data.ortho_scale=lens
    else:
        data.lens=lens
    data.clip_start=.035
    camera=bpy.data.objects.new(tag,data)
    scene.collection.objects.link(camera)
    camera.location=eye
    camera.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    return camera


def build(dest,width,samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='Gulou | Xin-Ren 35 m | candidate only'
    scene.unit_settings.system='METRIC'
    scene['status']='Hypothesis only. Do not substitute in campus without independent plan.'
    scene['grid_m']='10 x 3.50 / entrances +/-8.75 / basement and two upper floors + attic'
    scene['grade_m']='east=0; west=-3.45, assumed from related building'
    scene['orientation']='local +X east, +Y north, +Z up'
    scene['source']='https://dawww.nju.edu.cn/info/1201/10641.htm'
    scene.render.engine='CYCLES'
    scene.render.threads_mode='FIXED'
    scene.render.threads=1
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.seed=1954
    scene.cycles.diffuse_bounces=2
    scene.cycles.max_bounces=4
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.render.resolution_x=width
    scene.render.resolution_y=round(width*.40)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    q.illuminate(scene)
    p=q.palette()
    p.update({k:v for k,v in swatches().items() if k in ('linen','walnut','iron','dado')})
    dormitory(p)
    # Independent plinth with explicit grade break. Keep it outside TITLE.
    g=Parts()
    g.box('grass',0,0,-3.617,225,224,.31)
    g.box('grass',27,0,-1.731,41.52,89,3.447)
    g.box('paver',8.537,0,-.049,4.622,40,.076)
    for x in (6.265,10.836):
        g.box('stone',x,0,-.041,.077,40.083,.082)
    for side in (-1,1):
        g.box('granite',6.203,side*28.7,-1.724,.183,22.405,3.462)
    ob=g.emit('Candidate plinth | outside building collection',p)
    q.uv0(ob.data)
    finish_all()
    scene.camera=frame(scene,'xin35_east',(63,0,4.88),(0,0,4.88),52.,True)
    frame(scene,'xin35_west',(-63,0,4.88),(0,0,4.88),52.,True)
    frame(scene,'xin35_view',(54,13,10.18),(0,0,5.53),34.)
    frame(scene,'xin35_hall',(.06,-16.1,2),(0,6,2.03),24.)
    frame(scene,'xin35_room',(-1.43,-16.92,1.95),(-4.6,-15.62,1.52),22.)
    scene.render.filepath='//xin35_preview.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


def check(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    if scene.unit_settings.system!='METRIC' or bpy.data.libraries:
        raise ValueError('Expected standalone metric candidate')
    meshes=[o for o in bpy.data.collections[TITLE].all_objects if o.type=='MESH']
    for ob in meshes:
        m=ob.data
        if not m.uv_layers.get('UV0') or min(p.area for p in m.polygons)<=1e-10:
            raise ValueError(ob.name)
    outer=next(o for o in meshes if 'envelope' in o.name)
    # Strip 63 mm plinth projection from all four faces.
    v=np.asarray([tuple(outer.matrix_world@p.co) for p in outer.data.vertices])
    span=np.ptp(v[v[:,2]<v[:,2].min()+1e-5,:2],axis=0)-.126
    if np.max(abs(span-[12.48,35]))>.002:
        raise ValueError(('extents',span))
    # Count the actual free-standing rear glass panels on each floor.
    pane=[i for i,m in enumerate(outer.data.materials) if '_pane_' in m.name]
    glass=[f.center for f in outer.data.polygons if f.material_index in pane
           and f.normal.y>.999 and f.center.y>5.9 and f.area>2.]
    rows=[]
    for z in FLOORS[:-1]:
        centres=sorted(round(v.x,4) for v in glass if z<v.z<z+3.47)
        if len(centres)!=10 or max(abs(np.diff(centres)-3.5))>.001:
            raise ValueError(('rear windows',centres))
        rows.append(centres)
    graph=bpy.context.evaluated_depsgraph_get()
    def ray(a,b,expect=False):
        a=Vector(a)
        d=Vector(b)-a
        hit,p,_,_,ob,_=scene.ray_cast(graph,a,d.normalized(),distance=d.length)
        if hit!=expect:
            raise ValueError((tuple(a),tuple(b),ob))
        return p.z
    clear=0
    for z in FLOORS[:-1]:
        for eye in (1,1.64):
            ray((0,-16.7,z+eye),(0,16.7,z+eye))
            clear+=1
    for y in (-8.75,8.75):
        for eye in (1,1.64):
            z=.48+eye
            ray((7.47,y,z),(5.13,y,z))
            ray((5.13,y,z),(5.13,y-1.06,z))
            ray((5.13,y-1.06,z),(0,y-1.06,z))
            clear+=3
    floors=[round(ray((0,0,z+.18),(0,0,z-.18),True),4) for z in FLOORS]
    if max(abs(np.asarray(floors)-[-3,.48,3.96,7.44]))>.002:
        raise ValueError(('floor heights',floors))
    # Read the actual tread surfaces and the soffits above their centrelines.
    clearances=[]
    for start in (-8.75,8.75):
        for level in (-3.,.48,3.96):
            for i in range(20):
                x=1.025+(.5+(i if i<10 else 19-i))*.25
                y=start+.434+(-.517 if i<10 else .517)
                z=level+(i+1)*.174
                surface=ray((x,y,z+.051),(x,y,z-.06),True)
                if abs(surface-z)>.002:
                    raise ValueError(('tread height',i,z,surface))
                h=ray((x,y,surface+.02),(x,y,15.),True)-surface
                if h<1.97:
                    raise ValueError(('tread clearance',i,h))
                clearances.append(h)
    top=next(o.data for o in meshes if '_roof_' in o.name)
    return dict(status='separate hypothesis, unverified scale',sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                plan_xy_m=span.round(4).tolist(),entry_axes_m=[-8.75,8.75],
                rear_windows_y_m=rows,levels_including_attic_m=floors,clear_rays=clear,
                truss_to_tile_min_m=dorm_clearance(top,D),treads=len(clearances),
                min_tread_clearance_m=round(min(clearances),4),
                masonry_area_times_three_m2=round(float(span.prod()*3),2),
                mesh_objects=len(meshes),triangles=sum(len(o.data.loop_triangles) for o in meshes),
                cameras=sorted(o.name for o in scene.objects if o.type=='CAMERA'))


def elevation(scene,path):
    # Expose the semi-basement for a full architectural elevation. Do not
    # save the change to the working file. The comparator uses the same rig.
    scene.render.filepath=str(path)
    bpy.data.objects['Candidate plinth | outside building collection'].hide_render=True
    scene.render.film_transparent=True
    scene.render.image_settings.color_mode='RGBA'
    bpy.ops.render.render(write_still=True)
    return dict(width=scene.render.resolution_x,height=scene.render.resolution_y,
                samples=scene.cycles.samples,film_transparent=True,
                scale_m=scene.camera.data.ortho_scale,
                matrix=[list(v) for v in scene.camera.matrix_world],
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def reference(scene,path,original):
    if not original.is_file():
        raise FileNotFoundError(original)
    # The isolated library has the same grid orientation and zero on the
    # ground outside the principal entrance. Never save the temporary link.
    bpy.data.collections[TITLE].hide_render=True
    with bpy.data.libraries.load(str(original.resolve()),link=True) as (_,dst):
        dst.collections=['Asset xin']
    col=dst.collections[0]
    if col is None:
        raise ValueError('No reference Xin asset')
    scene.collection.children.link(col)
    bpy.context.view_layer.update()
    return elevation(scene,path)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--reference',type=Path,help='Optional quads.blend for paired orthographic study')
    parser.add_argument('--width',type=int,default=840)
    parser.add_argument('--samples',type=int,default=4)
    parser.add_argument('--skip-render',action='store_true')
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    target=out/'xin35.blend'
    qa=out/'xin35.json'
    png=out/'xin35_east.png'
    other=out/'xin45_east.png'
    if any(p.exists() for p in (qa,target,png,other)):
        raise FileExistsError(out)
    build(target,args.width,args.samples)
    report=check(target)
    if not args.skip_render:
        scene=bpy.context.scene
        report['render']=elevation(scene,png)
        if args.reference:
            report['reference']=reference(scene,other,args.reference)
            for field in ('width','height','samples','scale_m','matrix'):
                if report['render'][field]!=report['reference'][field]:
                    raise ValueError(('camera mismatch',field))
    with qa.open('x') as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write('\n')
    print(json.dumps(report))
