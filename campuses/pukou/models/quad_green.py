"""Young trees and clipped planting between the Humanities ring and the Star.

Street tree sizes vary by station and season. Sparse crowns leave the
building name visible from across the avenue. Species are illustrative.
"""
from math import cos,sin,pi,tau
from random import Random

from arbor import add, direction, spray
from court_tree import stem
from ribbons import cover
from quad_site import rect,WALK
import humanities as h

KEY="quadGarden"
# Eastern sapling centres are pulled back to the surveyed pavement.
PITS=((90.834,-3.403),(90.546,5.511),(90.356,15.139),
      (90.471,24.489),(90.229,40.713))
# Leave both paths into the recessed doors, the grass cut and the broad
# approach to the glass canopy free. Numbers are in the building frame.
BEDS=((84.064,88.968,-.874,7.109),(84.162,88.969,9.004,26.416),
      (81.097,81.892,9.858,13.182),(81.117,81.904,17.841,26.146),
      (88.146,88.936,34.723,41.519))


def sapling(p,seed,summer):
    rng=Random(seed)
    fork=(rng.uniform(-.118,.167),rng.uniform(-.104,.075),rng.uniform(1.386,1.781))
    stem(p,rng,True,.064,fork)
    colours=(0,1,2)
    for j in range(7):
        a=j*2.399963
        k=(j+.031)/7
        height=rng.uniform(.917,1.323)+k*.879
        reach=1.124-.81*k
        bend=add(fork,(cos(a)*reach*.41,sin(a)*reach*.41,height*.537))
        tip=add(fork,(cos(a)*reach,sin(a)*reach,height))
        p.tube(fork,bend,.036,"trunk_grey",7,end=.022)
        p.tube(bend,tip,.023,"trunk_ash",6,end=.009)
        for i in range(9):
            az=a+1.926*i
            t=(i+.612)/10
            start=tuple(x*(1-t)+y*t for x,y in zip(bend,tip))
            ext=add(start,direction(az,rng.uniform(.221,.869)),rng.uniform(.318,.674))
            p.tube(start,ext,.0094,"trunk_brown",5,end=.0026)
            for f in range(4):
                orig=tuple(x*.441+y*.559 for x,y in zip(start,ext)) if f%2 else ext
                q=add(orig,direction(az+f*1.877,rng.uniform(.416,.99)),rng.uniform(.118,.338))
                p.tube(orig,q,.0035,"trunk_grey",4,end=.0017)
                if summer or rng.random()<.407:
                    spray(p,rng,q,az+f,rng.randint(2,4),rng.choice(colours),.164 if summer else .093)
                    if summer:
                        spray(p,rng,q,az+f+1.638,rng.randint(1,3),1,.16)


def trunks(c,s):
    rng=Random(74854)
    trees=[]
    for j in range(3):
        p=c.part(KEY,"shoot"+str(j))
        sapling(p,3181+j,j>0)
        trees.append(p)

    def place(k,u,v,scale,pit=False):
        x,y=h.at(u,v)
        z=s.z(x,y)+(WALK if pit else 0.)
        c.instance(trees[k],x,y,z,h.TURN+rng.uniform(-pi,pi),scale)
        c.obstacle(KEY,x,y,.192,.195,z-.17,2.933*scale,h.TURN)

    soil=c.part(KEY,"soil")
    for j,(u,v) in enumerate(PITS):
        inner=rect(u-.511,u+.511,v-.53,v+.53)
        outer=rect(u-.586,u+.586,v-.608,v+.608)
        cover(s,soil,inner,"soil",WALK+.009,False)
        cover(s,soil,outer.difference(inner),"bluebrick0",WALK+.029)
        place(0 if j!=2 else 1,u,v,rng.uniform(.838,1.017),True)
    # T: sparse whitewashed two-sided planting, beside the cycle bays.
    for j,u in enumerate((-.776,4.736,9.989,15.252,20.464,25.282,28.761,
                          55.973,60.337,64.875,69.551,74.049,78.644,83.539)):
        place(j%3,u,rng.uniform(-9.692,-8.986),rng.uniform(.697,1.081))
    for j,u in enumerate((4.254,10.286,15.746,53.892,58.34,63.04,69.686,74.641,79.216)):
        place((j+1)%3,u,-18.197+rng.uniform(-.107,.35),rng.uniform(.791,1.009))
    for j,v in enumerate((-4.467,1.913,7.466,15.693,22.651,37.56,42.339)):
        place(j%3,-5.583,v,rng.uniform(.844,1.132))
    # In 1-08 left only the crown of the willow reaches across the
    # stand. The lower, thin row of trees stops at the cycle sign.
    for j,(u,v,k) in enumerate(((38.933,-22.614,.884),(45.357,-22.843,1.05),
                                (51.119,-23.01,.91),(59.45,-23.21,.869),
                                (66.48,-23.,.616),(71.357,-23.864,.779))):
        place((j+1)%3,u,v,k)


def infill(p,rng,shade):
    # The interior of a broad bed has few visible side faces. Keep the
    # same height but reserve the dense branching for its perimeter.
    for i in range(4):
        x,y=.437*(i%2-.5),.426*(i//2-.5)
        p.oval(x,y,.328,.493,.473,.274,f"leaf{shade}_0",8,4,rng,.188)
        for j in range(14):
            u=x+rng.uniform(-.211,.241)
            v=y+rng.uniform(-.222,.241)
            spray(p,rng,(u,v,rng.uniform(.548,.611)),j*2.39,rng.choice((1,1,2)),shade,.141)


def hedges(c,s):
    from star_green import block
    rng=Random(74701)
    outer,inner=[],[]
    for j,shade in enumerate((2,1)):
        p=c.part(KEY,"edge"+str(j))
        block(p,9817+j,shade)
        p.vertices[:]=[(x,y,z*1.154) for x,y,z in p.vertices]
        outer.append(p)
        q=c.part(KEY,"top"+str(j))
        infill(q,rng,shade)
        q.vertices[:]=[(x,y,z*1.167) for x,y,z in q.vertices]
        inner.append(q)
    for l,r,b,t in BEDS:
        nx=max(1,round((r-l)/.956))
        ny=max(1,round((t-b)/.971))
        for j in range(ny):
            for i in range(nx):
                u=l+(i+.5)*(r-l)/nx
                v=b+(j+.5)*(t-b)/ny
                x,y=h.at(u,v)
                edge=i in (0,nx-1) or j in (0,ny-1)
                source=outer if edge else inner
                c.instance(source[rng.randrange(2)],x,y,s.z(x,y),h.TURN+rng.randrange(4)*pi/2,
                           rng.uniform(.926,1.047))
        x,y=h.at((l+r)/2,(b+t)/2)
        c.obstacle(KEY,x,y,r-l,t-b,s.z(x,y)-.216,1.261,h.TURN)


def shade(c,s):
    from avenue_plants import broadleaf
    from landscape import willow
    # Two narrow tall crowns project over the north parapet in D.
    # Height and distance covary. Roots are kept in the grass between
    # the pavement and the glazed return, clear of the north road.
    for j,(u,v,high) in enumerate(((5.698,46.958,16.766),(-.664,48.947,16.941))):
        p=c.part(KEY,"column"+str(j))
        broadleaf(p,42117+j,2-j,True)
        top=max(z for x,y,z in p.vertices)
        p.vertices[:]=[(x*1.135,y*1.095,z*high/top) for x,y,z in p.vertices]
        x,y=h.at(u,v)
        c.instance(p,x,y,s.z(x,y),h.TURN+.322*j)
        c.obstacle(KEY,x,y,.517,.521,s.z(x,y)-.19,high,h.TURN)
    # A hanging crown and deeper planting behind the bicycles. These
    # screen the space between the southern street and the teaching row.
    p=c.part(KEY,"willow")
    willow(p,Random(72981))
    q=c.part(KEY,"shade")
    broadleaf(q,74255,0)
    r=c.part(KEY,"sun")
    broadleaf(r,74577,1)
    for i,(tree,u,v,k) in enumerate(((q,6.081,-22.892,.574),(r,12.692,-23.511,.526),
           (r,20.961,-24.238,.45),(q,26.316,-24.681,.409),(p,29.618,-24.742,1.592))):
        x,y=h.at(u,v)
        c.instance(tree,x,y,s.z(x,y),h.TURN+2.39996*i,k)
        c.obstacle(KEY,x,y,.568*k,.563*k,s.z(x,y)-.242,5.*k,h.TURN)


def build(c,s):
    c.group(KEY,"文科综合楼 · 道旁树和矮篱","veg","VR 1-03 / 07 / 08 / 09",h.at(68.,-1.))
    trunks(c,s)
    hedges(c,s)
    shade(c,s)
