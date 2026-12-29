"""Local assets, anchors and exact reassembly instructions.

All generated subassemblies use a named, true origin. Store the forward axis
as a local presentation convention, not as a measured entry-door position.
"""
from collections import defaultdict
from math import cos,sin,hypot
from pathlib import Path
import json
import numpy as np
from geometry import PLACES,AXIS,wing,rotate
from check import apply


NAMES={
    1:'office',2:'auditorium',3:'teaching',4:'library',5:'service',
    6:'clinic',7:'east_service',8:'nanyong',9:'tianshu',10:'wenzheng',11:'yuanhe',
    12:'research_1',13:'research_2',14:'research_3',15:'research_4',16:'vivarium',
    17:'east_a',18:'east_b',19:'west_a',20:'west_b',21:'innovation',
    22:'zhi',23:'ren',24:'yong',25:'cheng',26:'pu',27:'qin',28:'zhen',29:'pool',
    30:'gym',31:'activities',32:'west_sport',33:'east_sport',34:'community',35:'forum',
    37:'canteen_17',38:'canteen_18',39:'canteen_19',41:'retail_water',
    44:'east_gate',45:'southeast_gate',46:'south_gate',47:'west_gate',48:'north_gate',
    49:'tram_1',50:'tram_2',57:'lookout'}
OWNERS={'east_forecourt':9,'east_basketball':33,'east_housing_court':23,
        'west_basketball':32,'west_tennis':32,'residence_courts':25,'innovation_cafe':21,
        'yong_post':24,'post_letters':24}
EAST_PIVOTS={8:(0.,0.),9:(-17.65,57.),10:(2.8875,124.04),11:(-29.,158.),44:(58.,57.)}
NORTH_PIVOTS={23:(0.,2.03),24:(-82.21,122.26),37:(54.91,42.83)}
FORWARD={8:(0,1),9:(1,0),11:(1,0),44:(1,0),30:(-1,0),32:(1,0),33:(0,1),35:(0,-1)}
DEFAULT=(0.,0.,0.,0.)


def local_pose(t,anchor=DEFAULT):
    x,y,z,a,k=map(float,t)
    X,Y,Z,A=anchor
    return (*rotate(x-X,y-Y,-A),z-Z,a-A,k)


def local_point(p,anchor):
    return local_pose([*p,0.,1.],anchor)[:3]


def world_pose(t,anchor):
    x,y,z,a,k=t
    X,Y,Z,A=anchor
    u,v=rotate(x,y,A)
    return X+u,Y+v,Z+z,A+a,k


def bundles(data,streams):
    from ren_frame import site, ANGLE
    grouped=defaultdict(list)
    for p in data['parts']:
        tags=p['tags']
        n=OWNERS.get(p['key'],tags[0] if tags else None)
        if n in NAMES:grouped[n].append(p)
    assets={}
    for n,name in NAMES.items():
        parts=grouped[n]
        if not parts:raise ValueError(name)
        anchor=tuple(map(float,streams(parts[0])[-1][0,:4]))
        if n in EAST_PIVOTS:anchor=(*wing(*EAST_PIVOTS[n]),0.,AXIS)
        if n in NORTH_PIVOTS:anchor=(*site(*NORTH_PIVOTS[n]),0.,AXIS+ANGLE)
        fw=FORWARD.get(n,(0,-1))
        label=PLACES[n]['name']
        boxes=[];pieces=[];tris=0;maximum=0
        for p in parts:
            v,f,m,ins=streams(p)
            for pose in ins:
                q=local_pose(pose,anchor)
                rebuilt=world_pose(q,anchor)
                maximum=max(maximum,max(abs(float(x)-y) for x,y in zip(pose,rebuilt)))
                vs=apply(v,q)
                boxes.extend([vs.min(0),vs.max(0)])
                pieces.append(dict(key=p['key'],lod=p['lod'],pose=q))
                tris+=p['triangles']
        a,b=np.min(boxes,0),np.max(boxes,0)
        if maximum>1e-5:raise ValueError((name,maximum))
        assets[name]=dict(id=f'suzhou_bld_{name}_01',title=label,map_id=n,
            anchor=anchor,forward=[*fw,0],bounds_m=[a.tolist(),b.tolist()],
            pieces=pieces,triangles=tris,max_pose_roundtrip=maximum)
    return assets


def viewset(asset):
    # Use the transformed box and a stable three-quarter view, not a UI zoom.
    a,b=np.array(asset['bounds_m']);center=(a+b)*.5
    fw=np.array(asset['forward'],float);right=np.array([fw[1],-fw[0],0.])
    size=float(np.linalg.norm(b-a))
    front=center+fw*size*1.19
    top=center+np.array([0,0,1.4])*size
    hero=center+size*(.89*fw+.59*right+np.array([0.,0.,.736]))
    span=b-a
    front_width=max(abs(right[0])*span[0]+abs(right[1])*span[1],span[2]*16/9)
    top_width=max(span[0],span[1]*16/9)
    return {'Asset_View':dict(label=asset['title'],eye=hero.tolist(),target=center.tolist(),lens=33),
            'Asset_Front':dict(label='正视',eye=front.tolist(),target=center.tolist(),lens=35,ortho=float(front_width*1.16)),
            'Asset_Plan':dict(label='俯视',eye=top.tolist(),target=center.tolist(),lens=35,ortho=float(top_width*1.13))}


def save(path,assets):
    with path.open('x') as f:
        json.dump(dict(unit='m',up='+Z',frame='EPSG:32651 E/N offset',
            note='Place parent at (x,y,z), rotate around +Z by last anchor value in radians. '
                 'Forward denotes the local presentation side. Georeferencing is approximate.',
            counts=dict(assets=len(assets),parts=sum(len(a['pieces']) for a in assets.values())),
            bundles=assets),f,ensure_ascii=False,indent=2)
        f.write('\n')
