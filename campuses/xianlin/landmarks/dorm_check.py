"""Reopen a north-dorm build and inspect real surfaces in its local datum.

Requires the Blender Python environment. No scene is saved. A second library
can be supplied to constrain exactly which landmark groups changed.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from dorm_north import ANCHOR, LEVELS, YAW, WINGS, bounds_area

KEY = 'xl_hero_res26_27'


def check_geometry(src):
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    group = scene.collection.children[KEY]
    if scene.get('xl_dorm_north') != 'Survey 01' or group['ids'] != 'r14736891':
        raise ValueError('Unexpected model or map key')
    wings = {o['project_wing']: o for o in group.objects if 'project_wing' in o}
    labels = Counter(o['label'] for o in group.objects if 'label' in o)
    if wings.keys() != WINGS.keys() or labels != {'26':2, '27':2, '学生公寓':2}:
        raise ValueError((set(wings), labels))
    # Check the actual mesh vertices, independently of descriptive properties.
    ceilings = {}
    for k,o in wings.items():
        m = np.empty(3*len(o.data.vertices), dtype='f')
        o.data.vertices.foreach_get('co', m)
        xyz = m.reshape(-1,3)
        ceilings[k] = float((xyz @ np.array(o.matrix_world)[2,:3] + o.matrix_world[2][3]).max())
        if abs(ceilings[k]-15.) > .002 or o['storeys'] != 5:
            raise ValueError((k, ceilings[k]))
    dg = bpy.context.evaluated_depsgraph_get()
    u,v = math.cos(YAW), math.sin(YAW)

    def probe(x, y, start, target):
        pos = (ANCHOR[0]+x*u-y*v, ANCHOR[1]+x*v+y*u, start)
        hit, point, _, _, obj, _ = scene.ray_cast(dg, pos, (0,0,-1), distance=start+1.)
        if target is None:
            if hit and point.z > .025:
                raise ValueError(('Blocked court', pos, point[:], obj.name))
            return None if not hit else round(point.z,4)
        if not hit or abs(point.z-target) > .002 or obj.name not in group.objects:
            raise ValueError((pos, target, point[:] if hit else None))
        return round(point.z,4)

    levels = {}
    for k,(x,y) in dict(north=(-36.,46.),south=(-44.,-46.),east=(45.,-27.)).items():
        levels[k] = [probe(x,y,z+.87,z) for z in (.42,*LEVELS[1:-1],14.742)]
    courts = [probe(x,y,18.,None) for x,y in
              [(-16.,42.),(-15.,-40.),(31.,1.),(33.,-36.),(-36.,4.),(3.,32.),(13.,-39.)]]
    treads = {}
    for key,x,y,d in [('26',-42.1,41.65,-1),('27',-49.9,-40.3,-1),('east',49.9,-21.05,1)]:
        treads[key] = [probe(x+d*(2.684+.347*i), y, .82, .42-.14*i)
                       for i in range(2 if d == 1 else 3)]
        if d == -1:
            treads[key].append(probe(x+d*4.,y,.82,0.))
            # Sample beside the central paving seam, halfway along the apron.
            drop = .730 if key == '26' else .796
            treads[key].append(probe(x+d*8.832,y+.2,.82,-drop/2))
    area = {k:round(bounds_area(v),3) for k,v in WINGS.items()}
    gross = 5*sum(area.values())
    if abs(gross/26000.-1.) > .05:
        raise ValueError(('Check gross plate area', gross))
    return dict(collection=KEY, objects=len(group.objects), labels=labels, heights_m=ceilings,
                plate_m2=area, five_plates_m2=round(gross,3), reported_project_m2=26000,
                floors_and_roof_m=levels, open_courts_m=courts, entry_surfaces_m=treads)


def changes(prior, current, gym):
    sys.path.insert(0,str(HERE.parent/'teaching'))
    from guard import record
    before, after = map(record,(prior,current))
    ignored = {'xl_hero_gym'} if gym else set()
    changed = sorted(k for k in before if before[k] != after.get(k))
    if before.keys() != after.keys() or set(changed)-ignored != {KEY}:
        raise ValueError(('Unexpected group difference', changed))
    return dict(changed=changed, equal=len(before)-len(changed),
                digests={k:[before[k],after[k]] for k in changed})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('library', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--changed-gym', action='store_true',
                        help='Allow a separate gym change and report its digest')
    args = parser.parse_args()
    if args.changed_gym and not args.baseline:
        parser.error('--changed-gym requires --baseline')
    report = check_geometry(args.library)
    if args.baseline:
        report['comparison'] = changes(args.baseline,args.library,args.changed_gym)
    with args.out.open('x') as f:
        json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
    print(report)
