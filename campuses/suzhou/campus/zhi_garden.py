"""Zhi: raised walk, sloping and stepped thresholds over an open portico.

P parapet points from two rays in survey/zhideck.py. The flat fitted
elevation belongs to the tops of the edging, not to the walking surface.
"""
from math import atan2,cos,sin,pi,hypot
from random import Random

import shapely as sh
from geometry import lerp,rect
from zhi_frame import CENTER,DECK,PAD,W,D,A,L,origin
from zhi import GATE
from terrain import fill,polygons,chaikin,GRADE

LEVEL=4.03214
WALK=LEVEL-.128
P1,P2,P3,P4,P5,P6,P7,P8=POINTS=[
    (-31.37917,162.10869),(-38.10269,167.74925),(-35.56488,172.82977),
    (-42.13,176.84287),(-44.2807,178.44569),(-50.07379,184.69411),
    (-55.82994,185.22467),(-58.57476,186.58736)]
AX,AY=origin('a')
BX,BY=origin('b')
CX,CY=origin('c')
AG,BG,CG=AX+GATE,BX+GATE,CX+GATE
A0,B0,C0=AY+D,BY+D,CY+D
# Viewed from the river, west at the right. The roof projects past the rail.
FRONT=[(-22.357,164.923),(-20.447,167.938),(-23.381,171.488),(-28.176,170.542),
       (-30.799,171.872),(-33.347,175.604),(-43.411,181.842),(-48.105,187.747),
       (-56.537,190.761),(-63.127,195.822),(-74.938,201.185),(-79.821,205.171),
       (-90.66,211.789),(-96.239,212.429)]
OUTER=[(AX+W-.184,A0),(AX+W-.184,A0+7.965),*FRONT,
       (CX+A+.036,CY+L-.842),(CX+A+.036,C0),(CX+W,C0),
       (CX+W,188.229),(BX,182.311),(BX,BY+L+.019),(BX+A,BY+L+.019),
       (BX+A,B0),(BX+W,B0),(BX+W,162.218),(AX,155.277),
       (AX,AY+L+.018),(AX+A,AY+L+.018),(AX+A,A0)]
WELLS=[ [(-53.352,164.283),(-41.883,164.522),(-40.534,165.227),
         (-40.726,167.791),(-42.887,171.838),(-51.297,177.183),(-53.416,177.661)],
        [(-84.118,190.226),(-78.107,186.953),(-76.227,188.637),
         (-71.728,189.334),(-76.371,194.486),(-83.748,199.342)] ]
def outline():
    return sh.Polygon(OUTER,[chaikin(p,2,True) for p in WELLS])


GARDENS=[
    [P1,(-34.14,161.658),(-37.711,162.122),(-39.773,164.092),
     (-38.816,166.188),P2],
    [P3,P2,(-39.392,167.891),(-41.594,171.393),(-44.108,173.286),P4],
    [P5,(-45.836,175.06),(-52.436,178.833),(-57.881,179.026),P7,P6],
    [P8,(-64.586,180.068),(-66.583,182.861),(-67.289,187.813),
     (-66.31,189.919),(-61.484,191.021)],
    [(-62.452,192.169),(-67.653,190.857),(-70.248,189.677),
     (-74.717,195.689),(-71.837,197.357)],
    [(-74.822,198.913),(-76.795,196.834),(-82.843,200.913),
     (-84.033,203.073),(-83.32,203.973),(-79.714,201.818)]]
# A raised white roof, not a seventh planting bed. Its three NW bends
# are triangulated independently of the planter edges. Its use is unknown.
CROWN=6.19093
CAP=[(-24.28,166.84),(-26.35,166.644),(-29.83623,166.19462),
     (-31.36935,166.98864),(-31.43882,169.92535),(-30.60,173.452),
     (-30.73,174.154),(-28.981,174.028),(-27.98,173.312),
     (-24.413,173.301),(-22.597,171.384),(-22.884,168.654)]
# Lodged between the C entrance and the river. F31.5 is too close
# to F31 for reliable stereo depth. Use the height of the A coping.
WEST=[(-80.862,205.217),(-88.755,210.087),(-89.616,211.572),
      (-90.228,213.363),(-90.446,215.228),(-90.457,216.678),
      (-90.314,217.358),(-89.87,217.696),(-88.676,217.502),
      (-78.922,211.561),(-78.459,210.372),(-77.748,208.872),
      (-77.289,207.656),(-77.192,206.738),(-77.545,205.846),
      (-78.939,205.021)]
RAMP={
    'b':((BG,B0), (BG,B0+.971), (-57.225,186.342)),
    'c':((CG,C0), (CG+.683,205.829), (-85.082,205.829))}
A_LAND=158.138
AW=3.109
ATOP=A_LAND+1.332
def bridge(code):
    a,b,c=RAMP[code]
    w=1.221
    if code=='c':return sh.box(CG-1.432,C0,c[0],b[1]+w)
    pads=[(x+w,y)for x,y in (a,b,c)]+[(x-w,y)for x,y in (c,b,a)]
    return sh.Polygon(pads)

def deck():
    return outline().difference(sh.union_all([bridge('b'),bridge('c'),
        sh.box(AG-AW/2,A0-.004,AG+AW/2,ATOP)]))

def beds():
    return [sh.Polygon(p) for p in GARDENS]

PATH=[(AG,A0+1.516,DECK),(AG,A_LAND,DECK),(AG,ATOP,WALK),(-30.161,162.445,WALK),
      (-33.616,167.127,WALK),(-33.981,172.99,WALK),(-35.314,174.633,WALK),
      (-42.73,179.214,WALK),(-48.897,185.55,WALK),(-55.738,187.011,WALK),
      (-57.225,186.342,WALK),(-58.87,189.213,WALK),(-61.573,192.513,WALK),
      (-72.706,198.625,WALK),(-77.74,202.147,WALK),(-83.98,205.933,WALK),(-85.082,205.829,WALK)]

# The underside follows the diagonal path, with a separate grade entrance
# at each building. Each circulation case also follows the first return.
GROUND_ROUTE=[(AG,A0),(AG,157.12),(-28.29,164.073),(-30.44,168.869),
              (-34.744,175.534),(-42.883,179.441),(-49.1,185.214),
              (-56.738,187.966),(-62.181,192.602),(-71.164,198.171),
              (-78.661,203.294),(-86.363,206.568),(CG,207.12),(CG,C0)]
GROUND_BRANCH=[(BG,B0),(BG,B0+3.812),GROUND_ROUTE[7]]


def shell(m,mat,shape,h,Z,edge='stone',underside='paper'):
    from geometry import ccw
    fill(m,mat,shape,Z)
    for p in polygons(sh.orient_polygons(shape)):
        for f in sh.constrained_delaunay_triangles(p).geoms:
            a=list(f.exterior.coords)[:-1]
            if len(a)!=3 or f.area<2e-6:continue
            m.poly(underside,[(x,y,h) for x,y in ccw(a)[::-1]])
        for ring in [p.exterior,*p.interiors]:
            pts=list(ring.coords)
            for (x,y),(u,v) in zip(pts,pts[1:]):
                m.poly(edge,[(x,y,h),(u,v,h),(u,v,Z),(x,y,Z)])


def landing(m):
    m.slab('step',AG-AW/2,A0,AG+AW/2,A_LAND,DECK-.662,DECK)
    m.stair('step',AG,ATOP,WALK,ATOP-A_LAND,AW,DECK-WALK,4,-pi/2,'mist',.306)
    m.inclined('stone',[(AG-AW/2,ATOP),(AG-AW/2,A_LAND),
                        (AG+AW/2,A_LAND),(AG+AW/2,ATOP)],
               [WALK-.105,DECK-.101,DECK-.101,WALK-.105],.241)
    for side in (-1,1):
        u,v=AG+side*AW/2,AG+side*(AW/2+1.247)
        m.slab('white',u,A0+.941,v,A_LAND,WALK-.036,DECK+.133)
        m.slab('fern',u+.043*side,A0+1.021,v-.043*side,A_LAND-.097,DECK+.128,DECK+.216)
        x=u+side*.015
        m.rail((x,A_LAND,DECK),(x,ATOP,WALK),.934,.68,'steel')
        m.rail((x,A_LAND,DECK),(x,A_LAND-.65,DECK),.934,.68,'steel')
    w=1.221
    (x0,y0),(x,y),(u,v)=RAMP['b']
    m.slab('step',x-w,y0,x+w,y,DECK-.808,DECK)
    m.inclined('step',[(x-w,y),(x+w,y),(u+w,v),(u-w,v)],[DECK,DECK,WALK,WALK],.37)
    for s in (-1,1):
        m.slab('white',x+w*s,y0,x+(w+.153)*s,y,WALK-.051,DECK+.019)
        p,q=(x+w*s,y,DECK),(u+w*s,v,WALK)
        m.beam('white',p,q,.112,.091)
        m.rail(p,q,.921,1.761,'steel')
        for i in range(6):
            a,b,z=lerp(p,q,i/6.)
            c,d,h=lerp(p,q,(i+1)/6.)
            m.inclined('stone',[(a,b),(c,d),(c+.075*s,d),(a+.075*s,b)],
                       [z,h,h,z],z-WALK+.371)
    p,(x,y),(u,v)=RAMP['c']
    m.slab('step',CG-1.432,C0,x,y+w,DECK-.813,DECK)
    m.slab('white',x,C0,u,y-w,WALK-.251,WALK)
    m.inclined('step',[(x,y-w),(u,y-w),(u,y+w),(x,y+w)],[DECK,WALK,WALK,DECK],.373)
    for side in (-1,1):
        p,q=(x,y+side*w,DECK),(u,v+side*w,WALK)
        m.beam('white',p,q,.126,.119)
        m.rail(p,q,.93,1.813,'steel')
        m.wall('mist',p[:2],q[:2],WALK-.147,WALK+.013,.061)
    m.rail((CG-1.423,C0,DECK),(CG-1.423,y+w,DECK),.934,.879)
    m.rail((CG-1.423,y+w,DECK),(x,y+w,DECK),.934,.891)


def ends(m):
    # Fascias on the ends facing the first and last tower.
    for a,b in ((OUTER[0],OUTER[1]),(OUTER[1],FRONT[0]),(FRONT[-1],OUTER[16]),
                (OUTER[16],OUTER[17])):
        m.wall('ivory',a,b,WALK-.157,WALK+1.083,.191,.035)
        m.wall('mist',a,b,WALK+1.078,WALK+1.125,.268,.067)
    for p in outline().interiors:
        points=list(p.coords)
        for a,b in zip(points,points[1:]):
            m.wall('white',a,b,WALK-.314,WALK+.68,.218,.049)
            m.wall('stone',a,b,WALK+.671,WALK+.727,.246,.053)
            m.beam('steel',(*a,WALK+1.128),(*b,WALK+1.128),.064)
            m.beam('steel',(*a,WALK+.911),(*b,WALK+.911),.033)
            m.box('alum',*a,WALK+.91,.043,.043,.423)


    for i in (19,25):
        a,b=OUTER[i:i+2]
        m.wall('ivory',a,b,WALK-.219,WALK+.737,.174,.031)
        m.rail((*a,WALK),(*b,WALK),1.153,1.846,'steel')
    for corner in ((CX+A,C0),(BX+A,B0),(AX+A,A0)):
        x,y=corner
        m.wall('alabaster',corner,(x+1.419,y+.926),WALK-.172,WALK+.357,.202)


def pale_roof(m,loop,drains):
    top=CROWN-.803
    body=sh.Polygon(loop)
    shell(m,'stone',body,WALK-.384,top,'alabaster')
    for a,b in zip(loop,loop[1:]+loop[:1]):
        m.wall('white',a,b,WALK-.32,CROWN-.057,.208,.052)
        m.wall('ivory',a,b,CROWN-.102,CROWN,.284,.083)
        n=max(1,round(hypot(a[0]-b[0],a[1]-b[1])/1.474))
        for j in range(n):
            x,y=lerp(a,b,j/n)
            t=atan2(b[1]-a[1],b[0]-a[0])
            m.box('alum',x,y,(CROWN+WALK)/2-.062,.017,.216,CROWN-WALK-.084,t)
            m.cylinder('steel',x,y,CROWN-.009,CROWN+.056,.021,6)
    for px,py in drains:
        m.cylinder('iron',px,py,top-.016,top+.019,.173,12)
        for i in range(-2,3):
            m.box('alum',px,py+i*.05,top+.022,.237,.029,.013)


def portico(m):
    from shapely.geometry import LineString
    outer=LineString(FRONT)
    walk=LineString(GROUND_ROUTE).union(LineString(GROUND_BRANCH))
    slab=outline()
    # Narrow canopy at the right end where the outer path bends past C.
    tip=outer.offset_curve(-2.964,join_style='mitre')
    edge=sh.Polygon([*FRONT,*list(tip.coords)[::-1]])
    assert edge.is_valid
    shell(m,'mist',edge,WALK-.401,WALK-.176,'ivory','alabaster')
    for seg in sh.get_parts(outer.difference(sh.union_all([sh.Polygon(CAP),sh.Polygon(WEST)]))):
        for a,b in zip(seg.coords,seg.coords[1:]):
            m.wall('white',a,b,WALK-.361,WALK+.161,.159,.05)
            m.rail((*a,WALK+.11),(*b,WALK+.11),1.086,1.156,'steel',True)
    rim=list(tip.coords)
    for a,b in zip(rim,rim[1:]):
        m.wall('alabaster',a,b,WALK-.452,WALK-.151,.149,.047)
    return walk,slab,edge


def supports(m,k,walk,slab,edge):
    top=WALK-.352
    face=sh.LineString(FRONT)
    # Resolve the shared (collinear) frontage before the float32 export.
    surface=sh.union_all([sh.Polygon(OUTER),edge,sh.Polygon(CAP),sh.Polygon(WEST)],grid_size=.0001)
    # Continue the paving to each step across the two light courts. The
    # planted areas below sit directly on the ground, never over air.
    shell(m,'step',surface,-.171,.047,'base','base')
    front=sh.LineString(FRONT).offset_curve(-1.264,join_style='mitre')
    columns=[]
    def admit(x,y,a,narrow=False):
        p=sh.Point(x,y)
        if walk.distance(p)<1.267:return
        if not surface.contains(p):return
        if any(hypot(x-u,y-v)<3.43 for u,v in columns):return
        width=.397 if narrow else .58
        columns.append((x,y))
        h=top+.042
        m.box('alabaster',x,y,(h+.042)*.5,width,width,h-.042,a)
        m.box('stone',x,y,.184,width+.071,width+.072,.318,a)
        m.box('slate',x,y,top-.223,width+.062,width+.079,.045,a)
        m.box('ivory',x,y,top-.052,width+.242,width+.228,.286,a)
    for i in range(round(front.length/5.877)):
        p=front.interpolate(3.+5.877*i)
        b=front.interpolate(3.091+5.877*i)
        admit(p.x,p.y,atan2(b.y-p.y,b.x-p.x),True)
    for x,y in [(-89.273,215.472),(-85.103,213.989),(-80.914,211.184),
                (-79.433,207.125),(-23.872,170.698),(-29.819,172.641)]:
        admit(x,y,-.537)
    # Additional columns by the returns onto the building wings.
    for i in range(11):
        x=-25.867-6.541*i
        for j in range(9):
            y=155.292+6.072*j
            p=sh.Point(x,y)
            if not slab.contains(p) or slab.boundary.distance(p)<.793:continue
            admit(x,y,0.)
    for ring in [*slab.interiors,face]:
        pts=list(ring.coords)
        for a,b in zip(pts,pts[1:]):
            m.wall('ivory',a,b,top-.179,top+.116,.372,.014)
    # Secondary beams across the front span, plus soffit seams and strips.
    rim=list(face.coords)
    for p,q in zip(rim,rim[1:]):
        d=hypot(q[0]-p[0],q[1]-p[1])
        u=(q[1]-p[1])/d
        v=(p[0]-q[0])/d
        for i in range(max(1,round(d/.634))):
            x,y=lerp(p,q,(i+.5)/max(1,round(d/.634)))
            ray=sh.LineString([(x+.147*u,y+.147*v),(x+3.963*u,y+3.963*v)])
            line=ray.intersection(edge)
            for s in sh.get_parts(line):
                if s.length<.179:continue
                a,b=s.coords[0],s.coords[-1]
                k.wall('alum',a,b,WALK-.189,WALK-.139,.021)
                if i%4==1:
                    k.wall('ivory',a,b,top-.184,top-.032,.154)
                    k.wall('opal',lerp(a,b,.152),lerp(a,b,.848),top-.196,top-.173,.053)
    # Tie grid columns into the edge beams, stopping at both open wells.
    for i in range(11):
        x=-25.867-6.541*i
        support=sh.LineString([(x,150.),(x,213.)])
        for span in sh.get_parts(support.intersection(slab.buffer(-.096))):
            if span.length<.731:continue
            a,b=span.coords[0],span.coords[-1]
            k.wall('alabaster',a,b,top-.206,top+.021,.398)
    ceiling=slab.buffer(-.361)
    for branch in (GROUND_ROUTE,GROUND_BRANCH):
        line=sh.LineString(branch)
        for i in range(round(line.length/3.147)):
            s=1.772+i*3.147
            p=line.interpolate(s)
            pt=line.interpolate(s+.06)
            a=atan2(pt.y-p.y,pt.x-p.x)
            if not ceiling.contains(sh.Polygon(rect(p.x,p.y,1.532,.356,a))):continue
            if min(hypot(p.x-x,p.y-y) for x,y in columns)<1.356:continue
            k.box('alum',p.x,p.y,top-.146,1.472,.217,.192,a)
            k.box('ivory',p.x,p.y,top-.243,1.549,.284,.062,a)
            k.box('opal',p.x,p.y,top-.276,1.396,.178,.028,a)
    # Parallel stone inlays flank the through route. Restrict the markings
    # to the actual footprint so no strip bridges the end of the pavement.
    main=sh.LineString(GROUND_ROUTE)
    for side in (-1,1):
        for delta,width,mat in ((1.619,.193,'stone'),(1.428,.048,'lintel')):
            inlay=main.offset_curve(delta*side,join_style='mitre').buffer(width/2)
            fill(m,mat,inlay.intersection(surface.buffer(-.046)),.051)
    return len(columns)


def planted(k,park):
    rng=Random(616122)
    for i,b in enumerate(beds()):
        border=b.exterior
        shell(k,'green_sward',b,WALK-.025,LEVEL-.034,'ivory','mist')
        points=list(border.coords)
        for a,t in zip(points,points[1:]):
            k.wall('ivory',a,t,WALK-.009,LEVEL,.184,.02)
            k.wall('stone',a,t,LEVEL-.023,LEVEL+.012,.205,.026)
        # Trim the loose ground cover inside the planter. Keep the grass
        # lower towards the entrances so the transfer points stay visible.
        limit=b.buffer(-.471)
        if limit.is_empty:continue
        x,y,X,Y=b.bounds
        for j in range(round(b.area*3.89)):
            p=sh.Point(rng.uniform(x,X),rng.uniform(y,Y))
            if limit.contains(p):
                park.local(k,'shrub',p.x,p.y,LEVEL-.057,rng.random()*pi*2,
                           k=rng.uniform(.292,.488),conf=(1,0,4)[j%3],
                           mode='spec' if j%13==1 else 1)
        if i in (0,1,3,5):
            rim=b.buffer(-.366,join_style='round')
            for j in range(int(rim.length/.474)):
                p=rim.exterior.interpolate(j*.474)
                park.local(k,'shrub',p.x,p.y,LEVEL-.083,rng.random()*2*pi,
                           k=rng.uniform(.301,.411),conf=(1,0)[j%2])
        if i in (1,3,4):
            p=limit.representative_point()
            x,y=p.x,p.y
            if i==1:x,y=-38.464,172.386
            park.local(k,'tree',x,y,LEVEL-.064,.612+i*.71,k=.713 if i==1 else .598,
                       mode='sapling',conf=(0,3,2,1,0,2)[i])
            for j in range(3):
                a=pi*2*j/3+.118
                k.beam('teak',(x+.872*cos(a),y+.872*sin(a),LEVEL-.038),
                       (x+.084*cos(a),y+.084*sin(a),LEVEL+1.366),.067)
    for x,y in ((-31.885,162.719),(-45.826,179.052),(-61.853,189.346),
                (-74.744,196.489)):
        k.cylinder('steel',x,y,WALK-.041,WALK+2.033,.051,9)
        for side in (-1,1):
            k.box('steel',x+.153*side,y,WALK+1.986,.374,.086,.069)
            k.box('opal',x+.287*side,y,WALK+1.924,.161,.179,.094)


def build(s,park):
    def part(code,name,level=0):
        return s.site('05_housing','zhi_'+code,'知园 | '+name,*CENTER,tags=(22,),level=level)
    m=part('deck','公共平台与两处采光井')
    k=part('eaves','临河挑檐与灯带',1)
    shell(m,'walk',deck(),WALK-.36,WALK)
    landing(m)
    ends(m)
    pale_roof(part('cap','东端白色屋面'),CAP,[(-27.84,172.13),(-24.075,169.03)])
    pale_roof(part('west_cap','丙栋河侧白色屋面'),WEST,[(-81.741,210.741),(-88.631,214.948)])
    walk,slab,edge=portico(m)
    n=supports(part('pillars','底层柱廊与铺地'),k,walk,slab,edge)
    planted(part('beds','高花池与廊灯'),park)
    well_room(part('wells','内院照壁和层间树池'),park)
    approaches(part('grove','临河步道与楼旁绿篱',1),park,edge)
    s.avoid(m,list(sh.union_all([sh.Polygon(OUTER),edge,sh.Polygon(CAP),sh.Polygon(WEST)]).exterior.coords))
    s.meta['zhi']['terrace']=dict(level=WALK,kerb=LEVEL,columns=n,
                                  garden_m2=sum(b.area for b in beds()),
                                  deck_m2=slab.area,wells_m2=[sh.Polygon(g).area for g in slab.interiors])

def well_room(m,park):
    """Ground-level thresholds in the light wells. F30 shows a dark return
    below the pale coping. Door width, infill and furnishing are estimates.
    """
    from facade import glazed
    top=WALK-.356
    for x,y,width in ((-47.596,164.317,11.987),(-80.193,187.981,7.282)):
        h=2.438
        a,b=x-width/2,x+width/2
        for u,v in ((a,x-1.38),(x+1.38,b)):
            m.slab('mist',u,y-.116,v,y+.116,.042,top)
            m.slab('base',u,y+.112,v,y+.158,.023,.216)
        m.slab('mist',x-1.42,y-.127,x+1.42,y+.118,h,top)
        glazed(m,(x+1.37,y-.062),(x-1.37,y-.062),.04,h,1.344,'graphite','iron',cross=0)
        m.box('slate',x,y+.135,h,2.898,.337,.139)
        for sign in (-1,1):
            m.box('slate',x+sign*1.381,y+.126,1.231,.11,.161,2.462)
            m.box('steel',x+sign*.114,y+.083,1.165,.041,.16,.465)
            m.box('opal',x+sign*1.571,y+.133,1.636,.081,.081,.417)
        m.slab('stone',x-1.623,y+.021,x+1.623,y+.843,.029,.074)
        m.slab('green_sward',a+.932,y+1.93,b-.712,y+4.792,.039,.162)
        for i in range(10):
            park.local(m,'shrub',a+1.371+(width-2.412)*i/9,y+3.147+.567*sin(i*4),
                       .144,i*.227,k=.5+.163*sin(i*3.881),conf=i%5)
    for x,y in [(-49.097,168.949),(-80.151,192.986)]:
        m.prism('earth',rect(x,y,1.411,1.412),.046,.177)
        park.local(m,'tree',x,y,.129,1.181,k=.759,conf=1,mode='sapling')
    # Additional planting at the outer end of the A terrace. Do not let the
    # trunk encroach on the steps or block the light-ribbon calibration.
    for x,y in ((-27.637,156.213),(-26.537,158.926),(-35.219,157.14)):
        m.cylinder('white',x,y,WALK-.067,DECK+.134,1.041,12)
        m.cylinder('green_sward',x,y,DECK+.112,DECK+.213,.947,12)
        if y>158.:continue
        park.local(m,'tree',x,y,DECK+.146,-.29,k=.791,conf=1,mode='sapling')
        for i in range(4):
            t=pi*i*.5
            m.beam('cedar',(x+.707*cos(t),y+.707*sin(t),DECK+.182),
                   (x+.117*cos(t),y+.117*sin(t),DECK+1.887),.057)

def approaches(m,park,edge):
    from zhi_road import LANE,NEW
    from zhi import outline as profile
    rng=Random(222925)
    line=sh.LineString(chaikin(LANE,2))
    buildings=[sh.Polygon(OUTER),edge,sh.Polygon(CAP),sh.Polygon(WEST)]
    for c in 'abc':
        x,y=origin(c)
        buildings.extend([sh.Polygon([(x+u,y+v)for u,v in profile()]),
                          sh.box(x+W*.5-5.224,y-5.416,x+W*.5+5.224,y+.113)])
    kerb=sh.LineString(chaikin(NEW,3)).buffer(5.258)
    clear=sh.union_all([*buildings,kerb])
    # The river and the curve of the path leave a wider strip by B.
    # F31.5 shows young avenue trees, underplanting and road lamps.
    trees=[]
    for i in range(1,round(line.length/6.054)):
        d=i*6.054
        p,q=line.interpolate(d),line.interpolate(d+.12)
        a=atan2(q.y-p.y,q.x-p.x)
        width=rng.uniform(3.672,5.283)
        x,y=p.x+width*sin(a),p.y-width*cos(a)
        g=sh.Point(x,y)
        if clear.distance(g)<2.12 or line.distance(g)<3.33:continue
        if any(hypot(x-u,y-v)<4.5 for u,v in trees):continue
        trees.append((x,y))
        park.local(m,'tree',x,y,GRADE-.026,a+i,k=rng.uniform(.756,.942),
                   conf=(0,1,1,4,3)[i%5],mode='sapling')
        for j in range(3):
            u,v=cos(a+j*2*pi/3),sin(a+j*2*pi/3)
            m.beam('cedar',(x+.976*u,y+.976*v,GRADE),
                   (x+.043*u,y+.043*v,1.753),.047)
        for j in range(11):
            t=a+rng.gauss(0.,.36)+pi*(j%2)
            d=rng.uniform(.362,1.871)
            u,v=x+d*cos(t),y+d*sin(t)
            h=sh.Point(u,v)
            if clear.distance(h)<.633 or line.distance(h)<2.771:continue
            park.local(m,'shrub',u,v,GRADE-.049,t,
                       k=rng.uniform(.463,.753),conf=(0,1,4,0)[j%4])
    for x,y in ((-47.788,140.548),(-49.377,144.229),(-57.866,149.25),
                (-75.573,170.885),(-81.079,167.658),(-70.913,211.36)):
        p=sh.Point(x,y)
        if line.distance(p)<2.49 or clear.distance(p)<.857:continue
        if any(hypot(x-u,y-v)<1.748 for u,v in trees):continue
        park.local(m,'light',x,y,GRADE-.008,.294,k=.996)
