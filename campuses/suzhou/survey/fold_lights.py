"""Restore the four strips on a copy, leaving the original linked scene intact.

Use with Blender 4.5.16's Python module. No handlers or auto-executing text
blocks. To reverse, use 'day' as the final argument and choose another name.
"""
from argparse import ArgumentParser
from hashlib import file_digest,sha256
from pathlib import Path
import json

import bpy
import numpy as np

DAY='suzhou_mat_alloy_01'
LIT='suzhou_mat_light_01'
PARTS={'field_light':900,'south_trim':18,'ridge_links':728,'ridge_pair':1020}
SCENE='Suzhou · 折檐与宽梯'
MASTER='7305a8e3f45d495c6ffc9050f98a3aab5fee8fe430fe61e59858c20abf489472'


def require(test,reason):
    if not test:raise ValueError(reason)


def digest(path):
    with path.open('rb') as f:return file_digest(f,'sha256').hexdigest()


def open_scene(path):
    require(path.suffix=='.blend' and path.is_file(),'input')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    state=bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    require('FINISHED' in state and len(bpy.data.libraries)==1,'opening')
    library=bpy.data.libraries[0]
    require(library.filepath=='//Suzhou.blend' and
            digest(Path(bpy.path.abspath(library.filepath)))==MASTER,'library binding')
    sc=bpy.context.scene
    require(sc.name==SCENE and not sc.library and sc.use_fake_user and
            sc['master_sha256']==MASTER and len(sc.objects)==51007,'scene')
    return sc


def inspect(scene,label):
    records={}
    switches=[]
    keep={}
    for obj in scene.objects:
        key=obj.get('south_revision')
        if not key:continue
        require(key not in records and not obj.library and not obj.data.library,'local mesh')
        mesh=obj.data
        slot=np.empty(len(mesh.polygons),dtype=np.int32)
        mesh.polygons.foreach_get('material_index',slot)
        names=[m.name for m in mesh.materials]
        require(len(set(names))==len(names) and (slot>=0).all() and slot.max()<len(names),'slots')
        if key in PARTS:
            require(label in names and (LIT if label==DAY else DAY) not in names,'switch '+key)
            j=names.index(label)
            require(int((slot==j).sum())==PARTS[key],'count '+key)
            switches.append((mesh,j))
            names[j]='STRIP'
        if key=='stand_tiles':
            require(int((slot==names.index(LIT)).sum())==372,'tread lamps')
        v=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get('co',v)
        f=np.empty(len(mesh.loops),dtype=np.int32)
        mesh.loops.foreach_get('vertex_index',f)
        h=sha256(v)
        h.update(f)
        h.update(slot)
        h.update(json.dumps(names).encode('ascii'))
        records[key]=h.hexdigest()
        keep[key]=tuple(obj.matrix_world.translation)
    require(len(records)==8 and len(switches)==4,'coverage')
    return dict(geometry=records,xyz=keep),switches


def make(src,dst,mode):
    require(bpy.app.version==(4,5,16),'Blender 4.5.16')
    require(not dst.exists() and not dst.is_symlink() and dst.suffix=='.blend' and
            src.parent.resolve()==dst.parent.resolve(),'save beside source, new name')
    before=digest(src)
    old,new=(DAY,LIT) if mode=='lit' else (LIT,DAY)
    sc=open_scene(src)
    check,items=inspect(sc,old)
    mats={m.name:m for m in bpy.data.materials if m.library}
    for mesh,index in items:mesh.materials[index]=mats[new]
    sc['day_strips']=mode
    require(inspect(sc,new)[0]==check,'in-memory regression')
    bpy.context.preferences.filepaths.save_version=0
    state=bpy.ops.wm.save_as_mainfile(filepath=str(dst.resolve()),compress=True,relative_remap=False)
    require('FINISHED' in state and digest(src)==before,'save')
    sc=open_scene(dst)
    require(sc['day_strips']==mode and inspect(sc,new)[0]==check,'changed after reopening')
    print('reopened',dst.name,digest(dst),sum(PARTS.values()),'faces',mode,flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('src',type=Path)
    cli.add_argument('dst',type=Path)
    cli.add_argument('mode',choices=('day','lit'))
    make(**vars(cli.parse_args()))
