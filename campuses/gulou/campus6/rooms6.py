"""Write deterministic still-camera and lighting records for the outdoor tracer."""
from pathlib import Path
from math import cos,sqrt
import json,sys

# Eyes and lenses only; local roll and lens shift are omitted. Select matching
# native Blender cameras, not these scouts, for formal registration.
ORIGINAL=[
 'north_threshold','north_lobby','north_stairs','north_gallery','north_seminar','north_corridor',
 'hall_gate','hall_foyer','hall_stalls','hall_balcony','hall_lectern',
 'west_hero','west_lobby','west_oculus','west_gallery','west_detail_fit',
 'east_hero','east_detail','east_inside','east_theatre',
 'museum_hero','museum_detail','museum_inside','museum_gallery',
 'sw_hero','sw_inside','sw_lecture','se_hero','se_lecture','se_attic',
 'jia_hero','jia_inside','jia_room','bing_inside','bing_room','wu_inside','wu_room','xin_inside','xin_room']


def row(out,values):print(*(f'{float(v):.8f}' for v in values),file=out)


def lighting(fix):
    # Blender W -> diffuse proxy in preview units, damp luminaires near walls.
    # Broad area sources are approximated by finite-range cosine lobes.
    for lamp in fix:
        if lamp['name']=='Court fill':continue
        x=lamp['origin']
        t=lamp['type']
        w=lamp['watts']
        k=lamp['building']
        factor={'north':.009,'hall':.038,'west':.042,'east':.039,'museum':.028}.get(k,.017)
        if t=='SPOT':factor=.073
        if t=='POINT' and k=='north':factor=.022
        rgb=[c*factor*w for c in lamp['rgb']]
        distance=min(13.,max(4.2,.61*sqrt(w)))
        axis=lamp['axis']
        cone=cos(.5*lamp['spread']) if t=='SPOT' else -1 if t=='AREA' else -2
        yield [*x,*rgb,distance,*axis,cone]


def write(source,dest,selection=None):
    rig=json.loads(source.read_text())
    with dest.with_suffix('.txt').open('x') as cams,dest.with_suffix('.index').open('x') as idx:
        for key in selection or ORIGINAL:
            entry=rig['cameras'][key]
            eye=entry['grid']
            if entry['orthographic']:eye[-1]=-entry['span']
            row(cams,eye)
            print(key,file=idx)
    with dest.with_suffix('.light').open('x') as out:
        for values in lighting(rig['fixtures']):row(out,values)


if __name__=='__main__':write(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
