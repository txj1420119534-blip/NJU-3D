"""Read back seating poses, passage headroom and empty-room lines of sight.

Geometry checks on the supplied model only. Observer heights are assumptions.
No occupants in the room are simulated and no safety rating is implied.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model,AXIS,wing
from check import tri,apply,shaft
from visibility import hits
import southwest as sw


def audit(data,read,keys,seat,marks,aisles,bounds,eye_height=1.175):
    parts=[p for p in data['parts'] if p['key'] in set(keys)|{seat}]
    assert {p['key'] for p in parts}==set(keys)|{seat}
    room=dict(data,parts=parts)
    geometry=[]
    for p in parts:
        v,f,colors,poses=read(p)
        if p['key']==seat:
            chairs=poses.astype('f8')
            eyes=chairs[:,:3]+[0.,0.,eye_height]
            co,si=np.cos(AXIS),np.sin(AXIS)
            local=chairs[:,:3]@np.array([[co,-si,0],[si,co,0],[0,0,1.]])
            continue
        assert len(poses)==1 and abs(poses[0,3]-AXIS)<.00001 and np.linalg.norm(poses[0,:3])<.0001
        geometry.append(v[tri(f)].astype('f8'))
    lines={}
    for label,(x,y,z) in marks.items():
        rays=hits(room,read,(*wing(x,y),z),eyes,pad=.027)
        obstructed=[i for i,h in enumerate(rays) if h['blocked']]
        lines[label]=dict(clear=len(eyes)-len(obstructed),blocked=len(obstructed),
                          examples=np.round(local[obstructed[:4]],3).tolist(),
                          objects=dict(Counter(rays[i]['part'] for i in obstructed)))
    solid=np.concatenate(geometry)
    probe=shaft(solid,bounds)
    errs=[]
    seat_floor=[]
    for x,y,z in local:
        floors=probe(x,y)
        good=floors[np.abs(floors-z)<.016]
        if not len(good):errs.append(('unsupported seat',x,y,z))
        else:seat_floor.append(abs(z-good[-1]))
    clear=[]
    for x,y,z in aisles:
        col=probe(x,y)
        support=col[np.abs(col-z)<.018]
        if not len(support):
            errs.append(('unsupported path',x,y,z))
            continue
        top=col[col>support[-1]+.022]
        if len(top):
            c=top[0]-support[-1]
            clear.append([c,x,y])
            if c<2.1:errs.append(('obstruction',x,y,z,c))
        else:
            errs.append(('missing ceiling',x,y,z))
    return dict(seats=len(eyes),places_supported=len(seat_floor),
                seating_levels=len(np.unique(local[:,2].round(3))),
                eye_above_seat_floor_m=eye_height,max_seat_base_delta_m=round(float(max(seat_floor)),5),
                aisle_samples=len(aisles),minimum_headroom_xy_m=np.round(min(clear),5).tolist(),
                errors=len(errs),examples=errs[:10],sight=lines)


def southwest(data,read):
    # Inset the test rectangle slightly from the screen border.
    pts={'centre':(sw.WALL-.519,sw.CENTRE,3.669)}
    for k,j in enumerate([-1,1]):
        for where,h in [('low',1.779),('high',5.547)]:
            pts[f'{where}{k}']=(sw.WALL-.519,sw.CENTRE+j*3.83,h)
    aisle=[]
    for s in (-1,1):
        for k in range(24):
            for off in (-.39,0.,.39):
                for t in (.29,.72):
                    aisle.append((sw.MOUTH-(k+t)*sw.ROW*.5,sw.CENTRE+s*sw.LANE+off,(k+1)*sw.RISE))
        for k in range(9):
            y=sw.CENTRE+s*(5.023+(sw.DEPTH-5.023)*(k+.5)/9)
            for x in (-65.89,-65.24,-64.62):
                aisle.append((x,y,sw.BACK+(k+1)*(sw.UP-sw.BACK)/9))
        for off in (-.409,0.,.409):
            for x in np.linspace(-66.21,-49.593,120):
                aisle.append((x,sw.CENTRE+s*sw.WALK+off,sw.UP))
            for x in np.linspace(-51.942,-49.535,21):
                aisle.append((x,sw.CENTRE+s*sw.HIGH_SLOT+off,sw.UP))
    return audit(data,read,['nanyong_lecture','mountain_desks','mountain_return'],
                 'southwest_chair',pts,aisle,(-67.2,-131.1,-49.,-110.))


def ovals(data,read,index):
    from mountain import ROOMS
    from oval import KEYS,point_at,FRONT,PITCH,BASE,LINE,RISE,ROWS,perch
    room=ROOMS[index]
    x,y,a,b=room
    face=x+a
    marks={'centre':perch(room,3.296)}
    for s in (-1,1):
        for z,key in [(1.491,'low'),(5.103,'high')]:
            marks[key+str(s)]=(face-1.311,y+s*4.281,z)
    aisle=[]
    for side in (-1,1):
        for i in range(ROWS*2):
            h=BASE+max(0,i-1)*RISE/2
            for t in (.244,.718):
                r=FRONT+(i+t)*.5*PITCH
                for off in (-.39,0.,.39):
                    aisle.append(point_at(room,r,side*LINE+off/r,h))
        # Check the actual free area between row one and its neighbour.
        for r in np.linspace(FRONT+.06,FRONT+PITCH-.066,9):
            for u in (.129,.141,.17,.191):
                aisle.append(point_at(room,r,u*side,BASE))
    keys=['mountain_room_'+str(index+1),'mountain_shell','mountain_cheeks','mountain_garden']
    return audit(data,read,keys,KEYS[index],marks,aisle,(x-a-.1,y-b-.1,x+a+.1,y+b+.1))


def report_hall(data,read):
    import report as r
    marks={'centre':(r.CX,-r.SCREEN+.086,-3.47)}
    for i in (-1,1):
        for name,z in [('low',-5.176),('high',-1.764)]:
            marks[name+str(i)]=(r.CX+i*6.136,-r.SCREEN+.086,z)
    aisle=[]
    for x in (-r.SIDE,-r.AISLE,r.AISLE,r.SIDE):
        for a,b,z in r.treads():
            for u in (.196,.818):
                for t in (-.281,.0,.281):
                    aisle.append((r.CX+x+t,-a-u*(b-a),z))
    for x in np.linspace(-11.915,12.137,76):
        for d,z in ((125.084,r.REAR),(r.CROSS,r.MID_Z),(143.297,r.FLOOR)):
            for u in (-.312,.0,.312):
                aisle.append((x,-d+u,z))
    keys=['sunken_theatre','report_entry','report_doors','report_envelope','report_linings',
          'report_service','ridge_stand','hall_floor']
    return audit(data,read,keys,r.CHAIR,marks,aisle,(-12.6,-155.1,12.844,-124.111))


def run(model):
    data,read=read_model(model)
    return dict(report=report_hall(data,read),southwest=southwest(data,read),
                north_oval=ovals(data,read,0),south_oval=ovals(data,read,1))


def validate(report):
    room=report['report']
    assert room['seats']==room['places_supported']==500 and room['seating_levels']==13
    assert room['errors']==0 and room['minimum_headroom_xy_m'][0]>=2.1
    assert all(a['clear']==500 for a in room['sight'].values())
    room=report['southwest']
    assert room['seats']==room['places_supported']==240 and room['seating_levels']==12
    assert room['errors']==0 and room['minimum_headroom_xy_m'][0]>=2.1
    assert all(a['clear']==240 for a in room['sight'].values())
    for key in ('north_oval','south_oval'):
        r=report[key]
        assert r['seats']==r['places_supported']==159 and r['seating_levels']==8
        assert r['errors']==0 and r['minimum_headroom_xy_m'][0]>=2.1
        assert all(a['clear']==159 for a in r['sight'].values())


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('report',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    result=run(args.model)
    with args.report.open('x') as f:
        json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
    print(result)
    if args.strict:validate(result)
