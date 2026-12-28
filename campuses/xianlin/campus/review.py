"""Read back a composed campus and optional portable copy with no startup scripts."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import tablets as stone


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while data:=f.read(4096*1024):
            h.update(data)
    return h.hexdigest()


def rim_error(actual,source):
    """Independently recover the boundary edges from each triangulation."""
    def outer(tri):
        uv,f=np.unique(tri.reshape(-1,2),axis=0,return_inverse=True)
        f=f.reshape(-1,3)
        edges=np.concatenate([f[:,[i,(i+1)%3]] for i in range(3)])
        u,n=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
        if (n>2).any():
            raise ValueError('Nonmanifold glyph surface')
        ids,e=np.unique(u[n==1],return_inverse=True)
        return uv[ids],e.reshape(-1,2)
    a,i=outer(actual)
    b,j=outer(source)
    if a.shape!=b.shape or i.shape!=j.shape:
        raise ValueError('Outline vertex or edge count changed')
    mapped=np.concatenate([np.argmin(((chunk[:,None]-b)**2).sum(-1),axis=1)
                           for chunk in np.array_split(a,1+len(a)//72)])
    edges={tuple(row) for row in np.sort(mapped[i],axis=1)}
    if len(np.unique(mapped))!=len(b) or edges!={tuple(row) for row in j}:
        raise ValueError('Outline correspondence changed')
    return np.linalg.norm(a-b[mapped],axis=1)


def west_panel(scene, mounted):
    """Recover the outward stone face from the joint between the two courses."""
    import portico

    lintel = scene.objects['xl_WestLintel']
    points = np.empty((len(lintel.data.vertices), 3), dtype='f')
    lintel.data.vertices.foreach_get('co', points.ravel())
    mat = np.array(lintel.matrix_world)
    origin = (*portico.SITE[:2], -4.06)
    x, y, z = (points @ mat[:3, :3].T + mat[:3, 3] - origin).T
    yaw = np.radians(portico.SITE[2])
    normal = y * np.cos(yaw) - x * np.sin(yaw)
    # Stay below the cornice and above the pillars. Both project farther
    # toward the observer than the individual ashlar panels.
    joint = abs(z / portico.SCALE - portico.SPRING - .996) < .01
    face = (-portico.BEAM[1] / 2 + (portico.MOVEMENT[1] if mounted else 0.)) * portico.SCALE
    if not joint.any() or abs(float(normal[joint].min()) - face) > .00013:
        raise ValueError('West lettering and lintel no longer share a mounting plane')
    return face


def inscription_check(scene,path,save):
    """Recover the *actual* front triangles of the three entrance inscriptions.

    Compare in glyph coordinates, allowing for the inclined stone face. The
    error here measures preservation of a traced contour under meshing and
    serialization. It says nothing about how the stone was surveyed.
    """
    import portico

    marks = json.loads(path.read_text(encoding='utf8'))
    summary = {}
    masks = {}
    south = [(stone.X[i] + (i-1.5)*stone.PITCH, stone.BASE[i]) for i in range(4)]
    revised = 'xl_WestFlutes' in scene.objects
    registered = revised and scene.objects['xl_WestLintel'].get('source_notes','').startswith(portico.SOURCE)
    unit = portico.SCALE if registered else 1.
    masks['west_scale'] = np.array(unit)
    # Keep the previous four-pier assembly readable in the same inspector.
    rows = [('south', 'xl_NanjingUniversity', stone.SIZE, stone.TILT, stone.DEPTH,
             south, stone.FRONT-stone.RAISED, 'nju', '南京大學')]
    if revised:
        mounted = scene.objects['xl_WestNJU'].get('source_notes','')==portico.REGISTRATION
        facing = portico.OUTER if mounted else portico.OUTER_2013
        surface = portico.FRONT if mounted else portico.FRONT_2013
        backing = west_panel(scene, mounted) if registered else -portico.BEAM[1]/2
        masks['west_movement'] = np.array(portico.MOVEMENT if mounted else (0.,0.,0.))
        rows.extend([
            ('west','xl_WestNJU', portico.SIZE, 0., portico.DEPTH,
             facing, surface, 'nju', '南京大學'),
            ('central','xl_CentralUniversity', portico.REVERSE_SIZE, 0., portico.RETURN,
             portico.INNER, portico.REVERSE, 'west', '學大央中立國')])
    else:
        rows.append(('west','xl_WestNJU',1.305,0.,.079,
                     [((i-1.5)*1.98,8.89) for i in range(4)],-.989,'nju','南京大學'))

    for key,name,h,theta,depth,anchors,face,source_key,text in rows:
        ref = marks[source_key]
        if len(ref)!=len(text):
            raise ValueError('Wrong character count '+name)
        origin,yaw = ((71.03,-429.55,-4.43),9.88) if key=='south' else ((-823.3,384.7,-4.06),-69.8)

        if registered and key!='south':
            origin,yaw=(*portico.SITE[:2],-4.06),portico.SITE[2]
            h,depth,face=h*unit,depth*unit,face*unit
            anchors=np.asarray(anchors)*unit
        obj=scene.objects[name]
        mesh=obj.data
        points=np.empty((len(mesh.vertices),3),dtype='f')
        mesh.vertices.foreach_get('co',points.ravel())
        m=np.asarray(obj.matrix_world)
        points=points@m[:3,:3].T+m[:3,3]-origin
        a=np.radians(yaw)
        x,y,z=points.T
        x,y=x*np.cos(a)+y*np.sin(a),-x*np.sin(a)+y*np.cos(a)
        if key!='south':
            if not registered:
                x,y=x-.56,y+5.42
            if key=='central':
                x,y=-x,-y
        diff=y-theta*z-face
        front=np.abs(diff)<.00013
        rear=np.abs(diff-depth*(1.+theta**2))<.00013
        carved = key=='south' and np.any((diff>.008)&(diff<.043))
        if carved:
            front=(diff>.0118)&(diff<.0429)
        if front.sum()!=rear.sum() or not (rear|front).all():
            raise ValueError(f'{name} has an invalid depth profile')
        faces = np.empty((len(mesh.loop_triangles),3),dtype='i')
        mesh.loop_triangles.foreach_get('vertices',faces.ravel())
        shell=faces[front[faces].all(1)]
        # Validate the two-sided shell with a full edge incidence count.
        e=np.concatenate([faces[:,(i,(i+1)%3)] for i in range(3)])
        _,count=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
        if np.any(count!=2):
            raise ValueError('Open or multiply shared relief edge in '+name)
        # Disjoint partitions also catch unexpected detached front fragments.
        centres = np.asarray(anchors)[:,0]
        slots = np.searchsorted((centres[1:]+centres[:-1])*.5, x[shell].mean(1))
        data=[]
        for i,glyph in enumerate(ref):
            x0,baseline=anchors[i]
            actual=shell[slots==i]
            uv=np.stack([x-x0,(z-baseline)*np.hypot(1.,theta)],axis=-1)/h
            triangles=uv[actual]
            source=np.asarray([t for ring in glyph['faces'] for t in ring['triangles']])
            error=rim_error(triangles,source)*h*1000.
            a,b=(triangles[:,j]-triangles[:,0] for j in (1,2))
            area=(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5*h*h
            if error.max()>.13 or abs(area.sum())<.01:
                raise ValueError('Changed letter or misregistered sampling plane '+name)
            # Check interior coverage as well as the exact boundary edges.
            u,v=source[:,1]-source[:,0],source[:,2]-source[:,0]
            expected=np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]).sum()*.5*h*h
            if abs(expected-abs(area.sum()))>.00012 or (area<0).any():
                raise ValueError('Changed ink area or reversed strokes '+name)
            masks[key+str(i)]=triangles
            prefix='local' if key=='south' else key+'_xyz'
            masks[prefix+str(i)]=np.stack((x,y,z),axis=-1)[actual]
            if key=='west':
                # Only the outward-facing sign has an independent source shape.
                # Clip the extruded return at the stone, using the read-back mesh.
                local=np.stack((x,y,z),axis=-1)
                plane = backing if revised else -.92
                if not face < plane < face + depth:
                    raise ValueError('The stone does not intersect the gold returns')
                local[:,1]=np.minimum(local[:,1],plane)
                sides=faces[(~front[faces].all(1))&(~rear[faces].all(1))]
                masks['west_returns'+str(i)]=local[sides[np.searchsorted(
                    (centres[1:]+centres[:-1])*.5, x[sides].mean(1))==i]]
            data.append(dict(character=text[i],max_error_mm=round(float(error.max()),6),
                             front_triangles=len(actual),ink_m2=round(float(abs(area.sum())),6),
                             counters=sum(len(q['rings'])-1 for q in glyph['faces'])))
        summary[key]=dict(object=name,closed=True,characters=data,
                          face_depth_mm=np.round(np.percentile(diff[front],[0,50,100])*1000,4).tolist())
    if save:
        with save.open('xb') as out:
            np.savez_compressed(out,**masks)
    return summary


def animated_spray(scene):
    root=scene.get('xl_lake_show')
    if not root:
        return None
    group=bpy.data.collections[root]
    view,render=group.hide_viewport,group.hide_render
    group.hide_viewport=False
    group.hide_render=False
    peaks=[]
    try:
        for fr in (1,69,215,357,577):
            scene.frame_set(fr)
            obj=scene.objects['xl_display_animated'].evaluated_get(bpy.context.evaluated_depsgraph_get())
            a=np.empty((len(obj.data.vertices),3),'f')
            obj.data.vertices.foreach_get('co',a.ravel())
            if not np.isfinite(a).all():
                raise ValueError('Non-finite water display')
            if fr==1:
                base=a.copy()
            peaks.append(round(float(a[:,2].max()),6))
        error=float(np.abs(a-base).max())
        if len(set(peaks))<3 or error>.0001:
            raise ValueError('Fountain does not animate or has an open loop')
        return dict(cycle_frames=576,peaks_m=peaks,loop_error_m=error,vertices=len(a))
    finally:
        group.hide_viewport=view
        group.hide_render=render
        scene.frame_set(1)


def describe_blend(filename, portable, required, glyphs=None, save=None, action_files=()):
    bpy.ops.wm.open_mainfile(filepath=str(filename),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    errors,warnings = [],[]
    summary = {'blend_sha256':digest(filename),'blender':bpy.app.version_string}
    if scene.unit_settings.system!='METRIC' or abs(scene.unit_settings.scale_length-1.)>1.e-8:
        errors.append('Expected metres')
    paths = []
    for lb in bpy.data.libraries:
        p = Path(bpy.path.abspath(lb.filepath,library=lb.parent)).resolve()
        if not p.is_file() or getattr(lb,'is_missing',False):
            errors.append('Missing library '+lb.name)
            continue
        if portable and (not lb.filepath.startswith('//') or not p.is_relative_to(portable)):
            errors.append('External library '+lb.name)
        paths.append({'name':lb.name,'bytes':p.stat().st_size,'sha256':digest(p)})
    summary['links'] = paths
    images = Counter()
    for im in bpy.data.images:
        if im.source in ('GENERATED','VIEWER'):
            images['builtin']+=1
        elif im.packed_file or im.packed_files:
            images['packed']+=1
        else:
            images['external']+=1
            p = Path(bpy.path.abspath(im.filepath,library=im.library)).resolve()
            if not p.is_file():
                errors.append('Missing image '+im.name)
            if portable and (not p.is_relative_to(portable) or not im.filepath.startswith('//')):
                errors.append('Unpacked absolute/outside image '+im.name)
    summary['images'] = dict(images)
    # Count source and evaluated geometry separately. A linked prototype
    # used ten thousand times costs one mesh in the first column.
    source = Counter()
    empty = []
    no_uv = []
    h = hashlib.sha256()
    for me in sorted(bpy.data.meshes,key=lambda m:(m.library.name if m.library else '',m.name)):
        source['meshes']+=1
        n = len(me.vertices)
        source['vertices'] += n
        source['triangles'] += len(me.loop_triangles)
        xy = np.empty((n,3),dtype='f')
        me.vertices.foreach_get('co',xy.ravel())
        if not np.isfinite(xy).all():
            errors.append('Non-finite coordinates '+me.name)
        h.update(me.name.encode('utf8'))
        h.update(xy.tobytes())
        if not len(me.polygons):
            if n>0 and 'rotation_euler' in me.attributes and 'scale_xyz' in me.attributes:
                source['point_cloud_sources']+=1
                source['points']+=n
            else:
                empty.append(me.name)
            continue
        if len(me.uv_layers):
            uv = np.empty((len(me.loops),2),dtype='f')
            me.uv_layers.active.data.foreach_get('uv',uv.ravel())
            if not np.isfinite(uv).all():
                errors.append('Non-finite UV '+me.name)
        else:
            no_uv.append(me.name)
        if any(not m for m in me.materials):
            errors.append('Empty material slot '+me.name)
        idx=np.empty(len(me.polygons),dtype='i')
        me.polygons.foreach_get('material_index',idx)
        if idx.max(initial=0)>=len(me.materials) and len(me.materials)>0:
            errors.append('Material index '+me.name)
        area=np.empty(len(me.polygons),dtype='f')
        me.polygons.foreach_get('area',area)
        if (area==0.).any():
            source['zero_area_polygons']+=int((area==0.).sum())
            warnings.append(('Degenerate faces',me.name,int((area==0.).sum())))
        source['polygons']+=len(idx)
        if not np.isfinite(area).all():
            errors.append('Non-finite polygon areas '+me.name)
    summary.update(source=source,missing_uv=no_uv,empty_sources=empty,source_vertex_digest=h.hexdigest())
    summary['materials'] = len(bpy.data.materials)
    summary['objects'] = len(bpy.data.objects)
    summary['shapekey_groups'] = len(bpy.data.shape_keys)
    summary['lights'] = len(bpy.data.lights)
    summary['visible_groups'] = [o.name for o in scene.collection.children if not o.hide_render]
    for ob in bpy.data.objects:
        if ob.is_missing or ob.type=='MESH' and (not ob.data or ob.data.is_missing):
            errors.append('Broken object '+ob.name)
        if ob.type=='EMPTY' and ob.instance_type=='COLLECTION' and not ob.instance_collection:
            errors.append('Unresolved collection '+ob.name)
    # Check a few non-consecutive animation times with auto-run disabled.
    keys = []
    flag = bpy.data.objects.get('xl_Banner')
    water = bpy.data.objects.get('xl_Water_w608727939')
    for frame in [1,9,43,119]:
        scene.frame_set(frame)
        row=[]
        for ob in [flag,water]:
            if not ob or not ob.data.shape_keys:
                errors.append('Missing wave / flag rig')
                continue
            row += [round(float(k.value),7) for k in ob.data.shape_keys.key_blocks[1:]]
        keys.append(row)
    if len({tuple(row) for row in keys})!=len(keys):
        errors.append('Animation keys are inert')
    summary['wave_keys']=keys
    summary['fountain']=animated_spray(scene)
    if action_files:
        import actions
        summary['motion']=actions.confirm(scene,action_files)
    if glyphs:
        summary['inscriptions']=inscription_check(scene,glyphs,save)
    scene.frame_set(1)
    dp = bpy.context.evaluated_depsgraph_get()
    meshes={}
    count = Counter()
    for inst in dp.object_instances:
        ob = inst.object
        if ob.type!='MESH' or not inst.show_self or not ob.data.polygons:
            continue
        k = ob.data.as_pointer()
        if k not in meshes:
            meshes[k] = len(ob.data.loop_triangles)
        count['uses']+=1
        count['instanced_uses']+=int(inst.is_instance)
        count['expanded_triangles']+=meshes[k]
    count['unique_evaluated_triangles']=sum(meshes.values())
    count['unique_evaluated_meshes']=len(meshes)
    summary['evaluated'] = count
    cams={cam.name[8:]:cam for cam in scene.objects if cam.type=='CAMERA' and cam.name.startswith('xl_view_')}
    summary['view_count']=len(cams)
    if set(required)-set(cams):
        errors.append('Missing views '+str(sorted(set(required)-set(cams))))
    probes={}
    for name in (required or sorted(cams)):
        if name not in cams:
            continue
        cam=cams[name]
        origin=cam.matrix_world.translation
        rotation=cam.matrix_world.to_3x3()
        distances=[]
        first=''
        for x,y in [(0.,0.),(-.272,.15),(-.272,-.15),(.272,.15),(.272,-.15)]:
            d=rotation@Vector((36.*x,36.*y,-cam.data.lens))
            hit,p,n,face,o,world=scene.ray_cast(dp,origin,d.normalized(),distance=20000.)
            if hit and not distances:
                first=o.name
            distances.append(round((p-origin).length,4) if hit else None)
        probes[name]=dict(centre=first,distances_m=distances)
        if distances[0] is not None and distances[0]<.55:
            warnings.append(('Recheck near object',name,first))
    summary['cameras']=probes
    summary.update(errors=errors,warnings=warnings)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('blend',type=Path)
    p.add_argument('result',type=Path)
    p.add_argument('--portable',type=Path)
    p.add_argument('--glyphs',type=Path,help='Optional local epigraphy.json for the entrance inscriptions')
    p.add_argument('--save-triangles',type=Path,help='Optional private output of reprojected glyph triangles')
    p.add_argument('--actions',type=Path,action='append',default=[])
    p.add_argument('--views',nargs='+',default=[])
    o=p.parse_args()
    if o.result.exists():
        raise FileExistsError(o.result)
    info = describe_blend(o.blend.resolve(),o.portable.resolve() if o.portable else None,o.views,o.glyphs,o.save_triangles,o.actions)
    with o.result.open('x',encoding='utf8') as f:
        json.dump(info,f,indent=1,ensure_ascii=False,allow_nan=False)
    print({k:info[k] for k in ('evaluated','source','images','view_count','errors')},flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if info['errors']:
        raise SystemExit(1)


if __name__=='__main__':
    main()
