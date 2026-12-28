"""Assemble a stand-alone Blender 4.5 library and test the reopened product."""
from pathlib import Path
import sys
import time
import json
from math import radians
import resource

import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0,str(Path(__file__).resolve().parent))
from plan import LEVEL, STAIRS, AZ, xyz, interfaces
from model import Batch, collection
import surface
import skin


def lamps(film=False):
    c = collection('XL_Library_Lamps')
    def lamp(k,t,at,energy,colour,direction=(0,0,-1),size=3,span=None):
        data = bpy.data.lights.new('xl_dx_'+k,t)
        ob = bpy.data.objects.new(data.name,data)
        (collection('XL_Library_Sun') if t=='SUN' else c).objects.link(ob)
        ob.location = xyz(*at)
        data.energy = energy
        data.color = colour
        ob.rotation_euler = Vector(direction).to_track_quat('-Z','Y').to_euler()
        ob.rotation_euler.z += AZ
        if t=='SUN':
            data.angle = size
        else:
            data.shape = 'RECTANGLE'
            data.size = size
            data.size_y = span or size
            data.specular_factor = .3
    lamp('sun','SUN',(10,-20,40),3.3,(1.,.898,.765),(-.66,.49,-.87),.14)
    for x in (() if film else (-4.2,6.4,17.,27.6,38.2)):
        lamp('ceiling','AREA',(x,9.,13.05),953,(1.,.90,.777),size=8.,span=14.)
    lamp('atrium','AREA',(-4.5,-5.7,15.4),770,(.93,.965,1.),size=13.,span=6.)
    lamp('portico','AREA',(-4.72,-8.88,8.79),275,(.80,.93,1.),size=7.,span=2.1)
    for z in LEVEL[:-1]:
        for x,y,w in ((-34.,59.,18.),(-42.,14.,17.),(42.,50.,22.),(50.,6.,14.)):
            if z>18. and x<0:
                continue
            lamp('reading_strip','AREA',(x,y,z+3.85),2080,(1.,.957,.919),size=w,span=w)
        for x,y,w in ((-20.,-5.,6.),(31.,-9.,7.),(51.,-14.,9.),(-54.,40.,6.)):
            if x==-54. and z<1.:
                continue
            lamp('window','AREA',(x,y,z+3.71),390,(1.,.89,.73),size=w,span=2.85)
    lamp('shelf','AREA',(-32.,52.,13.02),765,(.85,.923,1.),size=15.,span=7.)


def cameras(s,basis):
    dest = collection('XL_Library_Views')
    for key,v in interfaces(basis)['cameras'].items():
        a,b,lens=v['eye'],v['aim'],v['lens']
        data = bpy.data.cameras.new('xl_dx_'+key)
        cam = bpy.data.objects.new(data.name,data)
        dest.objects.link(cam)
        if cam.name != 'xl_dx_'+key:
            raise ValueError('Camera ID collision '+key)
        cam.location = a
        q = (Vector(b)-cam.location).to_track_quat('-Z','Y').to_matrix()
        cam.rotation_euler = (q@Matrix.Rotation(-v.get('roll_rad',0.),3,'Z')).to_euler()
        data.lens = lens
        data.shift_x = v.get('shift_x',0.)
        data.shift_y = v.get('shift_y',0.)
        data.clip_end = 1800
        data.clip_start = .055
        if key=='south':
            s.camera = cam
    w = bpy.data.worlds.new('XL Studio')
    w.use_nodes = True
    back = w.node_tree.nodes['Background']
    back.inputs[0].default_value = (.635,.789,1.,1.)
    back.inputs[1].default_value = .77
    s.world = w


def stairs(scene,dep):
    checks=0
    for x,y in STAIRS:
        for z,t in zip(LEVEL,LEVEL[1:-1]):
            q=(z+t)*.5
            for h in (.34,1.67,2.03):
                for a,b in [((x+1.18,y,z+h),(x+1.18,y+4.48,q+h)),
                            ((x+3.32,y+4.48,q+h),(x+3.32,y,t+h)),
                            ((x+1.18,y+5.41,q+h),(x+3.32,y+5.41,q+h)),
                            ((x+3.32,y-.86,z+h),(x+1.18,y-.86,z+h))]:
                    u,v=Vector(xyz(*a)),Vector(xyz(*b))
                    hit,_,_,_,obj,_=scene.ray_cast(dep,u,(v-u).normalized(),distance=(v-u).length)
                    if hit:
                        raise ValueError(('Stair collision',obj.name,a,b))
                    checks+=1
    # Top elevations at all 30 risers of the main approach.
    error=[]
    for i,y in enumerate((-37.25,-30.15,-23.05)):
        for j in range(10):
            h=(i*10+j+1)*4.75/30
            p=xyz(-4.75,y+.555*(j+.5),h+.4)
            hit,pt,*_=scene.ray_cast(dep,Vector(p),Vector((0,0,-1)),distance=.6)
            if not hit or abs(pt.z-h)>.002:
                raise ValueError(('South stair',p))
            error.append(abs(pt.z-h))
    return dict(stair_rays=checks,mapped_steps=len(error),max_riser_error_m=max(error))


def verify(target,basis,started):
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
    s = bpy.context.scene
    assert not bpy.data.libraries and not any(i.source=='FILE' and not i.packed_file for i in bpy.data.images)
    root = bpy.data.collections['XL_Library']
    assert set(o.type for o in root.all_objects)=={'MESH'}
    verts = tris = expanded = 0
    checks = []
    for m in bpy.data.meshes:
        if not m.uv_layers.get('UV0'):
            raise ValueError(m.name)
        count = len(m.loop_triangles)
        areas = np.empty(count,dtype='f')
        m.loop_triangles.foreach_get('area',areas)
        if areas.min()<1e-10:
            raise ValueError((m.name,areas.min()))
        topology=bmesh.new()
        topology.from_mesh(m)
        if any(not e.is_contiguous or not e.is_manifold for e in topology.edges):
            raise ValueError(('Open batch',m.name))
        topology.free()
        verts += len(m.vertices)
        tris += count
        expanded += count*m.users
    print(f'{tris} individual, {expanded} instanced',flush=True)
    out = interfaces(basis)
    from bpy_extras.object_utils import world_to_camera_view
    from calibrate import SOURCES
    from walk import validate
    active=(s.render.resolution_x,s.render.resolution_y)
    for name,photo in basis['fit'].items():
        cam=s.objects['xl_dx_'+name]
        w,h=photo['size']
        s.render.resolution_x,s.render.resolution_y=w,h
        probe=SOURCES[name]
        errs=[]
        for p,pred in zip(probe['controls']+list(probe['check'].values()),photo['predicted']):
            q=world_to_camera_view(s,cam,Vector(xyz(*p[:3])))
            errs.extend([abs(q.x*w-pred[0]),abs((1-q.y)*h-pred[1])])
        if max(errs)>.05:
            raise ValueError(('Camera mismatch',name,max(errs)))
        out['photo_checks'][name]['roundtrip_px']=max(errs)
    s.render.resolution_x,s.render.resolution_y=active
    out['walk']=validate(target.parent)
    if basis.get('film'):
        from service import take
        out['service']=validate(target.parent,list(take()),'service')
    if basis.get('visitors'):
        ink = [m for m in bpy.data.meshes if 'private_reference' in m]
        out['visitor_edition']=dict(
            paper='private relief' if ink else 'plain',
            references=[m['private_reference'] for m in ink],
            sha256=[m['sample_sha256'] for m in ink],
            caveat='Aisle location and north bridge storey provisional.')
    out.update(basis['meta'])
    out.update(basis['metrics'])
    out.update(templates=len(bpy.data.meshes),objects=len(root.all_objects),vertices=verts,
               triangles=tris,expanded_triangles=expanded,materials=len(bpy.data.materials))
    dep = bpy.context.evaluated_depsgraph_get()
    out.update(stairs(s,dep))
    if basis.get('film'):
        from lakeside import check_scene
        out['east_check']=check_scene(s,dep)
        out['light_counts']={}
        for name in ('XL_Library_Lamps','XL_Library_Dusk'):
            sources=bpy.data.collections[name].all_objects
            if not all(ob.type=='LIGHT' and ob.data.type=='AREA' for ob in sources):
                raise ValueError(('Unexpected lamp in interior group',name))
            out['light_counts'][name]=len(sources)
        out['transcriptions']=[ob['transcription'] for ob in root.all_objects if 'transcription' in ob]
    out['camera_clearance_m']={}
    for cam in bpy.data.collections['XL_Library_Views'].objects:
        direction=cam.rotation_euler.to_matrix()@Vector((0,0,-1))
        hit,p,_,_,_,_=s.ray_cast(dep,cam.location,direction,distance=360)
        if hit and (p-cam.location).length<.6:
            raise ValueError(('Obstructed',cam.name))
        out['camera_clearance_m'][cam.name]=(p-cam.location).length if hit else None
    if basis.get('film'):
        # A single axial ray once passed along a narrow aperture while the
        # photograph was almost entirely behind an entrance cheek wall.
        from observation import INTERIORS
        out['near_obstructions'] = {}
        from visitor_control import VISITORS
        for name in (*INTERIORS,*(k for k in VISITORS if k in basis['fit'])):
            cam=s.objects['xl_dx_'+name]
            s.render.resolution_x,s.render.resolution_y=basis['fit'][name]['size']
            corners=cam.data.view_frame(scene=s)
            mid=sum(corners,Vector())/4
            rays=[mid+(q-mid)*.7 for q in corners]+[mid+(q-mid)*.35 for q in corners]+[mid]
            close=0
            for q in rays:
                hit,*_=s.ray_cast(dep,cam.location,(cam.matrix_world.to_3x3()@q).normalized(),distance=.95)
                close+=int(hit)
            out['near_obstructions'][name]=close
            if close>=8 or (name=='archive' and close):
                raise ValueError(('Close obstruction',name,close))
        s.render.resolution_x,s.render.resolution_y=active
    paths = out['paths_at_floor']
    for key,points in paths.items():
        for i,(a,b) in enumerate(zip(points,points[1:])):
            a,b = Vector(a),Vector(b)
            for dz in (.52,1.65,2.03):
                shift = Vector((0.,0.,dz))
                hit,p,n,index,ob,_ = s.ray_cast(dep,a+shift,(b-a).normalized(),distance=(b-a).length)
                if hit:
                    checks.append((key,i,dz,ob.name,tuple(p)))
    if basis.get('visitors'):
        # Test across the passage, including plinth, glass and shoulder
        # heights. The centreline alone could pass a projecting glass lid.
        rays = 0
        for dy in (-.56, -.28, 0., .28, .56):
            for h in (.057, .52, .91, 1.09, 1.65, 2.03):
                a,b = (Vector(xyz(x, 6.96+dy, 4.8+h)) for x in (19., 38.))
                hit,p,_,_,ob,_ = s.ray_cast(dep,a,(b-a).normalized(),distance=(b-a).length)
                rays += 1
                if hit:
                    checks.append(('case aisle',dy,h,ob.name,tuple(p)))
        out['case_aisle'] = dict(width_checked_m=1.12, length_m=19., rays=rays)
    print('path conflicts',checks,flush=True)
    if checks:
        raise ValueError(checks)
    out.update(section_rays=sum(3*(len(p)-1) for p in paths.values()),errors=checks,seconds=round(time.perf_counter()-started,3),
               peak_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,3))
    with target.with_suffix('.json').open('x') as f:
        json.dump(out,f,indent=1,ensure_ascii=False)
    print(out['seconds'],out['peak_mib'])


def build(path,folder,ink=None):
    started = time.perf_counter()
    folder.mkdir(exist_ok=False,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='Xianlin | Du Xia'
    s.unit_settings.system='METRIC'
    basis=json.loads(path.read_text())
    for k,v in basis['meta'].items():
        s[k] = v
    s['uncertainty']='Map and photographic interpretation, no verified construction dimensions.'
    surface.palette()
    for i,(z,p) in enumerate(zip(LEVEL,basis['slabs'])):
        g = Batch()
        g.patch(('carpet','tile','carpet','carpet','carpet','roof')[i],p,z-.353,z)
        g.finish(f'deck_{i+1}','Du Xia | Slabs')
    film = basis.get("film", False)
    skin.stone(film)
    visitors = basis.get("visitors",False)
    if ink and not visitors:
        raise ValueError('Private ink requires a --visitors plan')
    skin.walls(visitors)
    skin.roof()
    if visitors:
        surface.finish('portico_glass','629095',.091,.41,.031,8.,glaze=.747)
    skin.portal(film,visitors)
    import rooms
    import court
    court.build(basis['court'])
    rooms.build(basis['furniture'],film,visitors)
    lamps(film)
    if basis.get('dense'):
        import detailing
        detailing.build(film,visitors)
    if film:
        import lending
        lending.build(visitors)
        import approach
        approach.build()
        import periodicals
        periodicals.build()
        import reference
        reference.build()
        import commons
        commons.build()
        import exhibit
        exhibit.build()
    if visitors:
        import visitors as spaces
        spaces.build(ink)
        if ink:
            source=ink.with_name('credits.txt')
            if not source.is_file():
                raise ValueError('Supply the internal-use notice supplied by scroll.py')
            (folder/'credits.txt').write_text(source.read_text())
    cameras(s,basis)
    s.render.engine = 'CYCLES'
    s.cycles.samples = 16
    s.cycles.use_denoising = True
    s.cycles.transparent_max_bounces=14
    s.render.threads_mode = 'FIXED'
    s.render.threads = 1 if film else 2
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.render.image_settings.file_format = 'PNG'
    s.render.resolution_percentage = 100
    target = folder/'library.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    verify(target,basis,started)


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('plan',type=Path)
    cli.add_argument('target',type=Path)
    cli.add_argument('--ink',type=Path,help='Optional private ink.json from scroll.py')
    opt=cli.parse_args()
    build(opt.plan,opt.target.resolve(),opt.ink)
