"""East teaching complex. Local origin at the axial north threshold of Nanyong.

Local dimensions from the two plan scales and their staggered 18-m grid.
Floor / stair rises are estimates from published sections, not surveyed FFL.
"""
from math import floor, ceil, sin,cos,tan,atan2,hypot,pi
from random import Random

import mountain
import circulation
import skywalk

from geometry import arc, rect, ring, lerp, wing, AXIS, rotate
from facade import block, glazed, red_bays, ribbon, local

LEVELS=(0,5.25,9.52,13.79,18.06,22.33)
# Local positions of the seven number 10 labels in the 436 x 895 E1 plan.
# Symbols identify a space, not its geometric centre. Snapped centres below.
YARDS_UV=[(108,465),(107,562),(102,660),(284,516),(286,702),(226,562),(319,609)]
COURTS=[("west_north",-40,-31,0),("west_mid",-40,-67,0),("west_south",-40,-103,0),
        ("east_north",28,-49,0),("east_south",28,-121,0),
        ("ridge_light",6,-67,0),("east_steps",41.81,-85,3.57)]


def entry(s):
    # North crossbar: Wenzheng, in front of Yuanhe.
    m=s.east("wenzheng","文正楼 | 东门北侧")
    block(m,2.6,123.5,52,21,0,3,4.37,'glass','bluebrick','jade',1.67)
    m.slab('stone',-20,111,23,112,.02,4.55)
    m.slab('tar',-24,100.3,30,113,4.85,5.3)
    for x in (-18,-9,0,9,18,27):
        m.box('bluebrick',x,105,2.46,.65,.74,5.12)
    s.avoid(m,rect(2.6,118,55,35))

    m=s.east("yuanhe","元和楼 | 中央露天广场与十六食堂")
    # Curving glazed dining arc, open east side; bowl falls below the rim.
    cx,cy=-33.8,145.3
    for i in range(21):
        a,b=[radians_(-104+k*9.6) for k in (i,i+1)]
        def pt(r,t):return cx-r*cos(t),cy+r*sin(t)
        m.prism('roof',[pt(19,a),pt(39,a),pt(39,b),pt(19,b)],12.12,12.6)
        m.prism('stone',[pt(19,a),pt(39,a),pt(39,b),pt(19,b)],5.8,6.14)
        for r,mat in [(19,'vision'),(38.8,'jade')]:
            glazed(m,pt(r,a),pt(r,b),0,12.1,1.65,mat,'charcoal',cross=5)
        m.wall('pearl',pt(39,a),pt(39,b),11.3,12.8,.42)
    for i in range(11):
        m.circlewall('walk',cx,cy,9+i*.81,9+i*.81,.817,0,.33*(i+1),pi*.55,pi*1.43,30)
    m.cylinder('step',cx,cy,-.11,.02,8.3,48)
    m.circlewall('screen',cx,cy,10.3,10.3,.25,.06,6.3,-.68,.67,21)
    s.avoid(m,rect(cx-14,cy,49,68))
    s.meta['yuanhe_center']=(*wing(cx,cy),.026)


def radians_(a):
    return a*pi/180


def wings(s):
    # Alternating 18 m rooms / gardens. West block is five levels, east four.
    # Keep slabs separate from envelope for edits and section views.
    p=s.east("nanyong_slabs","南雍楼 | 楼板与架空通道")
    f=s.east("nanyong_windows","南雍楼 | 青砖立面与灰红窗")
    g=s.east("nanyong_glass","南雍楼 | 通高窗与玻璃隔屏")
    k=s.east("nanyong_rooms","南雍楼 | 教室、研讨间及屋面设备",level=1)
    blocks=[]
    # Compass direction indices follow CCW boundary: S E N W.
    blocks.append((-31.25,-130.2,-13.25,-4.2,5,[0,2]))
    for j in range(4):
        north=-4.2-36*j
        blocks.append((-49.25,north-18,-31.25,north,5,[0,2]))
    for start in (-22,-94):
        blocks.append((42,start-54,59.7,start,4,[0,1,2]))
        for j in (0,1):
            blocks.append((18.2,start-18-36*j,42,start-36*j,4,[0,2]))
    for i,(x,y,X,Y,stories,sides) in enumerate(blocks):
        foot=rect((x+X)/2,(y+Y)/2,X-x,Y-y)
        s.avoid(p,foot)
        for j in range(stories+1):
            z=LEVELS[j]
            surface = 'walk' if 0 < j < stories else ('roof' if j else 'step')
            circulation.floor(p, surface, x, y, X, Y, j + 1, z)
        # The side wings are divided by teaching rooms and corridors.
        # Clear the longitudinal galleries and the actual stair openings.
        if x == -49.25 or x == 42:
            for j in range(1, stories):
                z = LEVELS[j]
                for side in (-1, 1):
                    row = (y+Y)/2 + side*3.7
                    k.slab('ivory', x+4., row-.076, X-4., row+.076, z, LEVELS[j+1]-.31)
                for u in range(4):
                    for v in range(3):
                        xc, yc = x+5+u*1.57, y+1.13+v*1.28
                        k.box('oak', xc, yc, z+.76, 1.22, .54, .069)
                        k.box('steel', xc, yc, z+.37, .057, .40, .74)
                        k.box('teak', xc, yc+.47, z+.47, .51, .41, .062)
                        k.box('iron', xc, yc+.47, z+.225, .059, .27, .45)
        for ix in (x+.52,X-.52):
            for iy in (y+.52,Y-.52):
                p.box('bluebrick',ix,iy,2.66,.66,.67,5.52)
        for side,(a,b) in enumerate(zip(foot,foot[1:]+foot[:1])):
            if side not in sides: continue
            if not skywalk.transversal(x, y, X, Y, side, LEVELS, stories, f, i):
                red_bays(f,a,b,LEVELS[1],stories-1,2.8,4.27,.695,'bluebrick',seed=i)
            t=5.25
            glazed(g,a,b,.02,t-.29,1.63,('graphite','vision','graphite','jade'),'iron',cross=2)
            p.wall('coalbrick',a,b,4.66,t,.55)
        top=LEVELS[stories]
        if x == 18.2 and Y == -58:
            continue  # The roof is occupied by the upper bridge lobby here.
        k.box('base',(x+X)/2,(y+Y)/2,top+.74,min(14,(X-x)*.68),5.6,1.48)
        for j in range(4):
            k.box('alum',(x+X)/2-3.1+j*2,(y+Y)/2,top+1.63,1.43,2.8,.27)
    # Yard backs are recessed. Long faces on either side of the ridge are glazed.
    for j in range(3):
        end=-22.2-36*j
        # Courtyard elevations end in glazing, rather than repeating the
        # red masonry of the side walls. A ground-level doorway faces east.
        if j in (0,1):
            glazed(g,(-31.27,end),(-31.27,end-18),5.08,22.38,1.64,
                   ('sky','vision','sky','vision','jade'),'alum',cross=7)
            for u in range(12):
                g.box('alum',-31.49,end-u*18/11,13.81,.164,.063,17.45)
            for y in (end-.32,end-17.68):f.box('lightbrick',-31.51,y,13.76,.68,.64,17.94)
            g.box('steel',-31.4,end-9,5.12,.45,18,.27)
        else:
            red_bays(f,(-31.25,end),(-31.25,end-18),5.25,4,2.8,4.27,.7)
        for U,V in [(end,end-7.23),(end-10.77,end-18)]:
            glazed(g,(-31.25,U),(-31.25,V),.02,5.04,1.8,'clear','iron')
        glazed(g,(-31.25,end-7.23),(-31.25,end-10.77),3.24,5.06,1.8,'clear','iron')
        p.slab('walk',-31.415,end-10.78,-13.12,end-7.22,-.117,.014)
    for j in [0,1]:
        y=-40-72*j
        red_bays(f,(42,y),(42,y-18),5.25,3,2.8,4.27,.7)
    skywalk.ridge_sides(s, f, g, LEVELS)
    circulation.build(s, LEVELS)
    circulation.finishes(s, LEVELS)
    mountain.build(s,LEVELS)
    m=s.east("nanyong_lecture","南雍楼 | 西南阶梯教室")
    # West end extension to the stairs.
    block(m,-56.8,-121.2,14.8,17.5,0,2,3.97,'glass','slate','vision')
    s.avoid(m,rect(-57,-121,15,18))

    skywalk.links(s, LEVELS)
    s.meta["courts"]=[]
    for (name,x,y,h),(u,v) in zip(COURTS,YARDS_UV):
        X,Y=(u-210)*.385,(387-v)*.385
        s.meta["courts"].append(dict(name=name,center=(*wing(x,y),h),plan_1f_uv=[u,v],
                                     local_xy=[x,y],delta_xy_m=[round(x-X,3),round(y-Y,3)]))
    s.meta["module_m"]=18
    s.meta["nanyong_floor_m"]=LEVELS
