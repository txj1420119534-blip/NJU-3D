"""Build and check each legacy library independently and non-destructively."""
import sys,json,hashlib,argparse
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus5')]
from kit import Batch,Palette,mesh_check,json_write
from district import shoot,aim
from assemble6 import open_scene,sha,load,HEROES


WEST_STUDIES={
    'teaching':((5.597,3.522,3.419),(5.613,10.121,3.396),24.),
    'board':((-8.332,2.819,12.27),(-8.71,7.489,12.504),24.),
    'raised':((-4.097,-6.494,12.509),(-7.974,7.173,12.506),22.),
    'seats':((-10.714,4.997,12.474),(-7.651,-4.34,11.677),21.),
    'opening':((-.758,8.614,3.349),(4.973,10.067,3.286),23.4),
    'below':((-1.477,9.756,3.298),(-7.817,9.914,4.096),19.),
    'return':((-8.914,10.727,5.58),(-3.757,10.242,6.763),18.2),
    'mid':((-.86,-8.759,7.842),(-.216,8.961,7.796),23.7),
    'at_grade':((20.456,-1.253,1.942),(9.085,.35,2.953),36.),
    'outside':((17.,6.011,2.172),(10.18,.84,3.839),27.),
    'dial':((-18.921,-16.571,2.236),(-7.392,-8.659,15.736),47.)}

MUSEUM_STUDIES={
    'carving':((-2.902,-13.888,4.855),(-1.476,-11.319,5.289),68.7),
    'plinth':((-3.22,-14.864,1.315),(-2.229,-12.396,1.094),31.7),
    'stair':((7.125,-9.567,3.441),(6.473,-4.974,3.566),19.3),
    'turn':((7.601,-4.149,4.754),(3.714,-4.313,4.659),18.7),
    'upper':((-2.316,-7.501,6.054),(2.871,3.007,5.789),20.8),
    'shelves':((1.805,.365,6.064),(15.035,.334,5.89),23.7),
    'threshold':((.066,-6.484,2.167),(-.037,3.412,2.227),22.7),
    'returns':((-12.346,-12.497,4.691),(-8.311,-9.291,7.934),31.4)}


def study(sc,pose,path,width,spp,halfturn=True):
    cam=bpy.data.cameras.new('Site inspection')
    ob=bpy.data.objects.new('Site inspection',cam)
    sc.collection.objects.link(ob)
    prev=sc.camera
    sc.camera=ob
    eye,look,lens=pose
    if halfturn:
        eye=(-eye[0],-eye[1],eye[2])
        look=(-look[0],-look[1],look[2])
    aim(sc,eye,look,lens)
    shoot(sc,path,width,round(width*.64),spp)
    sc.camera=prev
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.cameras.remove(cam)


def snapshot(scene):
    cams={o.name:[*o.location,*o.rotation_euler,o.data.lens] for o in scene.objects if o.type=='CAMERA'}
    # Quad libraries are exposed via collection instances. The staged scene's
    # flat object list omits every member of the instanced collection.
    objects=set(o.name for o in scene.objects)
    for tag in ('se','sw','jia','bing','wu','xin'):
        col=bpy.data.collections.get('Asset '+tag)
        if col:objects.update(o.name for o in col.all_objects)
    return dict(original=sorted(objects),cameras=cams,
                groups=sorted(c.name for c in bpy.data.collections))


class Workshop:
    def __init__(self,scene):
        self.scene=scene
        self.p=Palette('gulou_heritage06')
        self.stats={}
        self.lamps={}
    def light(self,key,label,col,grid,p,q,energy,size,rgb=(1.,.902,.789)):
        """Adjustable studio lights, separate from the mesh-only library."""
        name='gulou_rig_'+key+'_'+label+'_06'
        if name in bpy.data.objects:raise ValueError(name)
        turn,scale=grid
        m=Matrix.Rotation(turn,3,'Z')@Matrix.Scale(scale,3)
        d=bpy.data.lights.new(name,'AREA')
        d.shape='DISK'
        d.energy=energy
        d.color=rgb
        d.size=size*scale
        o=bpy.data.objects.new(name,d)
        bpy.data.collections[col].objects.link(o)
        o.location=m@Vector(p)
        o.rotation_euler=(m@(Vector(q)-Vector(p))).to_track_quat('-Z','Y').to_euler()
        self.lamps[name]=dict(collection=col,origin=list(o.location),power=energy,size=d.size)
    def add(self,key,layer,g,col,matrix=None):
        if isinstance(matrix,tuple):
            turn,scale=matrix
            matrix=Matrix.Rotation(turn,4,'Z')@Matrix.Scale(scale,4)
        name='gulou_bld_'+key+'_'+layer+'_06'
        ob=g.build(name,self.p,bpy.data.collections[col],transform=matrix)
        if ob.name!=name:raise ValueError(('Duplicate',name))
        ob['study']='Gulou 06 | geometry by interpretation, not a survey.'
        self.stats[name]=dict(collection=col,triangles=mesh_check(ob.data))
        return ob


def verify(folder,k,before,report,cameras):
    scene=open_scene(folder/(k+'.blend'))
    after=snapshot(scene)
    added=set(after['original'])-set(before['original'])
    if added!=set(report['layers'])|set(report['lamps']) or set(before['original'])-set(after['original']):
        raise ValueError(('Changed object list',k))
    allow=[]
    if k=='hall':
        import auditorium6
        allow.append(auditorium6.OPTION)
    if after['groups']!=sorted(before['groups']+allow) or before['cameras']!=after['cameras']:
        raise ValueError('Group or camera drift')
    if bpy.data.libraries:raise ValueError('Unexpected library references')
    checked={}
    for name,data in report['lamps'].items():
        o=bpy.data.objects[name]
        if o.type!='LIGHT' or o.data.type!='AREA' or o.data.energy!=data['power'] or (
            data['collection'] not in [c.name for c in o.users_collection] or
            not np.allclose(o.location,data['origin'],atol=.00001)):
            raise ValueError(('Reopened lighting mismatch',name))
    for name,data in report['layers'].items():
        o=bpy.data.objects[name]
        if o.data not in checked:checked[o.data]=mesh_check(o.data)
        if checked[o.data]!=data['triangles'] or data['collection'] not in [c.name for c in o.users_collection]:
            raise ValueError(('Reopened layer mismatch',name))
    if k=='north':
        import north,north6,crest6
        report['clearance']=north.verify()
        report['pierced']=north6.window_check(scene,'gulou_bld_north_high_06')
        report['projection']=crest6.evaluate(crest6.roof_arrays(scene),cameras)
        if report['pierced']['clear']!=24:raise ValueError(('Ridge apertures',report['pierced']))
    if k=='hall':
        import importlib.util
        spec=importlib.util.spec_from_file_location('court_verify',HERE.parent/'court'/'verify.py')
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        report['clearance']=mod.inspect(folder/'hall.blend')
        scene=bpy.context.scene
        import auditorium6
        report['covers']=auditorium6.verify(scene)
        report['screen']=auditorium6.screen(scene)
    if k in ('east','west','museum'):
        import halls6
        report['clearance']=halls6.inspect(scene,k)
    if k=='quads':
        import importlib.util
        spec=importlib.util.spec_from_file_location('quad_verify',HERE.parent/'campus2'/'quad_check.py')
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        report['clearance']={tag:mod.check(tag) for tag in mod.ASSETS}
    return scene


def build(a):
    k,folder=a.key,a.dest
    folder.mkdir(exist_ok=True,parents=True)
    src=a.previous/(k+'.blend')
    dest=folder/src.name
    if dest.exists() or (folder/(k+'-06.json')).exists():raise FileExistsError(dest)
    source=sha(src)
    if source!=load(a.previous/(k+'-craft.json'))['sha256']:raise ValueError(('05 source mismatch',k))
    sc=open_scene(src)
    if bpy.data.libraries or 'edition05' not in sc or 'edition06' in sc:
        raise ValueError(('Expected standalone V',k))
    before=snapshot(sc)
    workshop=Workshop(sc)
    cameras={}
    report=dict(key=k,source_sha256=source,layers=workshop.stats,lamps=workshop.lamps,
                existing=len(before['original']),cameras=list(before['cameras']))
    if k=='north':
        import crest6,north6
        cameras=load(a.calibration)['cameras']
        report['prior']=crest6.evaluate(crest6.roof_arrays(sc),cameras)
        report['observations']=north6.layers(workshop)
    elif k=='hall':
        import auditorium6
        report['observations']=auditorium6.layers(workshop)
    elif k=='quads':
        import residences6
        report['observations']=residences6.layers(workshop)
    else:
        import halls6
        report['observations']=halls6.layers(workshop,k)
    sc['edition06']='Nanjing University, Gulou 06. See survey-06 and craft-06.'
    sc['heritage_sha256']=source
    bpy.context.view_layer.update()
    print('Built',k,len(workshop.stats),'objects',sum(d['triangles'] for d in workshop.stats.values()),'triangles with repetitions',flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
    sc=verify(folder,k,before,report,cameras)
    report['sha256']=sha(dest)
    json_write(folder/(k+'-06.json'),report)
    print('Reopened',k,report['sha256'],report.get('pierced'),flush=True)
    return sc


def check(folder,k,names,w,spp,sc=None):
    sc=sc or open_scene(folder/(k+'.blend'))
    print('Camera inspection',sc.name,names,flush=True)
    sc.render.engine='CYCLES'
    sc.render.threads_mode='FIXED'
    sc.render.threads=2
    sc.cycles.device='CPU'
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=5
    sc.cycles.diffuse_bounces=2
    sc.cycles.samples=spp
    sc.cycles.seed=66
    if k=='north':
        # Remove the standalone garden intentionally for facade inspections.
        for o in list(bpy.data.collections['Landscape'].all_objects):
            if not o.name.startswith(('Garden_Ivy_','Garden_Vine')):o.hide_render=True
    for label in names:
        name,sep,option=label.partition('+')
        if k=='hall':
            import auditorium6
            covers=bpy.data.collections.get(auditorium6.OPTION)
            if covers:covers.hide_render=covers.hide_viewport=(option!='event')
            bpy.data.collections['04 Courtyard'].hide_render=name not in ('east','court','tiles','gate')
        if k=='museum' and name=='vr34':
            import museum6
            museum6.match(sc,folder/(k+'-'+label+'.png'),w,spp)
            continue
        if k=='museum' and name in MUSEUM_STUDIES:
            study(sc,MUSEUM_STUDIES[name],folder/(k+'-'+label+'.png'),w,spp)
            continue
        if k=='west' and name in WEST_STUDIES:
            from halls6 import WEST
            a,b,l=WEST_STUDIES[name]
            study(sc,(Vector(a)*WEST[1],Vector(b)*WEST[1],l),folder/(k+'-'+label+'.png'),w,spp,False)
            continue
        cam=sc.objects.get(name)
        if not cam or cam.type!='CAMERA':raise ValueError((k,name))
        sc.camera=cam
        print('Render',k,label,flush=True)
        old=sc.view_settings.exposure
        if name in ['seminar','corridor','stairs','gallery','stalls','balcony','lectern','foyer','lobby']:
            sc.view_settings.exposure=old+.6
        shoot(sc,folder/(k+'-'+label+'.png'),w,round(w*.64),spp)
        sc.view_settings.exposure=old


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('dest',type=Path)
    p.add_argument('key',choices=HEROES)
    p.add_argument('--previous',type=Path)
    p.add_argument('--calibration',type=Path)
    p.add_argument('--views',nargs='+')
    p.add_argument('--width',type=int,default=700)
    p.add_argument('--spp',type=int,default=5)
    a=p.parse_args()
    a.dest=a.dest.resolve()
    sc=None
    if a.previous:
        a.previous=a.previous.resolve()
        sc=build(a)
    if a.views:check(a.dest,a.key,a.views,a.width,a.spp,sc)
