"""Read back one Jingwen NPZ set and check the three cropped Blender cameras.

A separate --render directory and --maps (campus/cache.py) are optional.
Use the Blender Python executable in isolated mode. Never saves a project.
"""
import argparse
import json
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from studio import camera, light, new_mesh, read, Surfaces


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('fit',type=Path)
    p.add_argument('geometry',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--maps',type=Path)
    p.add_argument('--render',nargs='+',choices=['JingwenAtrium','JingwenTheatre','JingwenRise'])
    p.add_argument('--width',type=int,default=810)
    p.add_argument('--samples',type=int,default=5)
    args=p.parse_args()
    if args.render and not args.maps:
        p.error('Pass the existing campus --maps directory for rendering')
    args.output.mkdir(parents=True,exist_ok=False)
    points=read(args.fit/'projection.json')
    views=read(args.fit/'cameras.json')
    sizes=read(args.fit/'report.json')['views']
    if len(views)!=3 or set(points)!=set(views):
        raise ValueError('Missing camera or projection')
    if not bpy.app.background or bpy.data.is_saved:
        raise RuntimeError('Use the standalone Blender Python interpreter')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.threads_mode='FIXED'
    scene.render.threads=1
    scene.render.resolution_percentage=100
    surf=Surfaces(args.maps)
    report={'parts':{},'cameras':{}}
    for name in ('Jingwen_Tower','Jingwen_West','Jingwen_Hall'):
        path=args.geometry/name
        meta=read(path.with_suffix('.json'))
        with np.load(path.with_suffix('.npz'),allow_pickle=False) as data:
            ob=new_mesh(name,data,surf,meta)
            scene.collection.objects.link(ob)
        if ob.data.validate(verbose=False):
            raise ValueError('Readback changed mesh '+name)
        report['parts'][name]=[len(ob.data.vertices),len(ob.data.polygons)]
        if report['parts'][name]!=[meta['verts'],meta['triangles']]:
            raise ValueError('Mesh count changed '+name)
    cameras={k:camera(scene.collection,k,**v) for k,v in views.items()}
    scene.view_layers[0].update()
    for k,eye in cameras.items():
        _,_,w,h,_,read_width=sizes[k]['crop']
        scene.render.resolution_x,scene.render.resolution_y=w,h
        errors=[]
        for xyz,pixel in points[k]:
            x,y,z=world_to_camera_view(scene,eye,Vector(xyz))
            if z<=0:
                raise ValueError('Control behind lens')
            errors.append(np.array([x,(1-y)*h/w])*read_width-pixel)
        maximum=float(np.max(np.abs(errors)))
        if maximum>=.05:
            raise ArithmeticError('Mismatched projection in '+k)
        report['cameras'][k]=dict(n=len(errors),max_component_px=maximum)
    if args.render:
        floor=bpy.data.meshes.new('Temporary base')
        floor.from_pydata([(x,y,-1.48) for x,y in [(-425,-200),(0,-200),(0,160),(-425,160)]],
                          [],[(0,1,2,3)])
        floor.materials.append(surf('paving_dark'))
        uv=floor.uv_layers.new()
        for corner in floor.loops:
            uv.data[corner.index].uv=(np.asarray(floor.vertices[corner.vertex_index].co)[:2]/2.8).tolist()
        scene.collection.objects.link(bpy.data.objects.new('Ground stand-in',floor))
        light.build(surf,scene,scene.collection)
        # Small previews do not require a 4K importance map.
        for world in bpy.data.worlds:
            world.cycles.sampling_method='MANUAL'
            world.cycles.sample_map_resolution=512
        scene.cycles.samples=args.samples
        scene.cycles.max_bounces=4
        scene.cycles.transparent_max_bounces=6
        scene.cycles.use_denoising=True
        scene.render.image_settings.file_format='PNG'
        for key in args.render:
            scene.camera=cameras[key]
            light.select(scene,'day',.24)
            scene.render.resolution_x=args.width
            scene.render.resolution_y=round(args.width/views[key]['aspect'])
            scene.render.filepath=str((args.output/(key+'.png')).resolve())
            bpy.ops.render.render(scene=scene.name,write_still=True)
        report.update(width=args.width,samples=args.samples,rendered=args.render)
    with (args.output/'verified.json').open('x') as f:
        json.dump(report,f,indent=1,allow_nan=False)
    print(report)


if __name__=='__main__':
    main()
