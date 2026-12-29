"""East teaching complex. Local origin at the axial north threshold of Nanyong.

Local dimensions from the two plan scales and their staggered 18-m grid.
Floor / stair rises are estimates from published sections, not surveyed FFL.
"""
from math import floor, ceil, sin,cos,tan,atan2,hypot,pi
from random import Random

import mountain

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
    # North garden and the public east-west opening. The mirror pool is inlaid
    # in its own surround so the water never shares a coplanar lawn surface.
    m=s.east("east_forecourt","东门 | 礼仪草坪与镜池")
    m.slab('walk',-50,2,32,99,-.18,-.044)
    m.slab('lawn',-8.5,5,30,93,-.056,-.008)
    m.slab('step',-56,42,-8.3,54,-.085,-.021)
    m.slab('stone',14.9,8.8,30.4,87.2,-.025,.085)
    m.slab('pond',15.4,9.3,29.9,86.7,.085,.114)
    m.path('slate',rect(22.65,48.05,14.75,77.67),.28,.15,.15,closed=True)
    m.path('walk',[(32,8),(32,94)],6,.15,0)
    for i in (-1,1):
        a=48+i*22
        m.slab('walk',34,a-10,64,a+10,-.175,-.008)
        m.slab('asphalt',36,a-3.9,70,a+3.9,-.01,.011)
        m.slab('limestone',38,a-2,51,a+2,.011,.18)
        m.slab('fern',38.3,a-1.8,50.7,a+1.8,.18,.21)
    # Echo the ordering of the entrance inscription with a low, bare plinth.
    # Neither tracing the calligraphy nor republishing the university seal.
    m.slab('stone',13.1,34,13.9,62,-.02,.14)
    for y in [6,93]:
        for x in [-5,1,7,14,22,30]:
            hedge(m,x,y,2.3,1.1,.018)
    columns=s.east("east_arcade","天枢楼 | 青砖柱廊与入口架空层")
    for j in (0,1):
        x=-21.25 if not j else -12.2
        for y in [6,10.5,15,19.5,24,28.5,33,63,67.5,72,76.5,81,85.5,90,94.5]:
            columns.box('lightbrick',x,y,4.8,1.07,1.55,9.68)
            columns.box('limestone',x,y,.30,1.04,1.64,.64)
            columns.box('scarlet',x+.49,y-.58,8.95,.044,.09,1.15)
        for y in (38.2,57.8):
            columns.box('coalbrick',x,y,4.42,1.9,4.1,8.94)
    for y in (2.8,95.3):
        for x in (-16,-10,-4,2,8,14,20,26):
            columns.box('bluebrick',x,y,4.82,1.,.65,9.72)
            columns.box('base',x,y,.33,1.12,.80,.70)
        columns.box('steel',3.5,y,9.68,46.,4.35,.43)
        columns.box('tar',3.5,y,9.96,46.15,4.51,.16)
    columns.slab('slate',-23,4,-10.5,97,9.28,9.77)
    columns.slab('tar',-23,4,-10.5,97,9.77,9.96)
    columns.slab('steel',-39,36,-22,60,8.39,8.89)
    columns.slab('pearl',-21.8,4,-11.1,97,9.16,9.31)
    for y in (36.8,59.2):
        columns.box('vermilion',-30.4,y,4.2,14,1.15,8.42)
        columns.box('coalbrick',-24.8,y,4.2,4,2.5,8.48)
    for k in range(11):
        columns.box('alum',-17.6+k*.42,48,8.37,.09,17,.18)
    for y in (6,99.8):
        columns.slab('coalbrick',-48,y-1,28,y+1,5,5.53)
        for x in (-45,-36,-27,-18,-9,0,9,18,27):
            columns.box('coalbrick',x,y,2.5,.65,.82,5)
    s.avoid(m,rect(4,49,78,96))

    m=s.east("tianshu","天枢楼 | 院落教学组团")
    # Lower two-storey returns, west road passage and ventilated upper storeys.
    for y1,y2 in [(16,36),(60,88)]:
        cy=(y1+y2)/2
        block(m,-36,cy,22.4,y2-y1,0,2,4.72,'glass','coalbrick','jade',2.15)
        m.slab('bluebrick',-49,y1,-40,y2,9.44,10.4)
        m.box("lawn",-44.5,cy,10.45,8.4,y2-y1-.5,.13)
    # Long glazed room spanning the two side rooms at the garden, with
    # alternating V-shaped curtainwall and opaque folded back.
    m.slab('iron',-39,22,-10.1,74,9.58,9.99)
    m.slab('roof',-39.2,21.9,-10.2,74.1,19.2,19.6)
    m.slab('inside',-36,22.5,-14.7,73.5,9.99,19.2)
    glass=s.east("tianshu_pleats","天枢楼 | 折板玻璃与百叶")
    for side,x in [(1,-10.45),(-1,-39.15)]:
        pts=[]
        n=28
        for i in range(n*2+1):
            pts.append((x+side*(.75 if i%2 else -.12),22+52*i/(n*2)))
        for i,(p,q) in enumerate(zip(pts,pts[1:])):
            c='sky' if not i%2 else 'screen'
            if side==-1 and not 20<=i<=34:c='alum' if i%2 else 'steel'
            glass.wall(c,p,q,9.98,19.58,.07)
            glass.box('charcoal',*p,14.8,.085,.085,9.84)
            for z in (10,11.2,14.6,15.4,18.65,19.53):
                glass.wall('iron',p,q,z,z+.067,.092)
            if side==-1 and c in ('alum','steel'):
                for j in range(1,16):
                    glass.wall('pearl',p,q,10+j*.59,10.04+j*.59,.115)
    for y in (22,74):
        glazed(glass,(-39.25,y),(-10.4,y),9.96,19.55,2.1,'sky','iron',cross=3)
    for y in (21.9,74.1):
        for x in (-35.5,-15.1):
            m.box('coalbrick',x,y,4.65,1.05,1.05,9.70)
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


def hedge(m,x,y,w,d,z):
    m.box("box",x,y,z+.32,w,d,.58)
    for k in range(5):
        X,Y=sin((x+y)*.43+k*3.6)*w*.38,cos(k*4+y*.39)*d*.38
        m.tube("gan" if k%2 else "green",(x+X,y+Y,z+.2),(x+X,y+Y,z+.64+.084*sin(k)),
               min(.47,d*.32),.2,6)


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
            p.slab('walk' if 0<j<stories else ('roof' if j else 'step'),x,y,X,Y,z-.31,z)
        for j in range(1,stories):
            z=LEVELS[j];top=LEVELS[j+1]
            # Shared service core doubles as optical backing away from accessible bays.
            if X-x>10 and Y-y>9:
                k.slab("ivory",x+5,y+4.2,x+5.15,Y-4.2,z,top-.31)
                k.slab("paper",x+5,y+4.1,X-4.5,y+4.25,z,top-.31)
                k.slab("inside",X-4.6,y+4.2,X-4.45,Y-4.1,z,top-.31)
                # Direct view through the corner suites.
                for a0 in range(3):
                    for b0 in range(4):
                        k.box("oak",x+1.7+a0*1.14,y+2.6+b0*1.27,z+.76,.88,.52,.063)
        for ix in (x+.52,X-.52):
            for iy in (y+.52,Y-.52):
                p.box('bluebrick',ix,iy,2.66,.66,.67,5.52)
        for side,(a,b) in enumerate(zip(foot,foot[1:]+foot[:1])):
            if side not in sides: continue
            red_bays(f,a,b,LEVELS[1],stories-1,2.8,4.27,.695,'bluebrick',seed=i)
            t=5.25
            glazed(g,a,b,.02,t-.29,1.63,('graphite','vision','graphite','jade'),'iron',cross=2)
            p.wall('coalbrick',a,b,4.66,t,.55)
        top=LEVELS[stories]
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
        p.slab('walk',-31.415,end-10.78,-13.12,end-7.22,-.117,.027)
    for j in [0,1]:
        y=-40-72*j
        red_bays(f,(42,y),(42,y-18),5.25,3,2.8,4.27,.7)
        glazed(g,(42,y),(42,y-18),.05,5.1,1.6,'jade','charcoal')
        for b in (0,1):
            z=y+18-36*b
            red_bays(f,(18.2,z),(18.2,z-18),5.25,3,2.65,4.27,.68)
            glazed(g,(18.2,z),(18.2,z-18),.03,5.14,1.5,'vision','iron')
    # Long glass wall. Its diamond lattice is a physical transom grid.
    glazed(g,(-13.26,-130.3),(-13.26,-4.2),5.24,22.2,2.42,'graphite','charcoal',cross=7)
    for i in range(37):
        y=-129+i*3.45
        for j in range(4):
            z=5.4+j*4.18
            g.beam('alum',(-13.15,y,z),(-13.15,y+3.14,z+4.16),.086,.105)
            g.beam('alum',(-13.15,y+3.14,z),(-13.15,y,z+4.16),.086,.105)
    mountain.build(s,LEVELS)
    m=s.east("nanyong_lecture","南雍楼 | 西南阶梯教室")
    # West end extension to the stairs.
    block(m,-56.8,-121.2,14.8,17.5,0,2,3.97,'glass','slate','vision')
    s.avoid(m,rect(-57,-121,15,18))

    m=s.east("nanyong_bridges","南雍楼 | 跨院连桥与屋面栏杆")
    for i,(y,z) in enumerate([(-31,13.79),(-68.5,18.06),(-102.5,13.79),(-138.8,9.52)]):
        # At the south end the connecting slab projects beyond the western bar.
        x0=-13.6 if i!=3 else -13.9
        m.box('iron',2.3,y,z-.18,32.6,4.45,.46)
        m.box('walk',2.3,y,z+.024,32.5,4.23,.07)
        m.box('roof',2.3,y,z+3.82,32.7,4.44,.41)
        for side in (-1,1):
            yy=y+side*2.07
            glazed(m,(x0,yy),(18.4,yy),z+.05,z+3.66,1.62,('vision','sky','vision'),'iron',cross=1)
        if i==3:
            m.box('bluebrick',-13.16,-134.2,10.8,2.5,10.7,4.97)
            for yy in (-134.2,-139.6):
                m.box('bluebrick',-13.2,yy,4.35,.67,.9,8.99)
    # Upper glass link across the open stair court, aligned with east rooms.
    m.slab('iron',38.3,-94.1,42.3,-75.9,9.17,9.52)
    m.slab('roof',38.25,-94.1,42.35,-75.9,13.27,13.63)
    for x in (38.38,42.21):
        glazed(m,(x,-94),(x,-76),9.53,13.3,1.65,'vision','iron',cross=1)
    s.meta["courts"]=[]
    for (name,x,y,h),(u,v) in zip(COURTS,YARDS_UV):
        X,Y=(u-210)*.385,(387-v)*.385
        s.meta["courts"].append(dict(name=name,center=(*wing(x,y),h),plan_1f_uv=[u,v],
                                     local_xy=[x,y],delta_xy_m=[round(x-X,3),round(y-Y,3)]))
    s.meta["module_m"]=18
    s.meta["nanyong_floor_m"]=LEVELS
