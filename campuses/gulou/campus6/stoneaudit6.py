"""Validate the editable V cuts against the local survey and the Blender die.

The control is the centre of the original 614 x 244 mm slate slab behind
the date. This verifies registration to the previous model only. Inspect
the actual oriented triangles instead of relying only on Euler counts.
"""
import json
import argparse
import hashlib
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inscribe6
from geometry6 import Stage
from stoneplate6 import survey,sha,save_json


def control(root,src):
    stage=Stage(src)
    name='gulou_bld_north_01_south_slate'
    i,=[i for i,v in enumerate(stage.objects) if v[:2]==['gulou_bld_north_02',name]]
    pts,tri,indices=stage.geo[stage.ids[i]]
    a=stage.instances[i]
    if len(pts)!=8 or len(tri)!=12:raise ValueError(name)
    world=pts@a[:,:3].T+a[:,3]
    local=world@a[:,:3]
    size=np.ptp(local,axis=0)
    if np.max(abs(size-[.614,.006,.244]))>.000008:raise ValueError('Control dimensions')
    anchor=Vector((inscribe6.W*.5-.274,.222-.199,0.))
    original=world.mean(axis=0)
    placed=root.matrix_world@anchor
    error=float(np.linalg.norm(np.array(placed)-original))
    if error>1.e-5:raise ValueError(('Anchor shift',error))
    return dict(control=name,original=original.tolist(),registered=list(placed),difference_m=error,
                dimensions_m=size.tolist(),terminus='Centre of old slate, model to model',
                survey_parts=sha(src/'survey.parts.json'))


def solid(mesh):
    mesh.calc_loop_triangles()
    pr=np.zeros(len(mesh.vertices)*3,dtype='f')
    mesh.vertices.foreach_get('co',pr)
    p=pr.reshape((-1,3)).astype(float)
    it=np.zeros(len(mesh.loop_triangles)*3,dtype='i')
    mesh.loop_triangles.foreach_get('vertices',it)
    t=it.reshape((-1,3))
    limit=len(p)
    lo=1.e+9
    volume=0.
    for start in range(0,len(t),8192):
        a,b,c=(p[d] for d in t[start:start+8192].T)
        n=np.cross(b-a,c-a)
        lo=min(lo,float(np.sqrt((n*n).sum(axis=1)).min()))
        volume+=float((a*n).sum()/6)
    if not volume>1.e-8 or lo<1.e-13:raise ValueError((mesh.name,'area / volume',lo,volume))
    # Directed pairs. Each undirected edge must occur twice, in opposition.
    j=t[:,[1,2,0]].ravel()
    code=it.astype(np.int64)*limit+j
    code.sort()
    if np.any(np.diff(code)==0):raise ValueError('Duplicated directed edge: '+mesh.name)
    opposite=j.astype(np.int64)*limit+it
    opposite.sort()
    if not np.array_equal(code,opposite):raise ValueError('Open rim: '+mesh.name)
    return dict(mesh=mesh.name,vertices=limit,triangles=len(t),volume_m3=volume,
                area_min_m2=lo*.5,coordinates=hashlib.sha256(pr).hexdigest())


def read(o):
    data=json.loads(o.blend.with_suffix('.stone.json').read_bytes())
    if sha(o.blend)!=data['sha256']:raise ValueError('Different file')
    bpy.ops.wm.open_mainfile(filepath=str(o.blend),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    q=survey(sc)
    if any(data[k]!=v for k,v in q.items()):raise ValueError('Unexpected rig')
    plaque=sc.objects['North · 1919']
    out=control(plaque.parent,o.survey)
    result=[]
    for ob in sorted(sc.objects,key=lambda x:x.name):
        if ob.type=='MESH' and ob.data.name.startswith(('North | ','Ashlar | ','Ivy | ')):
            result.append(solid(ob.data))
    print('Verified',out['control'],out['difference_m'],len(result),'closed components')
    out.update(solids=result,scene=sha(o.blend))
    if o.out.exists():
        if json.loads(o.out.read_bytes())!=out:raise ValueError('Results do not match')
    else:save_json(o.out,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('blend','survey','out'):p.add_argument(name,type=lambda s:Path(s).resolve())
    read(p.parse_args())
