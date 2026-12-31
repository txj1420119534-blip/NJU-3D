"""Independent GeoPackage-to-drawing check in metres.

Recover the two coordinates printed on each sheet from stored UTM XYZ.
Do not use the forward projection routine from sections/schedule.py.
"""
import math
from pathlib import Path
import struct

import numpy as np


# steps exclude one initial station at the head of each directed link
EDITION={
    'SZ01-geo/1':dict(drawing='SZ01-cuts/1',sections=16,plans=19,steps=425798,
                      observations=311,fit=185,reread=0,held=126,clear_held=101,blocked=72),
    'SZ01-geo/2':dict(drawing='SZ01-cuts/2',sections=24,plans=24,steps=426180,
                      observations=498,fit=309,reread=14,held=175,clear_held=137,blocked=116)}


def require(ok,note):
    if not ok:raise ValueError(note)


def routes(home,folder):
    base=folder if folder is not None else Path(home)/'qa/guide'
    return dict(graph=base/'pathways.json',samples=base/'verify.txt',
                guide=(base if folder is not None else Path(home)/'qa')/'final-guide.json')


def decode(raw,plan):
    order,typ=struct.unpack_from('<BI',raw)
    require(order==1,'byte order')
    if plan:
        require(typ in (1003,0x80000003),'PolygonZ')
        rings,n=struct.unpack_from('<II',raw,5)
        require(rings==1 and n==5,'closed rectangle')
        offset=13
    else:
        require(typ in (1002,0x80000002),'LineStringZ')
        n=struct.unpack_from('<I',raw,5)[0]
        require(n==2,'cut endpoints')
        offset=9
    require(len(raw)==offset+n*24,'vertex stride')
    return np.frombuffer(raw,dtype='<f8',offset=offset).reshape(n,3)


def errors(points,attrs,row,asset,origin):
    code=row['code']
    axis=row['axis']
    require(attrs['no']==asset['map_id'] and attrs['asset']==row['asset'] and
            attrs['title']==row['title'] and attrs['code']==code,('wrong sheet',code))
    origin=np.asarray(origin,float)
    require(origin.shape==(3,) and origin[2]==0.,'relative height')
    x0,y0,z0,heading=asset['anchor']
    heading+=row.get('yaw',0.)
    delta=np.asarray(points)-origin-[x0,y0,z0]
    require(np.isfinite(delta).all(),code)
    # Mirror the printed direction on X cuts. Y cuts read along increasing X.
    z=delta[:,2]
    x=delta[:,0]*math.cos(heading)+delta[:,1]*math.sin(heading)
    y=delta[:,1]*math.cos(heading)-delta[:,0]*math.sin(heading)
    (u,v),(U,V)=row['bounds']
    at=row['value']
    if axis=='z':
        require(len(points)==5 and np.array_equal(points[0],points[4]),code)
        expected=np.array([[u,v,at],[U,v,at],[U,V,at],[u,V,at]])
        got=np.stack([x,y,z],axis=1)[:4]
        # OGR providers are allowed to reverse or rotate an exterior ring.
        distance=min(float(np.linalg.norm(np.roll(order,j,axis=0)-expected,axis=1).max())
                     for order in (got,got[::-1]) for j in range(4))
        fields=[attrs['level_m']-row['base']-z0,attrs['plane_m']-at-z0]
    else:
        require(axis in ('x','y') and len(points)==2 and attrs['axis']==axis,code)
        got=np.stack([x,-y,z] if axis=='x' else [y,x,z],axis=1)
        expected=[[at,u,v],[at,U,v]]
        distance=float(np.linalg.norm(got-expected,axis=1).max())
        require(abs(attrs['yaw_deg']-math.degrees(row.get('yaw',0.)))<1e-8,code)
        fields=[attrs['value_m']-at,attrs['z_min']-v-z0,attrs['z_max']-V-z0]
    require(all(math.isfinite(f) for f in fields),code)
    peak=max(distance,*map(abs,fields))
    require(peak<1e-8,('coordinate or level',code,peak))
    return peak


def compare(book,version,read,origin):
    edition=EDITION[version]
    require(book['version']==edition['drawing'],version)
    rows={s['code']:s for s in book['slices']}
    require(len(rows)==len(book['slices'])==edition['sections']+edition['plans'],'drawing schedule')
    result={}
    for key,n in [('sections',edition['sections']),('floor_windows',edition['plans'])]:
        records={}
        count=0
        for attrs,raw in read(key):
            code=attrs['code']
            row=rows.pop(code)
            plan=row['axis']=='z'
            require(plan==(key=='floor_windows'),code)
            xyz=decode(raw,plan)
            count+=len(xyz)
            records[code]=errors(xyz,attrs,row,book['assets'][row['asset']],origin)
        require(len(records)==n,key)
        result[key]=dict(vertices=count,max_m=max(records.values()),sheets=records)
    require(not rows,'missing cuts')
    return result
