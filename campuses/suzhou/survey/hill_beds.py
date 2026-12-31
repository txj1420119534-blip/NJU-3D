"""Tapered planter rims, supports, ground lights and bedding on the ridge.

Update only the matched placements in the N8 arrays. Each tree stays a
true instance. No copied crowns are embedded in the deck meshes.
"""
from math import cos,sin,pi
from pathlib import Path
from random import Random
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hill_plan import BEDS,SKY,PLANTS,arcs,island,trail,rim,require,ridge
from hill_shell import xyz,ring,surface,geom,extract,blank,trim,join,C


def triples(k):
    u,d=BEDS[k][-3:-1]
    limit=sh.Polygon(island(BEDS[k],.253))
    out=[]
    for i in range(3):
        a=i*2*pi/3+(.47 if k==3 else .96)
        for r in np.arange(.81,.32,-.03):
            x=u+r*cos(a)
            y=-d+r*sin(a)
            if limit.contains(sh.Point(x,y)):break
        require(limit.contains(sh.Point(x,y)),'tripod')
        out.append((x,y,rim(k,y)-.118))
    return out


def basins():
    part=blank('ridge_planters')
    for k,b in enumerate(BEDS):
        at=lambda h:lambda x,y:rim(k,y)+h
        face=lambda i:island(b,i)
        ring(part,'cloud',face(.011),face(.172),at(-.59),at(-.019))
        ring(part,'white',face(0.),face(.175),at(-.026),at(0.))
        ring(part,'alum',face(.008),face(.186),at(-.07),at(-.059))
        xyz(part,'moss',sh.Polygon(face(.165)),at(-.63),at(-.079))
        u,d=b[-3:-1]
        if u is None:continue
        z=rim(k,-d)-.077
        for x,y,f in triples(k):
            end=(u+.086*(x-u),-d+.086*(y+d),z+1.897)
            part.tube('teak',(x,y,f),end,.033,.026,n=9)
            part.cylinder('slate',x,y,f-.044,f+.127,.048,10)
        part.cylinder('bark',u,-d,z+1.81,z+1.914,.129,16)
        part.cylinder('iron',u,-d,z+1.826,z+1.864,.134,16)
    return extract(part)


def bollards(source):
    v,f,m,t=source
    # Two northern benches stay on their pedestals. The seat by the
    # west opening and the tall streetlight are absent in the F sequence.
    require(len(f)==41 and np.all(v[f[:12],1]>-60) and
            np.all(v[f[12:],1]<-110),'old furniture bases')
    part=blank('ridge_furniture')
    runners=[]
    for d,side in ((70,-1),(79,-1),(86,-1),(92,-1),(96,1),
                   (101,-1),(108,1),(112,1),(117,-1),(122,-1),(127,1)):
        x=trail(d)+side*1.416
        z=surface(x,-d)
        skirts=[sh.Polygon(arcs(p)) for p in SKY]+[sh.Polygon(island(b)) for b in BEDS]
        if not ridge.west(d)+.9<x<3.62:continue
        if min(p.distance(sh.Point(x,-d)) for p in skirts)<.51:continue
        # Thin slit on the face looking towards the nearest paving.
        part.cylinder('slate',x,-d,z-.09,z+.03,.114,12)
        part.box('slate',x,-d,z+.267,.131,.117,.498)
        part.box('light',x-side*.067,-d,z+.336,.012,.045,.283)
        part.box('steel',x,-d,z+.52,.148,.134,.019)
        runners.append([x,d,z])
    return join(trim(source,np.arange(len(f))<12),extract(part)),runners

def plants(get,meta):
    original=meta['roof_trees']
    found={}
    edits=[]
    groups={}
    def match(keys,u,v,z):
        target=np.asarray([*geom.wing(u,v),z],dtype='<f4')
        candidates=[]
        for key in keys:
            if key not in groups:groups[key]=get(key)[-1].copy()
            src=groups[key]
            same=(src[:,:2]==target[:2]).all(1)
            dz=np.abs(src[:,2]-target[2])
            # Footing has already brought the two soles onto the old
            # piecewise surface instead of the continuous ridge profile.
            same&=dz<.003 if key=='person_4' else dz==0.
            candidates.extend((key,int(i)) for i in np.flatnonzero(same))
        require(len(candidates)==1,('old root',u,v,z,candidates))
        name,i=candidates[0]
        require((name,i) not in found,'double move')
        found[name,i]=True
        return name,i

    def place(k,pair,u,v,h,shrink=1.):
        name,i=pair
        t=groups[name][i]
        t[:3]=[*geom.wing(u,v),h]
        t[4]*=shrink
        edits.append(dict(key=name,index=i,bed=k,position=[float(u),float(v),float(h)]))

    roots=list(original[:2])
    for x,y,z,source in original[2:]:
        k=PLANTS[source]
        u,d=BEDS[k][-3:-1]
        top=rim(k,-d)-.077
        root=match([f'leaf_{i}_lspec' for i in range(4)],x,y,z-.06)
        place(k,root,u,-d,top-.019)
        roots.append([u,-d,top,d])
        field=sh.Polygon(island(BEDS[k],.367))
        shrubs=[f'shrub_{i}_close' for i in range(5)]
        for j in range(6):
            a=j*pi/3
            pair=match(shrubs,x+.98*cos(a),y+1.19*sin(a),z)
            # Sit around the trunk, pulled in on the narrow side.
            for r in np.arange(.89,.125,-.034):
                A=u+r*cos(a)
                B=-d+r*1.19*sin(a)
                if field.contains(sh.Point(A,B)):break
            require(field.contains(sh.Point(A,B)),'shrub root')
            place(k,pair,A,B,rim(k,B)-.073,.634 if k>=2 else .758)
    person=match(['person_4'],-4.21,-119.,ridge.height(119))
    v,_,_,poses=get(person[0])
    feet=v[v[:,2]<.0001]
    a=poses[person[1],3]-geom.AXIS
    z=[]
    for side in (-1.,1.):
        u,v=feet[feet[:,1]*side>0,:2].mean(0)
        x,y=geom.rotate(u,v,a)
        z.append(surface(x-4.60,y-119.27))
    require(abs(z[1]-z[0])<.012,'two soles')
    place(None,person,-4.60,-119.27,sum(z)*.5)
    removed=[]
    for name,x,d,z in (('bench',ridge.SEATS[112],112.,None),('light',2.81,119.,ridge.height(119))):
        t=get(name)[-1]
        xy=np.asarray(geom.wing(x,-d),dtype='<f4')
        ids=np.flatnonzero((t[:,:2]==xy).all(1))
        require(len(ids)==1 and abs(float(t[ids[0],2])-(z or ridge.height(d)))<.1,
                'old garden prop')
        which=int(ids[0])
        removed.append(dict(key=name,index=which))
        groups[name]=np.delete(t,which,axis=0)
    tables={}
    for key,values in groups.items():
        row=get(key)
        if np.array_equal(row[-1],values):continue
        if key not in ('bench','light'):
            changed=np.flatnonzero((row[-1]!=values).any(1))
            require(sorted(int(j) for j in changed)==sorted(j for name,j in found if name==key),
                    'unexpected plant change')
        tables[key]=(*row[:3],np.ascontiguousarray(values,dtype='<f4'))
    require(len(edits)==29 and len(tables)==11 and len(roots)==6,'placed plants')
    return tables,dict(roots=roots,placements=edits,removed=removed)

def hedge(part,rng,x,y,z,h):
    """Sparse upright stems on the inner row. Denser prostrate leaves below."""
    u=x+rng.uniform(-.053,.053)
    v=y+rng.uniform(-.053,.053)
    p=(x,y,z-.034)
    roof=(u,v,z+h)
    part.tube('bark',p,roof,.006,.002,n=4)
    angle=rng.uniform(-pi,pi)
    for i in range(11):
        a=angle+i*2.392
        t=.071+i*.089
        e=(1.-t)*np.asarray(p)+t*np.asarray(roof)
        l=rng.uniform(.074,.149)*(1.27-.59*t)
        w=rng.uniform(.019,.041)
        forward=np.array([l*cos(a),l*sin(a),l*rng.uniform(.09,.93)])
        side=np.array([-w*sin(a),w*cos(a),.014])
        tip=e+forward
        m=e+.47*forward
        key=rng.choice(['fir','gan','box','grass_dark','box'])
        part.poly(key,[e,m-side,tip,m+side])


def green(source):
    v,f,m,t=source
    # Preserve complete north detail. Blades have three independent
    # vertices. For the drainage strips retain six faces or none.
    strip=m==C['joint']
    ids=np.flatnonzero(strip)
    keep=(v[f][:,:,1].mean(axis=1)>-61.9)
    for group in ids.reshape(-1,6):
        keep[group]=(v[f[group],1].mean()>-61.9)
    part=blank('ridge_grass')
    rng=Random(73079)
    def tuft(x,y,z,h,n,width=.014):
        for _ in range(n):
            a=rng.uniform(-pi,pi)
            u=x+rng.uniform(-.042,.042)
            w=y+rng.uniform(-.042,.042)
            l=rng.uniform(.52,1.12)*width
            dx,dy=cos(a)*l,sin(a)*l
            H=rng.uniform(.41,1.2)*h
            key=rng.choice(('grass_dark','spring','box','gan','flax'))
            part.poly(key,[(u-dx,w-dy,z-.015),(u+dx,w+dy,z-.015),
                           (u+H*.164-dy*3.,w+dx*3.,z+H)])
    avoid=sh.union_all([sh.Polygon(arcs(p,-.151)) for p in SKY]+[
                       sh.Polygon(island(b,-.079)) for b in BEDS])
    sh.prepare(avoid)
    for _ in range(5860):
        d=rng.uniform(62.,129.94)
        side=rng.choice((-1,1))
        t=trail(d)
        x=t+side*((1.144 if d<66. else .945)+7.45*rng.random()**1.66)
        if x<ridge.west(d)+.76 or x>3.904 or sh.contains_xy(avoid,x,-d):continue
        tuft(x,-d,surface(x,-d),rng.uniform(.063,.129),5)
    # Dark perimeter strip behind the channel, lower planting at the open slot.
    for _ in range(570):
        d=rng.uniform(62.,127.9)
        x=ridge.west(d)+rng.uniform(.868,1.216)
        tuft(x,-d,surface(x,-d),rng.uniform(.145,.349),6,.019)
    for j,p in enumerate(SKY):
        for ring_no,off,n in [(0,.107,167),(1,.242,196),(2,.347,173)]:
            path=sh.LineString(sh.Polygon(arcs(p,-off)).exterior.coords)
            for t in range(n):
                u,v=path.interpolate((t+rng.random())/n,normalized=True).coords[0]
                if u>3.891 or abs(u-trail(-v))<1.011:continue
                z=surface(u,v)
                if ring_no==0:
                    h=rng.uniform(.452,.896)
                    hedge(part,rng,u,v,z,h)
                else:
                    tuft(u,v,z,rng.uniform(.173,.31),6,.026)
                    if t%2==1:hedge(part,rng,u,v,z,rng.uniform(.176,.363))
    for j,b in enumerate(BEDS):
        outline=sh.Polygon(island(b,.273))
        sh.prepare(outline)
        for k in range(301):
            x=rng.uniform(outline.bounds[0],outline.bounds[2])
            y=rng.uniform(outline.bounds[1],outline.bounds[3])
            if not sh.contains_xy(outline,x,y):continue
            z=rim(j,y)-.075
            tuft(x,y,z,rng.uniform(.124,.354),7,.022)
            if k%3==0 or j==4:hedge(part,rng,x,y,z,rng.uniform(.111,.326))
    return join(trim(source,keep),extract(part))
