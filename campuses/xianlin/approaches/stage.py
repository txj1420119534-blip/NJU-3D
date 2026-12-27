"""Register the rail corridor, underpass and covered courts on the finished ground."""
from hashlib import sha256
from math import cos, sin, radians, hypot, ceil
from pathlib import Path
import sys

import numpy as np
from pyproj import Transformer
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
import shapely as sh
from shapely.affinity import affine_transform
from shapely.geometry import mapping

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'landmarks'),str(HERE.parent/'campus')]
import prepare
import ground

# © OpenStreetMap contributors, ODbL 1.0, map API extract 2026-12-27.
# Public entrances 1/2, rail stops and station centre. No contributor metadata.
NODES=[
    (8040237016,1,'2020-10-23',118.9539276,32.1110159),
    (8040237017,1,'2020-10-23',118.9542349,32.1110672),
    (8040237018,1,'2020-10-23',118.9544771,32.1109100),
    (8040237019,1,'2020-10-23',118.9544513,32.1110527),
    (9164739489,4,'2026-02-02',118.9544479,32.1109794),
]
TRACKS=['w863035760','w863066554']
AXIS=radians(10.)
STRAIGHT=62.


def carve(site,data):
    info=data['index']['groups'][0]
    x,y=info['anchor']
    c,s=cos(info['yaw']),sin(info['yaw'])
    courts=[]
    # Clear two service lanes, one pedestrian axis and the two narrow galleries.
    gates={0:[(-24.5,19.6),(45.6,15.8)],1:[(44.2,16.5),(121.,18.4)],
           3:[(96.4,8.)],4:[(-2.3,8.)],6:[(44.2,16.5)]}
    for i,row in enumerate(data['buildings']):
        area=site.geo[row['id']]
        for cx,width in gates.get(i,[]):
            rect=sh.box(cx-width/2,-52,cx+width/2,52)
            area=area.difference(affine_transform(rect,[c,-s,s,c,x,y]))
        for part in sh.get_parts(area):
            if part.area>1:
                courts.append(prepare.plate(dict(id=row['id'],tags=row['tags'],geometry=mapping(part))))
    blocks=sh.union_all([sh.Polygon([row['vertices'][i] for i in row['loops'][0]]) for row in courts])
    for key in ('w448870005','w479395146','w608727875','w690292109'):
        if key in site.geo and site.geo[key].intersects(blocks):
            raise ValueError(('covered path obstructed',key))
    return courts


def stairs(site,data):
    result=[]
    for i,row in enumerate(data['stairs']):
        a,b=row['axis']
        length=hypot(b[0]-a[0],b[1]-a[1])
        top=site.point(*a)+.046
        bottom=-9.52 if i<2 else -7.58
        count=ceil((top-bottom)/.171)
        tread=(length-1.42)/count
        if tread<.274:
            raise ValueError((row['id'],tread))
        result.append(dict(**row,length=length,top=top,bottom=bottom,count=count,tread=tread,
                           far=site.point(*b),riser=(top-bottom)/count))
    parts=['w194512382','w194512378']
    a,b=[list(site.geo[k].coords) for k in parts]
    center=[a[1],site.geo['w187478923'].coords[0],b[1]]
    slopes=[]
    for i,line in enumerate([a,b,center]):
        floor=[-9.52,-7.58,-9.52][i]
        geom=sh.LineString(line)
        for j in range(65):
            t=j/64
            p=geom.interpolate(t,normalized=True)
            z=floor+(1.94*t if i==2 else 0.)
            slopes.append(site.point(p.x,p.y)-z-3.43)
    if min(slopes)<.27:
        raise ValueError(('Tunnel cover too small',min(slopes)))
    return dict(stairs=result,branches=[a,b],spine=center,min_cover=min(slopes))


def track(site,origin):
    proj=Transformer.from_crs(4326,32650,always_xy=True)
    endpoints=np.array([proj.transform(lon,lat) for _,_,_,lon,lat in NODES])-origin
    cx,cy=endpoints[-1]
    c,s=cos(AXIS),sin(AXIS)
    local=np.array([[c,-s],[s,c]])
    lines=[]
    for key in TRACKS:
        m=(np.array(site.geo[key].coords)-[cx,cy])@local
        if m[-1,0]<m[0,0]:
            m=m[::-1]
        lines.append(PchipInterpolator(m[:,0],m[:,1]))
    low=ceil(max(q.x[0] for q in lines))
    high=int(min(q.x[-1] for q in lines))
    u=np.linspace(low,high,round((high-low)/2.)+1)
    initial=np.stack([p(u) for p in lines],axis=1)
    avg=gaussian_filter1d(initial.mean(1),4)
    factor=ground.blend((abs(u)-STRAIGHT)/60.)
    v=avg*factor
    dx=np.gradient(v,u)
    width=np.maximum(4.30,(initial[:,0]-initial[:,1])/np.hypot(dx,1.))
    gap=16.+factor*(width-16.)
    center=np.array([u,v]).T@local.T+[cx,cy]
    angle=AXIS+np.arctan(dx)
    normal=np.stack([-np.sin(angle),np.cos(angle)],axis=1)
    pair=np.stack([center+normal*gap[:,None]*i/2 for i in (1,-1)],axis=1)
    err=np.array([sh.distance(sh.points(pair[:,i,:]),site.geo[k]) for i,k in enumerate(TRACKS)])
    ground_z=np.stack([site.height(*arm.T) for arm in pair.swapaxes(0,1)])
    terrain=site.height(*center.T)
    smooth=gaussian_filter1d(terrain,30)+9.11
    z0=site.point(cx,cy)+9.11
    z=z0+ground.blend((abs(u)-85.)/91.)*(smooth-z0)
    path=np.r_[0,np.cumsum(np.linalg.norm(np.diff(center,axis=0),axis=1))]
    if np.max(abs(np.gradient(z,path)))>.035 or np.min(z-ground_z)<7.26:
        raise ValueError(('track clearance',np.max(abs(np.gradient(z,path))),np.min(z-ground_z)))
    # Keep columns out of stair voids, arterial roads and the cross-street tunnel.
    avoid=[]
    for k in site.keys('road','tunnel','building',where='all'):
        poly=site.geo[k]
        if poly.distance(sh.LineString(center))>35.:
            continue
        if site.kind[k]=='road':
            typ=site.tags[k].get('highway')
            width={'primary':7.,'trunk':7.,'secondary':5.3,'tertiary':4.,'residential':3.4}.get(typ)
            if width is None:
                continue
        elif site.kind[k]=='building':
            width=1.
        else:
            width=3.7
        avoid.append(poly.buffer(width+1.08))
    no=sh.union_all(avoid)
    free=~sh.contains_xy(no,*center.T)
    for arm in pair.swapaxes(0,1):
        free &= (gap<7.) | (~sh.contains_xy(no,*arm.T))
    supports=[]
    limits=[]
    for side in (-1,1):
        domain=(side*u>77)
        prev=np.argmin(abs(u-side*68))
        while True:
            distance=side*(path-path[prev])
            ids=np.where(free & domain & (distance>=15.))[0]
            if not len(ids):
                break
            i=ids[np.argmin(abs(distance[ids]-27))]
            points=[center[i]] if gap[i]<7. else list(pair[i])
            for pt in points:
                supports.append([*pt,site.point(*pt),z[i],angle[i],gap[i] if gap[i]<7. else 0.])
            limits.append(distance[i])
            prev=i
    if max(limits)>59:
        raise ValueError(('blocked span',max(limits)))
    # Metric pitch and paired coordinates allow rendering without GIS in bpy.
    result=dict(anchor=[cx,cy],yaw=AXIS,forecourt=site.point(cx,cy)+.30,
                station_z=z0,entries=points_local(endpoints,local),supports=supports,
                samples=np.column_stack((u,path,z,angle,gap,pair.reshape(-1,4))).tolist())
    result['report']=dict(length_m=path[-1],supports=len(supports),max_span=max(limits),
        max_abs_grade=float(np.max(abs(np.gradient(z,path)))),
        min_below_rail=float(np.min(z-ground_z)),max_adjustment=float(err.max()),
        outside_approach_rms=float(np.sqrt(np.mean(err[:,abs(u)>132]**2))))
    return result


def points_local(points,rotation):
    known=((points[:2]-points[-1])@rotation).tolist()
    return [dict(id='n'+str(NODES[i][0]),uv=q) for i,q in enumerate(known)]


if __name__=='__main__':
    vectors,index,groups,base,dest=map(Path,sys.argv[1:])
    site=ground.Site(vectors,index,index,base)
    data=ground.read(groups)
    if ground.read(index)!=data['index']:
        raise ValueError('Mixed approach manifests')
    data['ground_sha256']=sha256((base/'field.npy').read_bytes()).hexdigest()
    data['courts']=carve(site,data)
    data['under']=stairs(site,data)
    data['rail']=track(site,data['index']['origin'])
    print(data['rail']['report'],data['under']['min_cover'])
    prepare.write(dest,data)
