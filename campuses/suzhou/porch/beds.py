"""Entrances under the stepped walls. The north bed follows A18 and F81.

Plant varieties and positions are illustrative. Leave a straight concrete
walk between the bed and the outside piers. Mirror the broad planting pattern
to the south. The existing shrubs of the main porch follow the new edge.
"""
from math import sin,cos,pi
from random import Random

import numpy as np
from shapely.geometry import Polygon,Point,box
from shapely.ops import unary_union

from geometry import AXIS, wing
from canopy import tuft,spray
from brick import returns

KEYS=('porch_brush','porch_lime','porch_azalea','porch_grass')
PREVIOUS=tuple(f'shrub_{i}_close' for i in range(4))
EDGE=-22.087
FLOOR=.048
SHAPE=[(-29.451,62.98),(EDGE,62.98),(EDGE,74.218),(-25.241,74.218),
       (-25.241,70.55),(-29.451,70.55)]
COLORS=[('gan','box','green'),('green','flax','linden'),
        ('box','flower','bloom'),('grass_dark','leaf','green')]


def base(p):
    for side in [1,-1]:
        def line(y):
            return 57.+side*(y-57.)
        p.prism('grass_dark',[(x,line(y)) for x,y in SHAPE],-.092,FLOOR)
        a,b=line(74.218),line(97.483)
        p.slab('fern',-25.226,a,EDGE,b,-.005,.098)
        p.slab('box',-22.884,a,EDGE-.073,b,.098,.296)
        # Separate fine trim along the paving from the low hedge.
        p.slab('stone',EDGE,line(62.98),EDGE+.061,b,-.024,.028)


def move(name,streams):
    """Translate just the 24 existing plants on the two hedge axes."""
    if name not in PREVIOUS:raise ValueError(name)
    v,f,m,t=streams
    c,s=cos(AXIS),sin(AXIS)
    x=t[:,0]*c+t[:,1]*s
    dy=np.abs(-t[:,0]*s+t[:,1]*c-57.)
    where=(abs(x+22.11)<.001)&(dy>15.)&(dy<38.4)
    stations=np.sort(dy[where])
    j=PREVIOUS.index(name)
    if not np.allclose(stations,np.repeat(15.04+2.12*np.arange(j,12,4),2),atol=.0001):
        raise ValueError('recheck '+name)
    out=t.copy()
    out[where,:2]+=wing(-1.383,0.)
    out[where,2]=np.where(dy[where]<17.218,FLOOR,.098)
    return v,f,m,out


def clump(p,rng,k):
    colors=COLORS[k]
    for j in range(9):
        phi=j*2.4
        a=.227*(j/9)**.5
        root=(a*cos(phi),a*sin(phi),-.022)
        if k==3:
            tuft(p,root,colors,rng.uniform(.18,.369),rng,21)
            continue
        top=(root[0]*1.14,root[1]*1.14,rng.uniform(.15,.264))
        p.tube('bark',root,top,.013,.004,4,False)
        tuft(p,top,colors if k!=2 else COLORS[0],.197,rng,13)
        for n in range(3):
            t=phi+(n-1)*1.63+rng.random()
            spray(p,top,t,rng.uniform(.29,1.022),.139,.081,colors,rng,7,True)
            if k==2:
                tuft(p,(top[0]+.064*cos(t),top[1]+.064*sin(t),top[2]+.119),
                     ('bloom','flower','lab_rose'),.052,rng,7)


def place(scene,dims):
    rng=Random(904861)
    ps=[]
    for k,key in enumerate(KEYS):
        p=scene.part('07_landscape_assets',key,'天枢楼 | 入口花池 %d'%(k+1),
                     proto=True,tags=(9,44))
        clump(p,rng,k)
        ps.append(p)
    cols=[box(x-dims[6]/2,y-depth/2,x+dims[6]/2,y+depth/2)
          for _,depth,centres in returns(dims) for x,y in centres]
    bed=Polygon(SHAPE).difference(unary_union(cols))
    for side in (1,-1):
        def at(k,x,y,z,scale):
            ps[k].add(*wing(x,57.+side*(y-57.)),z,AXIS+rng.random()*2*pi,scale)
        # Irregular spacing and depth near the turn. Keep even the root
        # balls out of the buttresses and clear of the paving.
        for n in range(27):
            y=63.235+.402*n
            for m in range(18):
                x=EDGE-.323-.398*m
                pt=Point(x+rng.uniform(-.082,.082),y+rng.uniform(-.089,.089))
                if not bed.contains(pt):continue
                distance=bed.boundary.distance(pt)
                if distance<.159:continue
                k=rng.choice([0,0,1,3,3,3])
                if (n-20)**2+m*m<6 or (n-2)**2+(m-11)**2<5:k=2
                size=rng.uniform(.57,1.123)
                if m>1 and k==0 and n%5==2:size*=1.43
                at(k,pt.x,pt.y,FLOOR,min(size,distance/.267))
        for n in range(63):
            y=74.423+n*.367
            at(1,-22.501+rng.uniform(-.073,.073),y,.102,rng.uniform(.735,.981))
            at(0,-24.549+rng.uniform(-.114,.114),y,.098,rng.uniform(.786,1.097))
    return {p.key:len(p.transforms) for p in ps}
