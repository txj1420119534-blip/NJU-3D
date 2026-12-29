"""Edit the two stair and lift routes without changing the library shell."""
from math import pi
import shapely as sh
from civic import xyz
from geometry import GRID
from library_frame import (CENTER,Z,MEZZ,DECK,PODIUM,TOP,W,D,WELL,LENGTH,
                           READING,PITCH)
from contour import extrude
from circulation import install_lift
from library import part

STOPS=(Z,MEZZ,DECK)+tuple(READING+PITCH*i for i in range(5))
CARS={'library':(-20.773,-7.612),'stacks':(-20.773,7.612)}
STAIR=(8.172,11.513)
BEGIN=-11.487
RUN=4.761
WIDTH=3.023
REST=2.237


def plates(s):
    """A single plate per reading floor with a through well and hoistways."""
    p=part(s,'library_levels','环形楼板、井道及中庭')
    well=sh.box(-WELL*.5,-LENGTH*.5,WELL*.5,LENGTH*.5)
    shafts=sh.union_all([sh.box(x-1.18,y-1.34,x+1.18,y+1.34) for x,y in CARS.values()])
    ground=sh.box(-W/2,-D/2,W/2,D/2).difference(shafts)
    extrude(p,'terrazzo',ground,-.264,Z,edge='stone')
    for i,z in enumerate(STOPS[1:],1):
        if i==1:A,B=30.179,27.838
        elif i==2:A,B=W/2-1.276,D/2-1.61
        else:A,B=33.38,32.801
        shape=sh.box(-A,-B,A,B).difference(well).difference(shafts)
        if i>=3:
            for side in (-1,1):
                for a,b,r in [(-10.48,10.48,31.913),(-33.48,-30.102,31.49),(30.102,33.48,31.49)]:
                    shape=shape.difference(sh.box(a,side*r,b,side*34.))
        extrude(p,'terrazzo' if i<3 else 'alabaster',shape,z-.344,z,base='white',edge='oak')
        # The opening of each loggia is beside both lower landings.
        line=WELL*.5
        for k in (-1,1):
            a,b=(-line*k,LENGTH/2),(line*k,LENGTH/2)
            if k>0:p.rail((*a,z),(*b,z),1.224,1.874,'gunmetal',True)
            u,v=(k*line,-LENGTH*.5),(k*line,LENGTH*.5)
            p.rail((*u,z),(*v,z),1.216,2.011,'brass',True)
            p.rail((0.,-LENGTH*.5,z),(k*6.321,-LENGTH*.5,z),1.214,1.644,'brass',True)
            p.rail((k*13.32,-LENGTH*.5,z),(k*line,-LENGTH*.5,z),1.217,1.745,'brass',True)
            p.wall('teak',u,v,z-.262,z+.074,.147)
            for y in (-LENGTH*.5,LENGTH*.5):
                p.slab('teak',0.,y-.071,k*line,y+.071,z-.283,z+.015)
        # Perimeter services, with a clear path to the entrance.
        if i==1:
            for k in (-1,1):
                p.slab('brass',k*25.227,-20.44,k*25.31,20.44,z,z+.012)
                for y in (-23.7,23.7):
                    p.slab('terrazzo',k*A,y-4.455,k*(W/2+.182),y+4.455,z-.331,z)
                    for u in (-4.38,4.38):
                        p.rail((k*A,y+u,z),(k*W/2,y+u,z),1.217,1.745,'brass',True)
        elif i==2:
            for k in (-1,1):
                for y in (-23.7,23.7):
                    p.slab('walk',k*(A-.17),y-4.455,k*(W/2+.182),y+4.455,z-.331,z)
    # The podium is a deep parapet, with its thin lower surface above
    # the third storey, leaving a sheltered walk beneath the shadow joint.
    roof=sh.box(-W/2,-D/2,W/2,D/2).difference(well).difference(shafts)
    extrude(p,'tar',roof,PODIUM-.287,PODIUM-.013,base='cloud',edge='slate')
    upper=sh.box(-34.654,-33.382,34.654,33.382).difference(well)
    extrude(p,'steel',upper,TOP-.469,TOP,edge='gunmetal',base='alabaster')


def flights(s):
    """Return flights along the open western and eastern atrium edges."""
    m=part(s,'library_stairs','中庭双向折返梯与平台')
    end=BEGIN+RUN
    for side in (-1,1):
        x,u=(q*side for q in STAIR)
        inner=6.313*side
        outer=13.331*side
        for i,(z,t) in enumerate(zip(STOPS,STOPS[1:])):
            mid=(z+t)*.5
            dz=mid-z
            # All flights and their handrails use the same two end sections.
            for X,start,finish,low,high in [(x,BEGIN,end,z,mid),(u,end,BEGIN,mid,t)]:
                m.stair('step',X,start,low,RUN,WIDTH,dz,15,
                        (1 if finish>start else -1)*pi/2,'brass',.289)
                pts=[(X-WIDTH/2,start),(X+WIDTH/2,start),(X+WIDTH/2,finish),(X-WIDTH/2,finish)]
                m.inclined('alabaster',pts,[low-.177,low-.177,high-.177,high-.177],.17)
                for sign in (-1,1):
                    w=X+sign*(WIDTH/2-.073)
                    m.rail((w,start,low),(w,finish,high),1.115,1.01,'brass',True)
                    m.beam('teak',(w,start,low-.037),(w,finish,high-.037),.167,.379)
                    m.beam('light',(w,start,low-.144),(w,finish,high-.144),.179,.034)
            m.slab('terrazzo',inner,end,outer,end+REST,mid-.341,mid)
            m.rail((inner,end+REST,mid),(outer,end+REST,mid),1.167,1.381,'brass',True)
            for a in (inner,outer):
                m.rail((a,end,mid),(a,end+REST,mid),1.172,1.227,'brass',True)
            # Landing bridges the last clear gap to the gallery and stays
            # separate from the rectangular lightwell above it.
            m.slab('terrazzo',inner,-LENGTH/2,outer,BEGIN,t-.347,t)
            for a in (inner,outer):
                m.rail((a,BEGIN,t),(a,-LENGTH*.5,t),1.177,1.353,'brass',True)
            if i==len(STOPS)-2:
                m.rail((inner,BEGIN,t),(x+1.538*side,BEGIN,t),1.178,1.478,'brass',True)
            m.box('opal',9.81*side,end+1.297,mid-.382,5.827,.143,.087)
        for q in (inner,outer):
            m.box('steel',q,end+REST,(TOP+Z)/2,.273,.274,TOP-Z)
            m.box('steel',q,BEGIN,(TOP+Z)/2,.234,.216,TOP-Z)


def lifts(s):
    def make(key,title):
        return s.site('02_library',key,title,*CENTER,tags=(4,))
    for key,(x,y) in CARS.items():
        install_lift(s,make,key,'南厅' if key=='library' else '北厅','图书馆',
                     x,y,STOPS,tuple(str(i+1) for i in range(len(STOPS))),
                     xyz(CENTER,x,y,0.)[:2],GRID)
