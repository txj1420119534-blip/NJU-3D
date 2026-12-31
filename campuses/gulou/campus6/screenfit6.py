"""Orthographic clearance checks for North's folded star and screen.
Use along with oblique renders. Samples approximate the visible crossings
only. This deliberately does not test the concealed fixing or claim its
as-built depth. Camera axes here are the local south face in metres.
"""
from collections import Counter
from pathlib import Path
import argparse
import json
from math import sin,cos,tau,radians
import sys
import bpy
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from corner6 import NORTH,one,sha,save_json

PREFIX='gulou_bld_north_01_towerroof_s_'
HIGH='gulou_bld_north_high_06'
RED=PREFIX+'red'
FIT='Roof | Screen supports'
HARDWARE=('slate','wood','brass','tile','ridge','ivory')
SHIFT=194
PITCH=2.25


def by_name(tower):
    return {o.get('crown_original',o.name):o for o in tower.instance_collection.all_objects}


def transform(depth,degrees,height=0.):
    anchor=Vector((0.,-9.522,27.848))
    return (Matrix.Translation(anchor+Vector((0.,-.001*depth,.001*height)))@
            Matrix.Rotation(radians(degrees),4,'X')@Matrix.Translation(-anchor))


def measure(tower,pitch):
    objects=by_name(tower)
    def field(items):
        triangles=[]
        points=[]
        tags=[]
        for label,ob in items:
            mesh=ob.data
            start=len(points)
            mesh.calc_loop_triangles()
            triangles.extend(tuple(start+i for i in r.vertices) for r in mesh.loop_triangles)
            points.extend(ob.matrix_world@v.co for v in mesh.vertices)
            tags.extend([label]*len(mesh.loop_triangles))
        return BVHTree.FromPolygons(points,triangles,all_triangles=True),tags,np.array(points)[triangles]
    star,_,facets=field([('star',objects[RED])])
    screen,labels,_=field([(k,objects[PREFIX+k]) for k in HARDWARE])
    contact={}
    for mm in (0,24,42,80,95,128,137,150,155,180,SHIFT,212,240):
        # An overhanging foreground element can hide a tip without
        # intersecting its front. Test triangle contact independently.
        t=facets.copy()
        t[:,:,1]-=.001*mm
        body=BVHTree.FromPolygons(t.reshape(-1,3),np.arange(60).reshape(-1,3),all_triangles=True)
        pairs=body.overlap(screen)
        contact[mm]={'front':dict(Counter(labels[j] for i,j in pairs if i<10)),
                     'back':dict(Counter(labels[j] for i,j in pairs if i>=10))}
    print('Triangles touching',contact,flush=True)
    blocked=Counter()
    coverage={}
    forward=Vector((0.,1.,0.))
    q=Vector((0.,-15.,0.))
    along=[]
    minimum=1.e9
    witness=None
    for z in np.arange(26.784,29.161,pitch):
        q.z=float(z)
        for x in np.arange(-1.248,1.25,pitch):
            q.x=float(x)
            t=star.ray_cast(q,forward,6.)[3]
            if t is None:continue
            h=screen.ray_cast(q,forward,6.)
            if h[3] is None:continue
            d=1000*(h[3]-t)
            along.append(d)
            if d<minimum:
                minimum=d;witness=dict(x=q.x,z=q.z,material=labels[h[2]])
            if d<0:
                name=labels[h[2]]
                blocked[name]+=1
                coverage.setdefault(name,[]).append((q.x,q.z,h[0].y,d))
    if len(along)<100:raise ValueError('Not enough shared samples')
    return dict(grid_mm=1000*pitch,common=len(along),blocked=dict(blocked),intersections=contact,
        extents={k:np.percentile(a,[0,100],axis=0).round(4).tolist() for k,a in coverage.items()},
        gap_mm=np.percentile(along,[0,1,50,100]).round(4).tolist(),minimum_at=witness)


def mask(mesh,ob):
    active={i for i,s in enumerate(ob.material_slots) if 'star' in s.material.name}
    group={i for p in mesh.polygons if p.material_index in active for i in p.vertices}
    fixed={i for p in mesh.polygons if p.material_index not in active for i in p.vertices}
    if group&fixed or not group or not fixed:raise ValueError('Folded strips share vertices with ridge')
    return group


def shim(follower,source,mm):
    # Move each part rigidly in the tower frame. Fixings share an object
    # with the trim. Move only components entirely in star slots.
    if source.name not in (RED,HIGH):raise ValueError('Non-star edit')
    mesh=follower.data
    if mesh==source.data:raise ValueError('Make an independent copy first')
    ids=range(12) if source.name==RED else mask(mesh,source)
    f=source.matrix_world.inverted()@transform(mm,PITCH)@source.matrix_world
    for idx in ids:
        mesh.vertices[idx].co=f@mesh.vertices[idx].co
    mesh.update()
    return len(ids)


def difference(tower,reference,mm):
    after=by_name(tower)
    for key in [RED,HIGH]:
        src=reference[key]
        dst=after[key]
        members=set(range(12)) if key==RED else mask(src.data,src)
        delta=transform(mm,PITCH)
        for k,p in enumerate(src.data.vertices):
            exp=src.matrix_world@p.co
            if k in members:exp=delta@exp
            actual=dst.matrix_world@dst.data.vertices[k].co
            if (exp-actual).length>6.e-6:raise ValueError('Unregistered relief')


def surface(objects,selection='full'):
    triangles=[]
    points=[]
    for ob in objects:
        n=len(points)
        points.extend(ob.matrix_world@v.co for v in ob.data.vertices)
        ob.data.calc_loop_triangles()
        if selection=='full':
            triangles.extend(tuple(n+j for j in p.vertices) for p in ob.data.loop_triangles)
        else:
            held=mask(ob.data,ob)
            triangles.extend(tuple(n+j for j in p.vertices) for p in ob.data.loop_triangles
                             if (p.vertices[0] in held)==(selection=='star'))
    return BVHTree.FromPolygons(points,triangles,all_triangles=True)


def trials(tower,pitch=False):
    objects=by_name(tower)
    static={k:surface([objects[PREFIX+k]]) for k in HARDWARE}
    static['rims']=surface([objects[HIGH]],'ridge')
    all_fixed=surface([objects[PREFIX+k] for k in HARDWARE])
    p=[];indices=[]
    for k in (RED,HIGH):
        ob=objects[k]
        base=len(p)
        p.extend(ob.matrix_world@v.co for v in ob.data.vertices)
        moving=mask(ob.data,ob) if k==HIGH else set(range(12))
        ob.data.calc_loop_triangles()
        indices.extend(tuple(base+i for i in tri.vertices)
            for tri in ob.data.loop_triangles if tri.vertices[0] in moving)
    chosen,faces=np.unique(indices,return_inverse=True)
    coords=np.array(p)[chosen]
    faces=faces.reshape(-1,3)
    rows=[]
    vars=([(0,j*.25) for j in range(1,19)] if pitch else
           [(h,0.) for h in (0,4,8,12,16,20,24,28,32,36,40,52,64,80,100,120)])
    for height,angle in vars:
        for depth in (range(144,217,4) if pitch else range(160,253,4)):
            mat=np.array(transform(depth,angle,height))
            pts=coords@mat[:3,:3].T+mat[:3,3]
            tree=BVHTree.FromPolygons(pts,faces,all_triangles=True)
            hits=tree.overlap(all_fixed)
            status=bool(hits) or bool(tree.overlap(static['rims']))
            if not status or depth in (180,192,196,204,216,244):
                detail={k:len(tree.overlap(t)) if status else 0 for k,t in static.items()}
                pairs=[i for i,_ in hits]
                limits=pts[faces[pairs]].reshape(-1,3) if pairs else None
                rows.append(dict(height=height,depth=depth,pitch=angle,count=detail,
                    bounds=[limits.min(0).round(4).tolist(),limits.max(0).round(4).tolist()] if pairs else None))
    return rows


def posts(tower,create):
    objects=by_name(tower)
    a=surface([objects[RED]])
    b=surface([objects[PREFIX+k] for k in HARDWARE])
    hits=a.overlap(b)
    if hits:raise ValueError(('Front or return hits the screen',len(hits)))
    clasp=surface([objects[HIGH]],'star')
    fixed=surface([objects[HIGH]],'ridge')
    if clasp.overlap(b) or a.overlap(fixed) or clasp.overlap(fixed):
        raise ValueError(('Clasp contacts',len(clasp.overlap(b)),len(a.overlap(fixed)),len(clasp.overlap(fixed))))
    # Supports are inferred. Seat each post on the actual backing and
    # use a ray from behind to locate the rear face of the folded sheet.
    points=[];faces=[];records=[]
    for j in range(5):
        x=.469*sin(tau*j/5)
        z=27.848+.469*cos(tau*j/5)
        start=a.ray_cast((x,-8.8,z),(0,-1,0),1.25)[0].y
        end=b.ray_cast((x,-10.3,z),(0,1,0),1.25)[0].y
        if not .037<end-start<.29:raise ValueError(('Seat',j,start,end))
        records.append(dict(x=x,z=z,tip=start,back=end,span_mm=round((end-start)*1000,3)))
        rings=[(start-.006,.012),(start+.001,.014),(start+.004,.015),
               (end-.013,.015),(end-.012,.028),(end-.009,.031),(end+.006,.031)]
        base=len(points)
        for k,(y,r) in enumerate(rings):
            for m in range(16):
                points.append((x+r*cos(tau*m/16),y,z+r*sin(tau*m/16)))
                if k:
                    u=base+(k-1)*16
                    c,d=u+m,u+(m+1)%16
                    faces.append((d,c,c+16,d+16))
        faces.append(tuple(range(base,base+16)))
        faces.append(tuple(reversed(range(len(points)-16,len(points)))))
    if create:
        geo=bpy.data.meshes.new(FIT)
        geo.from_pydata(points,[],faces)
        geo.update()
        mat=bpy.data.materials.new('VI / Roof | Supports')
        mat.use_nodes=True
        mat.diffuse_color=(.051,.034,.031,1.)
        bs=mat.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value=mat.diffuse_color
        bs.inputs['Metallic'].default_value=.638
        bs.inputs['Roughness'].default_value=.487
        geo.materials.append(mat)
        item=bpy.data.objects.new(FIT,geo)
        tower.instance_collection.objects.link(item)
        bpy.context.view_layer.update()
    else:
        item=objects[FIT]
    post=surface([item])
    if (not post.overlap(a) or not post.overlap(b) or len(item.data.vertices)!=len(points)
        or any((item.matrix_world@v.co-Vector(p)).length>3.e-6 for v,p in zip(item.data.vertices,points))):
        raise ValueError('Standoff connection')
    return records


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--mm',type=float,default=3.)
    p.add_argument('--trials',action='store_true')
    p.add_argument('--pitch',action='store_true')
    o=p.parse_args()
    if not 1.<=o.mm<=10.:p.error('Grid pitch in millimetres')
    bpy.ops.wm.open_mainfile(filepath=str(o.file),load_ui=False,use_scripts=False)
    north=one(bpy.context.scene.objects,NORTH)
    if o.trials:result=dict(trials=trials(north,o.pitch))
    else:
        result=measure(north,.001*o.mm)
        print('Clearance',result,flush=True)
    result.update(file=o.file.name,sha256=sha(o.file))
    save_json(o.out,result)
