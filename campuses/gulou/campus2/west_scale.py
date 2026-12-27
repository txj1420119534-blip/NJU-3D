"""Check the West Building area hypothesis, dimensions and access after reopening.

Use .venv-bpy/bin/python -I west_scale.py west.blend NEW_REPORT.json
All three length estimates are conditional, not survey measurements.
Reference pixels from NJU Archives 10651 are in the original 1054 x 426,
1031 x 448 and 1080 x 457 rasters. No downloaded graphics required.
"""
import argparse
import json
from math import sqrt, cos, radians
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'campus'))
from check import require, headroom, geometry


def attic(hull, length, apron):
    """Area fractions under the main tile pans, excluding beams and partitions.

    Query the underside directly on a regular sample at ~15 cm pitch. Slope
    clearance bands are an explicit sensitivity study, not a certification of
    how NJU counted floor area. Iterate as human clearance stays in metres.
    """
    depth, span, extra, width = apron
    roof = next(o for o in hull if o.name.endswith('roof_pan'))
    tree = BVHTree.FromPolygons([roof.matrix_world @ v.co for v in roof.data.vertices],
                               [p.vertices[:] for p in roof.data.polygons])
    slab_z = 10.478*length/56.96
    heights = []
    for y in np.arange(.075-span/2,span/2,.15):
        for x in np.arange(depth/2-.075,-depth/2-(extra if abs(y)<width/2 else 0),-.15):
            point,_,_,_ = tree.ray_cast(Vector((x,y,slab_z-2)),Vector((0,0,1)))
            require(point is not None, f'Missing overhead tile pan at {x}, {y}')
            heights.append(point.z-slab_z)
    clearance = np.asarray(heights)
    outline_px = 886*316 + 268*41

    def estimate(share):
        return 886*sqrt(3604 / ((3+share)*outline_px))

    result = {}
    for label, lo, hi in [('above_1.2m',1.2,1.2),('half_band',1.2,2.1),('above_2.1m',2.1,2.1)]:
        trial = estimate(.75)
        for _ in range(12):
            h = clearance*trial/length
            share = .5*((h>=lo).mean()+(h>=hi).mean())
            trial = estimate(share)
        result[label] = dict(attic_fraction=round(float(share),4),length_m=round(trial,3))
    return dict(plan_image_px=[1054,426],outline_px=outline_px,ray_count=len(clearance),
                attic_slab_m=round(slab_z,3),three_outlines_m=round(estimate(0),3),
                four_outlines_m=round(estimate(1),3),sensitivity=result)


def inspect(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    require(scene['revision']=='gulou_bld_west_02','Expected West revision 02')
    hull = list(bpy.data.collections['Asset west'].all_objects)
    require(all(o.type=='MESH' for o in hull),'Lights or cameras linked to West')
    expected = {o for o in scene.objects if o.type=='MESH'} - set(bpy.data.collections['04 West garden'].objects)
    require(set(hull)==expected,'Building and garden overlap or missing objects')
    graph = bpy.context.evaluated_depsgraph_get()
    report = geometry(scene,'west')
    depth,length,extra,width = list(scene['footprint_m'])
    S = length/56.96
    require(abs(length-51)<.0001,'West length changed')
    # Query the actual model, independent of the scene properties.
    for axis, object_name, size in [(1,'east',length),(0,'side_1',depth),(1,'lecture',width)]:
        ob = bpy.data.objects[f'gulou_bld_west_{object_name}']
        require(abs(ob.dimensions[axis]-size)<.001,'West envelope changed')
    roof = bpy.data.objects['gulou_bld_west_01_roof_roll']
    result = dict(length_m=length,depth_m=depth,return_m=extra,return_width_m=width,
                  rear_grade_m=scene['rear_grade'],front_floor_m=scene['front_floor'],
                  eave_span_m=roof.dimensions.y,
                  peak_m=max((ob.matrix_world @ Vector(v)).z for ob in hull for v in ob.bound_box))
    report['dimensions'] = {k:round(v,4) for k,v in result.items()}
    report['area_inference'] = attic(hull,length,scene['footprint_m'])
    # 868 px between eastern corners, 890 on west. The step in the
    # ground lines is independent of any inferred slope under the shell.
    report['grade_delta_m'] = [round(length*24.5/868,3),round(length*25/890,3)]
    # The uncertain length includes both curved eaves. Estimate only a range
    # from the imagery. The 0.253 m map sampling differs from the source GSD.
    pixel = 40075016.686*cos(radians(32.05859))/2**27
    report['eave_inference'] = dict(
        service='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer',
        source='Vantor Vivid Advanced WV02, 2025-06-16. Metadata layer 9',
        source_resolution_m=.5, source_accuracy_m=8.47, z=19,
        ground_m_per_px=round(pixel,5), estimated_native_span_px=[206,215],
        wall_to_eave_ratio=round(868/910,5),
        approximate_wall_m=[round(px*pixel*868/910,1) for px in (206,215)])
    levels,clearance = [],[]
    for i in range(9):
        z = S*(.12+(1.548-.12)*(i+1)/9)
        x = S*(5.386-.289*(i+.5))
        hit,floor,_,_,ob,_ = scene.ray_cast(graph,Vector((x,0,z+.29)),Vector((0,0,-1)))
        require(hit and abs(floor.z-z)<.001,f'Tread {i+1} at {floor}, {ob}')
        levels.append(round(floor.z,4))
        clearance.append(headroom(scene,graph,x,0,floor.z))
    for y in (-.57,0,.57):
        hit,p,_,_,ob,_ = scene.ray_cast(graph,Vector((15,y,2.34)),Vector((-1,0,0)),distance=15)
        require(not hit,f'West entry blocked by {ob} at {p}')
    for x in (-.95,-.55,-.15):
        hit,p,_,_,ob,_ = scene.ray_cast(graph,Vector((x,-24,2.52)),Vector((0,1,0)),distance=48)
        require(not hit,f'West corridor blocked by {ob} at {p}')
    for sign in (-1,1):
        for y in (5.84,12.805,20.42):
            hit,p,_,_,ob,_ = scene.ray_cast(graph,Vector((-.5,sign*y*S,2.52)),Vector((-1,0,0)),distance=5)
            require(not hit,f'West room blocked by {ob} at {p}')
    # At the head of the open door leaves, measure four real intersections.
    origin = Vector((10.65*S,0,1.4))
    ends = []
    for direction in ((0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
        hit,p,_,_,ob,_ = scene.ray_cast(graph,origin,Vector(direction),distance=2.)
        require(hit,f'West door at {origin} lacks enclosure along {direction}')
        ends.append(p)
    passage = [(ends[j]-ends[j+1]).length for j in (0,2)]
    require(1.59<passage[0]<1.63 and 2.5<passage[1]<2.65, f'West door {passage}')
    report['access'] = dict(treads_m=levels,min_headroom_m=min(clearance),entry_clear_rays=3,
                            jamb_width_m=round(passage[0],4),head_height_m=round(passage[1],4),
                            corridor_clear_rays_48m=3,room_clear_rays=6)
    return report


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('blend',type=Path)
    parser.add_argument('out',type=Path)
    args = parser.parse_args()
    result = inspect(args.blend)
    with args.out.open('x') as output:
        json.dump(result,output,indent=2)
        output.write('\n')
    print(result)
