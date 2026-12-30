"""An interactive survey section along the approach in shot 48.

The ground line comes from rays, not a staircase drawing. Horizontal
chainage follows the camera (including sway). Sound marks are the actual
heel cues, not inferred by selecting a frame at each change of height.
"""
from pathlib import Path
from math import dist,isfinite
import argparse,csv,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import digest,rd,FPS


def passage(take,stereo,sound_sha256):
    movie=rd(take/'edit.json')
    check=rd(take/'sweep.json')
    audio=rd(stereo.with_suffix('.json'))
    camera=take/'camera.txt'
    rays=take/'rays.csv'
    if (movie['hash']!=digest(camera) or check['poses_sha256']!=movie['hash']
            or check['failures'] or check['measurements_sha256']!=digest(rays)
            or audio['hash']!=digest(stereo) or audio['hash']!=sound_sha256
            or audio['edit']!=movie['hash'] or movie['fps']!=FPS):
        raise ValueError('Select the same roll, clearance survey and stereo cue')
    shot=movie['shots'][47]
    start,stop=shot['first'],shot['stop']
    if shot['name']!='threshold' or not shot['floor'] or stop-start!=708:raise ValueError(shot)
    with rays.open(encoding='utf8') as f:survey=list(csv.DictReader(f))
    lines=camera.read_text().splitlines()
    if not len(survey)==len(lines)==movie['frames']:raise ValueError('Ray count')
    ground=[]
    previous=None
    marks=[]
    along=run=0.
    for k in range(start,stop):
        q=survey[k]
        xyz=[float(v) for v in lines[k].split()[:3]]
        height=float(q['floor'])
        z=xyz[2]-height
        if (int(q['frame'])!=k or int(q['cut'])!=47 or int(q['floor_id'])<0 or
            float(q['clear'])<shot['radius'] or int(q['path_id'])>=0 or int(q['body_id'])>=0 or
            not all(map(isfinite,xyz)) or not 1.50<height<1.71):
            raise ValueError(('Walk',k))
        if previous is not None:
            segment=dist(xyz[:2],previous[:2])
            rise=z-ground[-1][1]
            if not 0<segment<.065 or not -.025<rise<.2:raise ValueError(('Landings',k,segment,rise))
            if rise>.075:marks.append(k-start)
            along+=segment
            run+=dist(xyz,previous)
        ground.append([along,z,xyz[2],height])
        previous=xyz
    if len(marks)!=15 or abs(shot['distance_m']-run)>.001:raise ValueError('Steps or arc length')
    beats=[(x[0]*FPS-start,x[2],x[3]) for x in audio['events']
           if x[1]=='step' and start<=x[0]*FPS<stop]
    if (len(beats)!=55 or [n for _,n,_ in beats]!=list(range(1,56)) or
        not all(a[0]<b[0] for a,b in zip(beats,beats[1:]))):
        raise ValueError('Step count or order')
    steps=[f for f,_,kind in beats if kind=='riser']
    # A heel lands after the eye crosses the riser. The contact belongs on
    # the tread, not on the vertical face or over the following riser.
    for a,b,f in zip(marks,marks[1:]+[stop-start],steps,strict=True):
        if not a<=f<min(b,a+10):raise ValueError(('Sound beyond edge',a,b,f))
    return dict(first=start,stop=stop,rate=FPS,
        trace=[[round(v,5) for v in row] for row in ground],
        strikes=[[round(t,5),kind] for t,_,kind in beats],risers=marks,
        horizontal_m=round(along,5),path_m=round(run,5),
        height_m=[round(f(v[3] for v in ground),5) for f in (min,max)],
        climb_m=round(ground[-1][1]-ground[0][1],5),
        camera=movie['hash'],measurements=check['measurements_sha256'],audio=audio['hash'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('take','stereo','out'):p.add_argument(key,type=Path)
    o=p.parse_args()
    section=passage(o.take,o.stereo,rd(o.stereo.with_suffix('.json'))['hash'])
    with o.out.open('x',encoding='utf8') as f:
        json.dump(section,f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    if section!=rd(o.out):raise ValueError('Section readback')
    print({k:v for k,v in section.items() if k not in ('trace','strikes')})
