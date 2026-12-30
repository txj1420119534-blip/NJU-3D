"""East teaching complex. Local origin at the axial north threshold of Nanyong.

Local dimensions from the two plan scales and their staggered 18-m grid.
Floor / stair rises are estimates from published sections, not surveyed FFL.
"""
import mountain
import circulation
import skywalk
import southwest

from geometry import rect, wing
from facade import glazed

LEVELS=(0,5.25,9.52,13.79,18.06,22.33)
# Local positions of the seven number 10 labels in the 436 x 895 E1 plan.
# Symbols identify a space, not its geometric centre. Snapped centres below.
YARDS_UV=[(108,465),(107,562),(102,660),(284,516),(286,702),(226,562),(319,609)]
COURTS=[("west_north",-40,-31,0),("west_mid",-40,-67,0),("west_south",-40,-103,0),
        ("east_north",28,-49,0),("east_south",28,-121,0),
        ("ridge_light",6,-67,0),("east_mid",41.81,-85,.015)]


def entry(s,park):
    import wenzheng
    import yuanhe
    wenzheng.build(s,park)
    yuanhe.build(s,park)


def wings(s):
    # Alternating 18 m rooms / gardens. The three red courses sit over two recessed storeys.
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
        blocks.append((42,start-54,59.7,start,5,[0,1,2]))
        for j in (0,1):
            blocks.append((18.2,start-18-36*j,42,start-36*j,5,[0,2]))
    for i,(x,y,X,Y,stories,sides) in enumerate(blocks):
        foot=rect((x+X)/2,(y+Y)/2,X-x,Y-y)
        s.avoid(p,foot)
        for j in range(stories+1):
            z=LEVELS[j]
            surface = 'walk' if 0 < j < stories else ('roof' if j else 'step')
            circulation.floor(p, surface, x, y, X, Y, j + 1, z)
        # The side wings are divided by teaching rooms and corridors.
        # Clear the longitudinal galleries and the actual stair openings.
        if (x == -49.25 and y != -130.2) or (x == 42 and y != -148):
            for j in range(1, stories):
                z = LEVELS[j]
                for side in (-1, 1):
                    row = (y+Y)/2 + side*3.7
                    k.slab('ivory', x+4., row-.076, X-4., row+.076, z, LEVELS[j+1]-.31)
                for u in range(4):
                    for v in range(3):
                        xc, yc = x+5+u*1.57, y+1.13+v*1.28
                        if x==42 and y==-76 and j==2:yc+=9.228
                        k.box('oak', xc, yc, z+.76, 1.22, .54, .069)
                        k.box('steel', xc, yc, z+.37, .057, .40, .74)
                        k.box('teak', xc, yc+.47, z+.47, .51, .41, .062)
                        k.box('iron', xc, yc+.47, z+.225, .059, .27, .45)
        for ix in (x+.52,X-.52):
            for iy in (y+.52,Y-.52):
                # End inside the first suspended slab. A 5.42 m pier
                # formerly pierced its walking surface by 170 mm.
                p.slab('bluebrick',ix-.33,iy-.335,ix+.33,iy+.335,-.10,LEVELS[1]-.018)
        for side,(a,b) in enumerate(zip(foot,foot[1:]+foot[:1])):
            if side not in sides: continue
            if (i,side) in ((2,0),(3,2)):continue  # A16R, paired faces in bamboo.py
            if not skywalk.transversal(x, y, X, Y, side, LEVELS, stories, f, i):
                skywalk.two_low(f,a,b,LEVELS,i)
            if x>0 and Y==-22 and side==2:
                # Continuous plinth and an open doorway across both bars.
                continue
            t=5.25
            tier=(x==18.2 and a[1]==b[1] and a[1] in (-22,-76,-94,-148))
            welcome=x==42 and y==-148
            tint='clear' if tier or welcome or (x>0 and Y==-22) else ('graphite','vision','graphite','jade')
            if welcome and side==1:
                import welcome as river
                river.curtain(g)
            else:
                end=(58.641,-148.) if welcome and side==0 else b
                glazed(g,a,end,.006,t-.29,1.63,tint,'iron',cross=2)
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
        if j==1:
            import bamboo
            bamboo.envelope(s,LEVELS)
        elif j==0:
            glazed(g,(-31.27,end),(-31.27,end-18),5.08,22.38,1.64,
                   ('sky','vision','sky','vision','jade'),'alum',cross=7)
            for u in range(12):
                g.box('alum',-31.49,end-u*18/11,13.81,.164,.063,17.45)
            for y in (end-.32,end-17.68):f.box('lightbrick',-31.51,y,13.76,.68,.64,17.94)
            g.box('steel',-31.4,end-9,5.12,.45,18,.27)
        else:
            # A12 and the offset of the circulation strip at the end of
            # the western court in E1/E2. Its ground entrance is recessed.
            x=-34.68
            for j0,z in enumerate(LEVELS[1:],1):
                p.slab('walk' if j0<5 else 'roof',x,end-18,-31.24,end,z-.316,z)
                g.box('gunmetal',x-.043,end-9,z-.118,.17,17.81,.437)
                if j0<5:
                    glazed(g,(x,end),(x,end-18),z,LEVELS[j0+1]-.276,1.534,
                           'clear','iron',mull=.073)
                    g.box('graphite',x-.034,end-9,z+.474,.054,17.98,.85)
                    g.box('light',x+.871,end-9,LEVELS[j0+1]-.363,.094,17.11,.057)
            g.box('graphite',x,end-9,23.008,.146,18.,1.46)
            g.box('steel',x,end-9,23.79,.195,18,.114)
            g.box('inside',-33.019,end-9,4.915,3.246,17.85,.048)
        for U,V in [(end,end-7.23),(end-10.77,end-18)]:
            glazed(g,(-31.25,U),(-31.25,V),.02,5.04,1.8,'clear','iron')
        glazed(g,(-31.25,end-7.23),(-31.25,end-10.77),3.24,5.06,1.8,'clear','iron')
        p.slab('walk',-31.415,end-10.78,-13.12,end-7.22,-.117,.014)
    for j in [0,1]:
        y=-40-72*j
        skywalk.two_low(f,(42,y),(42,y-18),LEVELS,j)
    skywalk.ridge_sides(s, f, g, LEVELS)
    import south_front
    south_front.build(s,f,LEVELS)
    circulation.build(s, LEVELS)
    circulation.finishes(s, LEVELS)
    mountain.build(s,LEVELS)
    southwest.build(s,LEVELS)

    skywalk.links(s, LEVELS)
    import lab_frame,south_labs
    lab_frame.views(s)
    south_labs.build(s,LEVELS)
    import tier_frame,river_frame,north_front
    north_front.build(s)
    river_frame.views(s)
    tier_frame.views(s)
    s.meta["courts"]=[]
    for (name,x,y,h),(u,v) in zip(COURTS,YARDS_UV):
        X,Y=(u-210)*.385,(387-v)*.385
        s.meta["courts"].append(dict(name=name,center=(*wing(x,y),h),plan_1f_uv=[u,v],
                                     local_xy=[x,y],delta_xy_m=[round(x-X,3),round(y-Y,3)]))
    s.meta["module_m"]=18
    s.meta["nanyong_floor_m"]=LEVELS
