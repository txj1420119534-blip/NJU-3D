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


def snapshot(scene):
    cams={o.name:[*o.location,*o.rotation_euler,o.data.lens] for o in scene.objects if o.type=='CAMERA'}
    return dict(original=sorted(o.name for o in scene.objects),cameras=cams,
                groups=sorted(c.name for c in bpy.data.collections))


class Workshop:
    def __init__(self,scene):
        self.scene=scene
        self.p=Palette('gulou_heritage06')
        self.stats={}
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
    if added!=set(report['layers']) or set(before['original'])-set(after['original']):
        raise ValueError(('Changed object list',k))
    allow=[]
    if k=='hall':
        import auditorium6
        allow.append(auditorium6.OPTION)
    if after['groups']!=sorted(before['groups']+allow) or before['cameras']!=after['cameras']:
        raise ValueError('Group or camera drift')
    if bpy.data.libraries:raise ValueError('Unexpected library references')
    checked={}
    for name,data in report['layers'].items():
        o=scene.objects[name]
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
    report=dict(key=k,source_sha256=source,layers=workshop.stats,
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
