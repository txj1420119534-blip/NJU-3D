"""Build an editable survey scene that links the immutable N8 master once."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from author import model,verify,check,check_finish,PICK,NOTICE,save,read,digest,bpy,blender,finishes

BASE='7305a8e3f45d495c6ffc9050f98a3aab5fee8fe430fe61e59858c20abf489472'
TARGET='Suzhou-Edition.blend'
SCENE='苏州校区 · 整校增订'
GROUPS=('01_nanyong','05_housing','06_sport','07_landscape_assets')
GUIDE="""南京大学苏州校区    /    第一轮整校增订

把 Suzhou-Edition.blend 与指定版本的 Suzhou.blend 放在同一个目录。
打开前者，当前场景为「苏州校区 · 整校增订」。另一个场景是链接的 N8 底模。
两者共用原点、相机和光照。X 向东，Y 向北，Z 向上，米制。北门门槛为本地零高。
01_nanyong、05_housing、06_sport、07_landscape_assets 中带 survey_key 属性的是
本地修订的 67 个原型及其放置。按名称筛选对象，进入编辑模式即可修改共享网格。
改动一个实例的共享网格会影响其余实例。仅改单个实例时请先复制其网格数据。
未变建筑链接自同目录的底模。请在另存副本中按需本地化，或从源码生成独立整校。
航拍、建筑照片及图纸只用于位置与尺寸估计。背面、室内与绿化均可修订。
时间轴 1–6330 帧保留整校相机路线。单独拍摄的南雍楼短片另见说明。
不能把同一楼栋的独立工程叠入本场景。不要运行来源不明的脚本。

"""


def master(path):
    check(path.is_file() and not path.is_symlink() and digest(path)==BASE,
          'expected the issued N8 Suzhou.blend')


def populate(scene,base,source,streams,changes):
    initial={p['key']:p for p in read(base/'campus.json')['parts']}
    old=Counter({p['asset_id']:p['instances'] for k,p in initial.items() if k in changes})
    check(len(old)==61 and sum(old.values())==5352 and 'west_veil' in changes,'replaced inventory')
    require_groups={p['group'] for p in changes.values()}
    check(set(GROUPS)==require_groups,'active groups')
    # A shallow collection copy preserves the surviving instances, lights,
    # visibility and library parents. Unlink the previous version of every
    # edited prototype, including all its placements.
    folders={}
    parents={}
    omitted=Counter()
    for name in GROUPS:
        prev=scene.collection.children[name]
        check(prev.library and not prev.children,'flat master group '+name)
        folder=prev.copy()
        check(not folder.library,'local collection '+name)
        folder.name=name
        check(folder.name==name,'collection name '+name)
        for obj in list(folder.objects):
            aid=obj.get('asset_id')
            if aid in old:
                check(obj.type=='MESH' and obj.library==prev.library,'expected library mesh')
                omitted[aid]+=1
                folder.objects.unlink(obj)
        folders[name]=folder
        parents[name]=folder.objects['suzhou_'+name]
        check(parents[name].type=='EMPTY' and parents[name].library==prev.library,'root')
        scene.collection.children.unlink(prev)
    check(omitted==old,'unlinked inventory')
    prior={m.name:m for m in bpy.data.materials if m.library}
    slots=[prior.get('suzhou_mat_'+row[0]+'_01') for row in source['materials']]
    created=0
    for p in source['parts']:
        key=p['key']
        if key not in changes:continue
        v,f,m,t=streams(p)
        for i in np.unique(m):
            if slots[i] is None:slots[i]=blender.shade(source['materials'][i])
        mesh=blender.to_mesh(p,v,f,m,slots)
        mesh['survey_key']=key
        group=p['group']
        for j,pose in enumerate(t):
            name=p['asset_id']+(f'_{j+1:04}' if len(t)>1 else '')
            obj=bpy.data.objects.new(name,mesh)
            obj.parent=parents[group]
            x,y,z,a,s=blender.local_pose(pose,blender.DEFAULT)
            obj.location=(x,y,z)
            obj.rotation_euler.z=a
            obj.scale=(s,s,s)
            obj['label']=p['label']
            obj['asset_id']=p['asset_id']
            obj['lod']=p['lod']
            obj['source_index']=j
            obj['survey_key']=key
            folders[group].objects.link(obj)
            created+=1
    check(created==5337,'local placements')
    for name in GROUPS:scene.collection.children.link(folders[name])
    return created


def setup(site,delta,folder,original):
    master(original)
    with model(site,delta) as (source,streams,changes,receipt):
        folder.mkdir()
        lib=folder/PICK
        os.link(original,lib)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        empty=bpy.context.scene
        with bpy.data.libraries.load(str(lib.resolve()),link=True,relative=False) as (a,b):
            check('Suzhou 01' in a.scenes,'campus name')
            b.scenes=['Suzhou 01']
        base=b.scenes[0]
        check(base.library and len(bpy.data.libraries)==1,'single library')
        scene=base.copy()
        scene.name=SCENE
        scene.use_fake_user=True
        bpy.context.window.scene=scene
        check(scene.collection!=base.collection and not scene.library,'local scene')
        bpy.data.scenes.remove(empty)
        print('loaded',len(base.objects),'objects',flush=True)
        count=populate(scene,site,source,streams,changes)
        scene['master_sha256']=BASE
        scene['mesh_sha256']=receipt['mesh']
        scene['survey_sha256']=receipt['exchange']
        scene['scene_sha256']=receipt['scene']
        scene['triangles']=receipt['summary']['triangles']
        doc=bpy.data.texts.new('读我 · 苏州整校增订')
        doc.write(GUIDE+NOTICE.read_text())
        doc.use_fake_user=True
        doc.use_module=False
        # Match the standalone compiler's long-distance viewport. On a
        # default startup file the west campus would otherwise be clipped.
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':
                    space=area.spaces.active
                    space.clip_start=.088
                    space.clip_end=28600
                    space.overlay.show_extras=False
                    space.shading.color_type='MATERIAL'
                    space.region_3d.view_distance=945
                    space.region_3d.view_location=(-216,-182,6)
        bpy.context.view_layer.update()
        check(len(scene.objects)+15==len(base.objects) and scene.camera==base.camera and
              scene.users>0 and base.users>0 and scene==bpy.context.scene,'both scenes')
        review=check_finish(scene,False)
        check(set(review['coatings'])==finishes.PANES.keys(),'all coatings')
        base.library.filepath='//'+PICK
        bpy.context.preferences.filepaths.save_version=0
        target=folder/TARGET
        check(not target.exists() and 'FINISHED' in bpy.ops.wm.save_as_mainfile(
              filepath=str(target.resolve()),compress=True,relative_remap=False),'save')
        master(original)
        report=dict(blender=bpy.app.version_string,inventory=receipt,changed=count,library=BASE,
                    project=digest(target),bytes=target.stat().st_size,materials=review,
                    sources={Path(p).name:digest(Path(p)) for p in
                             (__file__,blender.__file__,finishes.__file__)})
        save(folder/'library.json',report)
        print('saved',target.name,report['bytes'],report['project'],flush=True)

def reopen(site,delta,folder,out):
    lib=folder/PICK
    path=folder/TARGET
    master(lib)
    doc=read(folder/'library.json')
    check(doc['project']==digest(path) and doc['library']==BASE,'project identity')
    with model(site,delta) as (data,streams,changes,receipt):
        check(doc['inventory']==receipt,'edition selected')
        stats=verify.verify(path,None,data,streams)
        scene=bpy.context.scene
        other=bpy.data.scenes['Suzhou 01']
        libraries=bpy.data.libraries
        check(scene.name==SCENE and not scene.library and scene.use_fake_user and
              len(libraries)==1 and libraries[0].filepath=='//'+PICK and
              Path(bpy.path.abspath(libraries[0].filepath)).samefile(lib) and
              len(bpy.data.scenes)==2 and other.library==libraries[0] and
              len(other.objects)==len(scene.objects)+15,'linked comparison')
        check(check_finish(scene,False)==doc['materials'],'finishes')
        check(scene['mesh_sha256']==receipt['mesh'] and scene['scene_sha256']==receipt['scene']
              and scene['survey_sha256']==receipt['exchange'] and scene['master_sha256']==BASE,
              'source identity')
        check(all(not scene.collection.children[k].library for k in GROUPS),'editable groups')
        graph=bpy.context.evaluated_depsgraph_get()
        check(graph.scene==scene,'active graph')
        placements=Counter()
        local=Counter()
        for item in graph.object_instances:
            obj=item.object.original
            if obj.type!='MESH':continue
            check(not obj.is_missing and not obj.data.is_missing and
                  np.max(np.abs(np.asarray(item.matrix_world)-np.asarray(obj.matrix_world)))<1.e-6,
                  'evaluated placement')
            aid=obj['asset_id']
            placements[aid]+=1
            if obj.library:
                check(obj.library==libraries[0] and obj.data.library==libraries[0],
                      'wrong library')
            else:
                key=obj['survey_key']
                row=changes[key]
                check(not obj.data.library and obj.data['survey_key']==key and aid==row['asset_id']
                      and obj.parent.name=='suzhou_'+row['group'] and
                      len(obj.users_collection)==1 and obj.users_collection[0].name==row['group'],
                      'editable component '+key)
                local[key]+=1
        check(placements==Counter({p['asset_id']:p['instances'] for p in data['parts']}) and
              local==Counter({k:p['instances'] for k,p in changes.items()}) and
              sum(local.values())==doc['changed']==5337,'evaluated inventory')
        # The editable attribute table includes one entry per shared mesh.
        attributes=stats.pop('local_attributes')
        check(len(attributes)==stats['meshes']==1138 and stats['instances']==48688 and
              stats['triangles']==receipt['summary']['triangles'] and
              stats['motion']['frames']==6330 and stats['framing']['count']==1436 and
              stats['interior_lights']==852,'whole campus audit')
        stats.update(project=doc['project'],source=doc['inventory'],scene=SCENE,library=BASE,
                     components=local,attributes=sha256(
                         json.dumps(attributes,sort_keys=True).encode()).hexdigest(),
                     script=digest(Path(__file__)),reader=digest(Path(verify.__file__)))
    master(lib)
    check(doc['project']==digest(path),'asset changed during inspection')
    save(out,stats)
    check(read(out)==json.loads(json.dumps(stats)),'audit')
    print('verified',stats['instances'],stats['triangles'],stats['max_world_error_bound'],flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    for mode,last in [('setup','original'),('reopen','out')]:
        s=sub.add_parser(mode)
        for key in ('site','delta','folder',last):s.add_argument(key,type=Path)
    args=vars(cli.parse_args())
    (setup if args.pop('mode')=='setup' else reopen)(**args)
