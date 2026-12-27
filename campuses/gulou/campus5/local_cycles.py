"""Render selected frames or a range from the delivered Blender folder.

blender -b --disable-autoexec --python-exit-code 1 -P local_cycles.py -- --frames 1 7401 8500
Also runs under a Python 3.11 interpreter with bpy 4.5.
"""
import argparse
from pathlib import Path
import sys
import time
import struct
import json

import bpy


def configure(scene,device):
    scene.cycles.device='CPU'
    if device=='CPU':
        return ['CPU']
    pref=bpy.context.preferences.addons['cycles'].preferences
    try:
        pref.compute_device_type=device
        pref.refresh_devices()
    except (ValueError,TypeError) as exc:
        raise RuntimeError(f'{device} unavailable. Choose one of the backends installed locally or CPU.') from exc
    selected=[]
    for item in pref.devices:
        item.use=item.type==device
        if item.use:selected.append(item.name)
    if not selected:
        raise RuntimeError(f'No {device} device. Choose another backend or CPU.')
    scene.cycles.device='GPU'
    return selected


def main(args):
    folder=args.source.resolve()
    path=folder/'campus.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    libs=bpy.data.libraries
    if len(libs)!=6 or any(x.is_missing for x in libs) or scene.get('edition')!='campus-05':
        raise ValueError('Expected the Gulou 05 assembly with six local libraries')
    if scene.camera.name!='Gulou_05_Walk':raise ValueError('Select Gulou_05_Walk and restore the original shot')
    frames=args.frames or range(args.start,args.stop or scene.frame_end+1)
    if not frames or min(frames)<scene.frame_start or max(frames)>scene.frame_end:
        raise ValueError('Frame outside camera timeline')
    if args.width%16 or args.width<128 or args.samples<1:raise ValueError('Width must be a multiple of 16 and samples positive')
    scene.render.engine='CYCLES'
    scene.render.resolution_x=args.width
    scene.render.resolution_y=args.width*9//16
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='16'
    scene.render.use_persistent_data=True
    scene.render.use_overwrite=False
    scene.render.film_transparent=False
    scene.cycles.samples=args.samples
    scene.cycles.use_denoising=True
    devices=configure(scene,args.device)
    dest=(args.output or folder/'frames').resolve()
    dest.mkdir(exist_ok=True,parents=True)
    print('Cycles',devices,'frames',len(frames),flush=True)
    for idx in frames:
        target=dest/f'walk_{idx:05}.png'
        render=dest/f'.walk_{idx:05}.png'
        if target.exists():
            print('Keep existing frame',target,flush=True)
            continue
        if render.exists():raise FileExistsError('Check incomplete render '+str(render))
        scene.frame_set(idx)
        scene.render.filepath=str(render)
        start=time.monotonic()
        bpy.ops.render.render(write_still=True)
        with render.open('rb') as f:
            header=f.read(24)
        if header[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',header[16:])!=(args.width,args.width*9//16):
            raise ValueError('Unexpected frame dimensions')
        if target.exists():raise FileExistsError(target)
        render.rename(target)
        print(json.dumps(dict(frame=idx,samples=args.samples,width=args.width,seconds=round(time.monotonic()-start,2),
                              device=args.device,bytes=target.stat().st_size)),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=Path(__file__).resolve().parent)
    p.add_argument('--output',type=Path)
    p.add_argument('--device',choices=('CPU','OPTIX','CUDA','HIP','METAL','ONEAPI'),default='CPU')
    p.add_argument('--width',type=int,default=1920)
    p.add_argument('--samples',type=int,default=128)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--frames',type=int,nargs='+')
    group.add_argument('--start',type=int,default=1)
    p.add_argument('--stop',type=int,help='End frame, excluded')
    params=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    if not params:p.error('Provide --frames 1 for one frame or --start 1 to render the full walk')
    main(p.parse_args(params))
