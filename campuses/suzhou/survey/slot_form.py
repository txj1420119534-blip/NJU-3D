"""Editable west cut in the planted roof. Local (x, d, z) in metres.

A line surveyed at the top of the rail is distinct from the kerb and
the soffit. Each has its own lateral offset. The north return beyond
the last visible double post and the soil profiles are provisional.
"""
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from slot_solve import PARAM,design
from hill_plan import grade,floor,step,ridge,trail,SKY,arcs,require
from hill_shell import xyz,NEGATIVE,surface,trim,join,blank,extract,C

N=90.
S=PARAM[1]
CUTS=[*range(90,112,2),S]
WEST=-13.25
TERRACE=-11.875
WALL=-13.943
OLD=-8.79
DECK='ridge_deck'
LAWN='ridge_garden'


def centre(d):return PARAM[0]+(S-d)*PARAM[3]/PARAM[4]
def height(d):return PARAM[2]+(S-d)*PARAM[5]/PARAM[4]
def edge(d):return centre(d)-.212
def end(d):return max(centre(d)+1.315,-7.40)
def root(d):return height(d)-1.076


def court():
    return sh.Polygon([(WEST,-N),(WEST,-S),(edge(S),-S),(edge(N),-N)])


def section(d,mode):
    """Cross sections (x, top of turf, top of slab, role of next span).

    Interpolate explicitly from face corners at changes of grade.
    Keep a constant-width central panel so that the original stepping
    stones and lamp footings can be rechecked without reprojection.
    """
    h=grade(d)
    a=floor(d)
    inner=h if d<100 else min(h,a)
    def seam(x,z,k='turf'):
        return (x,z,min(z-.133,inner-.130),k)
    def lip(x,z,k='turf'):
        return (x,z,z-.130,k)
    if mode=='north':
        # The last two metres ease down to the measured rail. The
        # original western edge and its earlier handrail stay in place.
        right=root(N) if d==N else a
        row=[lip(OLD,a,''),lip(OLD+.10,a),seam(edge(N),right),
             seam(centre(N)+.127,right),seam(end(N),h)]
    elif mode=='court':
        row=[lip(edge(d),root(d),''),lip(centre(d)+.127,root(d)),seam(end(d),h)]
    elif mode=='south':
        # Follow the end of the horizontal return and then flatten out
        # along the west gallery. At S, match the cut on its east side.
        near=root(S) if d==S else (5.27+.053*(a-5.25))
        row=[lip(WEST,5.25,'paving'),lip(TERRACE,5.27),
             lip(edge(S),near),lip(centre(S)+.127,near),seam(-7.40,h)]
    else:raise ValueError(mode)
    row.extend([seam(2.74,h),lip(4.35,a,''),lip(4.45,a,'')])
    require(np.all(np.diff([x for x,*_ in row])>.08),'narrow turf')
    return row


def bands():
    for d,D in ((88,N),):yield d,D,'north'
    for d,D in zip(CUTS[:-1],CUTS[1:],strict=True):yield d,D,'court'
    runs=[S,*range(112,131,2)]
    for d,D in zip(runs[:-1],runs[1:],strict=True):yield d,D,'south'


def patches():
    for d,D,label in bands():
        first=section(d,label)
        last=section(D,label)
        for j,(p,q) in enumerate(zip(first,last,strict=True)):
            if j+1==len(first):break
            a=first[j+1]
            b=last[j+1]
            require(p[3]==q[3],'finish change')
            def at(node,station):return [node[0],-station,*node[1:3]]
            nw,sw,se,ne=at(p,d),at(q,D),at(b,D),at(a,d)
            for v in ([nw,sw,se],[nw,se,ne]):
                yield p[3],np.array(v)


def plane(v):
    return np.linalg.solve(np.column_stack((v[:,:2],np.ones(3))),v[:,2:])


def make():
    slab=blank(DECK)
    soil=blank(LAWN)
    stone=blank('ridge_slot')
    total=0.
    pieces=0
    for role,v in patches():
        home=sh.Polygon(v[:,:2])
        keep=home.difference(NEGATIVE)
        total+=home.area-keep.area
        if keep.is_empty:continue
        coeff=plane(v)
        def levels(x,y):return (x*coeff[0]+y*coeff[1]+coeff[2]).tolist()
        def top(x,y):return levels(x,y)[0]
        def plate(x,y):return levels(x,y)[1]
        xyz(slab,'stone',keep,lambda x,y:plate(x,y)-.43,plate)
        if role=='turf':
            xyz(soil,'lawn',keep,lambda x,y:plate(x,y)-.013,top)
        elif role=='paving':
            xyz(stone,'walk',keep,lambda x,y:plate(x,y)-.005,top)
        pieces+=1
    require(abs(total-NEGATIVE.area)<1.e-6 and pieces>120,'well contours')
    return tuple(extract(s) for s in (slab,soil,stone)),dict(holes=total,facets=pieces)


def redo(data,get):
    keys=[r[0] for r in data['materials']]
    (concrete,soil,paving),info=make()
    v,f,m,t=get(DECK)
    p=v[f]
    remove=(m==C['stone'])&(p[:,:,1].max(1)<=-87.99999)
    require(len(f)==6962 and remove.sum()>410,'deck topology')
    # Nineteen two-metre modules. Remove posts by owning module,
    # including their overhangs and the post at the end of the run.
    for a in np.flatnonzero(m==C['limestone']).reshape(-1,6):
        if -p[a,:,1].mean()<90.:continue
        ids=np.arange(a[0],a[0]+30)
        require(np.array_equal(m[ids],np.repeat([C['limestone'],C['steel'],C['clear']],
                                                  [6,18,6])) and p[ids,:,0].max()<-8.,
                'rail replacement')
        remove[ids]=True
    require(np.sum(remove&(m==C['limestone']))==19*6,'modules')
    deck=join(trim((v,f,m,t),~remove),concrete)
    info['old_slab_faces']=int(remove.sum())
    v,f,m,t=get(LAWN)
    colour=keys.index('hill_fescue')
    remove=(m==colour)&(v[f][:,:,1].max(1)<=-87.99999)
    require(np.all(v[f[~remove&(m==colour)],1]>=-88.00001),'cut across existing turf')
    require(np.all(soil[2]==C['lawn']),'turf only')
    soil[2][:]=colour
    garden=join(trim((v,f,m,t),~remove),soil)
    idx=keys.index('hill_sand')
    a,b,c,_=garden
    require(np.array_equal(a[b[c==idx]],v[f[m==idx]]) and (c==idx).sum()==558,
            'do not move the stepping stones')
    info.update(old_surface_faces=int(remove.sum()),court=float(court().area))
    return {DECK:deck,LAWN:garden},paving,info


def check_shape():
    """Record the margin of the finished deck, including prior wells."""
    mask=court()
    light=sh.Polygon(arcs(SKY[0],-.15))
    samples=np.linspace(N,S,1201)
    line=min(trail(t)-centre(t)-1. for t in samples)
    margin=min(trail(t)-end(t)-1. for t in samples)
    require(light.distance(mask)>1.45 and line>1.7 and margin>.45,'west pinch')
    # The eastern top rail point appears at a fractional first span.
    start=design(PARAM,np.arange(11))
    require(abs(-start[-1,1]-N)<.08 and abs(-start[0,1]-S)<.72,'post stations')
    return dict(well=float(light.distance(mask)),path_m=float(line),
                centre_clear_m=float(margin),posts=start.tolist())
