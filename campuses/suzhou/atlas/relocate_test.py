"""Minimal isolated Blender test for picking, diagonal transfer and editing.

Run via .venv-bpy/bin/python -I relocate_test.py NEW_OUTPUT_DIRECTORY.
Creates only a synthetic project, with no user scene or external references.
"""
from hashlib import sha256
from pathlib import Path
import base64
import json
import math
import sys
import zlib

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from relocate import Surface,main,digest,load,check_doc,objects,check


def warped_leaf(scene):
    # The measured case at GroveA16. A-C and B-D give materially different
    # results even though the vertices survive the round trip bit for bit.
    xyz=[(-41.93720, -65.86542, .110000),(-41.96638, -65.86811, .427829),
         (-41.98470, -65.92016, .555139),(-41.93575, -65.89469, .428274)]
    mesh=bpy.data.meshes.new('leaf')
    mesh.from_pydata(xyz+[(1.,0.,0.),(2.,0.,0.),(1.,1.,1.)],[],[(4,5,6),(0,1,2,3)])
    mesh.update()
    ob=bpy.data.objects.new('GroveA16',mesh)
    ob.rotation_euler.z=.5558425256092824
    scene.collection.objects.link(ob)
    graph=bpy.context.evaluated_depsgraph_get()
    pt=[-.880153,-78.136921,.48903]
    paired=Surface(ob,graph,ordered=True)
    ac,i,e,bd,gap,split=paired.pair(ob.matrix_world,pt,.003)
    check(i==1 and e<.00002 and .0127<gap<.0129 and .0127<split<.0129,(i,e,gap,split))
    real,face,d=Surface(ob,graph).nearest(ob.matrix_world,pt,.02)
    check(face==i and math.dist(real,bd)<1.e-8 and abs(gap-d)<1.e-8,'native split')
    try:paired.pair(ob.matrix_world,pt,.000000001)
    except ValueError:pass
    else:raise ValueError('failed to reject displacement')
    print('diagonal test',i,e,gap,split)
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.meshes.remove(mesh)


def synthetic(root):
    root.mkdir()
    folder=root/'proof'/'measures'
    folder.mkdir(parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    warped_leaf(scene)
    cam=bpy.data.objects.new('TEST',bpy.data.cameras.new('TEST'))
    cam.location.z=10
    cam.data.lens=36
    cam.data.sensor_fit='HORIZONTAL'
    cam.data.shift_x=-.05
    cam.data.shift_y=.04
    scene.collection.objects.link(cam)
    scene.camera=cam
    asset='suzhou_bld_sample_plane_01'
    key='sample_plane'
    h,w=52,64
    def xyz(x,y):return ((x+.5-w*.55)*10/w,(h*.5+.04*w-y-.5)*10/w,0)
    mesh=bpy.data.meshes.new('synthetic')
    mesh.from_pydata([(-1.4,-1,0),(1.4,-1,0),(1.4,1,0),(-1.4,1,0)],[],[(0,1,2,3)])
    mesh.update()
    for i,x in enumerate([16,46]):
        ob=bpy.data.objects.new('sample_'+str(i),mesh)
        ob.location=xyz(x,22)
        ob.scale=(.93+i*.07,)*3
        ob.rotation_euler.z=-.18+i*.62
        ob['asset_id']=asset
        ob['source_index']=i
        scene.collection.objects.link(ob)
    project=root/'small.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(project.resolve()),compress=True)
    points=[]
    proof=[]
    raw=np.zeros((4,h,w),dtype='<u2')
    for i,x in enumerate([16,46]):
        for j in range(x-3,x+4):
            for y in range(20,25):
                raw[0,y,j]=i+1
                raw[1,y,j]=1
                proof.append(dict(x=j,y=y,pass_id=0,placement=i+1,key=key,source_index=i,
                                  position=xyz(j,y)))
        u=x-2+i*3
        v=21+i
        points.append(dict(mark='AB'[i],pixel=[u,v],key=key,label='test',asset_id=asset,
                           source_index=i,placement=i+1,assets=[],xyz_m=xyz(u,v),forward_m=10.,
                           pixel_m=10./w,layered=False))
    diff=raw.copy()
    diff[:,:,1:]-=raw[:,:,:-1]
    z=zlib.compress(diff.view('u1').reshape(4,-1,2).transpose(0,2,1).tobytes())
    witness=folder/'TEST.json'
    witness.write_text(json.dumps(proof))
    (root/'index.html').write_bytes(b'<script type="application/octet-stream" id="depth-TEST">'+
                                    base64.b64encode(z)+b'</script>')
    meta=dict(base_m=10.,step=.0001,bytes=len(z),width=w,height=h,witnesses=digest(witness),
              matches=len(proof),sha256=sha256(z).hexdigest(),
              basis=[[0,0,10],[(.5-.55*w)/w,(h*.5+.04*w-.5)/w,-1],[1/w,0,0],[0,-1/w,0]])
    index=dict(project=digest(project),model='test',scene='testscene',
               parts=[dict(key=key,count=2,first=1,owners=[],label='test')],frames=dict(TEST=meta))
    (folder/'index.json').write_text(json.dumps(index))
    a,b=[v['xyz_m'] for v in points]
    p=dict(schema='SZ01-surface-points/1',camera='TEST',through=False,points=points,
           size=[w,h],mesh_sha256='test',scene_sha256='testscene',lookup_sha256=meta['sha256'],
           delta=dict(distance_m=math.dist(a,b),horizontal_m=math.dist(a[:2],b[:2]),
                      xyz_m=[y-x for x,y in zip(a,b)]))
    sample=root/'sample.json'
    sample.write_text(json.dumps(p))
    args=sys.argv
    try:
        sys.argv=['test',str(project),str(folder),str(sample),'--audit',
                  '--save',str(root/'pair.blend'),'--report',str(root/'check.json')]
        main()
    finally:
        sys.argv=args
    result=load(root/'check.json')
    check(result['audit']['samples']==70 and result['audit']['native_over_limit']==0,'coverage')
    bpy.ops.wm.open_mainfile(filepath=str(project.resolve()),load_ui=False,use_scripts=False)
    table=objects(index)
    graph=bpy.context.evaluated_depsgraph_get()
    doc=load(sample)
    bounds=[math.dist(row['xyz_m'],meta['basis'][0])*math.expm1(meta['step']*.5+1.e-12)
            for row in doc['points']]
    correct=dict(method='SZ01-log-depth/1',points_m=bounds,distance_m=sum(bounds))
    doc['quantisation']=correct
    check_doc(doc,index,folder,table,graph)
    for k,value in [('method','other'),('points_m',[]),('points_m',[0.,0.]),
                    ('points_m',[math.nan,bounds[1]]),('distance_m',0.)]:
        doc['quantisation']={**correct,k:value}
        try:check_doc(doc,index,folder,table,graph)
        except ValueError:print('rejected quantisation',k)
        else:raise ValueError('accepted quantisation '+k)
    for k,value in [('pixel',[14,19]),('asset_id','bad'),('placement',2),('xyz_m',[0,0,0]),
                    ('source_index',1),('forward_m',1.)]:
        doc=load(sample)
        doc['points'][0][k]=value
        try:check_doc(doc,index,folder,table,graph)
        except (ValueError,KeyError):print('rejected',k)
        else:raise ValueError('accepted '+k)
    print('reopened synthetic project, markers and linked edges')


if __name__=='__main__':
    check(bpy.app.background and len(sys.argv)==2,'use a background interpreter and a new path')
    synthetic(Path(sys.argv[1]))
