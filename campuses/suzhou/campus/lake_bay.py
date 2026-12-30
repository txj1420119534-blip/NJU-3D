"""Telescope backdrop and plan coverage of the north-western bay, in metres.

No reference image, flat backdrop or camera-specific planes. See survey/taihu.py.
Water is at the canal datum. Relief is relative. Trees and town blocks are
representative and independent of the campus controls.
"""
import json
from math import sin,cos,pi,exp
from random import Random

import numpy as np
import shapely as sh

from geometry import SURVEY

OBS=json.loads((SURVEY/'taihu.json').read_text())
BASE=sh.box(-4500,-4500,4500,4500)
SECTOR=sh.box(-17800,-5915.3,6890,16500)
LEVEL=-1.38
LAND=-.109


def coast():
    from terrain import chaikin
    holes=[chaikin(a,1,True) for a in OBS['islands']]
    p=sh.Polygon(chaikin(OBS['outer'],1,True),holes).buffer(0)
    p=sh.set_precision(p.intersection(SECTOR),.01)
    assert p.is_valid and p.geom_type=='Polygon'
    return p


def relief(mesh,bay,block):
    """Keep 40/45 m samples on each island and a coarser western ridge."""
    a,b=block['origin']
    step=block['step']
    Z=np.array(block['z'],dtype=float)
    X,Y=np.meshgrid(a+np.arange(Z.shape[1])*step,b+np.arange(Z.shape[0])*step)
    fringe=sh.distance(sh.points(X,Y),bay)
    # Below 1 m the DSM cannot resolve a shoreline. Let the relief sink
    # into the ground there, without projecting out into the lake.
    Z=LAND-.133+np.maximum(0.,Z-4.61)*np.clip((fringe/step-.83)/1.81,0.,1.)
    Z[[0,-1],:]=LAND-.133
    Z[:,[0,-1]]=LAND-.133
    idx=mesh.verts(list(zip(X.ravel(),Y.ravel(),Z.ravel())))
    width=Z.shape[1]
    for j in range(Z.shape[0]-1):
        for i in range(width-1):
            k=j*width+i
            if Z[j:j+2,i:i+2].max()<=LAND:continue
            mesh.index(idx,[(k,k+1,k+1+width),(k,k+1+width,k+width)],'far_land')
    return round(float(Z.max()),3)


def terrain(s,bay):
    from terrain import fill
    def item(key,label):
        return s.part('12_context','taihu_'+key,'太湖 | '+label,level=3)
    m=item('water','卫星估读岸线')
    fill(m,'taihu',bay,LEVEL)
    frame=item('land','对岸与两岛地形')
    fill(frame,'far_land',SECTOR.difference(BASE).difference(bay),LAND)
    for loop in (bay.exterior,*bay.interiors):
        for a,b in zip(loop.coords,loop.coords[1:]):
            if min(SECTOR.boundary.distance(sh.Point(q)) for q in (a,b))<.002:continue
            frame.poly('far_land',[(*a,LEVEL-.14),(*b,LEVEL-.14),(*b,LAND+.012),(*a,LAND+.012)])
    heights={k:relief(frame,bay,OBS[k]) for k in ('west','east','peninsula')}
    s.meta['taihu']=dict(source=OBS['item'],area_m2=round(bay.area,2),
                         surface_z=LEVEL,islands=len(bay.interiors),peaks=heights)


def districts(s,bay):
    """Mass the intervening waterfront. Blocks kept outside the water area."""
    m=s.part('12_context','taihu_town','太湖 | 对岸街区估计体量',level=3)
    rng=Random(440051)
    guard=bay.buffer(36.)
    sh.prepare(guard)
    number=0
    for x,y,coverage,top in OBS['town']:
        angle=rng.uniform(-.33,.28)
        period=86.4
        # Sunlit white faces can be factories, apartments or road surfaces.
        # Heights fall off in the more isolated cells and on the shore.
        # Tallest group north of the bay lies in the dense district to
        # the west of the inlet. Use the *relative* roof skyline in V195,
        # not the absolute height of the distant shore in that image.
        peaks=[(-6030.,11860.,572.,119.),(-4810.,12200.,398.,68.),
               (-4150.,12409.,307.,49.),(-7150.,11640.,637.,46.)]
        height=max(g*exp(-((x-a)**2+(y-b)**2)/(r*r)) for a,b,r,g in peaks)
        for i in (-.5,.5):
            for j in (-.5,.5):
                if rng.uniform(.0,1.)>min(.91,.16+.0086*coverage):continue
                u=x+(i*cos(angle)-j*sin(angle))*period+rng.uniform(-11.,11.)
                v=y+(i*sin(angle)+j*cos(angle))*period+rng.uniform(-11.,11.)
                if sh.contains_xy(guard,u,v):continue
                tall=coverage>38 and (top>14.5 or rng.random()<.178+height*.005)
                high=top*1.82+rng.uniform(12.,44.)+height*rng.uniform(.634,1.24)
                h=min(209.,high if tall else max(5.,top*rng.uniform(.78,1.85)))
                w,d=rng.uniform(23.,46.),rng.uniform(17.,34.)
                m.box('far_wall',u,v,.5*h-.32,w,d,h+.64,angle)
                if tall:
                    m.box('far_roof',u,v,h+2.82,.64*w,.54*d,5.862,angle)
                    for side in (-1,1):
                        m.box('distant_window',u+side*d*.5*sin(angle),v-side*d*.5*cos(angle),
                              .46*h,.664*w,.624,.865*h,angle)
                number+=1
    s.meta['taihu']['town_blocks']=number


def grove(m,c):
    from plants import bulb
    rng=Random(873+c)
    palette=[('shadow_leaf','canopy','haze_wood'),('fir','haze_wood','reedbed'),
             ('shadow_leaf','fir','canopy'),('canopy','haze_wood','box')][c]
    for j in range(7):
        a=j*2*pi/7
        x=rng.uniform(3.,9.1)*cos(a)
        y=rng.uniform(3.,8.6)*sin(a)
        h=rng.uniform(3.9,6.45)
        bulb(m,palette,x,y,h*.764,rng.uniform(4.,6.8),rng.uniform(3.626,5.616),h,6,3,rng,.19)
    bulb(m,palette,0.,.067,5.8,6.417,5.877,6.46,7,3,rng,.165)


def trees(s,t,mask):
    """One stand for each occupied part of the 40 m shoreline grid."""
    rng=Random(170995)
    plots={}
    sh.prepare(mask)
    count=0
    for x,y,number in OBS['shore']:
        for i in (-1,1):
            for j in (-1,1):
                if rng.random()>number/16.:continue
                u=x+10.583*i+rng.uniform(-4.1,4.1)
                v=y+10.332*j+rng.uniform(-4.1,4.1)
                if sh.contains_xy(mask,u,v):continue
                if u<-3500. and v>2510.:continue
                c=rng.randrange(4)
                if c not in plots:
                    m=s.part('12_context',f'taihu_green_{c}','太湖 | 近岸林带',level=3,proto=True)
                    grove(m,c)
                    plots[c]=m
                plots[c].add(u,v,LAND-.23,rng.uniform(-pi,pi),rng.uniform(.537,1.336))
                count+=1
    s.meta['taihu']['shore_clusters']=count

def woodland(m,kind,variant):
    """Forks and open sprays on the south slope facing the campus.

    Reuse each small group as a linked mesh. The higher trunks should
    clear the terrain even at the upper end of an inclined triangle.
    """
    from plants import bulb,spray
    rng=Random(2241+kind*519+variant)
    a,b,c={
        0:('shadow_leaf','fir',('gan','box','reedbed')[variant]),
        1:('shadow_leaf','canopy',('box','fir','gan')[variant]),
        4:('canopy','box',('gan','reedbed','flax')[variant])}[kind]
    height=rng.uniform(6.83,7.91)
    knee=(.164,.039,height*.336)
    top=(rng.uniform(-.79,.61),rng.uniform(-.82,.95),height*.907)
    m.tube('bark',(0.,0.,-.63),knee,.182,.148,6,False)
    m.tube('bark',knee,top,.151,.071,5,False)
    for i in range(12):
        angle=i*2.39996+variant*.379+rng.uniform(-.398,.398)
        r=(1.-i*.072)*rng.uniform(2.4,3.65)
        x,y=r*cos(angle),r*sin(angle)
        z=height*(.495+i*.048)+rng.uniform(-.47,.44)
        radius=rng.uniform(.879,1.304)
        limb=(x*.625,y*.625,z-.687)
        m.tube('bark',knee,limb,.114,.052,4,False)
        shade=(a,a,b) if i<3 else (a,b,b) if i<7 else (b,b,c)
        bulb(m,shade,x,y,z,radius,radius*.865,radius*.877,7,4,rng,.28)
        # Large forks split into finer twigs, leaving air between crowns.
        for j in range(7):
            az=angle+(j-3)*.938+rng.uniform(-.337,.43)
            arm=radius*rng.uniform(.338,1.246)
            dx,dy=arm*cos(az),arm*sin(az)
            h=z+radius*rng.uniform(-.464,.937)
            tip=x+dx,y+dy,h
            d=rng.uniform(.324,.636)
            m.tube('bark',limb,tip,.041,.0127,4,False)
            bulb(m,shade,*tip,d*1.127,d,d*.821,5,3,rng,.29)
            fresh=(b,b,c) if h<height*.779 else (b,c,c)
            for k in range(6):
                t=az+k*2.395
                q=(k/5)*1.21-.305
                center=(tip[0]+.901*d*cos(q)*cos(t),tip[1]+.893*d*cos(q)*sin(t),h+d*sin(q))
                spray(m,center,t,fresh,rng,6,.53)
