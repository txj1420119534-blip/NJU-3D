"""Detailed envelope between the teaching wing, planted deck and light well.

Build a separate scene. Verify that the unmodified generator still exactly
matches the two N8 source tables before changing a single bay. All wall
coordinates are local to the principal wing until the instance is placed.
"""
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from eave_section import original as roof,section,START,END,ridge,require
from garden_solids import blank,extract,trim,join,geom
from hill_site import coat
from geometry import lerp
from arc_frame import LIGHT

FRONT='ridge_glass'
FRAME='ridge_veil'
GUTTER='ridge_eaves'
OLD=geom.COLOR


def translated(p,x=0.,z=0.,y=0.):
    return (p[0]+x,p[1]+y,p[2]+z)


def inset(p,r=.155):
    # Inward: behind even the steep panel at the north and below the
    # near-horizontal one at the foot of the same facet.
    return translated(p,.812*r,-.973*r)


def brise(frame,x,y,u,v):
    """Two triangular fins per bay. Keep the exposed cover strips separate."""
    m,n=lerp(x,u,.5),lerp(y,v,.5)
    frame.beam('steel',inset(m),inset(n),.064,.122)
    for P,Q,R,S in ((x,y,m,n),(m,n,u,v)):
        a,b=inset(P),inset(S)
        frame.beam('anodized',a,b,.078,.133)
        foot=lerp(a,b,.06)
        toe=lerp(a,b,.956)
        l=translated(foot,.018,-.144,-.054)
        r=translated(toe,.048,-.492,-.235)
        frame.poly('alum',[foot,l,r,toe])
        frame.beam('iron',l,r,.051,.081)


def skin(glass,frame,a,b,d,rows):
    """Two ruled surfaces. The main pane faces up and west.

    The much shorter return tilts back above the louvres. Sloped shoulders
    meet the fixed clerestory rail or stay below the fourth-floor door.
    """
    for j,count in enumerate((8,3)):
        for k in range(count):
            def corners(c):
                return tuple(lerp(c[j],c[j+1],u/count) for u in (k,k+1))
            x,y=corners(a)
            u,v=corners(b)
            rows.append((len(glass.mat),d,j,k))
            glass.poly('veilglass',[u,v,y,x])
            # Upright and transverse aluminium rebates are thin on the
            # outside. The deeper load-bearing member is inside the room.
            frame.beam('steel',x,u,.022,.028)
            frame.beam('alum',x,y,.043,.067)
            if d+2==END:frame.beam('anodized',u,v,.061,.095)
            if j==0:
                frame.beam('iron',inset(x),inset(u),.067,.103)
                frame.beam('anodized',inset(x),inset(y),.083,.137)
                if d<106:brise(frame,x,y,u,v)
                else:
                    w,t=(u,y) if k%2==0 else (x,v)
                    frame.beam('steel',inset(lerp(w,t,.018)),inset(lerp(w,t,.986)),.041,.074)
            elif d<108:
                # The return presents its underside. Its backing section
                # is east of and above the outside face.
                frame.beam('iron',translated(x,.118,.061),translated(y,.118,.061),.04,.071)
        frame.beam('steel',a[j+1],b[j+1],.082,.108)
    if d+2==END:
        # Top of the third point agrees with the continuous south screen.
        # Cap only the small remaining depth behind the gutter.
        u,v=b[:2]
        p,q=(u[0],-END,5.396),(v[0],-END,5.396)
        glass.poly('veilglass',[p,q,v,u])
        frame.beam('steel',p,u,.107,.126)
        frame.beam('steel',q,v,.109,.121)
        frame.beam('steel',p,q,.124,.133)


def fixed(glass,frame,a,b,d,D):
    """Close the gallery at its original floor datum and keep the lamps."""
    A,B=a[2],b[2]
    require(min(A[2],B[2])>=13.343,'gallery sill')
    glass.poly('clear',[(13.812,-D,13.361),(13.812,-d,13.361),A,B])
    if d>=112:
        glass.poly('clear',[(17.967,-d,9.498),(17.967,-D,9.498),
                            (17.967,-D,13.42),(17.967,-d,13.42)])
        frame.box('iron',17.967,-d,11.42,.094,.11,4.04)
    if d<118:
        z,Z=ridge.height(d),ridge.height(D)
        h,H=roof.fascia(d,z),roof.fascia(D,Z)
        def low(s):return max(2.871,s-1.47)
        frame.solid('white',[(x,-i,v) for cap in (False,True)
            for x,i,v in ((4.302,D,H-.102 if cap else low(H)),
                          (4.459,D,H-.102 if cap else low(H)),
                          (4.459,d,h-.102 if cap else low(h)),
                          (4.302,d,h-.102 if cap else low(h)))])
        frame.beam('iron',(4.453,-d,h-.104),(4.453,-D,H-.104),.169,.236)
        # Close the side of the fixed garden slab facing the court.
        frame.poly('white',[(4.348,-d,h-.095),(4.348,-D,H-.095),
                            (4.348,-D,Z-.11),(4.348,-d,z-.11)])
        x,y,u,drop=LIGHT
        for k in range(-4,49):
            Y=y+k*u
            if not d<=-Y<D:continue
            if 0<=k<16:centre=ridge.height(-Y)+drop
            else:
                t=(-Y-d)/(D-d)
                centre=h*(1-t)+H*t-.455
            roof.sconce(frame,x,Y,centre)
    if d in (114,120,126):
        from report import GALLERY_Z
        base=0.
        if d==126:
            base=GALLERY_Z+.318
            frame.box('steel',4.82,-d,base+.159,.644,.644,.341)
        cap=ridge.height(d)-.50
        require(base<cap-.3,'gallery post')
        frame.cylinder('white',4.82,-d,base,cap,.231,16)

def lip(m,a,b,d,D):
    """Join the widened turf to the sill. The interior reveal drops
    separately at the north end. Retain a small shadow line under the drip."""
    width=min(.411,max(.064,min(a[0],b[0])-4.49))
    xa,xb=a[0],b[0]
    ha,hb=ridge.height(d),ridge.height(D)
    def pavement(key,first,last,A,B,H,K,depth):
        require(len(first)==len(last)==2 and
                min(first[1]-first[0],last[1]-last[0])>.013,'channel pinched')
        m.inclined(key,[(first[0],-d),(last[0],-D),(last[1],-D),(first[1],-d)],
                   [A,H,K,B],depth)
    if d>=START+2:
        if d>=76:
            pavement('stone',(4.45,xa+.007),(4.45,xb+.007),ha-.13,ha-.179,hb-.13,hb-.179,.429)
            if xa-width>4.366 and xb-width>4.366:
                pavement('lawn',(4.35,xa-width),(4.35,xb-width),ha,ha-.042,hb,hb-.042,.183)
            pavement('gravel',(xa-width,xa-.019),(xb-width,xb-.019),
                     ha-.051,ha-.062,hb-.051,hb-.062,.143)
        else:
            # Where the glass is still lower than the roof, close the
            # outside of the old upstand down to the sloping rebate.
            m.poly('iron',[(4.35,-d,ha-.106),(4.35,-D,hb-.106),
                           (xb,-D,b[2]-.047),(xa,-d,a[2]-.047)])
    # Return from the fixed interior lamps to the inner face of the eave.
    h=roof.fascia(d,ha);H=roof.fascia(D,hb)
    m.poly('paper',[(4.442,-d,h-.099),(4.442,-D,H-.099),
                    (xb+.022,-D,b[2]-.207),(xa+.022,-d,a[2]-.207)])
    if d>=76:
        lo=.194 if d<100 else .267
        m.poly('charcoal',[(xa-.014,-d,a[2]-.132),
                            (xa-.014,-d,ha-lo),(xb-.014,-D,hb-lo),
                            (xb-.014,-D,b[2]-.132)])
        x,y=translated(a,.051,-.046),translated(b,.051,-.046)
        m.beam('steel',x,y,.145,.182)
    m.beam('iron',translated(a,-.039,-.055),translated(b,-.039,-.055),.098,.110)
    m.beam('anodized',translated(a,-.057,.013),translated(b,-.057,.013),.121,.041)
    m.beam('joint',translated(a,-.072,-.136),translated(b,-.072,-.136),.035,.052)


def original_tables():
    parts=[blank(k) for k in (FRONT,FRAME)]
    for d in range(20,END,2):
        roof.bay(*parts,d,d+2,ridge.height(d),ridge.height(d+2),ridge.height)
    return {k:extract(p) for k,p in zip((FRONT,FRAME),parts,strict=True)}


def low_return(row,palette):
    v,f,m,t=row
    ids=np.flatnonzero((m==OLD['veilglass'])&(v[f,2].max(1)<13.344)
                       &(v[f,1].max(1)<=-129.99)&(v[f,1].min(1)<-130.1))
    require(len(ids)==21 and palette[-1]==coat.MATERIAL,'original south return')
    tags=m.copy()
    tags[ids]=len(palette)-1
    return (v,f,tags,t),ids


def tables(get,palette):
    old=original_tables()
    old[FRONT],index=low_return(old[FRONT],palette)
    for name,row in old.items():
        require(all(np.array_equal(x,y) for x,y in zip(row,get(name),strict=True)),
                'different inherited table '+name)
    glass=blank(FRONT)
    frame=blank(FRAME)
    gutter=blank(GUTTER)
    rows=[]
    # The stock north bay routine also builds the upper clerestory.
    # Supply the revised cross section just for this local generation.
    with patch.object(roof,'edge',section):
        for d in range(20,START,2):
            roof.bay(glass,frame,d,d+2,ridge.height(d),ridge.height(d+2),ridge.height)
    for d in range(START,END,2):
        D=d+2
        a,b=section(d,ridge.height(d)),section(D,ridge.height(D))
        skin(glass,frame,a,b,d,rows)
        fixed(glass,frame,a,b,d,D)
        lip(gutter,a[0],b[0],d,D)
    glazing,ends=low_return(extract(glass),palette)
    a,b=old[FRONT],glazing
    require(np.array_equal(a[0][a[1][index]],b[0][b[1][ends]]),'south 21 geometry')
    prior=old[FRAME]
    after=extract(frame)
    def lamps(p):
        v,f,m,t=p
        return v[f[m==OLD['opal']]]
    require(np.array_equal(lamps(prior),lamps(after)),'moved lamps')
    info=dict(lamp_faces=len(lamps(after)),faces=rows,previous=ends.tolist())
    require(len(rows)==11*((END-START)//2),'main pane inventory')
    return {FRONT:glazing,FRAME:after,GUTTER:extract(gutter)},info
