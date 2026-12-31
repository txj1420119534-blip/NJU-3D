"""Open the entire campus and edit the eight south return parts locally.

The only required neighbour of the new file is the unmodified Suzhou.blend.
Nothing is written into that library. The checker uses the original campus
reader on the composite, including evaluated matrices, UV, lights and path.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent/'exchange'))
import crown_site
from crown_site import MESHES,REPLACED,local,require,read_model
from verify import verify as audit
import blender

BASE='7305a8e3f45d495c6ffc9050f98a3aab5fee8fe430fe61e59858c20abf489472'
TRIAL='bb3c56a7401ee4b59f7953d2f0bea7cea168c7dd8cd5a6837407cfeb8b1c3941'
NAME='Suzhou-Fold.blend'
CAMPUS='Suzhou.blend'
GROUP='01_nanyong'
EDITION='Suzhou · 折檐与宽梯'
DOC="""苏州校区    /    南雍楼    /    整校链接工程

将本文件与本版 Suzhou.blend 放在同一个目录。校区 X 东、Y 北、Z 上，单位米。
启动时选择折檐场景。另一个场景 Suzhou 01 为链接主库原版，供同机位对照。
在 Suzhou · 折檐与宽梯 场景的 01_nanyong 集合，按自定义属性 south_revision 筛选
八个本地网格。可编辑折檐、转角、排字、嵌灯及桥廊。其余建筑从同目录
Suzhou.blend 相对链接，需编辑时另存副本，在副本中按需本地化。
整校相机、光照与 1–6330 帧的原路径保留。影片的独立镜头试验另附。
局部模型以 2023 竣工图像和后续公开资料推定。檐口、板缝、玻璃颜色
与排字高度可修订。此文件不含第三方照片、纹理或可执行脚本。
"""


def source(site,delta):
    record=crown_site.verify(site,delta)
    require(record['trial']==TRIAL and record['finish']['slots']['faces']==102,'finish')
    data,old=local.original(site)
    change,new=read_model(delta)
    parts={p['key']:p for p in change['parts']}
    inventory,combined=crown_site.stream(site,delta)
    layout={p['key']:p for p in data['parts']}
    require(inventory['mesh']==TRIAL and set(parts)==MESHES and
            set(parts)&layout.keys()==REPLACED,'retained parts')
    def get(p):
        k=p['key']
        return new(parts[k]) if k in parts else old(layout[k])
    return dict(data,parts=combined),get,parts,inventory


def library(path):
    require(path.is_file() and not path.is_symlink() and local.sha(path)==BASE,'N8 master')


def build(site,delta,folder,master):
    library(master)
    data,read,changes,inventory=source(site,delta)
    folder.mkdir()
    path=folder/CAMPUS
    os.link(master,path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    temp=bpy.context.scene
    with bpy.data.libraries.load(str(path.resolve()),link=True,relative=False) as (a,b):
        require('Suzhou 01' in a.scenes,'campus scene')
        b.scenes=['Suzhou 01']
    campus=b.scenes[0]
    library_id=campus.library
    require(library_id is not None and len(bpy.data.libraries)==1,'direct campus dependency')
    print('loaded',len(campus.objects),'objects',len(campus.collection.children),'groups',flush=True)
    scene=campus.copy()
    scene.name=EDITION
    # In background bpy 4.5.16 assigning the new active scene to the
    # window does not increment a copied scene's user count. A zero-user
    # scene can vanish on save even when it is active.
    scene.use_fake_user=True
    bpy.context.window.scene=scene
    require(not scene.library and scene.camera==campus.camera and scene.collection!=campus.collection,
            'local scene')
    bpy.data.scenes.remove(temp)
    prev=scene.collection.children[GROUP]
    require(prev.library==library_id and not prev.children,'Nanyong collection')
    keep=bpy.data.collections.new(GROUP)
    scene.collection.children.unlink(prev)
    scene.collection.children.link(keep)
    omitted={changes[k]['asset_id'] for k in REPLACED}
    removed=[]
    for o in prev.objects:
        if o.get('asset_id') in omitted:
            removed.append(o['asset_id'])
        else:
            keep.objects.link(o)
    parent=keep.objects['suzhou_'+GROUP]
    require(set(removed)==omitted and len(removed)==7 and parent.type=='EMPTY','replacement keys')
    known={m.name:m for m in bpy.data.materials if m.library==library_id}
    mats=[known.get('suzhou_mat_'+row[0]+'_01') for row in data['materials']]
    for key,p in changes.items():
        v,f,ma,poses=read(p)
        require(len(poses)==1 and p['group']==GROUP and all(mats[i] for i in np.unique(ma)),key)
        geom=blender.to_mesh(p,v,f,ma,mats)
        o=bpy.data.objects.new(p['asset_id'],geom)
        keep.objects.link(o)
        o.parent=parent
        x,y,z,a,s=blender.local_pose(poses[0],blender.DEFAULT)
        o.location=(x,y,z)
        o.rotation_euler.z=a
        o.scale=(s,s,s)
        o['label']=p['label']
        o['asset_id']=p['asset_id']
        o['lod']=p['lod']
        o['source_index']=0
        o['south_revision']=key
    scene['master_sha256']=BASE
    scene['mesh_sha256']=TRIAL
    scene['finish_sha256']=local.sha(delta/'campus.json')
    scene['triangles']=inventory['placed_triangles']
    notes=bpy.data.texts.new('读我 · 南雍楼修订')
    notes.write(DOC)
    notes.use_fake_user=True
    notes.use_module=False
    bpy.context.view_layer.update()
    require(len(scene.objects)==len(campus.objects)+1,'scene inventory')
    require(scene.users>0 and scene==bpy.context.scene and campus.users>0,'scene retention')
    library_id.filepath='//'+CAMPUS
    bpy.context.preferences.filepaths.save_version=0
    target=folder/NAME
    require(not target.exists() and 'FINISHED' in bpy.ops.wm.save_as_mainfile(
            filepath=str(target.resolve()),compress=True,relative_remap=False),'save')
    library(master)
    print(target.name,target.stat().st_size,local.sha(target),flush=True)


def check(site,delta,folder,out):
    target=folder/NAME
    master=folder/CAMPUS
    library(master)
    initial=local.sha(target)
    data,read,changes,inventory=source(site,delta)
    result=audit(target,None,data,read)
    sc=bpy.context.scene
    require(sc.use_fake_user and len(bpy.data.scenes)==2 and
            bpy.data.scenes['Suzhou 01'].library and
            len(bpy.data.scenes['Suzhou 01'].objects)+1==len(sc.objects),'retained scenes')
    require(sc.name==EDITION and not sc.library and sc['master_sha256']==BASE and
            sc['mesh_sha256']==inventory['mesh'] and sc['finish_sha256']==local.sha(delta/'campus.json')
            and sc.unit_settings.system=='METRIC' and sc.unit_settings.scale_length==1,'edition')
    require(len(bpy.data.libraries)==1 and bpy.data.libraries[0].filepath=='//'+CAMPUS and
            Path(bpy.path.abspath(bpy.data.libraries[0].filepath)).samefile(master),'portability')
    coll=sc.collection.children[GROUP]
    require(not coll.library,'work group')
    objects=[o for o in sc.objects if o.type=='MESH']
    free=[o for o in objects if not o.library]
    require(len(free)==8 and {o.get('south_revision') for o in free}==MESHES and
            all(not o.data.library and o.name in coll.objects and o.parent and
                o.parent.name=='suzhou_'+GROUP for o in free),'local assets')
    graph=bpy.context.evaluated_depsgraph_get()
    require(graph.scene==sc,'dependency graph')
    found=Counter()
    for instance in graph.object_instances:
        item=instance.object.original
        if item.type!='MESH':continue
        require(not item.is_missing and not item.data.is_missing and
                np.max(np.abs(np.asarray(instance.matrix_world)-np.asarray(item.matrix_world)))<2.e-5,
                'graph '+item.name)
        found[item['asset_id']]+=1
    expect={p['asset_id']:p['instances'] for p in data['parts']}
    require(found==expect and sum(found.values())==48704,'evaluated world')
    require((result['instances'],result['meshes'],result['triangles'],result['interior_lights'],
             result['framing']['count'])==(48704,1133,inventory['placed_triangles'],852,1436),
            'whole campus audit')
    result['local_slots']={o['south_revision']:o['asset_id'] for o in free}
    result['component_summary']=sha256(json.dumps(result.pop('local_attributes'),sort_keys=True).encode()).hexdigest()
    result.update(project=initial,master=BASE,trial=TRIAL,library='//'+CAMPUS,scene=sc.name,
                  script=local.sha(Path(__file__)),bytes=target.stat().st_size)
    require(initial==local.sha(target),'changed file')
    library(master)
    local.save(out,result)
    print('verified complete scene',result['instances'],result['max_world_error_bound'],flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['build','check'])
    for name in ('site','delta','folder','other'):parser.add_argument(name,type=Path)
    args=parser.parse_args()
    require(bpy.app.version==(4,5,16),'Blender 4.5.16 LTS')
    (build if args.mode=='build' else check)(args.site,args.delta,args.folder,args.other)
