"""Local lighting schedule from the east reading buildings' modelled strips.

The drawing gives no photometry. Powers, broad fills and their colour are
estimates for the Blender presentation. They never alter geometry.
"""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'campus'),str(ROOT/'exchange')]
import catalog
from check import wing_mesh
from geometry import AXIS,COLOR,wing,read_model

DETAILS={
    'tianshu':('PorchF818 HallA17 GardenBridge GardenDoor GardenHole TianshuHall '
               'TianshuStair TianshuPass TianshuRead PondG14'),
    'wenzheng':'PorchDoor PorchOffice Wenzheng WenzhengCorner WenzhengHall WenzhengNorth'}
RIG={'tianshu':'92_tianshu','wenzheng':'93_wenzheng'}
BLOCKS={'tianshu_read':('tianshu',42),'east_arcade':('tianshu',31),
        'wenzheng':('wenzheng',11),'wenzheng_study':('wenzheng',18),
        'wenzheng_bays':('wenzheng',2)}


def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def check(cond,why):
    if not cond:raise ValueError(why)


def revision(site):
    spec=json.loads((site/'splice.json').read_text())
    check(not spec['preview'] and digest(site/'mesh.bin')==spec['mesh'] and
          digest(site/'campus.json')==spec['catalogue'],'incorrect update')
    data,read=read_model(site)
    meta=data['meta']
    check('horizon' in meta and 'town' in meta['horizon'] and
          meta['readers']['aisles'] and len(data['route'])==6330,'requires installed campus')
    for building,keys in DETAILS.items():
        check(set(keys.split())<=set(data['cameras']),'missing cameras for '+building)
    return data,read


def watt(key,z):
    if key=='tianshu_read':
        if z<5:return 372.
        if z<11:return 398.
        return 195.
    if key=='wenzheng_study':return 138. if z>7 else 122.
    if key=='wenzheng_bays':return 49.
    return 78. if key=='wenzheng' else 61.


def strips(key,n,record):
    v,f,m=wing_mesh(record)
    quads=f[m==COLOR['light']]
    check(len(quads)==6*n and np.all(quads>=0),('lamp surfaces',key))
    for i,slot in enumerate(quads.reshape(n,6,4),1):
        # Every strip must be a closed eight-vertex box with one lower face.
        points=v[np.unique(slot)].astype(float)
        lo,hi=points.min(axis=0),points.max(axis=0)
        check(len(points)==8 and np.all(hi>lo) and np.all((points==lo)|(points==hi)),
              ('rotated or merged fitting',key,i))
        faces=v[slot]
        # A repeated end face, a diagonal slice and a bow-tie can all
        # have the same bounding box and the right number of corners.
        check(len(np.unique(points,axis=0))==8 and
              all(len(set(q))==4 for q in slot) and
              np.all(np.count_nonzero(faces!=np.roll(faces,1,axis=1),axis=2)==1),
              ('edges',key,i))
        sides=np.concatenate([np.all(faces==p,axis=1) for p in (lo,hi)],axis=1)
        check(np.all(sides.sum(0)==1) and np.all(sides.sum(1)==1),('open casing',key,i))
        x,y,_=(lo+hi)*.5
        w,d,_=hi-lo
        z=lo[2]-.018
        check(w>.15 and d>.01 and .02<z<15,('dimensions',key,i))
        yield dict(name=f'{key}.{i:02}',origin=key,index=i,kind='strip',
                   point=[float(x),float(y),float(z)],span=[float(.97*w),float(.97*d)],
                   watts=watt(key,z),sky=False)


def schedule(data,read):
    parts={p['key']:p for p in data['parts']}
    rooms={key:[] for key in RIG}
    for key,(owner,n) in BLOCKS.items():
        part=parts[key]
        check(part['instances']==1 and part['tags'][0]==(9 if owner=='tianshu' else 10),key)
        rooms[owner].extend(strips(key,n,read(part)))

    def fill(owner,name,x,y,z,w,d,power,sky=False):
        rooms[owner].append(dict(name=name,origin='estimate',index=0,kind='fill',
                                 point=[x,y,z],span=[w,d],watts=power,sky=sky))

    # Keep all fills inside the stair openings and under the actual decks.
    for j,x in enumerate((-14.47,16.23),1):
        fill('wenzheng','文正梯厅.'+str(j),x,128.45,8.75,2.93,4.45,351.)
    for side,tag in [(-1,'南'),(1,'北')]:
        for j,z in enumerate((4.38,9.94),1):
            fill('tianshu','天枢梯厅.'+tag+str(j),-30.43,57.+side*30.82,z,4.74,4.63,621.)
        fill('tianshu','梯顶天光.'+tag,-30.16,57.+side*31.25,13.88,4.63,3.9,950.,True)
    for j in range(-2,3):
        fill('tianshu','高厅天光.'+str(j+3),-34.53,57.+j*10.48,20.64,11.4,8.8,1640.,True)
    fill('tianshu','桥下漫射',-45.025,57.,4.53,3.1,14.4,532.,True)
    fill('tianshu','连桥漫射',-45.025,57.,8.37,3.1,14.4,684.,True)
    for owner,items in rooms.items():
        check(len({item['name'] for item in items})==len(items),owner)
        for item in items:
            x,y,z=item['point']
            item['world_m']=[*wing(x,y),z]
            check(owner!='wenzheng' or z<9.7,'lamp above parapet')
    return rooms


def report(site,doc):
    data,read=revision(site)
    rooms=schedule(data,read)
    for building,items in rooms.items():
        print(building,len(items),Counter(p['origin'] for p in items),
              'watts',sum(item['watts'] for item in items))
    with doc.open('x') as f:
        json.dump(dict(model=digest(site/'mesh.bin'),scene=digest(site/'campus.json'),
                       lights=rooms,details=DETAILS,estimated=True),f,ensure_ascii=False,indent=1)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path)
    p.add_argument('doc',type=Path)
    report(**vars(p.parse_args()))
