"""Open the deck, soil, turf and lining while keeping the timber ceiling.

All clipping is done in plan at full scale. Extrude each layer using
its own existing cross section. The lower ceiling remains a series of
battens, not a graphic repeated on an opaque plane.
"""
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from garden_solids import blank,extract,join,trim,geom
from hill_plan import (SKY,arcs,ceiling,grade,step,floor,crown,require,
                       path_stones,ridge)

C=geom.COLOR
MOUTHS=tuple(sh.Polygon(arcs(p,.421)) for p in SKY)
NEGATIVE=sh.union_all(MOUTHS)
PANEL='veilglass'


def xyz(part,material,poly,base,cap):
    """Closed prism with shared cap and side vertices, possibly with holes."""
    if poly.is_empty:return
    for p in sh.get_parts(poly):
        if p.area<1.e-9:continue
        p=sh.orient_polygons(p)
        require(p.is_valid and p.geom_type=='Polygon','invalid deck section')
        loops=[list(loop.coords)[:-1] for loop in (p.exterior,*p.interiors)]
        vertices=sum(loops,[])
        n=len(vertices)
        lookup={v:i for i,v in enumerate(vertices)}
        require(len(lookup)==n,'duplicate section corner')
        top=[cap(x,y) for x,y in vertices]
        bottom=[base(x,y) for x,y in vertices]
        require(min(np.subtract(top,bottom))>.008,'pinched section')
        offset=part.verts((x,y,z) for h in (bottom,top)
                          for (x,y),z in zip(vertices,h,strict=True))
        faces=[]
        for loop in loops:
            for a,b in zip(loop,loop[1:]+[loop[0]]):
                i,j=lookup[a],lookup[b]
                faces.append((i,j,j+n,i+n))
        # Keep the same diagonal on corresponding top and bottom facets.
        for piece in sh.get_parts(sh.constrained_delaunay_triangles(p)):
            i,j,k=[lookup[v] for v in list(sh.orient_polygons(piece).exterior.coords)[:-1]]
            faces.extend(((k,j,i),(i+n,j+n,k+n)))
        require(len(faces)==n+2*(n-2+2*len(p.interiors)),'prism triangulation')
        part.index(offset,faces,material)


def cut(part,key,original,skip):
    """Reproduce a strip inclination from the source block's eight vertices."""
    v,f,m,_=original
    ids=np.flatnonzero(skip)
    require(len(ids)%6==0,'section cardinality')
    removed=0.
    for block in ids.reshape(-1,6):
        pts=v[np.unique(f[block])].astype(float)
        require(len(pts)==8 and np.all(m[block]==C[key]) and
                np.allclose(pts[:4,:2],pts[4:,:2]),'old plate')
        poly=sh.Polygon(pts[:4,:2])
        section=poly.difference(NEGATIVE)
        removed+=poly.area-section.area
        def plane(corners):
            a,b,h=np.linalg.lstsq(np.c_[corners[:,:2],np.ones(4)],corners[:,2],rcond=None)[0]
            return lambda x,y:a*x+b*y+h
        xyz(part,key,section,plane(pts[:4]),plane(pts[4:]))
    return removed


def starts(m,key):
    """Return first face indices of runs of one material."""
    mask=m==C[key]
    return np.flatnonzero(mask & np.r_[True,~mask[:-1]])


def six(m,indices):
    mask=np.zeros(len(m),bool)
    mask[(indices[:,None]+np.arange(6)).ravel()]=True
    return mask


def deck(source):
    v,f,m,_=source
    part=blank('ridge_deck')
    # One stone block per 2 m strip. The original kerb steel remains.
    first=starts(m,'stone')
    require(len(first)==65,'deck strips')
    omit=six(m,first[51:60])
    area=cut(part,'stone',source,omit)
    require(abs(area-NEGATIVE.area)<1.e-6,'open both wells')
    # The rail seen on the left in V200 is at the open slot. The right
    # edge above d=80 meets the closed glass fold at a gravel channel.
    count=0
    for i in range(40,64):
        at=first[i+1]-36
        ids=np.arange(at,at+36)
        points=v[f[ids]]
        require((m[ids]==C['steel']).all() and points[:,:,0].min()>4.0 and
                points[:,:,0].max()<4.09 and points[:,:,1].max()<-2*i+.04,
                'east handrail')
        omit[ids]=True
        count+=1
    return join(trim(source,~omit),extract(part)),dict(area=area,rails=count)


def ceiling_cut(source):
    v,f,m,_=source
    part=blank('atrium_lining')
    first=starts(m,'paper')
    require(len(first)==67,'ceiling modules')
    paper=six(m,first[48:66])
    white=six(m,first[58:66]+6)
    total=[cut(part,'paper',source,paper),cut(part,'white',source,white)]
    require(total[0]>18. and total[1]>6. and sum(total)>NEGATIVE.area and
            sum(total)-NEGATIVE.area<1.,'soffit cuts')
    # Two narrow suspended baffles, all slats and luminaire faces remain.
    require(not np.any((paper|white)&np.isin(m,[C['oak'],C['light']])),'battens')
    return join(trim(source,~(paper|white)),extract(part)),total


def lines(d):
    return (ridge.west(d)+.1,-7.40,2.74,4.35)


def surface(x,y):
    d=-y
    a=int(d//2)*2
    # Project onto the actual triangles of the two sloping margins.
    if -7.4<=x<=2.74 or a<100:return grade(d)
    i=0 if x<-7.40 else 2
    t=(d-a)/2
    u,v=lines(a)[i:i+2]
    r,s=lines(a+2)[i:i+2]
    base=[ridge.height(a),crown(a),crown(a),ridge.height(a)][i:i+2]
    end=[ridge.height(a+2),crown(a+2),crown(a+2),ridge.height(a+2)][i:i+2]
    # Diagonal from north-west (u) to south-east (s).
    h=base[0]*(1-t)+end[1]*t
    k=x-(u*(1-t)+s*t)
    if k<0:return h+k*(end[1]-end[0])/(s-r)
    return h+k*(base[1]-base[0])/(v-u)


def soils(part):
    area=0.
    for d in range(100,130,2):
        D=d+2
        for i in range(3):
            u,v=lines(d)[i:i+2]
            r,s=lines(D)[i:i+2]
            for shape in (((u,-d),(r,-D),(s,-D)),((u,-d),(s,-D),(v,-d))):
                poly=sh.Polygon(shape)
                section=poly.difference(NEGATIVE)
                area+=poly.area-section.area
                def root(x,y):
                    return min(floor(-y)-.145,surface(x,y)-.098)
                xyz(part,'lawn',section,root,surface)
    require(abs(area-NEGATIVE.area)<1e-6,'turf aperture')
    return area


def lawn(source):
    v,f,m,_=source
    part=blank('ridge_garden')
    # d=0..4 has only turf. d=4..130 has three steps and one slab.
    # First two original planted beds stay in place above the landing.
    mask=np.zeros(len(m),bool)
    require(len(m)==3372,'garden source')
    for d in range(64,130,2):
        i=12+(d-4)//2*24
        require((m[i:i+18]==C['step']).all() and (m[i+18:i+24]==C['lawn']).all()
                and abs(float(v[f[i:i+18],1].max())+d)<1e-4,'old pavers')
        mask[i:i+(24 if d>=100 else 18)]=True
    mask[2140:]=True
    area=soils(part)
    blocks=path_stones()
    for i,(d,w,l,p) in enumerate(blocks):
        # Interpolate elevations independently on four corners. Nearly
        # planar quadrangles rest in the turf where the grade changes.
        xy=list(p.exterior.coords)[:-1]
        part.inclined('ivory',xy,[step(-y) for x,y in xy],.099)
    return join(trim(source,~mask),extract(part)),dict(area=area,count=len(blocks))

def ring(part,material,outer,inner,base,cap):
    """Hollow spandrel with top and underside sharing the side loops."""
    n=len(outer)
    require(n==len(inner),'rings')
    offset=part.verts((x,y,z(x,y)) for z,xy in (
            (base,outer),(cap,outer),(cap,inner),(base,inner)) for x,y in xy)
    for j in range(4):
        a=j*n
        b=((j+1)%4)*n
        part.index(offset,[(a+i,a+(i+1)%n,b+(i+1)%n,b+i) for i in range(n)],material)


def glass(part,outline,z):
    """One outward-facing layer. Rim and rebate are separate solids."""
    xy=[tuple(v) for v in outline]
    offset=part.verts((x,y,z(x,y)) for x,y in xy)
    centre=(np.mean(outline,axis=0)).tolist()
    mid=part.verts([(*centre,z(*centre))])-offset
    part.index(offset,[(i,(i+1)%mid,mid) for i in range(mid)],PANEL)


def ribs(part,p,opening,plane,angle):
    """Three families of narrow seams sharing a triangular lattice."""
    u,v=opening.centroid.coords[0]
    ribs=0
    span=0.
    for i in range(3):
        a=angle+i*np.pi/3.
        x,y=np.cos(a),np.sin(a)
        for j in range(-4,5):
            t=j*1.205
            line=sh.LineString([(u-t*y+x*k,v+t*x+y*k) for k in (-8.,8.)])
            run=line.intersection(opening)
            if run.is_empty or run.length<.23:continue
            def end(q,d):return (*q,plane(*q)+d)
            a0,a1=run.coords
            part.beam('gunmetal',end(a0,-.029),end(a1,-.029),.032,.061)
            part.beam('alum',end(a0,.004+i*.0009),end(a1,.004+i*.0009),.013,.007)
            ribs+=1
            span+=run.length
    return ribs,float(span)


def lights():
    frame=blank('ridge_curbs')
    skin=blank('ridge_skylights')
    records=[]
    for j,p in enumerate(SKY):
        def at(delta):return lambda x,y:ceiling(p,x,y)+delta
        def face(t):return arcs(p,t)
        # Pale precast enclosure, dark vertical reveal, aluminium cover
        # and a second gasket in front of the small structural member.
        ring(frame,'cloud',face(.004),face(.268),at(-.678),at(-.016))
        ring(frame,'white',face(0.),face(.281),at(-.027),at(0.))
        ring(frame,'joint',face(.268),face(.431),at(-.129),at(.029))
        ring(frame,'charcoal',face(.278),face(.435),at(.013),at(.114))
        ring(frame,'steel',face(.274),face(.419),at(.101),at(.122))
        ring(frame,'anodized',face(.412),face(.458),at(.044),at(.109))
        # Window returns extend below all opaque layers. The central
        # beam at x=.895 and the lamps remain in front of the light.
        def bottom(x,y):
            return floor(-y)-(.548 if j==0 else .925)
        ring(frame,'paper',face(.398),face(.449),bottom,at(-.074))
        ring(frame,'alum',face(.39),face(.455),
             lambda x,y:bottom(x,y)-.017,lambda x,y:bottom(x,y)+.023)
        # Limit cover depth for near horizontal views through the grille.
        glass(skin,face(.441),at(.084))
        opening=sh.Polygon(face(.427))
        lines,length=ribs(frame,p,opening,at(.084),(.387,-.338)[j])
        records.append(dict(plan=float(sh.Polygon(face(.458)).area),
                            ribs=lines,length=length))
    return extract(frame),extract(skin),records


def shell(get):
    rows={}
    receipt={}
    for key,build in (('ridge_deck',deck),('atrium_lining',ceiling_cut),('ridge_garden',lawn)):
        rows[key],receipt[key]=build(get(key))
    rows['ridge_curbs'],rows['ridge_skylights'],receipt['glazing']=lights()
    return rows,receipt


def open_wells(get,old):
    """Cast through a 89 × 93 mm grid set in from both gaskets."""
    from check import tri,shaft
    result=[]
    for j,p in enumerate(SKY):
        poly=sh.Polygon(arcs(p,.50))
        x,y,X,Y=bounds=poly.bounds
        def build(row,mats=None):
            v,f,m,t=row
            if mats is not None:f=f[np.isin(m,[C[key] for key in mats])]
            return shaft(v[tri(f)].astype(float),bounds)
        test=[
            build(old('ridge_deck'),['stone']),
            build(get('ridge_deck'),['stone']),
            build(get('ridge_garden'),['lawn']),
            build(get('atrium_lining'),['paper']),
            build(get('atrium_lining'),['white']),
            build(get('atrium_lining'),['oak','light']),
            build(get('ridge_curbs')),
            build(get('ridge_skylights'))]
        grid=np.array([(u,v) for v in np.arange(y+.021,Y,.093)
                       for u in np.arange(x+.017,X,.089) if sh.contains_xy(poly,u,v)])
        mask=np.array([[len(run(u,v))>0 for run in test] for u,v in grid])
        before,plate,turf,paper,white,batten,frame,light=mask.T
        intact=~mask[:,1:7].any(1)&light
        require(before.all() and light.all() and not (plate|turf|paper).any(),
                'skylight plate')
        require(not white.any() if j==0 else white.mean()<.075,'return fascia')
        require(intact.mean()>.49,'blocked aperture')
        result.append(dict(total=len(grid),through=int(intact.sum()),intercept=mask.sum(0).tolist()))
    return result
