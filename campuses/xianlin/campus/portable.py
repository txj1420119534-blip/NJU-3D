"""Rebase a reviewed Xianlin campus into a self-contained Blender project.

Run under the Blender Python environment. A new main file and copies of the
six library files go into a previously nonexistent directory. Never rewrite
or pack a source library in place. Keep packed HDR/texture names portable.
"""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import timeline


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def clone(path,copy):
    if not path.is_file() or copy.exists() or copy.is_symlink():
        raise ValueError('Expected a regular source and fresh destination')
    shutil.copyfile(path,copy)
    h=sha(path)
    if sha(copy)!=h:
        raise ValueError('Copy verification failure')
    return dict(bytes=copy.stat().st_size,sha256=h)


def plain_path(image):
    # Packed image records may still display a reference string in Blender.
    # A relative unpack target also avoids exposing the build machine path.
    return '//Textures/'+Path(image.filepath.replace('\\','/')).name


def isolate(scene,root):
    group=root/'Libraries'
    group.mkdir()
    links={}
    records={}
    for lib in bpy.data.libraries:
        if lib.parent or lib.is_missing or lib.packed_file:
            raise ValueError('Expected separate first-level library '+lib.name)
        src=Path(bpy.path.abspath(lib.filepath)).resolve(strict=True)
        if not src.is_file() or src.suffix!='.blend':
            raise ValueError('Unexpected project link')
        name=src.name
        if name in records:
            raise ValueError('Two libraries have the same name '+name)
        dst=group/name
        records[name]=clone(src,dst)
        links[lib]='//'+dst.relative_to(root).as_posix()
    if len(records)!=6:
        raise ValueError('Expected six district archives including Du Xia')
    textures=0
    for image in bpy.data.images:
        if image.source in ('GENERATED','VIEWER'):
            continue
        if image.source!='FILE':
            raise ValueError('Separate image sequences require a media archive')
        if image.library:
            if not image.packed_file:
                raise ValueError('Unpacked image belongs to library '+image.name)
            continue
        if not image.packed_file:
            # Only pack credited maps which the user has already loaded.
            image.pack()
        if not image.packed_file:
            raise RuntimeError('Missing texture '+image.name)
        target=plain_path(image)
        image.filepath_raw=target
        for pack in image.packed_files:
            if not pack.is_property_readonly('filepath'):
                pack.filepath=target
        textures+=1
    for font in bpy.data.fonts:
        if font.filepath and font.filepath!='<builtin>' and not font.packed_file:
            raise ValueError('External typeface '+font.name)
    for lib,path in links.items():
        lib.filepath=path
    scene.render.filepath='//renders/frame_'
    scene.render.image_settings.file_format='PNG'
    scene.render.resolution_x=1920
    scene.render.resolution_y=1080
    scene.render.resolution_percentage=100
    scene.render.fps=24
    scene.cycles.device='CPU'
    scene.cycles.samples=64
    scene.cycles.use_denoising=True
    return dict(links=records,packed_images=textures)


def layout(scene):
    # In a multi-million triangle scene do not open in rendered mode by
    # default. Preserve a clean camera frame in solid shading.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.clip_end=18400
                view.clip_start=.033
                view.shading.type='SOLID'
                view.shading.light='STUDIO'
                view.shading.color_type='MATERIAL'
                view.overlay.show_overlays=False
                if view.region_3d:
                    view.region_3d.view_perspective='CAMERA'
                    view.region_3d.view_camera_zoom=4.
            if area.type=='TEXT_EDITOR' and 'Xianlin · 阅读说明' in bpy.data.texts:
                area.spaces.active.text=bpy.data.texts['Xianlin · 阅读说明']
    if scene.camera:
        scene.camera.data.passepartout_alpha=.96


def identify(root):
    row=[]
    for lib in bpy.data.libraries:
        p=Path(bpy.path.abspath(lib.filepath)).resolve()
        if not lib.filepath.startswith('//') or not p.is_relative_to(root) or not p.is_file() or lib.is_missing:
            raise ValueError('Nonportable link '+lib.name)
        row.append(p.name)
    if len(row)!=6 or len(set(row))!=6:
        raise ValueError('District names changed')
    if any(im.source not in ('GENERATED','VIEWER') and not im.packed_file for im in bpy.data.images):
        raise ValueError('An image was unpacked')


def make(a):
    root=a.folder.resolve()
    root.mkdir(parents=True,exist_ok=False)
    main=root/'Xianlin.blend'
    bpy.ops.wm.open_mainfile(filepath=str(a.base.resolve()),load_ui=False,use_scripts=False)
    primary=bpy.context.scene
    data=isolate(primary,root)
    if a.foreground:
        import foreground
        data['closer_grass']=foreground.install(primary)
    if a.annual:
        import annual
        summer,normal=annual.plant(primary,apply=False)
        data['entrance_beds']=dict(standard=normal.name,alternate=summer.name)
    if a.edit:
        edit=json.loads(a.edit.read_text())
        timeline.install(primary,edit)
        primary.frame_set(1)
    if a.memo:
        t=bpy.data.texts.new('Xianlin · 阅读说明')
        t.write(a.memo.read_text(encoding='utf-8'))
    if a.camera:
        primary.camera=bpy.data.objects['xl_view_'+a.camera]
        primary.render.resolution_y=round(1920/primary.camera.get('aspect',16/9))
    layout(primary)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(main),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(main),load_ui=False,use_scripts=False)
    identify(root)
    if a.annual:
        for key,hidden in (('standard',False),('alternate',True)):
            collection=bpy.data.collections[data['entrance_beds'][key]]
            if collection.hide_render!=hidden or collection.hide_viewport!=hidden or not collection.objects:
                raise ValueError('Incorrect visibility for planting layer '+key)
    if a.edit:
        data['timeline']=timeline.audit(bpy.data.scenes[timeline.TITLE],edit)
    data['main']=dict(file=main.name,bytes=main.stat().st_size,sha256=sha(main))
    with (root/'libraries.json').open('x') as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
    print(data,flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('base',type=Path)
    cli.add_argument('folder',type=Path)
    cli.add_argument('--edit',type=Path)
    cli.add_argument('--memo',type=Path)
    cli.add_argument('--annual',action='store_true',
                     help='Also include a hidden annual planting variant for the historic panorama')
    cli.add_argument('--camera')
    cli.add_argument('--foreground',action='store_true',
                     help='Refine south gate grass, material weathering and close focusing')
    args=cli.parse_args()
    try:
        make(args)
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
