"""Validate the linked collections and render low-cost temporary inspection views."""
from pathlib import Path
import sys
import json
from math import sin,cos

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'landmarks'))
import review

SHOTS={
    'courts':('experiment',(214,-244,158),(63,-3,8),33),
    'court':('experiment',(-24.52,14.76,1.84),(-24.51,-11.43,10.23),18),
    'lab':('experiment',(207,-100,7),(161,-23,8),37),
    'station':('rail',(0,-120,89),(0,0,7.8),28),
    'concourse':('rail',(-49,33,-.29),(-35,11,2.9),24),
    'island':('rail',(-52.5,3.34,9.21),(-23,2.17,10.12),22),
    'road':('rail',(195.,-51.,.14),(127.,-5.,5.17),35),
    'mouth':('under',(30.23,-484.45,-2.66),(48.03,-482.3,-7.74),26),
    'corridor':('under',(85.36,-488.,-7.64),(90.42,-519.,-6.99),23),
}


def verify(sc,data):
    expected={i['collection'] for i in data['index']['groups']} | set(data['index']['absolute'])
    if set(sc.collection.children.keys())!=expected or bpy.data.libraries:
        raise ValueError('Invalid collection names or external references')
    for col in sc.collection.children:
        if col.name in data['index']['absolute'] and col['ground_sha256']!=data['ground_sha256']:
            raise ValueError('Incorrect ground')
    if any(ob.type!='MESH' or ob.parent or min(ob.scale)<=0 for ob in sc.objects):
        raise ValueError('Unexpected object, parent or scale')
    meshes={ob.data for ob in sc.objects}
    for mesh in meshes:
        uv=mesh.uv_layers['UV0']
        for prop,items,size in [('co',mesh.vertices,3),('uv',uv.data,2),('area',mesh.loop_triangles,1)]:
            values=np.empty(size*len(items),'f')
            items.foreach_get(prop,values)
            if not np.isfinite(values).all() or (prop=='area' and values.min()<=0):
                raise ValueError((mesh.name,prop,float(values.min())))
    return dict(objects=len(sc.objects),meshes=len(meshes),vertices=sum(len(m.vertices) for m in meshes),
                triangles=sum(len(m.loop_triangles) for m in meshes),
                expanded=sum(len(o.data.loop_triangles) for o in sc.objects),materials=len(bpy.data.materials))


def walk(sc,data):
    dg=bpy.context.evaluated_depsgraph_get()
    checks=[]
    def probe(a,b,z0,z1,t,offset):
        vec=(Vector(b)-Vector(a))
        p=Vector(a)+t*vec+offset*Vector((-vec.y,vec.x)).normalized()
        h=z0+t*(z1-z0)
        pt=(*p,h+1.36)
        hit,xyz,*_=sc.ray_cast(dg,pt,(0,0,-1),distance=2.63)
        if not hit:
            raise ValueError(('Missing floor',p))
        diff=abs(xyz.z-h)
        clear,top,*_=sc.ray_cast(dg,pt,(0,0,1),distance=2.71)
        clearance=top.z-xyz.z if clear else None
        if (clear and clearance<2.1) or diff>.082:
            raise ValueError(('Obstruction',p,clearance,diff))
        checks.append((diff,clearance))
    for row in data['under']['stairs']:
        a,b=row['axis']
        for sign in (-1,1):
            for j in range(1,51):
                d=j*row['length']/51
                ramp=d-min(1.42,max(0.,d-row['tread']*(row['count']//2)))
                h=row['top']-np.ceil(ramp/row['tread']-1.e-7)*row['riser']
                probe(a,b,h,h,j/51,sign)
    u=data['under']
    for j,(a,b,c) in enumerate(u['branches']):
        floor=u['stairs'][j*2]['bottom']
        for outer in (a,c):
            for k in range(51):
                probe(outer,b,floor,floor,k/50.,.57)
    a,b,c=u['spine']
    z0,z1=u['stairs'][0]['bottom'],u['stairs'][2]['bottom']
    for j in range(201):
        probe(a,c,z0,z1,j/200.,0.)
    return dict(rays=len(checks),min_headroom=min(t for _,t in checks if t),max_height_residual=max(q for q,_ in checks))


def photos(sc,data,dest,width,samples,names):
    eye,key=review.studio(sc)
    plane=bpy.context.object
    sc.render.resolution_x,sc.render.resolution_y=width,round(width*.624)
    sc.cycles.samples=samples
    for shot in names:
        topic,origin,target,lens=SHOTS[shot]
        plane.hide_render=topic=='under'
        plane.location.z=-.012 if topic=='experiment' else -2.97
        row={'experiment':data['index']['groups'][0],'rail':data['rail'],'under':dict(anchor=(0,0),yaw=0)}[topic]
        yaw=row['yaw']
        a,b=row['anchor']
        def pos(x,y,z):
            return Vector((a+x*cos(yaw)-y*sin(yaw),b+x*sin(yaw)+y*cos(yaw),z))
        eye.location=pos(*origin)
        d=pos(*target)-eye.location
        eye.data.lens=lens
        eye.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
        key.rotation_euler=Vector((.44*d.x+.73*d.y,.44*d.y-.73*d.x,-.78*d.length)).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str((dest/(shot+'.png')).resolve())
        sc.view_settings.exposure=1.17 if shot in ('island','mouth','corridor','court') else .03
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    src,stage,dest=map(Path,sys.argv[1:4])
    data=json.loads(stage.read_text(encoding='utf8'))
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),use_scripts=False,load_ui=False)
    sc=bpy.context.scene
    audit=verify(sc,data)
    print(audit,flush=True)
    audit.update(pedestrian=walk(sc,data),rail=data['rail']['report'])
    print(audit['pedestrian'],flush=True)
    dest.mkdir(exist_ok=False,parents=True)
    with (dest/'audit.json').open('x') as f:
        json.dump(audit,f,indent=2)
    if len(sys.argv)>4:
        w,s,*names=sys.argv[4:]
        photos(sc,data,dest,int(w),int(s),names or SHOTS)
