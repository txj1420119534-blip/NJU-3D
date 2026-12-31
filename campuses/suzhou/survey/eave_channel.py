"""Sections and checks at the lower drip of the garden curtain wall.

The light-coloured indoor liner must not cross its supporting plate.
Retain the ridge deck datum at the seam, drain the taper separately.
"""
from pathlib import Path
from random import Random
from math import sin
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from eave_mesh import START,END,section,ridge,roof,translated,blank,extract,GUTTER,require,OLD
from hill_beds import hedge
from check import tri

SEAM=4.350


def profile(d):
    h=ridge.height(d)
    x,y,z=section(d,h)[0]
    width=x-SEAM
    require(width>.100 and -y==d,'drain span')
    # Small turn under the turf at the northern crossover. At d>=76
    # taper the strip continuously with the glass instead of using the
    # smaller width of a bay for both ends.
    u=x-min(.372,width*.472)
    rise=max(0.,min((u-SEAM)*.238,z-h-.291))
    bed=h+rise
    curb=bed-.056
    bottom=min(h-.598,roof.fascia(d,h)-.099)
    under=min(bed-.61,z-.641)
    return dict(d=d,x=x,y=y,z=z,h=h,u=u,bed=bed,curb=curb,
                bottom=bottom,under=under)


def cap(part,L,H):
    """Inner liner faces the atrium. The drip and narrow steel riser
    face the planted deck. Return the grated surface for plant placement.
    """
    def a(k):return L[k],H[k]
    d,D=a('d')
    ha,hb=a('h')
    xa,xb=a('x')
    za,zb=a('z')
    ua,ub=a('u')
    ea,eb=a('bed')
    ca,cb=a('curb')
    x=(xa,-d,za)
    y=(xb,-D,zb)
    # Facing away from the grass, towards the room.
    part.poly('paper',[(4.442,-d,L['bottom']),(xa+.022,-d,L['under']),
                       (xb+.022,-D,H['under']),(4.442,-D,H['bottom'])])
    # Close the end of the drop, facing the hall, up to the box support.
    part.poly('white',[(xa+.022,-d,L['under']),(xa+.022,-d,za-.082),
                       (xb+.022,-D,zb-.082),(xb+.022,-D,H['under'])])
    def slab(key,left,right,levels,depth):
        (l,L),(r,R)=left,right
        require(r-l>.018 and R-L>.018,'narrow ledge')
        xy=[(l,-d),(L,-D),(R,-D),(r,-d)]
        part.inclined(key,xy,levels,depth)
        return np.column_stack([xy,levels])
    turf=None
    if d<76:
        slab('iron',(SEAM,SEAM),(xa-.012,xb-.012),
             [ha-.042,hb-.042,zb-.064,za-.064],.133)
    else:
        slab('stone',(4.446,4.446),(xa+.007,xb+.007),
             [ha-.134,hb-.134,cb-.091,ca-.091],.413)
        turf=slab('lawn',(SEAM,SEAM),(ua,ub),[ha,hb,eb,ea],.187)
        slab('gravel',(ua-.009,ub-.009),(xa-.019,xb-.019),
             [ea-.028,eb-.028,cb,ca],.183)
        # The folded liner terminates behind this upstand. It never
        # doubles as the upper surface of either turf or gravel.
        part.poly('charcoal',[(xa-.020,-d,za-.071),(xa-.020,-d,ca-.179),
                              (xb-.020,-D,cb-.179),(xb-.020,-D,zb-.071)])
        part.beam('steel',translated(x,.051,-.046),translated(y,.051,-.046),.145,.182)
        part.beam('joint',(ua-.007,-d,ea-.011),(ub-.007,-D,eb-.011),.029,.046)
        # Fine removable grate over the gully at the wide end.
        if d>=112:
            A,B=(xa-.074,-d,ca+.03),(xb-.074,-D,cb+.03)
            C,F=(ua+.048,-d,ea-.006),(ub+.048,-D,eb-.006)
            for p,q in ((A,B),(C,F)):part.beam('iron',p,q,.027,.018)
            for j in range(16):
                t=(j+.5)/16
                a,b=(np.asarray(w)*(1-t)+np.asarray(v)*t for w,v in ((A,B),(C,F)))
                part.beam('steel',a,b,.018,.021)
    for mat,X,Z,w,h in (('iron',-.039,-.055,.098,.110),
                        ('anodized',-.057,.013,.121,.041),('joint',-.072,-.136,.035,.052)):
        part.beam(mat,translated(x,X,Z),translated(y,X,Z),w,h)
    return turf


def plants(part,rng,corners):
    # Place on the two actual facets, leaving the narrow throat and last
    # bay free for maintenance. Heights and density are provisional.
    a,b,c,d=corners
    if min(d[0]-a[0],c[0]-b[0])<.521 or -a[1]>=128:return 0
    count=0
    for i in range(48):
        s=rng.uniform(.015,.985)
        width=(d[0]-a[0])*(1-s)+(c[0]-b[0])*s
        offset=rng.uniform(.158,min(.589,width-.19))
        # Resolve on the correct side of the 0--2 diagonal. Linear
        # interpolation of a normalised width would warp this trapezoid.
        if width-offset<=s*(c[0]-b[0]):
            t=(width-offset)/(c[0]-b[0])
            p=a*(1-s)+b*(s-t)+c*t
        else:
            t=1.-offset/(d[0]-a[0])
            p=a*(1-t)+d*(t-s)+c*s
        require(abs(p[0]-(d[0]*(1-s)+c[0]*s-offset))<1.e-6,'bed position')
        if sin(p[1]*1.381)+sin(p[1]*3.414)<-1.532:continue
        hedge(part,rng,*p,rng.uniform(.117,.288))
        count+=1
    return count


def construct():
    part=blank(GUTTER)
    rng=Random(9368166)
    shrubs=0
    stations=[profile(d) for d in range(START,END+1,2)]
    for A,B in zip(stations,stations[1:]):
        sheet=cap(part,A,B)
        if sheet is not None:shrubs+=plants(part,rng,sheet)
    row=extract(part)
    v,f,m,t=row
    a,b,c=v[tri(f)].astype(float).transpose(1,0,2)
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
    require(area.min()>1.e-8 and shrubs>0,'channel geometry')
    return row,dict(profile=stations,plants=shrubs,triangles=len(a),area=float(area.min()))
