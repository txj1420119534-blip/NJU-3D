"""Render native contact proofs, stills or the actual Cycles takes of two furnished bays.

A new output area is required. On restart use the same scene and settings.
Verify every retained PNG before deciding which frame to expose next.
"""
from pathlib import Path
import sys,json,argparse,hashlib,time,struct
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from chamber6 import check,SPEC
from travelling6 import digest


def read(p):return json.loads(p.read_text(encoding='utf8'))


def film_materials():
    """Limit bump detail below the moving camera's pixel footprint.

    At 22.6 mm and 2.6 m a pixel already covers ~2 mm on a frontal
    surface. Retain the colour ramps, sheen, specular response and
    modelling. A static high-resolution take can still use every fibre.
    """
    total=0
    for m in bpy.data.materials:
        if not m.use_nodes or not m.name.startswith('G06 · '):continue
        tree=m.node_tree
        for node in tree.nodes:
            if node.type=='BSDF_PRINCIPLED':
                for link in list(node.inputs['Normal'].links):
                    if link.from_node.type=='BUMP':
                        tree.links.remove(link)
                        total+=1
            if node.type=='TEX_NOISE':
                scale=node.inputs['Scale'].default_value
                node.inputs['Detail'].default_value=1.62 if scale<10. else .45
                node.inputs['Distortion'].default_value=0.
                node.inputs['Scale'].default_value=min(scale,111.)
    # After saving and reopening, only the finishes used by that room
    # survive. The study uses fewer fabric materials than the lodging.
    if not total:raise ValueError('No microdetail nodes in the selected scene')
    return total


def display_panel(scene):
    """Keep sub-millimetre strokes legible in a moving, distant monitor.

    The drawing curves remain individual physical elements. As the pen
    broadens, lower the glow to conserve approximately the same radiance
    integrated across each line. No change to the two task luminaires.
    """
    cards=[q for q in scene.objects if q.type=='CURVE' and q.name.startswith('North Building · study')]
    if len(cards)!=6:raise ValueError(('Drawing elements',len(cards)))
    for item in cards:
        item.data.bevel_depth*=1.796
    for label in ['ruling','diagram','amber','screen','cold']:
        mat=bpy.data.materials['G06 · '+label]
        mat.cycles.emission_sampling='NONE'
        if label in ['ruling','diagram','amber']:
            node=mat.node_tree.nodes.get('Principled BSDF')
            node.inputs['Emission Strength'].default_value*=.643
    return len(cards)


def run(o):
    o.dest.mkdir(exist_ok=True,parents=True)
    rec=read(o.blend.with_suffix('.json'))
    if digest(o.blend)!=rec['sha256'] or digest(o.take/'camera.txt')!=rec['script']:
        raise ValueError('Re-check camera and scene')
    key=rec['shot']
    which,=[k for k,x in SPEC.items() if x[0]==key]
    route=read(o.take/'edit.json')
    shot,=[r for r in route['shots'] if r['name']==key]
    n,start=shot['frames'],shot['first']
    poses=np.loadtxt(o.take/'camera.txt',skiprows=start,max_rows=n)
    T=np.asarray(rec['local_to_ENU'])
    poses[:,:3]=(poses[:,:3]-T[:,3])@T[:,:3]
    poses[:,3]-=np.degrees(np.arctan2(T[1,0],T[0,0]))
    if (start!=rec['first'] or n!=rec['frames'] or rec['script']!=route['hash']
        or route['fps']!=24 or o.width%64 or o.width>8192 or o.width<256):raise ValueError('Take')
    bpy.ops.wm.open_mainfile(filepath=str(o.blend.resolve()),load_ui=False)
    s=bpy.context.scene
    if s['camera_table']!=rec['script'] or s['shot']!=key or s['survey']!=rec['source']:
        raise ValueError('Scene changed')
    check(s,poses)
    w,h=o.width,o.width*27//64
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.render.resolution_percentage=100
    s.render.threads_mode='FIXED'
    s.render.threads=o.threads
    s.render.use_overwrite=False
    s.render.use_persistent_data=True
    s.render.image_settings.compression=21
    s.render.image_settings.color_depth='8'
    s.render.image_settings.color_mode='RGB'
    s.render.use_motion_blur=not o.still
    s.cycles.use_adaptive_sampling=False
    s.cycles.samples=o.samples
    s.cycles.use_denoising=not o.raw
    s.cycles.seed=61071
    s.cycles.use_animated_seed=False
    if o.fast:
        s.cycles.max_bounces=3
        s.cycles.diffuse_bounces=2
        s.cycles.glossy_bounces=1
        s.cycles.denoising_prefilter='FAST'
    if o.ev:s.view_settings.exposure+=o.ev
    for title,ratio in [('Sun',o.sun),('Side window',o.sky),('Sky at end',o.sky),
                        ('Office fill',o.fill),('Reading lamp',o.lamp),('Paper bounce',o.fill)]:
        lamp=s.objects.get(title)
        if lamp:lamp.data.energy*=ratio
    args=dict(sha256=rec['sha256'],track=route['hash'],geometry=rec['source'],shot=key,
              size=[w,h],samples=o.samples,engine='Cycles CPU',version=bpy.app.version_string,seed=s.cycles.seed,
              still=o.still,fast=o.fast,denoise=not o.raw,shutter=s.render.motion_blur_shutter if not o.still else 0.,
              agx=[s.view_settings.look,s.view_settings.exposure],lamps=[o.sun,o.sky,o.lamp,o.fill])
    if o.lowpass:args['filtered_bumps']=film_materials()
    if o.panel:args['broader_strokes']=display_panel(s)
    frames=o.frames if o.frames else list(range(n))
    if not frames or not set(frames)<=set(range(n)):raise ValueError('Frame outside the camera path')
    if o.piece:
        first,last=o.piece
        if last>n or first<0 or first>=last:raise ValueError('Range')
        frames=[j for j in frames if first<=j<last]
    if not frames:raise ValueError('No exposures')
    log=o.dest/'exposure.json'
    if log.is_file():
        if read(log)!=args:raise ValueError('Incompatible exposure')
    else:
        with log.open('x') as f:json.dump(args,f,indent=2,allow_nan=False)
    for index in frames:
        out=o.dest/f'F{start+index:04}.png'
        report=out.with_suffix('.json')
        if report.exists():
            p=read(report)
            if p['file']!=out.name or p['exposure']!=digest(log) or p['sha256']!=digest(out):
                raise ValueError('Stored frame changed')
            continue
        if out.exists():raise FileExistsError(out)
        t=time.perf_counter()
        s.frame_set(index+1)
        s.render.filepath=str(out.resolve())
        if bpy.ops.render.render(write_still=True)!={'FINISHED'}:raise ValueError('Frame')
        with out.open('rb') as f:
            header=f.read(26)
            if header[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>IIBB',header[16:])!=(w,h,8,2):
                raise ValueError('Output dimensions')
        p=dict(frame=start+index,local=index+1,file=out.name,sha256=digest(out),bytes=out.stat().st_size,
               seconds=round(time.perf_counter()-t,3),exposure=digest(log))
        with report.open('x') as f:json.dump(p,f,indent=2,allow_nan=False)
        print('Photographed',which,p['frame'],p['seconds'],p['sha256'][:15],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('blend','take','dest'):p.add_argument(key,type=Path)
    p.add_argument('--frames',nargs='+',type=int)
    p.add_argument('--piece',nargs=2,type=int,metavar=('START','STOP'))
    p.add_argument('--width',type=int,default=2048)
    p.add_argument('--samples',type=int,default=16)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--still',action='store_true')
    p.add_argument('--raw',action='store_true')
    p.add_argument('--fast',action='store_true')
    p.add_argument('--lowpass',action='store_true')
    p.add_argument('--panel',action='store_true')
    p.add_argument('--ev',type=float,default=0.)
    for flag in ('sun','sky','fill','lamp'):p.add_argument('--'+flag,type=float,default=1.)
    run(p.parse_args())
