"""Bing-Ding window repair candidate. Keep the source and delivery unchanged.

Use bpy from the repo root. The source is the edition 03 quads.blend.
The destination must not exist. --preview keeps the edits in memory only.
"""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import sys

import bpy
import bmesh
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus2'),str(HERE.parent/'campus'),str(HERE.parent/'study')]
import shoot
from quad_check import check, ASSETS

OBJECT='gulou_bld_bing_envelope_01'
SHOT='bing_room'
RAYS=((133,347),(146,324),(133,385),(133,373))
ROI=(118,305,163,415)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def footprint(mesh):
    """Find horizontal wall caps which intrude into a 95 mm stone sill."""
    tops=[]
    for f in mesh.polygons:
        if f.normal.z<.99999 or min(abs(f.center.z-z) for z in (1.34,4.82))>1e-5:
            continue
        p=np.array([tuple(mesh.vertices[k].co) for k in f.vertices])
        box=np.array([p.min(axis=0),p.max(axis=0)])
        tops.append((f,box,mesh.materials[f.material_index].name))
    sills=[]
    walls=defaultdict(list)
    total=0.
    for face,b,name in tops:
        if '_stone_' not in name or not np.allclose(sorted((b[1]-b[0])[:2]),(.47,1.38),atol=.00001):
            continue
        sills.append(face.index)
        for wall,w,kind in tops:
            if abs(w[0,2]-b[0,2])>.00001 or wall.index==face.index:
                continue
            lo=np.maximum(b[0],w[0])
            hi=np.minimum(b[1],w[1])
            if min((hi-lo)[:2])<.00001:
                continue
            if not ('_brick_' in kind or '_lime_' in kind):
                raise ValueError(('unexpected cap',kind,wall.index))
            walls[wall.index].append((w,lo,hi))
            total+=float(np.prod((hi-lo)[:2]))
    if len(sills)!=50:
        raise ValueError(('window count',len(sills)))
    report=dict(windows=len(sills),intruding_caps=len(walls),
                coplanar_pairs=sum(map(len,walls.values())),
                horizontal_overlap_m2=round(total,4))
    return walls,report


def cut(mesh,walls):
    """Seat each sill at its original elevation without a second visible cap.

    Lower the entire support to the underside of the stone. Refill only the
    wall area outside each stone. Leave the existing 10 mm plaster return.
    Keep the panel, glass, stone, lintel, frame and ground-level edges intact.
    """
    if sum(map(len,walls.values()))!=100:
        raise ValueError('Expected two wall layers under each of 50 sills')
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    pending=[]
    for index,rects in walls.items():
        f=bm.faces[index]
        w=rects[0][0]
        level=round(float(w[0,2]),4)
        bed=round(level-.095,4)
        for v in f.verts:
            if abs(v.co.z-level)>1e-5:
                raise ValueError('Wall is not a rectangular support')
            v.co.z=bed
        long=int(np.argmax((w[1]-w[0])[:2]))
        cross=1-long
        x0,x1=w[:,long]
        y0,y1=w[:,cross]
        def fill(a,b,c,d):
            if min(b-a,d-c)>1e-5:
                pending.append((a,b,c,d,bed,level,f.material_index) if long==0
                               else (c,d,a,b,bed,level,f.material_index))
        cursor=x0
        for _,lo,hi in sorted(rects,key=lambda item:item[1][long]):
            if lo[long]<cursor-1e-5:
                raise ValueError('Sill collision')
            fill(cursor,lo[long],y0,y1)
            fill(lo[long],hi[long],y0,lo[cross])
            fill(lo[long],hi[long],hi[cross],y1)
            cursor=hi[long]
        fill(cursor,x1,y0,y1)
    for x0,x1,y0,y1,z0,z1,mat in pending:
        verts=[bm.verts.new((x,y,z)) for z in (z0,z1)
               for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
        for ids in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            bm.faces.new([verts[i] for i in ids]).material_index=mat
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    if mesh.validate():
        raise ValueError('Unexpected topology changes')
    # Repeat the edition 02 UV0 projection at the original metric pitch.
    from model import uv0
    mesh.uv_layers.remove(mesh.uv_layers['UV0'])
    uv0(mesh)
    bpy.context.view_layer.update()
    return len(pending)


def observe(scene):
    """Cast through the same four image positions on both editions."""
    cam=scene.objects[SHOT]
    r=scene.render
    saved=(r.resolution_x,r.resolution_y)
    r.resolution_x,r.resolution_y=800,500
    a,b,c,d=cam.data.view_frame(scene=scene)
    r.resolution_x,r.resolution_y=saved
    graph=bpy.context.evaluated_depsgraph_get()
    result=[]
    for u,v in RAYS:
        ray=(a*u/800+d*(1-u/800))*(1-v/500)+(b*u/800+c*(1-u/800))*v/500
        ray=(cam.matrix_world.to_3x3()@ray).normalized()
        origin=cam.location+ray*(cam.data.clip_start*1.001)
        hit,p,n,i,o,_=scene.ray_cast(graph,origin,ray)
        if not hit or o.name!=OBJECT or abs(p.z-1.34)>.00001 or n.z<.9999:
            raise ValueError(('unexpected cast',u,v,p))
        mat=o.data.materials[o.data.polygons[i].material_index].name
        result.append(dict(pixel=[u,v],position_m=[round(x,6) for x in p],
                           material=mat,distance_m=round((p-cam.location).length,6)))
    return result


def image_stats(path):
    image=bpy.data.images.load(str(path),check_existing=False)
    image.colorspace_settings.name='Non-Color'
    w,h=image.size
    p=np.empty(w*h*4,dtype='f')
    image.pixels.foreach_get(p)
    bpy.data.images.remove(image)
    rgb=np.round(p.reshape((h,w,4))[::-1,:,:3]*255).astype(np.int16)
    x0,y0,x1,y1=ROI
    box=rgb[round(y0*h/500):round(y1*h/500),round(x0*w/800):round(x1*w/800)]
    spot=[rgb[round(y*h/500),round(x*w/800)].tolist() for x,y in RAYS]
    return dict(sha256=sha(path),size=[w,h],roi_at_800x500=list(ROI),
                near_black_rgb_under_8=int(np.sum(box.max(axis=2)<8)),samples_rgb=spot)


def inventory(scene):
    _,summary=footprint(bpy.data.objects[OBJECT].data)
    m=bpy.data.objects[OBJECT].data
    summary.update(vertices=len(m.vertices),triangles=len(m.loop_triangles),rays=observe(scene))
    return summary


def cameras(scene):
    return {o.name:shoot.pose(o) for o in scene.objects if o.type=='CAMERA'}


def build(source,dest,preview):
    dest.mkdir(parents=True,exist_ok=False)
    view=dest/'views'
    view.mkdir()
    scene=shoot.load(source)
    if bpy.data.libraries or 'gulou_bld_bing_fittings_03' not in bpy.data.objects:
        raise ValueError('Expected a standalone edition 03 quads library')
    ref=json.loads((HERE.parents[2]/'docs/evidence/campus-02/manifest.json').read_text())['views'][SHOT]
    saved=cameras(scene)
    if saved[SHOT]!=ref['pose']:
        raise ValueError('Camera drift before repair')
    report=dict(asset=OBJECT,preview=preview,source_sha256=sha(source),
                before=inventory(scene),unchanged_cameras=sorted(saved))
    ob=bpy.data.objects[OBJECT]
    contacts,_=footprint(ob.data)
    report['infill_blocks']=cut(ob.data,contacts)
    path=dest/'quads.blend'
    if not preview:
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
        report.update(sha256=sha(path),size_bytes=path.stat().st_size)
        scene=shoot.load(path)
    if bpy.data.libraries or saved!=cameras(scene):
        raise ValueError('Changed camera or dependencies')
    before=report['before']
    after=report['after']=inventory(scene)
    if after['coplanar_pairs'] or any('_stone_' not in r['material'] for r in after['rays']):
        raise ValueError(('unexpected face',after))
    if any(abs(a['distance_m']-b['distance_m'])>.00001
           for a,b in zip(before['rays'],after['rays'])):
        raise ValueError('Changed sill height or depth')
    if not preview:
        report['assets']={name:check(name) for name in ASSETS}
    print('Sill checks',before['coplanar_pairs'],after['coplanar_pairs'],
          'triangles',before['triangles'],after['triangles'],flush=True)
    scene.render.threads_mode='FIXED'
    scene.render.threads=1
    scene.cycles.seed=ref['seed']
    scene.render.use_border=False
    shot=(320,2) if preview else (ref['pixels'][0],ref['samples'])
    shoot.render(scene,view,SHOT,*shot)
    rendered=json.loads((view/(SHOT+'.json')).read_text())
    for k in (('pose','seed','engine') if preview else ('pose','seed','engine','pixels','samples')):
        if ref[k]!=rendered[k]:
            raise ValueError(('photo specification',k))
    original=source.parent/'views'/(SHOT+'.png')
    if original.is_file():
        report['image_before']=image_stats(original)
    stats=report['image_after']=image_stats(view/(SHOT+'.png'))
    if stats['near_black_rgb_under_8']>5 or any(max(rgb)<8 for rgb in stats['samples_rgb']):
        raise ValueError(('remaining black pixels',stats))
    if sha(source)!=report['source_sha256']:
        raise ValueError('Source changed')
    with (dest/'sill.json').open('x') as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write('\n')
    print('Sill image',stats,flush=True)


def link(folder,verify=False):
    """Make a sibling editing master. Do not change the photographed scene."""
    orig=folder/'campus.blend'
    after=folder/'campus-fixed.blend'
    report=json.loads((folder/'sill/sill.json').read_text())
    data=json.loads((folder/'campus.json').read_text())
    if report['sha256']!=sha(folder/'sill/quads.blend') or report['source_sha256']!=sha(folder/'quads.blend'):
        raise ValueError('Sill inputs have changed')
    if not verify:
        if after.exists():raise FileExistsError(after)
        shot=shoot.load(orig)
        lib,=[l for l in bpy.data.libraries if l.filepath=='//quads.blend']
        lib.filepath='//sill/quads.blend'
        shot['revision']='03 / Bing-Ding sills'
        # In Blender 4.5 the camera lens is usually in the second Action slot.
        sys.path.insert(0,str(HERE))
        from assemble3 import channels
        for fc in channels(shot.camera.data):
            for key in fc.keyframe_points:
                key.interpolation='LINEAR'
        bpy.ops.wm.save_as_mainfile(filepath=str(after),compress=True,relative_remap=False)
    scene=shoot.load(after)
    expected=set(data['relative_libraries'])-{'//quads.blend'}|{'//sill/quads.blend'}
    if {l.filepath for l in bpy.data.libraries}!=expected or any(l.is_missing for l in bpy.data.libraries):
        raise ValueError('Missing library')
    total=0
    counts={}
    for name,info in data['linked'].items():
        root=scene.objects['gulou_bld_'+name+'_02'].instance_collection
        meshes=[x for x in root.all_objects if x.type=='MESH']
        if any(ob.is_missing or ob.data.is_missing for ob in meshes) or len(meshes)!=info['meshes']:
            raise ValueError(('Incomplete collection',name))
        count=sum(len(x.data.loop_triangles) for x in meshes)
        add=report['after']['triangles']-report['before']['triangles'] if name=='bing' else 0
        if count!=info['triangles']+add:raise ValueError(('Triangle inventory',name,count))
        total+=count
        counts[name]=count
    obj=bpy.data.objects[OBJECT]
    _,check_sills=footprint(obj.data)
    if obj.library.filepath!='//sill/quads.blend' or check_sills['coplanar_pairs']:
        raise ValueError('Incorrect sill library')
    if scene.frame_end!=912 or scene.camera.name!='Gulou_03_Travel':
        raise ValueError('Animation')
    rec=dict(sha256=sha(after),libraries=sorted(expected),linked_triangles=counts,
             total_base_triangles=total,windows=check_sills['windows'],coplanar_pairs=check_sills['coplanar_pairs'])
    log=folder/'sill/master.json'
    if verify:
        if rec!=json.loads(log.read_text()):raise ValueError('Master changed')
    else:
        with log.open('x') as f:
            json.dump(rec,f,indent=2)
            f.write('\n')
    print('Editing master',rec,flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path,help='The edition 03 quads.blend or campus folder for --link/--verify-link')
    p.add_argument('dest',type=Path,nargs='?',help='A new directory')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--link',action='store_true',help='Save campus-fixed.blend linked to the sill subdirectory')
    group.add_argument('--verify-link',action='store_true',help='Reopen and verify the edited master')
    p.add_argument('--preview',action='store_true',help='Render a test without writing a library')
    args=p.parse_args()
    if args.link or args.verify_link:
        if args.dest or args.preview:p.error('Link mode takes one folder')
        link(args.source.resolve(),args.verify_link)
    elif args.dest:
        build(args.source.resolve(),args.dest.resolve(),args.preview)
    else:
        p.error('Expected destination directory')
