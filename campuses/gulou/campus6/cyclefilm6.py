"""Reopen an unpacked Gulou VI film package and expose actual Cycles proofs.

Use the Blender 4.5 LTS Python environment. No changes are saved to the
linked files. Test the package in a new directory away from the build roots.
"""
import argparse
import hashlib
import json
import resource
import time
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector


def sha(path):
    with path.open('rb') as stream:
        h=hashlib.sha256()
        for piece in iter(lambda:stream.read(1<<20),b''):h.update(piece)
    return h.hexdigest()


def package(base):
    root=base.resolve()
    paths={}
    for record in (root/'SHA256SUMS.txt').read_text('utf8').splitlines():
        value,name=record.split('  ',1)
        file=(root/name).resolve()
        if (file in paths or not file.is_relative_to(root) or not file.is_file()
                or sha(file)!=value):raise ValueError(('Bad archive entry',name))
        paths[file]=value
    sources={p for p in paths if p.suffix=='.blend'}
    entry=root/'Gulou-Film.blend'
    if entry not in sources or len(sources)!=12:raise ValueError('Library count')
    edit=json.loads((root/'数据/edit.json').read_text('utf8'))
    lines=(root/'数据/camera.txt').read_text().strip().splitlines()
    if paths[root/'数据/camera.txt']!=edit['hash'] or edit['frames']!=len(lines):
        raise ValueError('Exposure sheet')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=str(entry),load_ui=True,use_scripts=False)
    scene=bpy.context.scene
    if (scene.get('timeline_sha256')!=edit['hash'] or len(scene.timeline_markers)!=52
            or scene.render.engine!='CYCLES'):raise ValueError('Film timeline')
    libraries={Path(lib.filepath_from_user()).resolve() if hasattr(lib,'filepath_from_user')
               else Path(bpy.path.abspath(lib.filepath,library=lib.parent)).resolve()
               for lib in bpy.data.libraries}
    if libraries!=sources-{entry}:raise ValueError(('Relocation',libraries^(sources-{entry})))
    files=[im for im in bpy.data.images if im.source=='FILE']
    if not files or not all(img.packed_file for img in files):raise ValueError('Texture pack')
    print('Local package',len(sources),'Blender files',len(files),'packed images',flush=True)
    return scene,edit,lines,dict(file=entry.name,sha256=paths[entry],checksums=len(paths),
                     packed=len(files),libraries=sorted(p.name for p in libraries),
                     blender=bpy.app.version_string,poses=edit['hash'],timeline=scene.name,
                     engine=scene.render.engine,objects=len(scene.objects))


@contextmanager
def shared_pose(scene,enabled):
    """Keep one Cycles mesh per animated tree prototype in a still exposure.

    Shape keys can cause a render engine to expand every tree instance at
    sync. Prove that their evaluated positions are identical at THIS frame.
    Replace only the repeated, identically deformed trees in memory. Restore
    their original keys and animation before evaluating another frame.
    """
    if not enabled:
        yield {}
        return
    if scene.render.use_motion_blur:
        raise ValueError('Do not freeze deformation across multiple shutter times')
    trees=defaultdict(list)
    for ob in scene.objects:
        if ob.type=='MESH' and ob.data.shape_keys and not ob.modifiers:
            trees[ob.data].append(ob)
    dg=bpy.context.evaluated_depsgraph_get()
    fresh=[]
    saved=[]
    info=dict(nodes=0,prototypes=0,vertices=0,verified_positions=0)
    try:
        for m,objects in trees.items():
            if len(objects)<2:continue
            if not all(o.name.startswith('gulou_veg_') for o in objects):
                raise ValueError(('Unexpected animated surface',m.name))
            v=objects[0].evaluated_get(dg)
            # Object modifiers are excluded. Material overrides and all
            # placements remain on the original objects.
            data=bpy.data.meshes.new_from_object(v,preserve_all_data_layers=True,depsgraph=dg)
            if (data.shape_keys or len(data.vertices)!=len(m.vertices)
                    or len(data.polygons)!=len(m.polygons) or list(m.materials)!=list(data.materials)):
                raise ValueError(('Shape bake',m.name))
            xyz=np.empty(3*len(m.vertices),'f')
            data.vertices.foreach_get('co',xyz)
            probe=np.empty_like(xyz)
            for tree in objects:
                loaded=tree.evaluated_get(dg).data
                loaded.vertices.foreach_get('co',probe)
                if not np.array_equal(xyz,probe):raise ValueError(('Individual pose',tree.name))
            fresh.append((objects,m,data))
            info['nodes']+=len(objects)
            info['prototypes']+=1
            info['vertices']+=len(m.vertices)
            info['verified_positions']+=len(objects)*len(m.vertices)
        if not fresh:raise ValueError('No shared trees')
        print('Matched animated meshes',info,flush=True)
        for objects,m,data in fresh:
            for ob in objects:
                ob.data=data
                saved.append((ob,m))
        bpy.context.view_layer.update()
        yield info
    finally:
        for ob,m in saved:ob.data=m
        bpy.context.view_layer.update()
        for _,_,data in fresh:
            if not data.users:bpy.data.meshes.remove(data)


def shot(scene,edit,lines,n,out,shared=False):
    row=[float(x) for x in lines[n-1].split()]
    label=edit['shots'][int(row[-1])]
    scene.frame_set(n)
    camera=scene.camera
    if camera.name!=f"G06_{1+int(row[-1]):02d}_{label['name']}":raise ValueError('Camera binding')
    p=camera.matrix_world.translation
    if (p-Vector(row[:3])).length>.0001:raise ValueError('Camera moved')
    path=out/f'B{n:04d}-{label["name"]}.png'
    if path.exists():raise FileExistsError(path)
    scene.render.filepath=str(path)
    before=time.monotonic()
    with shared_pose(scene,shared) as trees:
        status=bpy.ops.render.render(write_still=True,scene=scene.name)
    if status!={'FINISHED'} or not path.is_file():raise ValueError('Cycles render failed')
    record=dict(frame=n,camera=camera.name,lens=camera.data.lens,file=path.name,
                  sha256=sha(path),bytes=path.stat().st_size,
                  peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  seconds=round(time.monotonic()-before,3),shared_pose=trees)
    print(record,flush=True)
    return record


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('unpacked',type=Path)
    parser.add_argument('proofs',type=Path)
    parser.add_argument('frames',type=int,nargs='+')
    parser.add_argument('--samples',type=int,default=4)
    parser.add_argument('--width',type=int,default=768)
    parser.add_argument('--threads',type=int,default=2)
    parser.add_argument('--reuse',action='store_true',help='retain BVH between frames')
    parser.add_argument('--shared-pose',action='store_true',help='share identical evaluated shape keys within each still')
    a=parser.parse_args()
    if a.width%64 or min(a.width,a.samples,a.threads)<1:raise ValueError('64:27 frame or threads')
    if a.proofs.exists():raise FileExistsError(a.proofs)
    scene,edit,lines,report=package(a.unpacked)
    if any(n<1 or n>len(lines) for n in a.frames) or len(set(a.frames))!=len(a.frames):
        raise ValueError('Frame range')
    scene.render.resolution_x=a.width
    scene.render.resolution_y=a.width*27//64
    scene.render.resolution_percentage=100
    scene.render.threads_mode='FIXED'
    scene.render.threads=a.threads
    scene.render.use_persistent_data=a.reuse
    scene.cycles.device='CPU'
    scene.cycles.samples=a.samples
    report.update(width=a.width,height=scene.render.resolution_y,threads=a.threads,
                  samples=a.samples,denoise=scene.cycles.use_denoising,reuse=a.reuse,renders=[])
    a.proofs.mkdir(parents=True,exist_ok=False)
    for n in a.frames:
        record=shot(scene,edit,lines,n,a.proofs.resolve(),a.shared_pose)
        report['renders'].append(record)
        with (a.proofs/f'B{n:04d}.json').open('x') as fp:json.dump(record,fp,indent=2)
    with (a.proofs/'cycles.json').open('x') as fp:json.dump(report,fp,indent=2,ensure_ascii=False)
