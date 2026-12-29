"""Walkways inferred from marked entries, T17 alignments and native road edges.

Run in the GIS interpreter. Uses the same EPSG 32650 offsets as siteE and later
terrain revisions. Projects each new paving polygon onto the original breaklines.
"""
from pathlib import Path
import json
import sys
from math import pi,cos,sin,hypot
import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from contour import Ground,foot,move
from terrain import DOORS
from inventory import entries


def load(f):
    return json.loads(f.read_text())


def save(p,v):
    with p.open('x') as f:
        json.dump(v,f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
        f.write('\n')


def frame(o):
    x,y,a=o[:3]
    M=np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])
    return (lambda p:np.asarray(p)@M+[x,y]),(lambda v:np.asarray(v)@M)


def corridor(points,w,rounded=False):
    return sh.LineString(points).buffer(w*.5,cap_style=1 if rounded else 2,join_style=1 if rounded else 2,quad_segs=4)


def disk(pt,r):
    return sh.Point(pt).buffer(r,quad_segs=6)


def join(p):
    return sh.union_all(list(p))


def bodies(raw):
    # Portion of the portal or yard to protect in front of each collision boundary.
    # Offsets terminate at the first visible step in the custom model.
    for b in entries(raw):
        f=b['fit06']['front']
        X,V=frame(b['frame'])
        tag=b['family']
        poses={'stacks':[((-48.352,3.94),(-1,0),14.021,5.352)],
               'villa':[((9.511,-.08),(1,0),2.837,5.)],
               'lecture':[((0,-13.578),(0,-1),11.718,10.889),
                          ((-5.918,36.904),(0,1),3.419,3.187),
                          ((5.918,37.275),(0,1),3.419,3.582)],
               'physics':[((38.12,4.031),(1,0),10.804,6.401)],
               'observatory':[((3.842,13.58),(0,1),8.047,3.75)],
               'chapel':[((8.863,0),(1,0),3.327,3.268)]}
        if tag=='management':
            poses[tag]=[((0,s*b['frame'][4]*.5),(0,s),6.12,1.) for s in (-1,1)]
        if tag in poses:
            for p,n,w,d in poses[tag]:yield b,X(p),V(n),w,d
            continue
        if tag=='meng':
            p,q=np.asarray(b['ring'][:2])
            e=(q-p)/np.linalg.norm(q-p)
            normal=e[[1,0]]*[1,-1]
            yield b,p+(q-p)*.53+normal*1.436,normal,10.318,2.
            continue
        n=np.asarray(f['normal'])
        p=np.asarray(f['anchor'])
        if tag in ('gym','pool'):
            p0,q=np.asarray(b['ring'])[np.array([0,1])+f['edge']-len(b['ring'])]
            p=.5*(p0+q)
        w={'archive':4.55,'hotel':4.53,'street':3.758,'gym':9.668,'pool':9.668,
           'service':1.971,'flats':2.667}.get(tag,3.41)
        if b['id'] in (156050898,156229064,156229061,99978657):w=4.574
        d=4.67 if tag in ('gym','pool') else 2.727
        yield b,p+d*n,n,w,d+.12
    for b in raw['buildings']:
        if not b['asset']:continue
        key=b['asset']
        X,V=frame(b['pose'])
        points=DOORS[key]
        if key in ('north','west','hall'):points=points[:1]
        w={'north':8.,'hall':10.,'west':6.,'east':6.,'museum':7.}.get(key,2.163)
        for x,y in points:
            if key in ('se','sw','wu','jia','xin'):
                n=(np.sign(x),0)
                if key in ('se','sw') and abs(y)>20:n=(np.sign(x),0)
            elif key in ('bing','north','museum'):n=(0,np.sign(y))
            else:n=(np.sign(x),0)
            yield b,X([x,y]),V(n),w,1.14


def surface(G,name):
    kind=G.surface['materials'].index(name)
    q=sh.coverage_union_all(G.mesh[np.asarray(G.surface['index'])==kind])
    if not q.is_valid:q=sh.make_valid(q)
    return q


def paved_entrances(raw,roads,keep):
    # The path from a surveyed or estimated door to the closest visible pavement.
    paths=[]
    probes=[]
    entries0=[]
    streets=sh.get_parts(roads)
    tree=sh.STRtree(streets)
    for b,p,n,w,d in bodies(raw):
        start=p-n*d
        limit=1.77 if w>5 else 1.25
        landing=sh.LineString([start,p+n*limit]).buffer(w*.5,cap_style=2,join_style=2)
        if b['asset']:
            zone=foot(b,True).difference(foot(b))
            probes.append(zone)
        key=b['asset'] or b['id']
        q=p+n*min(1.3,w*.314)
        test=sh.Point(q)
        nearest=streets[tree.nearest(test)]
        v=np.array(sh.shortest_line(test,nearest).coords[-1]) if not test.intersects(nearest) else q
        L=np.linalg.norm(v-q)
        if L>.05:
            ahead=(v-q)/L
            trail=corridor([q-ahead*.413,v+ahead*.232],min(w,2.347))
            candidate=landing.union(trail)
        else:candidate=landing
        # No overlay on existing roads. Adjacent grass is replaced visually,
        # while retaining the original ground and texture underneath.
        paths.append(candidate)
        probes.append(candidate.buffer(.394))
        entries0.append(dict(way=b['id'],key=key,title=b['label'],xy=p.tolist(),direction=n.tolist(),
                             width=w,road=v.tolist(),gap=round(float(L),3)))
    layout=join(paths).difference(keep)
    return layout,join(probes),entries0


def civic_paths(public):
    def strip(key,points,width):
        b=public[key]
        X,_=frame([*b['pose'][:2],b['pose'][3]])
        return corridor(X(points),width)
    # Back of the lecture hall. Two routes down to a common road.
    b=public['memorial']
    X,_=frame([*b['pose'][:2],b['pose'][3]])
    zones=[]
    for sign in (-1,1):
        off=5.918*sign-1.82
        zones.append(corridor(X([(off,-22.313),(off,-19.36),(sign*1.04,-13.3),(0,-9.11)]),3.423))
        zones.append(corridor(X([(sign*10.6,-9.647),(sign*10.612,3.142),
                           (sign*6.165,7.79),(1.893,7.79)]),2.27))
    zones.append(strip('memorial',[(-3.02,-21.643),(-1.84,-18.63),(-1.,-13.51),(0,-10.1)],4.298))
    zones.append(strip('lineage',[(-.918,-7.605),(-.918,-8.122),(8.933,-8.122)],2.68))
    zones.append(strip('lineage',[(-.032,1.014),(-.032,6.744),(-6.58,10.998),(-14.268,11.064)],1.276))
    zones.append(strip('lineage',[(.532,4.194),(8.76,4.194)],1.369))
    zones.append(strip('ding',[(-4.275,-5.937),(-4.275,-8.594)],3.347))
    zones.append(strip('ding',[(4.287,-5.937),(4.287,-8.594)],3.347))
    zones.append(strip('ding',[(3.966,4.53),(3.966,8.731)],1.234))
    zones.append(strip('ding',[(-3.966,4.53),(-3.966,8.731)],1.234))
    # Meandering garden centre lines north of the museum. T17 and VR33/43.
    for points in [
        [(-38.34,-200.26),(-33.18,-216.66),(-29.48,-222.72),(-18.86,-227.21),
         (-4.397,-228.908),(4.906,-226.641),(8.751,-221.647),(9.688,-213.326),
         (5.833,-205.117),(-.476,-199.513),(-8.111,-196.946)],
        [(-32.508,-216.809),(-26.479,-218.36),(-10.807,-216.258),(-6.82,-208.383)],
        [(-6.82,-208.383),(2.839,-214.212),(9.257,-223.583),(16.798,-226.615)],
        [(7.359,-184.486),(26.561,-165.342),(53.386,-167.192)],
        [(58.95,-181.14),(55.014,-167.949),(54.918,-147.376),(49.43,-137.832)]]:
        zones.append(corridor(points,1.469,True))
    return join(zones)


def parts(p):
    if p.is_empty:return
    if isinstance(p,sh.Polygon):
        if p.area>1.e-5:yield p
        return
    if hasattr(p,'geoms'):
        for q in p.geoms:yield from parts(q)


def paved_mesh(G,poly,offset):
    """Cut along all terrain edges. Evaluate heights in each carrier triangle."""
    ps=np.asarray(list(parts(poly)))
    if not len(ps):return {}
    i,j=G.tree.query(ps,predicate='intersects')
    clipped=sh.intersection(ps[i],G.mesh[j])
    accepted=sh.area(clipped)>.00001
    # shapely may return geometry collections with lower-dimensional touches.
    cells,idx=sh.get_parts(clipped[accepted],return_index=True)
    valid=(sh.get_type_id(cells)==3)&(sh.area(cells)>.00001)
    cells=cells[valid]
    which=j[accepted][idx[valid]]
    tri,idx=sh.get_parts(sh.constrained_delaunay_triangles(cells),return_index=True)
    tri=sh.orient_polygons(tri)
    good=(sh.area(tri)>.000018)&(sh.minimum_clearance(tri)>.000136)
    xyz=sh.get_coordinates(tri[good]).reshape(-1,4,2)[:,:3,:]
    which=which[idx[good]]
    z=G.v[G.f[which],2]
    u,v=G.u[which],G.vv[which]
    d=xyz-G.a[which,None,:]
    determinant=2*G.area[which,None]
    x,y=d.transpose(2,0,1)
    i=(v[:,1,None]*x-v[:,0,None]*y)/determinant
    j=(u[:,0,None]*y-u[:,1,None]*x)/determinant
    levels=z[:,0,None]*(1-i-j)+i*z[:,1,None]+j*z[:,2,None]
    pts=np.concatenate([xyz,levels[:,:,None]+offset],axis=2)
    return dict(points=pts.reshape(-1,3).tolist(),area=round(float(sh.area(tri[good]).sum()),3),
                planned=round(poly.area,3))

BOULEVARD=(-30.3599,-342.8585,.15625)


def avenue():
    """Register T17 strips on the OSM axis, leave corners and cross streets open."""
    X,V=frame(BOULEVARD)
    def shift(v):
        return np.interp(v,[0.,11.,62.4,84.7,143.,192.3],[0.,0.,-.8,-.8,-.8,-.6])
    stations=[5.6,10.,13.7,17.,62.4,84.7,139.9,143.,151.7,184.4,190.,192.8]
    width=[4.,4.497,5.748,5.906,5.906,5.904,6.007,6.509,5.77,5.77,6.113,6.21]
    p=sh.Polygon([X([shift(v)+s*w,v]) for s in (-1,1)
                  for v,w in list(zip(stations,width))[::-s]])
    # Crossings on both sides of the gate. Hatch marks are a placement study.
    gate,_=frame([*BOULEVARD[:2],.112])
    crossings=[sh.Polygon(gate(rectangle(-5.667+i*.898,-8.342,-5.23+i*.898,-4.119)))
               for i in range(13)]
    islands=[]
    companions=[]
    plane=[]
    for side in (-1,1):
        for a,b in [(12.94,59.568),(65.362,82.304),(87.455,139.248),(147.18,186.449)]:
            d=7.439 if a<142 else 7.278
            # Rounded refuge/island ends in the reference.
            u=X([shift(a)+side*d,a+1.46])
            v=X([shift(b)+side*d,b-1.46])
            islands.append(corridor([u,v],2.862,True))
            count=max(2,round((b-a)/8.72))
            for j,t in enumerate(np.linspace(a+3.121,b-3.121,count)):
                pt=X([shift(t)+side*(d+.18*sin(j*2.39+b)),t])
                plane.append([*pt,side,float(t)])
        for a,b in [(9.5,62.5),(62.5,143.),(143.,191.)]:
            if a>141 and side>0:
                # In the east garden the walk turns off before the houses.
                b=169.54
            pts=[X([shift(v)+side*10.747,v]) for v in (a,b)]
            companions.append(corridor(pts,3.524))
        for v in [10.76,62.42,84.68,142.97,192.30]:
            u0=-.8
            d=5.373 if v==142.97 else 5.108 if v>190 else 2.91 if 25<v<135 else 4.751
            companions.append(corridor([X([u0+4.3*side,v]),X([u0+side*13.,v])],d))
    return p,join(islands),join(companions),plane,join(crossings)


def rectangle(x0,y0,x1,y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]


def boundaries(G,geometry,interval=1.224):
    paths=[]
    geom=sh.get_parts(sh.line_merge(geometry))
    for line in geom:
        if line.length<.23:continue
        xy=np.asarray(sh.segmentize(line.simplify(.026),interval).coords)
        if len(xy)<2:continue
        paths.append(xy)
    if not paths:return []
    allpts=np.vstack(paths)
    z=G.sample(allpts)
    rows=np.c_[allpts,z]
    edges=[]
    j=0
    for path in paths:
        a=rows[j:j+len(path)]
        for b,c in zip(a,a[1:]):
            if hypot(*(c-b)[:2])>.088:
                edges.append([*b,*c])
        j+=len(path)
    return np.asarray(edges).round(5).tolist()


def patch_paths(raw,G,public):
    kinds={k:surface(G,k) for k in G.surface['materials']}
    walls=join(foot(b) for b in raw['buildings'])
    covered=join(foot(b,True) for b in raw['buildings'])
    keep=join([walls,kinds['pond']])
    domain=sh.coverage_union_all(G.mesh)
    if not domain.is_valid:raise ValueError('Non-conforming terrain')
    interior=domain.buffer(-.18)
    drive,planted,bikes,trees,stripes=avenue()
    carriage=(drive.union(kinds['asphalt'])).difference(keep)
    slow=bikes.difference(keep.union(carriage))
    roads=join([carriage,slow,kinds['walk'],kinds['parking']])
    portals,landings,doorlist=paved_entrances(raw,roads,keep)
    civic=civic_paths(public)
    grounds=join([move(sh.box(*o['limits']),[*o['pose'][:2],o['pose'][3]]) for o in public.values()])
    # The upper bridge and light well are not in the footprint in OpenStreetMap.
    lecture=next(b for b in raw['buildings'] if b['id']==88778622)
    extra=move(join([sh.box(-3.28,10.32,3.28,21.56),
                     sh.box(-9.048,20.813,9.048,34.261),
                     sh.box(-8.162,33.7,8.162,37.473),
                     sh.box(-6.623,-13.69,6.623,-3.96)]),lecture['frame'])
    library=next(b for b in raw['buildings'] if b['id']==88778617)
    canopy=move(sh.box(-48.433,-4.981,-42.323,12.821),library['frame'])
    bell=next(b for b in raw['buildings'] if b['id']==187808012)
    tower=move(sh.box(9.723,-4.876,13.21,-.991),bell['frame'])
    objects=join([grounds,extra,canopy,tower,walls])
    apron=join([portals,civic]).difference(keep.union(roads))
    islands=planted.difference(roads.buffer(.058)).difference(apron)
    walk=join([apron,slow,kinds['walk'],kinds['parking']])
    exclusion=join([objects,landings,walk,carriage,covered,kinds['pond']])
    # Green belts above the old mesh. Filter surface specks smaller than gravel.
    surfaces={}
    for k,shape,dz in [('asphalt',drive,.021),('service',slow,.016),
                       ('apron',apron,.018),('strip',islands,.089),('crossing',stripes,.043)]:
        q=shape.intersection(interior)
        if q.intersection(walls).area>.001:raise ValueError(('Wall conflict',k))
        surfaces[k]=paved_mesh(G,q,dz)
        if abs(surfaces[k]['area']-q.area)>.5:raise ValueError(('Projection loss',k,q.area,surfaces[k]['area']))
    claims=objects.union(landings)
    # The previous scene contains a conformal wet-stone apron as part of
    # the gate, spanning beyond the raw OSM drive. Its openings take priority.
    forecourt=move(sh.box(-12.24,-25.016,12.24,10.07),[*BOULEVARD[:2],.112])
    openings=forecourt.union(grounds.buffer(.162))
    # Only draw along true edges. Remove all junctions and door crossings.
    mask=walk.buffer(.231).union(claims.buffer(.093)).union(openings)
    curb=carriage.boundary.intersection(interior).difference(mask)
    main_kerb=boundaries(G,curb)
    slow_kerb=boundaries(G,slow.boundary.intersection(interior).difference(
           join([carriage.buffer(.461),landings.buffer(.19),kinds['walk'].buffer(.17),apron.buffer(.066),openings])))
    stone=walk.boundary.intersection(interior).difference(join([carriage.buffer(.26),claims.buffer(.107),slow.buffer(.26),openings]))
    small_kerb=boundaries(G,stone,1.553)
    for records in (main_kerb,slow_kerb,small_kerb):
        p=np.asarray(records).reshape(-1,2,3)[:,:,:2]
        if sh.intersects(sh.linestrings(p),forecourt.buffer(-.045)).any():
            raise ValueError('Kerb inside Hankou gate')
    stats={k:dict(triangles=len(v['points'])//3,area=v['area']) for k,v in surfaces.items()}
    stats.update(streets_m=round(curb.length,2),small_m=round(stone.length,2),
                 entries=len(doorlist),ways=len(set(e['way'] for e in doorlist)),
                 paving_footprint_m2=round(float(apron.intersection(walls).area),5))
    return dict(inventory=doorlist,surfaces=surfaces,summary=stats,
                kerbs=dict(street=main_kerb,slow=slow_kerb,garden=small_kerb)),dict(
           plant=trees,blocked=exclusion.union(forecourt),claims=claims,objects=objects,drive=carriage,
           garden=walk,hard=join([drive,slow,apron,grounds,extra,canopy,tower]),
           lanes=slow,ground=kinds,domain=interior,landings=landings,strip=islands)

def green_belt(raw,side):
    fields=[sh.Polygon(ring) for _,kind,pose,ring in raw['sports']]
    allowed=join([side['ground'][k] for k in ('green','lawn')])
    edge=sh.Polygon(raw['border'])
    if not edge.is_valid:edge=sh.make_valid(edge)
    return allowed.intersection(edge).difference(join(fields))


def protected(raw,public):
    prospects=[]
    for b,p,n,w,d in bodies(raw):
        # Free the approach at ground level. Preserve the view under the
        # crowns of the avenue and cap the reach in narrow side courts.
        depth=14.37 if w>=5. else 10.1 if w>=3.35 else 5.16
        prospects.append(corridor([p-n*.53,p+n*depth],min(max(2.07,w*.89),7.16)))
    for k,b in public.items():
        X,V=frame([*b['pose'][:2],b['pose'][3]])
        a,c={'lineage':(-14.012,10.44),'ding':(-15.99,4.),'memorial':(-26.61,1.92)}[k]
        prospects.append(corridor(X([[0,a],[0,c]]),5.133))
        if k=='lineage':
            # Protect the whole path up to the inscribed (southern) side.
            prospects.append(corridor(X([(-4.616,-12.177),(-3.111,-7.395)]),2.853,True))
        if k=='ding':
            prospects.append(corridor(X([(4.21,-12.016),(4.157,-6.271)]),3.52))
    X,V=frame(BOULEVARD)
    prospects.append(sh.Polygon(X(rectangle(-12.85,-16.69,12.85,9.61))))
    return join(prospects)


def transit(raw,G,payload,side,stock,public):
    """Reuse all 05 trees. Transplant only in conflict zones on native lawn."""
    stock=load(stock/'plants.json')
    ids=np.array(list(stock))
    xy=np.asarray([v['at'][:2] for v in stock.values()])
    stems=np.array([k.startswith('gulou_veg_tree_') for k in stock])
    shrub=np.array([k.startswith('gulou_veg_05_') for k in stock])
    lamps=np.array(raw['lamps'])
    plane=np.array(side['plant'])[:,:2]
    verge=green_belt(raw,side)
    prospects=protected(raw,public)
    holes=side['blocked']
    # Dense native lawn produces many isolated slivers, so test a jittered
    # lattice once, build a nearest-neighbour index, then reserve occupied sites.
    x0,y0,x1,y1=verge.bounds
    step=1.163
    rng=np.random.default_rng(190228)
    xx,yy=np.meshgrid(np.arange(x0,x1,step),np.arange(y0,y1,step))
    cloud=np.c_[xx.ravel(),yy.ravel()]+rng.uniform(-.428,.428,size=(xx.size,2))
    def hit(P,Q,buffer=0):
        if buffer:P=P.buffer(buffer,quad_segs=2)
        sh.prepare(P)
        return sh.intersects_xy(P,Q[:,0],Q[:,1])
    law=cloud[hit(verge,cloud)]
    law=law[~hit(holes,law,.259)]
    sparse=law[~hit(prospects,law,.291)&~hit(side['objects'],law,1.26)]
    obstructions=hit(holes,xy,.187)
    trunk_clear=hit(prospects,xy,.268)
    rowspace=cKDTree(plane).query(xy)[0]
    moving=stems&(obstructions|trunk_clear|(rowspace<4.014))
    small=shrub&(hit(side['hard'],xy,.26)|hit(side['claims'],xy,.065))
    columns=hit(holes,lamps,.131)|hit(prospects,lamps,.211)|(cKDTree(plane).query(lamps)[0]<1.75)
    print('Ground sites',len(law),len(sparse),'alerts',moving.sum(),small.sum(),columns.sum(),flush=True)
    def shift(index,pts,choices,separation,avoid,margin):
        coords=pts.copy()
        tree=cKDTree(choices)
        free=cKDTree(avoid).query(choices)[0]>margin
        for i in index:
            idx=tree.query(pts[i],k=min(450,len(choices)))[1]
            if not free[idx].any():
                alt=np.flatnonzero(free)
                if not len(alt):raise ValueError(('Out of room',i,margin))
                j=alt[np.argmin(((pts[i]-choices[alt])**2).sum(axis=1))]
            else:
                j=idx[np.flatnonzero(free[idx])[0]]
            coords[i]=choices[j]
            free[tree.query_ball_point(coords[i],separation)]=False
        return coords
    # The two planted strips take the nearest trunks in conflict first.
    changes=np.flatnonzero(moving)
    from scipy.optimize import linear_sum_assignment
    from scipy.spatial.distance import cdist
    oi,oj=linear_sum_assignment(cdist(plane,xy[changes]))
    if len(oi)!=len(plane):raise ValueError('Not enough trees to reassign')
    chosen=changes[oj]
    still=stems&~moving
    # Don't pull mature specimens across the entire campus to fill a row.
    far=(np.linalg.norm(xy[chosen]-plane[oi],axis=1)>13.1)
    treeid={int(i):int(j) for i,j in zip(chosen[~far],oi[~far])}
    index=np.setdiff1d(changes,list(treeid))
    tree_sites=sparse[cKDTree(plane).query(sparse)[0]>4.176]
    out=shift(index,xy,tree_sites,3.718,np.vstack([xy[still],lamps[~columns]]),3.004)
    for i,j in treeid.items():out[i]=plane[j]
    # Only displace the border shrubs that grew into the new stonework.
    near=law[cKDTree(np.vstack([out[stems],plane,lamps[~columns]])).query(law)[0]>.66]
    out=shift(np.flatnonzero(small),out,near,.684,xy[shrub&~small],.581)
    # Prefer lamp sites facing the street, clear of doors, trees and other lamps.
    cand=law[~hit(prospects,law)]
    cand=cand[cKDTree(np.vstack([out[stems],plane])).query(cand)[0]>1.632]
    rim=hit(side['drive'],cand,3.071)|hit(side['garden'],cand,2.312)
    lamps1=shift(np.flatnonzero(columns),lamps,cand[rim],6.,lamps[~columns],4.)
    plane_z=G.sample(plane)+.085
    new=G.sample(out)
    def slot(j):
        return [*plane[j],plane_z[j],j]
    edits={}
    for i in np.flatnonzero(moving|small):
        if i in treeid:
            j=treeid[i]
            edits[ids[i]]=dict(xyz=slot(j)[:3],plane=j)
        else:edits[ids[i]]=dict(xyz=[*out[i],new[i]])
    if hit(holes,out[moving|small]).any() or hit(holes,lamps1[columns]).any():
        raise ValueError('Obstructed transplant')
    payload['transplant']=edits
    payload['new_planes']=[slot(j) for j in range(len(plane)) if j not in treeid.values()]
    payload['lamps']=dict(before=lamps.tolist(),after=lamps1.tolist(),
                          delta=(G.sample(lamps1)-G.sample(lamps)).tolist())
    d=np.linalg.norm(out-xy,axis=1)
    payload['summary'].update(plane_trees=len(plane),new_plane_trees=len(plane)-len(treeid),
                              trees_moved=int(moving.sum()),hedges_moved=int(small.sum()),
                              lamps_moved=int(columns.sum()),largest_transplant_m=round(float(d.max()),2),
                              alerts=dict(trunks_paved=int((stems&obstructions).sum()),
                                          at_doors=int((stems&trunk_clear).sum()),near_plane=int((stems&(rowspace<4.014)).sum())))
    side.update(sites=law,trunks=np.vstack([out[stems],plane]),lamps=lamps1,shrubs=out[~stems],
                prospects=prospects,verge=verge,positions=dict(zip(ids,out)))


def mask_scatter(stock,out,side):
    # New construction occludes only matching grass and litter below its surface.
    region=side['hard'].union(side['strip']).buffer(.098,quad_segs=2)
    sh.prepare(region)
    masks={}
    with np.load(stock/'scatter.npz') as f:
        for key in f.files:
            points=f[key]
            masks[key]=np.flatnonzero(sh.intersects_xy(region,*points.T)).astype('i4')
    with (out/'cover.npz').open('xb') as f:np.savez_compressed(f,**masks)
    return {k:len(v) for k,v in masks.items()}


def loose(G,side,payload):
    # VR35/25, scattered leaves concentrate against the lip of the planter.
    # Sample original triangles rather than a single grade along the avenue.
    rng=np.random.default_rng(190032)
    X,_=frame(BOULEVARD)
    def height(q):
        raw=G.sample(q)
        W,j=G.sample(q,True)
        z=G.v[G.f[j],2]
        u,v=G.u[j],G.vv[j]
        p=z[:,1]-z[:,0]
        s=z[:,2]-z[:,0]
        x=(p*v[:,1]-s*u[:,1])/(2*G.area[j])
        y=(s*u[:,0]-p*v[:,0])/(2*G.area[j])
        return raw,x,y
    grates=[]
    drive=avenue()[0]
    for side0 in (-1,1):
        for station in (21.2,45.4,74.3,104.47,135.71,160.83,181.42):
            segment=sh.LineString(X([(side0*3,station),(side0*9,station)]))
            edge=sh.intersection(segment,drive.boundary)
            grates.append(np.asarray(edge.coords[0])-(X([side0*.372,0])-X([0,0])))
    z,x,y=height(np.asarray(grates))
    payload['grates']=np.column_stack([grates,z+.024,0*z+BOULEVARD[2]+pi/2,x,y]).tolist()
    nt=9200
    t=rng.uniform(13.66,189.,nt)
    choice=rng.choice([-1,1],nt)
    u=np.interp(t,[11.,62.4,143.,192.3],[0.,-.8,-.8,-.6])
    q=X(np.c_[u+choice*(5.666-rng.random(nt)**2.78*5.714),t])
    q=q[sh.contains_xy(drive,*q.T)]
    z=G.sample(q)
    payload['litter']=np.column_stack([q,z+.028]).round(5).tolist()
    nt=7248
    t=rng.uniform(13.08,186.78,nt)
    u=np.interp(t,[11.,62.4,143.,192.3],[0.,-.8,-.8,-.6])
    q=X(np.c_[u+rng.choice([-1,1],nt)*rng.uniform(6.,8.825,nt),t])
    q=q[sh.contains_xy(side['strip'],*q.T)]
    payload['tufts']=np.column_stack([q,G.sample(q)+.089]).round(5).tolist()


def main():
    import argparse,shutil
    p=argparse.ArgumentParser()
    p.add_argument('site',type=Path)
    p.add_argument('stock',type=Path)
    p.add_argument('public',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    raw=load(args.site/'metric.json')
    public=load(args.public/'public.json')
    G=Ground(raw)
    payload,side=patch_paths(raw,G,public)
    transit(raw,G,payload,side,args.stock,public)
    loose(G,side,payload)
    print(payload['summary'],flush=True)
    folder=args.out
    folder.mkdir(parents=True,exist_ok=False)
    for ext in ('.blend','.json'):
        shutil.copyfile(args.public/('public'+ext),folder/('public'+ext))
    payload['scatter']=mask_scatter(args.stock,folder,side)
    save(folder/'garden.json',payload)


if __name__=='__main__':
    main()
