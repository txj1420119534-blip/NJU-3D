"""Xianlin Avenue, neighbourhood roofs, and distant urban context in campus XY."""
from __future__ import annotations

from collections import Counter, defaultdict
from math import cos, hypot, radians, sin
from pathlib import Path
from random import Random
import sys
import time
import json

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from ground import Site, parser, terrain, dem, GRID, SURVEY
from cartography import frame_of, load
from mesh import Mesh, polygons

CREDIT='© OpenStreetMap contributors · ODbL 1.0 · height studies and Copernicus terrain adaptation'
LIMIT=900000
HOMES={'residential','apartments','dormitory'}
SEPARATE={'w187486133'}  # station separately modelled by approaches
WINDOW=('glass','glass_dark','glass_soft','glass_green','glass','glass_soft')


def envelope(code,tag,geom,near):
    typ=tag.get('building','yes')
    x,y=geom.centroid.coords[0]
    area=geom.area
    front=near and -724<y<-505 and -290<x<345 and typ in ('commercial','retail')
    heyuan=(-1300<y<-560 and -417<x<355 and typ in HOMES)
    small=near and y>1010 and area<265
    residential=typ in HOMES or (near and 340<x<694 and 400<y<644)
    # Never inflate a known height or silently convert an ambiguous multi-value tag.
    value=tag.get('building:levels','')
    levels=int(value) if value.isdigit() else None
    height=float(tag['height']) if tag.get('height','').replace('.','',1).isdigit() else None
    storey=3.08 if residential else 4.19 if typ=='retail' else 3.79
    if height is not None:
        floors=levels or max(1,round(height/storey))
    elif levels:
        floors=levels
        height=floors*storey+.69
    else:
        if code in ('w188142631','w1241795692'):
            floors=1
        elif small:
            floors=2
        elif front:
            floors=3
        elif heyuan:
            floors=6
        elif residential:
            floors=3 if area<225 else 6
        elif typ in ('school','university','hospital'):
            floors=4
        elif typ in ('hangar','industrial','grandstand','toilets'):
            floors=1
        elif typ=='stadium':
            floors=4
        elif near and y>1230 and area>528:
            floors=5
        elif near and x>450 and -140<y<465:
            floors=5 if area>693 else 3
        else:
            floors=1 if area<134 else 2 if area<395 else 4 if area<770 else 5
        height=floors*storey+.69
    state='height' if tag.get('height') else 'floors' if levels else 'estimate'
    return dict(height=height,floors=floors,evidence=state,typ=typ,
                retail=front,home=heyuan,residential=residential,small=small)


def sample(site,far,x,y):
    values=site.height(x,y)
    other=(x<GRID[0])|(y<GRID[1])|(x>GRID[2])|(y>GRID[3])
    if other.any():
        values[other]=dem(far,x[other],y[other])-.23
    return values


def collect(site,base):
    remote=json.loads((HERE/'far.json').read_text(encoding='utf8'))
    if site.library.get('origin_id',remote['origin_id'])!=remote['origin_id']:
        raise ValueError('Check the origin of the campus frame')
    layers=load(base)
    # Do not mutate source polygons while trimming a few road/kerb conflicts.
    protected=sh.union_all([site.geo['w89910837'],layers['all_water'],layers['road'],layers['cuts'],
                           *[site.geo[k].buffer(4.15) for k in site.keys('rail','bridge','tunnel',where='all')]])
    sh.prepare(protected)
    remote_grid=terrain.load(SURVEY/'context/horizon.json')
    rows=[(k,site.geo[k],site.tags[k],True) for k in site.keys('building',where='context') if k not in SEPARATE]
    rows.extend((q['id'],sh.Polygon(q['rings'][0],q['rings'][1:]),q['tags'],False) for q in remote['items'])
    seen=set()
    for k,source,tags,near in rows:
        if k in seen or k in site.core or k in SEPARATE:
            raise ValueError(('Duplicate outline',k))
        seen.add(k)
        poly=source
        if protected.intersects(poly):
            # Local buffer only. Keep the narrow outer masonry strips off the road.
            x0,y0,x1,y1=poly.bounds
            local=protected.intersection(sh.box(x0-1,y0-1,x1+1,y1+1))
            poly=poly.difference(local.buffer(.199,quad_segs=2))
        parts=[q for q in polygons(poly) if q.area>4]
        if len(parts)!=1:
            raise ValueError(('Check footprint after clipping',k))
        poly=sh.orient_polygons(parts[0])
        v=sh.get_coordinates(sh.segmentize(poly,7. if near else 21.))
        elev=sample(site,remote_grid,*v.T)
        base_z=float(np.quantile(elev,.60))
        basement=float(elev.min()-(1.66 if near else 7.8))
        center=poly.representative_point().coords[0]
        style=envelope(k,tags,poly,near)
        # A low shed on a steep slope needs a visible roof. This is architectural
        # placement only. It never edits the reference height or the site field.
        base_z=max(base_z,float(elev.max())+.72-style['height'])
        yield dict(id=k,near=near,geom=poly,center=center,terrain=base_z,low=basement,
                   removed=max(0.,source.area-poly.area),**style)


class Side:
    """Outward-facing wall detail in a horizontal left-to-right edge frame."""
    def __init__(self,m,a,b):
        self.m=m
        self.x,self.y=a
        self.w=hypot(b[0]-a[0],b[1]-a[1])
        self.c=(b[0]-a[0])/self.w
        self.s=(b[1]-a[1])/self.w

    def pt(self,u,z,d):
        return (self.x+u*self.c+d*self.s,self.y+u*self.s-d*self.c,z)

    def face(self,tag,l,r,z,h,d=.034):
        if r-l<.039 or h<.018:
            return
        self.m.patch(tag,[self.pt(l,z,d),self.pt(r,z,d),self.pt(r,z+h,d),self.pt(l,z+h,d)])

    def lip(self,tag,l,r,z,depth=.157):
        self.m.patch(tag,[self.pt(l,z,depth),self.pt(r,z,depth),self.pt(r,z,0),self.pt(l,z,0)])


def avenue(q,row,rng,eave):
    """Red shops and recessed glazing along the frontage facing the tracks."""
    w=q.w
    base=row['terrain']
    levels=row['floors']
    pitch=(eave-base)/levels
    if w<2.18:
        return
    n=max(1,round(w/3.86))
    for j in range(levels):
        z=base+pitch*j
        q.face('slate',0,w,z+.011,.177)
        for k in range(n):
            l,r=k*w/n+.29,(k+1)*w/n-.29
            sill=z+(.17 if j==0 else .72)
            h=z+pitch-.419-sill
            q.face('room' if rng.random()>.083 else 'room_light',l,r,sill,h,.053)
            q.face(rng.choice(('glass','glass_green','glass_dark')),l,r,sill,h,.097)
            mid=(l+r)/2
            q.face('alum',mid-.027,mid+.027,sill,h,.115)
            if j==0:
                q.face(rng.choice(('maroon','frame','terracotta','pine')),l-.17,r+.17,z+pitch-.674,.591,.125)
                q.face('inlay',l+.31,r-.31,z+pitch-.387,.089,.132)
                q.lip('steel',l-.15,r+.15,z+pitch-.724)
    for i in range(0,n,2):
        a=i*w/n
        q.face('clay',a,a+.347,base,eave-base,.127)
    q.face('frame',0,w,eave-.11,.18,.151)
    q.face('slate',0,w,row['low']+.01,base-row['low'],.029)
    q.face('steel',0,w,eave+.043,.27,.076)
    for i in range(0,n,3):
        mid=w*(i+.5)/n
        q.face('room',mid-1.1,mid+1.1,base+.023,2.77,.126)
        q.face('glass_green',mid-.96,mid+.96,base+.053,2.49,.137)
        q.face('alum',mid-.035,mid+.035,base+.033,2.49,.151)
        q.face('steel',mid-1.23,mid+1.23,base+2.77,.203,.136)
        q.lip('alum',mid-1.23,mid+1.23,base+2.96)


def apartment(q,row,rng,eave):
    w=q.w
    if w<1.7:
        return
    levels=row['floors']
    base=row['terrain']
    height=(eave-base)/levels
    n=max(1,round(w/3.39))
    bay=w/n
    q.face('slate',0,w,base-.16,.44,.044)
    for j in range(n):
        l,r=bay*(j+.143),bay*(j+.857)
        broad=(j%4==1 or n==1) and w>3.1
        if broad:
            q.face(rng.choice(('cement','flint','slate')),l-.22,r+.22,base,eave-base,.036)
        for k in range(levels):
            z=base+height*k
            sill=z+.716
            h=height-1.086
            q.face(rng.choice(('room','room','cool','blind','room_light' if j%5==0 else 'room')),l,r,sill,h,.056)
            q.face(rng.choice(WINDOW),l,r,sill,h,.089)
            if not broad:
                q.face('frame',(l+r)/2-.032,(l+r)/2+.032,sill,h,.101)
            else:
                q.face('ivory',l-.183,r+.183,z+.078,.294,.125)
                q.face('steel',l-.156,r+.156,z+1.086,.067,.128)
                q.lip('concrete',l-.156,r+.156,z+.364)
                q.face('alum',l+.114,l+.17,z+.369,.742,.133)
                q.face('alum',r-.17,r-.114,z+.369,.742,.133)
    q.face('slate',0,w,eave-.14,.136,.108)


def local(q,row,rng,eave):
    if q.w<2.7:
        return
    levels=row['floors']
    base=row['terrain']
    pitch=(eave-base)/levels
    n=max(1,round(q.w/3.91))
    w=q.w/n
    for h in range(levels):
        z=base+h*pitch
        q.face('joint',0.,q.w,z+.17,.146,.061)
        for i in range(n):
            a,b=(i+.179)*w,(i+.821)*w
            lo=z+.857
            q.face('room',a,b,lo,pitch-1.286,.042)
            q.face(rng.choice(WINDOW),a,b,lo,pitch-1.286,.081)
            if w>4.03:
                q.face('alum',w*(i+.5)-.042,w*(i+.5)+.042,lo,pitch-1.286,.096)
    if n>2 and row['residential']:
        q.face('flint',0,.233,base,eave-base,.113)


def distance_lod(q,row,rng,eave,level):
    """Floor rhythm readable at 1–4 km. No individual distant room meshes."""
    if q.w<max(3.1,level*4.36):
        return
    base=row['terrain']
    levels=row['floors']
    pitch=(eave-base)/levels
    if levels>=20:
        for i in range(round(q.w/7.31)):
            x=(i+.46)*7.31
            q.face('glass_soft',x-1.83,min(q.w-.21,x+1.77),base+1.8,eave-base-3.31,.084)
    stride=1 if levels>=20 else level
    for i in range(0,levels,stride):
        h=min(1.91,pitch*.46)
        q.face('distant_glass' if i%3 or levels<20 else 'glass_soft',
               .6,q.w-.6,base+pitch*(i+.28),h,.055)
    if q.w>14. and level==1:
        for j in range(1,round(q.w/7.2)):
            x=j*q.w/round(q.w/7.2)
            q.face('distant',x-.39,x+.39,base,eave-base,.104)


def roof(m,row,rng,end,frame,w,d):
    poly=row['geom']
    if row['typ']=='stadium':
        for j in range(4):
            off=.5+j*1.67
            ring=poly.buffer(-off,join_style='mitre').difference(poly.buffer(-off-.83,join_style='mitre'))
            m.horizontal('steel' if j%2 else 'panel',ring,end+.09*j,end-.24)
        return
    if row['near']:
        inset=poly.buffer(-.27,join_style='mitre')
        m.horizontal('slate' if row['home'] else 'distant_roof',inset,end-.418)
    elif row['floors']>1:
        m.horizontal('distant_roof',poly,end+.089)
    if row['home'] or row['retail']:
        # Projected stairheads with paired pitched planes, confirmed on XL-1.
        n=max(1,round(w/14.8))
        for j in range(n):
            c,s=cos(radians(frame[2])),sin(radians(frame[2]))
            shift=w*((j+.5)/n-.5)
            x,y=frame[0]+shift*c,frame[1]+shift*s
            if poly.boundary.distance(sh.Point(x,y))<3.64 or not sh.contains_xy(poly,x,y):
                continue
            t=Mesh((x,y,frame[2]),end-.46)
            t.box('panel' if j%3 else 'stone_858582',0.,0.,0.,4.23,3.97,2.23)
            for side in (-1,1):
                pts=[(-2.35,2.37*side,2.15),(2.35,2.37*side,2.15),(2.35,0.,3.21),(-2.35,0,3.21)]
                t.patch('frame',pts[::-1] if side>0 else pts)
                face=[(2.11*side,-2.05,2.16),(2.11*side,2.05,2.16),(2.11*side,0.,3.188)]
                t.patch('concrete',face if side>0 else face[::-1])
            if j%2:
                t.box('alum',0.,0.,3.169,.099,1.33,.82)
            m.merge(t)
        return
    x,y=row['center']
    radius=poly.boundary.distance(sh.Point(x,y))
    if radius<2.2 or row['height']<6.19:
        return
    if row['near'] or row['floors']>=8:
        u=min(radius*1.23,12.9)
        h=3.61 if row['floors']>=8 else 1.61
        m.box('flint',x,y,end-.481,u,.72*u,h,frame[2])
        m.box('panel',x,y,end+h-.552,u+.27,.72*u+.27,.196,frame[2])
    elif rng.random()<.43:
        w=min(7.11,radius*1.23)
        m.box('distant_roof',x,y,end-.15,w,.72*w,1.69,frame[2])


def one(m,row,level):
    rng=Random(row['id'])
    p=row['geom']
    frame,w,d=frame_of(p)
    wall=('clay' if row['retail'] else rng.choice(('white','panel','ivory')) if row['home']
          else rng.choice(('plaster','ivory','panel','stone','concrete')) if row['near']
          else rng.choice(('distant','distant','lip','stone','panel','granite')))
    crest=row['terrain']+row['height']
    end=crest-(.46 if row['near'] else 0.)
    m.horizontal(wall,p,end,row['low'])
    if row['near']:
        shell=p.difference(p.buffer(-.253,join_style='mitre'))
        m.horizontal('flint' if row['home'] else 'lip',shell,crest,end-.144)
    roof(m,row,rng,crest,frame,w,d)
    if row['typ']=='stadium':
        for k,ring in enumerate([p.exterior,*p.interiors]):
            points=list(ring.coords)
            for a,b in zip(points,points[1:]):
                q=Side(m,a,b)
                n=max(1,round(q.w/2.21))
                low=row['terrain']
                q.face('slate',0,q.w,low,end-low-.24)
                for j in range(n):
                    l,r=j*q.w/n,(j+1)*q.w/n
                    q.face('glass_soft' if k else 'glass_green',l+.09,r-.09,low+1.21,end-low-2.48,.071)
                    q.face('alum',l,l+.168,low+.36,end-low-.41,.124)
                for h in (3.99,7.94,11.57,14.55):
                    q.face('panel',0,q.w,low+h,.39,.134)
                    q.lip('steel',0,q.w,low+h+.37)
                q.face('post',0,q.w,end-.51,.94,.096)
                m.bar('alum',(a[0],a[1],end+.42),(b[0],b[1],end+.42),.25,.44)
                if not k:
                    m.bar('post',(a[0],a[1],low+.09),(b[0],b[1],end-.09),.43,.34)
            if k:
                for dist in np.linspace(0,ring.length,13,endpoint=False):
                    a=ring.interpolate(dist)
                    m.tube('alum',(a.x,a.y,end),(a.x,a.y,end+2.48),.069,n=5)
        return
    for ring in [p.exterior,*p.interiors]:
        points=list(ring.coords)
        for a,b in zip(points,points[1:]):
            if hypot(a[0]-b[0],a[1]-b[1])<.2:
                continue
            q=Side(m,a,b)
            if row['retail']:
                avenue(q,row,rng,end)
            elif row['home']:
                apartment(q,row,rng,end)
            elif row['near']:
                local(q,row,rng,end)
            else:
                distance_lod(q,row,rng,end,level)


def generate(rows):
    for detail in (1,2,4,8):
        batches=defaultdict(Mesh)
        count=0
        for row in rows:
            x,y=row['center']
            size=450 if row['near'] else 1100
            name=('District' if row['near'] else 'Far')+'_%+03d_%+03d'%(x//size,y//size)
            one(batches[name],row,detail)
        for m in batches.values():
            count+=len(m.faces)+sum(len(t[1]) for t in m.batches)
        if count<LIMIT:
            return batches,detail
        print('Reducing distant ribbon count',count,flush=True)
    raise ValueError('Exceeded triangle budget')


def main(opt):
    if opt.output.exists() and any(opt.output.iterdir()):
        raise FileExistsError(opt.output)
    start=time.monotonic()
    site=Site(opt.vectors,opt.library,opt.landmarks,opt.base)
    if opt.output.with_suffix('.audit.json').exists():
        raise FileExistsError(opt.output.with_suffix('.audit.json'))
    rows=list(collect(site,opt.base))
    print('outlines',len(rows),'near',sum(r['near'] for r in rows),
          Counter(r['evidence'] for r in rows),round(time.monotonic()-start,1),flush=True)
    batches,detail=generate(rows)
    counts=Counter()
    for name,m in sorted(batches.items()):
        # Float rounding at distant coordinates can collapse nearly straight
        # Delaunay slivers. Remove only faces with numerically zero area.
        v,f,tags,soft=m.arrays()
        a,b,c=v[f].transpose(1,0,2)
        ok=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1.e-8
        counts['zero']+=int((~ok).sum())
        out=Mesh()
        out.mats=m.mats.copy()
        out.batch(tags[ok],v,f[ok],soft[ok])
        info=out.save(opt.output,'Skyline_'+name,'Skyline',note=CREDIT)
        counts[name.split('_')[0]]+=info['triangles']
    report=dict(outlines=len(rows),district=sum(r['near'] for r in rows),triangle_counts=counts,
                adjusted=[{'id':r['id'],'trim_m2':round(r['removed'],3)} for r in rows if r['removed']>.001],
                height_sources=Counter(r['evidence'] for r in rows),batches=len(batches),lod_stride=detail,
                items=[{k:v for k,v in row.items() if k!='geom'} for row in rows])
    with opt.output.with_suffix('.audit.json').open('x',encoding='utf8') as f:
        json.dump(report,f,ensure_ascii=False,allow_nan=False)
    print(counts,'batches',len(batches),'stride',detail,'runtime',round(time.monotonic()-start,1),flush=True)


if __name__=='__main__':
    p=parser(__doc__)
    p.add_argument('output',type=Path)
    main(p.parse_args())
