"""Reopen and inspect both stand-alone assets without modifying either scene.

.venv-bpy/bin/python -I campuses/gulou/campus2/east_check.py FOLDER NEW_REPORT.json

Independent probes check principal masonry extents, not the roofs or steps.
This measures the models against their drawing constraints, not a site survey.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from check import LANDSCAPE, geometry, headroom, require


# Entrance pavement is the local height datum in both scenes.
# Each wall test is (axis, station along wall, height, minimum, maximum).
TESTS = {
    'east': {
        'top': 23.285,
        'walls': ((0,4.20,.448,-12.1775,12.1775),
                  (0,11.3,.448,-12.1775,5.4775),
                  (1,-4.55,.448,-24.715,24.715),
                  (1,10.62,.448,-7.495,7.495)),
        'floor': ((-12,0,.10),(-9,0,.10),(-5,0,.10),(-2.65,0,.10),
                  (-2.65,-9,.10),(-2.65,9,.10),(-2.65,9,3.60),(-2.65,9,7.10)),
    },
    'museum': {
        'top': 20.405,
        'walls': ((0,1.94,1.414,-26.5175,26.5175),
                  (1,4.08,1.414,-10.695,10.695),
                  (1,12.07,1.414,-8.355,7.110),
                  (0,9.56,1.414,-8.63,8.63)),
        'floor': ((0,10,.54),(0,8,.54),(0,6,.54),(0,2,.54),(0,-2,.54),
                  (17,0,4.405),(-17,0,4.405)),
    },
}


def measurements(scene,key):
    bpy.data.collections['Garden '+key].hide_viewport = True
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    asset = bpy.data.collections['Asset '+key]
    objects = set(asset.all_objects)

    def cast(origin, direction):
        hit,point,_,_,obj,_ = scene.ray_cast(graph,Vector(origin),Vector(direction))
        require(hit and obj in objects, f'{key} failed to hit architecture from {origin}, hit {obj}')
        return point

    walls = []
    for axis,station,z,low,high in TESTS[key]['walls']:
        pair = []
        for sign,target in ((-1,low),(1,high)):
            origin = [station,station,z]
            origin[axis] = 40*sign
            direction = [0,0,0]
            direction[axis] = -sign
            value = cast(origin,direction)[axis]
            # Allow brick offsets and relief panels. This is deliberately
            # smaller than a window reveal or a roof overhang.
            require(abs(target-value)<.065,f'{key} wall from {origin}, expected {target}, hit {value}')
            pair.append(round(value,5))
        walls.append(dict(axis='xy'[axis],station_m=station,height_m=z,
                          target_m=[low,high],hits_m=pair,span_m=round(pair[1]-pair[0],5)))

    floors = []
    for x,y,z in TESTS[key]['floor']:
        found = cast((x,y,z+.1),(0,0,-1)).z
        require(abs(found-z)<.026, f'{key} floor at {(x,y,z)}, hit {found}')
        floors.append(dict(at_m=[x,y,z],hit_m=round(found,5),
                           headroom_m=headroom(scene,graph,x,y,found)))
    return dict(wall_rays=walls,floors=floors,min_headroom_m=min(r['headroom_m'] for r in floors))


def inspect(folder,key):
    path = folder/(key+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    require(scene.get('study')==key,f'Wrong scene in {path}')
    asset = bpy.data.collections.get('Asset '+key)
    require(asset and all(o.type=='MESH' for o in asset.all_objects), f'Invalid collection in {path}')
    for shot in ('hero','inside','detail'):
        camera = scene.objects.get(key+'_'+shot)
        require(camera and camera.type=='CAMERA' and camera.data.sensor_fit=='HORIZONTAL',
                f'{key} missing horizontal {shot} camera')
    LANDSCAPE[key] = 'Garden '+key
    result = geometry(scene,key)
    building = result['building']
    require(building['mesh_objects']==len(asset.all_objects), f'{key} unlinked building mesh')
    require(abs(building['top_z_m']-TESTS[key]['top'])<.025,f'{key} unexpected ridge height')
    with path.open('rb') as f:
        digest = hashlib.file_digest(f,'sha256').hexdigest()
    result.update(blend_bytes=path.stat().st_size,sha256=digest,measurements=measurements(scene,key))
    print(key,building,result['measurements']['min_headroom_m'],flush=True)
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    report = dict(blender=bpy.app.version_string)
    for key in TESTS:
        report[key] = inspect(args.directory.resolve(),key)
    with args.output.open('x') as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write('\n')
