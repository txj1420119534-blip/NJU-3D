"""Three sloping river banks. No vertical soil wall behind the planted toe."""
from math import ceil
import numpy as np
import shapely as sh
from geometry import uv
from terrain import GRADE,polygons

STAGE=-1.38
PROFILE=[(0.,STAGE,'earth'),(.147,-.974,'hill'),(.51,-.407,'fern'),
         (.812,-.173,'moss'),(1.,GRADE,None)]


def reaches(water):
    """Return original, unresampled runs with dry ground to the left."""
    banks=[]
    for poly in polygons(water):
        for ring in [poly.exterior,*poly.interiors]:
            coords=np.array(ring.coords)
            u,v=uv(*coords.T)
            mask=(u>912)&(u<1435)&(v>345)&(v<794)
            if not mask.any():continue
            if mask[0]:
                coords=np.roll(coords[:-1],-int(np.where(~mask)[0][0]),axis=0)
                mask=np.roll(mask[:-1],-int(np.where(~mask)[0][0]))
            pairs=np.flatnonzero(np.diff(np.r_[0,mask*1,0]))
            for a,b in pairs.reshape(-1,2):
                if b-a<4:continue
                p=coords[a:b].copy()
                d=p[1]-p[0]
                normal=np.array([-d[1],d[0]])/np.linalg.norm(d)
                if water.contains(sh.Point(p[0]+.5*d+.01*normal)):p=p[::-1]
                banks.append(p)
    assert len(banks)==3,len(banks)
    return sorted(banks,key=lambda q:float(q[:,0].mean()))


def series(points,part):
    delta=np.diff(points,axis=0)
    dist=np.linalg.norm(delta,axis=1)
    s=np.r_[0.,np.cumsum(dist)]
    z=np.concatenate([np.linspace(a,b,ceil((b-a)/1.62),endpoint=False)
                      for a,b in zip(s,s[1:])]+[[s[-1]]])
    def along(A):return np.stack([np.interp(z,s,p) for p in A.T],axis=1)
    N=np.array([-delta[:,1],delta[:,0]]).T/dist[:,None]
    normals=np.vstack([N[0],(N[:-1]+N[1:])*.5,N[-1]])
    # Reduce bank width at tight corners on the far shore.
    widths=np.clip(np.r_[dist[0],np.minimum(dist[:-1],dist[1:]),dist[-1]]*.49,1.,3.751)
    widths*=.99+.079*np.sin(.057*s+part)+.088*np.cos(.158*s)
    P=along(points)
    V=along(normals*widths[:,None])
    outer=P+V
    poly=sh.Polygon([*points,*outer[::-1]])
    assert poly.is_valid,sh.is_valid_reason(poly)
    return z,P,V,poly


def graded(s,t):
    """Open the actual ground, maintain the original analytical water line."""
    land=s.part('08_land','jiu_banks','九曲河 | 三岸坡脚、滩地和草坡',tags=(59,))
    strips=[]
    t.jiu=[]
    t.face_skip.clear()
    for i,points in enumerate(reaches(t.water['river'])):
        z,P,V,poly=series(points,i)
        t.jiu.append((z,P,V))
        strips.append(poly)
        for a,b in zip(points,points[1:]):
            t.face_skip.update(((tuple(a),tuple(b)),(tuple(b),tuple(a))))
        for (u,h,mat),(v,k,_) in zip(PROFILE,PROFILE[1:]):
            A=P+u*V
            B=P+v*V
            for a,b,c,d in zip(A,A[1:],B[1:],B):
                land.poly(mat,[(*a,h),(*b,h),(*c,k),(*d,k)])
            for j in (0,-1):
                edge=[(*A[j],h),(*A[j],GRADE)]
                if k<GRADE:edge.append((*B[j],GRADE))
                edge.append((*B[j],k))
                land.poly('earth',edge if j else edge[::-1])
        for a,b in zip(P,P[1:]):
            land.poly('earth',[(*b,STAGE-.27),(*a,STAGE-.27),(*a,STAGE),(*b,STAGE)])
    t.jiu_land=sh.union_all(strips)
    assert t.water['river'].intersection(t.jiu_land).area<.00001
    s.meta['jiu']=dict(lengths_m=[round(float(d[-1]),3) for d,_,_ in t.jiu],
                       banks_m2=round(t.jiu_land.area,3),level=STAGE)
    return t.jiu_land

def position(reach,s,d):
    """Position a planting or sample station d metres onto the dry side."""
    station,P,V=reach
    j=max(0,min(len(station)-2,np.searchsorted(station,s)-1))
    f=(s-station[j])/(station[j+1]-station[j])
    a=P[j]+f*(P[j+1]-P[j])
    n=V[j]+f*(V[j+1]-V[j])
    return a+d*n/np.linalg.norm(n)


START=(1133.14,574.32)
LOOK=(1071.,517.)
UPSTREAM=(1097.,448.)


def study(reach):
    from geometry import mapxy
    path=[mapxy(*START),*[position(reach,s,14.1-.0346*(s-350)) for s in np.arange(353.,439.,4.)],
          mapxy(*LOOK)]
    other=[mapxy(*START),*[position(reach,s,14.1) for s in np.arange(345.,213.,-4.)]]
    water=[mapxy(*START),position(reach,349.37,0.)]
    return path,other,water


def populate(s,t,park,net):
    from math import sin,cos,pi
    from random import Random
    from scipy.spatial import cKDTree
    from woodland import canopy,tuft
    from wetland_plants import willow,rush
    from geometry import mapxy
    from surroundings import records
    rng=Random(18459)
    wet=t.water['river']
    dry=t.jiu_land
    paths=study(t.jiu[0])
    route=sh.union_all([sh.LineString(path) for path in paths])
    # Keep the foot of the slope readable and reserve existing paths and
    # planted beds. Avoid introducing a formal walkway on unnamed turf.
    road=sh.union_all([p.buffer(w*.5+.795,quad_segs=2) for _,p,w,*_ in net.routes])
    reserve=sh.union_all([sh.Polygon(p).buffer(.25,quad_segs=2) for p in s.exclusion])
    estate=sh.union_all([sh.Polygon(p['p']).buffer(.34) for p in records('landuse')
                         if p['kind']=='residential' and p['id']==896835035])
    bank=sh.union_all([dry,wet])
    exclude=sh.union_all([bank,estate,road,reserve])
    planted=exclude.buffer(1.41,quad_segs=3)
    views=[]
    for name,eye,look in [('ZhiNorth',None,None),('JiuEye',None,None),
                           ('Shore59',START,UPSTREAM)]:
        if eye is None:
            if name not in s.cameras:continue
            view=s.cameras[name]
            a,b=np.array(view['eye'][:2]),np.array(view['target'][:2])
        else:
            a,b=np.array(mapxy(*eye)),np.array(mapxy(*look))
        end=a+(b-a)*min(1.,29./np.linalg.norm(b-a))
        views.append(sh.LineString([a,end]).buffer(4.375 if name!='Shore59' else 3.016))
    openings=sh.union_all([*views,route.buffer(2.21),
        sh.Point(mapxy(1021,371)).buffer(3.6),
        sh.LineString([mapxy(*START),mapxy(1126,591)]).buffer(2.343)])
    zone=sh.Polygon([mapxy(*q) for q in [(945,337),(1454,337),(1454,810),(945,810)]])
    # Some earlier tree pits were sampled against the wider, older water
    # geometry. Check all of them against both water and the new cut.
    roots=[]
    skipped={}
    for k,m in park.kind.items():
        tree=k.startswith('leaf_')
        if not m.transforms or not (tree or k.startswith('shrub_')):continue
        xy=np.array(m.transforms)[:,:2]
        near=sh.contains_xy(zone,*xy.T)
        if not near.any():continue
        drops=near&sh.contains_xy(bank,*xy.T)
        if tree:roots.extend(xy[near&~drops])
        if not drops.any():continue
        m.transforms[:]=[row for row,b in zip(m.transforms,drops) if not b]
        assert m.transforms,k
        skipped[k]=int(drops.sum())
        if k.startswith('leaf_') and k.endswith(('_l1','_l0','_lshore','_lsapling','_lspec')):
            park.count['tree']-=skipped[k]
        if k.startswith('shrub_'):park.count['shrub']-=skipped[k]
    previous=cKDTree(roots)
    for o in (exclude,planted,openings,wet,zone):sh.prepare(o)
    cells={}
    stats=[]
    for i,data in enumerate(t.jiu):
        length=data[0][-1]
        trees=drooping=under=herbs=fringe=0
        def grow(x,y,which,k):
            nonlocal trees,drooping
            if (sh.contains_xy(planted,x,y) or sh.contains_xy(openings,x,y) or
                    previous.query([x,y])[0]<3.46):return
            a,b=int(np.floor(x*.235)),int(np.floor(y*.235))
            for l in range(a-1,a+2):
                for h in range(b-1,b+2):
                    if any((x-u)**2+(y-v)**2<3.93**2 for u,v in cells.get((l,h),())):return
            cells.setdefault((a,b),[]).append((x,y))
            angle=rng.random()*2*pi
            if which=='willow':
                shade=rng.randrange(2)
                ob=park.proto(f'leaf_53_willow_{shade}','滨岸垂枝乔木',0,willow,shade)
                ob.add(x,y,GRADE-.076,angle,k)
                drooping+=1
            elif which=='thicket':
                shade=rng.choice([0,1,4,5,0,1])
                ob=park.proto(f'leaf_53_{shade}_0','滨岸林',1,canopy,shade,False,False)
                ob.add(x,y,GRADE-.095,angle,k)
            else:
                shade=rng.choice([0,1,1,3,4])
                park.put('tree',x,y,GRADE-.03,angle,k=k,conf=shade,mode=which)
            trees+=1
        # The west (campus) edge has two broken rows of small trees on M1.
        # The two other banks have broader cover in the satellite composite.
        rows=[(6.63,7.02),(19.9,8.51)] if i==0 else [(6.72,6.529),(12.,6.812),
                                                       (19.43,6.047),(27.58,7.31),(36.,8.16)]
        for j,(offset,step) in enumerate(rows):
            for k,a in enumerate(np.arange(2.21+step*rng.random(),length-3.87,step)):
                if rng.random()<(.22 if not i else .116):continue
                q=a+rng.uniform(-1.83,1.83)
                width=offset+rng.uniform(-1.15,2.44) if not j else offset+rng.uniform(-4.,3.86)
                x,y=position(data,q,width)
                if not j and k%6==1:grow(x,y,'willow',rng.uniform(.81,1.091))
                elif not i:
                    mode=rng.choice(['shore','sapling',0,1] if not j else [1,1,0,'shore'])
                    grow(x,y,mode,rng.uniform(.654,1.071))
                elif not j and k%3==1:grow(x,y,0,rng.uniform(.89,1.271))
                else:grow(x,y,'thicket',rng.uniform(.835,1.483))
        for a in np.arange(.34,length-.516,.862):
            shape=.49*sin(a*.064+i)+.31*sin(a*.417)+.404*cos(a*.176+i*2.41)
            if shape>-.223:
                for n in range(1+int(shape>.427)):
                    xy=position(data,a+rng.uniform(-.31,.14),-.27-rng.uniform(.07,.59)-.973*n)
                    if not sh.contains_xy(wet,*xy):continue
                    c=rng.choice([0,0,1,2]) if not i else rng.choice([0,1,2,2])
                    ob=park.proto('reed_53_'+str(c),'浅滩长叶与穗',1,rush,c)
                    ob.add(*xy,STAGE+.042,2*pi*rng.random(),rng.uniform(.652,1.026)+.124*shape)
                    fringe+=1
            # Small sedge tufts just above the high-water mark. Use the
            # profile coordinates so each root follows the sloping ground.
            if rng.random()<.648+shape*.27:
                idx=np.searchsorted(data[0],a)
                v,w=data[1][idx],data[2][idx]
                u=rng.uniform(.137,.827)
                x,y=v+u*w
                z=np.interp(u,*np.array([r[:2] for r in PROFILE]).T)
                c=rng.randrange(3)
                p=park.proto('shrub_sedge_'+str(c),'林下 | 草丛',1,tuft,c)
                p.add(x,y,z-.043,rng.random()*2*pi,rng.uniform(1.04,1.963))
                herbs+=1
            if shape>.311 or rng.random()<.304:continue
            count=1 if i==0 else 2
            for j in range(count):
                x,y=position(data,a,rng.uniform(4.05,6.37)+3.36*j)
                if sh.contains_xy(exclude,x,y) or sh.contains_xy(openings,x,y):continue
                close=i==0 and 275.<a<535.
                park.put('shrub',x,y,GRADE-.051,rng.random()*2*pi,k=rng.uniform(.54,1.147),
                         conf=rng.choice([0,1,3,4]),mode='spec' if close else 1)
                under+=1
        stats.append(dict(trees=trees,willows=drooping,shrubs=under,sedges=herbs,rushes=fringe))
    checks=[]
    for d in [157.,198.,221.,239.,293.,342.,374.,404.,414.,456.,483.]:
        checks.append([position(t.jiu[0],d,a).tolist() for a in (4.44,0.)])
    s.meta['jiu'].update(plants=stats,pits_removed=skipped,lip_checks=checks,
                          paths=[np.array(q).tolist() for q in paths])
