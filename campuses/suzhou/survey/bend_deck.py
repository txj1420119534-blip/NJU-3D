"""Finite folded plates below the northern return.

The lower room and the timber battens extend west to a straight curtain.
Above it, a non-walkable standing-seam apron occupies the space outside
the posts. Keep the interior of the main band at the original grass level.
"""
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bend_shape as shape
from bend_shape import JOIN,BACK,FACE,SECTIONS,centre,high,base,edge,seam
from slot_form import OLD,DECK,LAWN,plane,require,C,join,trim,blank,extract,xyz
from slot_rails import SHADE,fascia
from hill_plan import grade
from hill_shell import NEGATIVE

GRID=sorted({*SECTIONS,*range(int(BACK),int(JOIN)+1,2)})
GUTTER='anodized'


def datum(d):
    # First station joins the old stone upstand at its full height.
    return float(grade(BACK) if d==BACK else base(d))


def shoulder(d):
    return max(OLD+.062,float(edge(d)))


def band(d,front):
    x,z=centre(d),datum(d)
    h=grade(d)
    row=[]
    if not front:row.append((OLD,h,'roof'))
    row.append((shoulder(d),z,'cap'))
    row.append((OLD+.10 if d==BACK else x+.127,z,'turf'))
    row.extend([(seam(d),h,'turf'),(2.74,h,'turf'),(4.35,h,'side'),(4.45,h,'')])
    require(np.diff([x for x,z,mat in row]).min()>.03,('narrow seam',d))
    return row


def facets():
    for a,b in zip(GRID[:-1],GRID[1:],strict=True):
        A=band(a,a>=FACE)
        B=band(b,a>=FACE)
        def at(t,d):
            x,z,_=t
            return [x,-d,z,z-.13]
        for i in range(len(A)-1):
            p,q,r,s=at(A[i],a),at(B[i],b),at(B[i+1],b),at(A[i+1],a)
            for v in ([p,q,r],[p,r,s]):
                yield A[i][2],np.array(v)


def build():
    slab=blank(DECK)
    lawn=blank(LAWN)
    roof=blank(SHADE)
    count={}
    for finish,coords in facets():
        outline=sh.Polygon(coords[:,:2])
        require(outline.is_valid and outline.area>.001 and
                not outline.intersects(NEGATIVE),'roof triangle')
        level=plane(coords)[:,0]
        def height(x,y):
            return x*level[0]+y*level[1]+level[2]
        def below(drop):return lambda x,y:height(x,y)-drop
        xyz(slab,'stone',outline,below(.56),below(.13))
        if finish=='turf':
            xyz(lawn,'lawn',outline,below(.143),height)
        elif finish=='roof':
            xyz(roof,GUTTER,outline,below(.14),below(.036))
        elif finish=='cap':
            xyz(roof,'limestone',outline,below(.14),below(.012))
        count[finish]=count.get(finish,0.)+float(outline.area)
    whole=sh.Polygon([(OLD,-BACK),(OLD,-FACE),*[(edge(d),-d) for d in GRID if d>=FACE],
                      (4.45,-JOIN),(4.45,-BACK)])
    require(abs(sum(count.values())-whole.area)<1.e-6,'area sum')
    return extract(slab),extract(lawn),extract(roof),count


def replace(data,get):
    slab,turf,roof,counts=build()
    metal,runs=shape.rail()
    v,f,m,t=get(DECK)
    old=shape.stock.rail()[0]
    start=len(m)-len(old[1])
    require(start==7613 and np.array_equal(v[f[start:]],old[0][old[1]]) and
            np.array_equal(m[start:],old[2]),'provisional rail')
    def spans(x,faces):
        d=-x[faces,1]
        # The vertical end cap at a station belongs to exactly one
        # neighbouring panel. Pick it by shared vertices, never by d alone.
        core=(d.min(1)>BACK-1.e-5)&(d.max(1)<JOIN+1.e-5)&(np.ptp(d,axis=1)>.001)
        vertices=np.zeros(len(x),bool)
        vertices[faces[core]]=True
        return vertices[faces].all(1)
    cut=(m==C['stone'])&spans(v,f)
    # The first west revision removed the southern end faces of both
    # 86..88 panels, whose closing faces were provided by the next band.
    require(cut.sum()==179 and cut[5676:5681].all() and
            np.allclose(np.abs(v[f[5676:5681],1]).max(),88.),('slab panels',int(cut.sum())))
    cut[start:]=True
    groups=np.flatnonzero(m[:start]==C['limestone']).reshape(-1,6)
    removed=[]
    for group in groups:
        d=-float(v[f[group],1].mean())
        if not BACK<d<FACE:continue
        ids=group[0]+np.arange(30)
        require(np.array_equal(m[ids],np.repeat([C['limestone'],C['steel'],C['clear']],[6,18,6]))
                and v[f[ids],0].max()<-8.,'old post group')
        cut[ids]=True
        removed.append(d)
    require(np.allclose(removed,np.arange(69.,90.,2.)),'post bays')
    deck=join(join(trim((v,f,m,t),~cut),slab),metal)
    v,f,m,t=get(LAWN)
    names=[q[0] for q in data['materials']]
    grass=names.index('hill_fescue')
    path=names.index('hill_sand')
    cut=spans(v,f)&(m==grass)
    require(cut.sum()==139 and cut[744:803].all() and np.all(turf[2]==C['lawn']),
            ('grass',int(cut.sum())))
    turf[2][:]=grass
    garden=join(trim((v,f,m,t),~cut),turf)
    w,i,j,_=garden
    require((j==path).sum()==558 and np.array_equal(w[i[j==path]],v[f[m==path]]),'stones')
    return {DECK:deck,LAWN:garden},roof,dict(runs=runs,areas=counts,old=removed)


def infill(row,roof):
    v,f,m,t=row
    keep=np.ones(len(m),bool)
    # In the straight outer wall, remove the former metal railing
    # and the strip of gravel. Preserve all glazing below the eaves.
    for d in range(68,90,2):
        k=985+(d-68)//2*37
        require(np.array_equal(m[k:k+12],np.repeat([C['steel'],C['gravel']],6))
                and abs(v[f[k:k+6],1].mean()+d+1.)<.0001,'former edge')
        keep[k:k+12]=False
    require(len(m)==2021 and m[1510]==C['clear'] and
            np.array_equal(np.flatnonzero(m==C['clear'])[-3:],[1916,1953,1990]),
            'north return modules')
    keep[1492:1535]=False
    keep[1910:2015]=False
    part=blank(SHADE)
    for a,b in zip(GRID[:-1],GRID[1:],strict=True):
        P=(centre(a)+.199,-a,datum(a)+.018)
        Q=(centre(b)+.199,-b,datum(b)+.018)
        part.beam('gravel',P,Q,.177,.067)
        if a>=FACE:
            fascia(part,(edge(a),-a),(edge(b),-b),(datum(a),datum(b)))
            continue
        part.beam('steel',(OLD+.036,-a,grade(a)-.045),
                  (OLD+.036,-b,grade(b)-.045),.065,.199)
    # Seams across the metal apron follow the planes of the actual
    # folded roof, split on each internal diagonal for a tight fit.
    seams=0
    for d in np.arange(68.571,89.999,.718):
        a,b=next((a,b) for a,b in zip(GRID,GRID[1:]) if a<=d<b)
        t0=(d-a)/(b-a)
        x=OLD+t0*(shoulder(b)-OLD)
        z=grade(a)+(datum(b)-grade(a))*t0
        end=shoulder(a)+(shoulder(b)-shoulder(a))*t0
        endz=datum(a)+(datum(b)-datum(a))*t0
        pts=[(OLD,-d,grade(d)-.022),(x,-d,z-.022),(end,-d,endz-.022)]
        for p,q in zip(pts,pts[1:]):
            if q[0]-p[0]>.001:
                part.beam('alum',p,q,.022,.038)
                seams+=1
    xs=np.linspace(OLD,edge(FACE),4)
    zs=np.linspace(grade(FACE),datum(FACE),4)
    for a,b,h,H in zip(xs[:-1],xs[1:],zs[:-1],zs[1:],strict=True):
        fascia(part,(a,-FACE),(b,-FACE),(h,H))
    part.box('steel',edge(FACE),-FACE,(datum(FACE)-.5+5.25)*.5,.182,.179,datum(FACE)-5.75)
    return join(join(trim(row,keep),roof),extract(part)),seams
