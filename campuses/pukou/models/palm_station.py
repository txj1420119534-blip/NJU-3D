"""Closed exterior of the small rendered building on the 7 to 8 slope.

No equipment or internal layout is modelled. Local x and y run from the
south-west corner along the short and long facades, z is absolute.
"""
from random import Random
import numpy as np

import palm as a
from palm_walk import record
from arbor import topiary

KEY=a.STATION
W,D,H=a.UNIT[2:5]
Z=a.CAP
BASE=.734
SILL=Z+.996
LINTEL=SILL+1.842
ROOF=H-.598
WIDTH=1.137


def wall(p):
    # Long recessed openings face the ring. Both short ends appear
    # blank, and the east face is obscured. Leave that face plain too.
    p.block(.213,W,0.,D,BASE,Z-.048,"foundation")
    p.block(.213,W,0.,D,Z-.048,SILL,"facade_grey")
    p.block(.213,W,0.,D,SILL,ROOF,"tile_cream")
    p.block(.0,.213,.0,D,BASE,Z-.048,"foundation")
    v=0.
    gaps=sorted([(y,w,True) for y,w in a.DOORS]+[(y,WIDTH,False) for y in a.WINDOWS])
    for y,w,door in gaps:
        left,right=y-w*.5,y+w*.5
        p.block(.0,.213,v,left,Z-.048,SILL,"facade_grey")
        if not door:
            p.block(.0,.213,left,right,Z-.048,SILL,"facade_grey")
        else:p.block(.0,.213,left,right,Z-.048,Z+.091,"stone")
        p.block(.0,.213,v,left,SILL,LINTEL,"tile_cream")
        v=right
    p.block(.0,.213,v,D,Z-.048,SILL,"facade_grey")
    p.block(.0,.213,v,D,SILL,LINTEL,"tile_cream")
    p.block(.0,.213,0.,D,LINTEL,ROOF,"tile_cream")
    # Parapet, shallow reveal above the openings and inset roofing.
    p.block(.242,W-.242,.242,D-.242,ROOF,ROOF+.041,"tar")
    for x in (0.,W-.242):
        p.block(x,x+.242,0.,D,ROOF,H-.056,"tile_cream")
        p.block(x-.022,x+.264,-.021,D+.021,H-.056,H,"slate")
    for y in (0.,D-.242):
        p.block(.242,W-.242,y,y+.242,ROOF,H-.056,"tile_cream")
        p.block(.264,W-.264,y-.021,y+.263,H-.056,H,"slate")
    for z in (LINTEL+.119,H-1.156):
        for x in (0.,W):
            p.box(x,D*.5,z,.014,D,.022,"cool")
        for y in (0.,D):
            p.box(W*.5,y,z,W,.014,.022,"cool")


def openings(p):
    for v in a.WINDOWS:
        # Dark reveal behind the grille. Bars are genuine volumes.
        p.box(.181,v,SILL+.921,.035,WIDTH,1.842,"ink")
        for y in (v-WIDTH*.5+.029,v+WIDTH*.5-.029):
            p.box(.094,y,SILL+.921,.129,.058,1.842,"rail")
        for z in (SILL+.036,SILL+.892,LINTEL-.031):
            p.box(.093,v,z,.126,WIDTH-.116,.061,"rail")
        for i in range(1,10):
            p.cyl(.061,v+(i*.1-.5)*WIDTH,SILL+.052,.013,1.737,"rail",6)
        for i in range(11):
            p.box(.121,v,SILL+.106+i*.152,.039,WIDTH-.116,.019,"slate")
        p.box(.016,v,SILL-.028,.197,WIDTH+.066,.064,"stone")
    for v,w in a.DOORS:
        low=Z+.091
        for sign in (-1,1):
            p.box(.119,v+sign*(w*.5-.035),(low+LINTEL)*.5,.187,.07,
                  LINTEL-low,"slate")
            p.box(.142,v+sign*(w*.25-.036),(low+LINTEL)*.5,.086,
                  w*.5-.083,LINTEL-low-.043,"service_duct")
            for i in range(8):
                p.box(.093,v+sign*(w*.25-.036),low+.177+i*.046,.024,w*.5-.188,.019,"rail")
        p.box(.105,v,LINTEL-.031,.163,w-.123,.062,"slate")
        p.box(.179,v,(low+LINTEL)*.5,.014,.028,LINTEL-low,"ink")
        p.box(-.131,v,Z+.051,.478,w+.087,.08,"flag_grey")
        top=LINTEL+.293
        p.box(-.592,v,top-.086,1.211,w+.532,.172,"tile_cream")
        p.box(-.617,v,top+.017,1.249,w+.594,.036,"seam")
        p.box(-1.172,v,top-.152,.076,w+.524,.109,"cool")
        for sign in (-1,1):
            y=v+sign*(w*.5+.138)
            p.tube((-.014,y,top-.539),(-.874,y,top-.163),.032,"slate",6)

def plinth(c,s):
    # Continuous narrow foot around the building. The downslope
    # return is raised above the grass, not a route into the station.
    p=c.part(KEY,"paving")
    low=Z+.021
    with p.at(*a.UNIT[:2],yaw=a.ANGLE):
        p.block(-1.292,W+.594,-.661,D+.649,BASE-.126,Z-.139,"foundation")
        p.block(-1.292,W+.594,-.661,D+.649,Z-.139,low,"flag_hint")
        for i in range(1,14):
            y=-.661+i*(D+1.31)/14
            p.box(-.672,y,low+.001,1.228,.012,.003,"slate")
    pts=[a.station(x,y,low) for x,y in
         ((-1.292,-.661),(W+.594,-.661),(W+.594,D+.649),(-1.292,D+.649))]
    record(s,np.array(pts),np.array([(0,1,2),(0,2,3)]))
    c.obstacle(KEY,*a.station(W*.5,D*.5),W,D,BASE,H-BASE,a.ANGLE)
    # The back and ends show the raised edge. Keep walkers off the
    # drop. There is no threshold passage in the real-time model.
    for u,v,w,d in ((W+.488,D*.5,.235,D+1.26),(W*.5,-.545,W+1.174,.221),
                    (W*.5,D+.543,W+1.174,.221)):
        c.obstacle(KEY,*a.station(u,v),w,d,BASE,low+.242-BASE,a.ANGLE)
    s.free(*a.station(W*.5,D*.5),W+3.137,D+1.691,a.ANGLE)


def planting(c,s):
    # Stone outcrop and the low bush in front of the north end are
    # visible in opposite ground faces. Positions are less certain.
    p=c.part(KEY,"outcrop")
    rng=Random(330215)
    for i,(x,y,size) in enumerate(((-381.48,2.88,.973),(-381.37,2.12,.696),
                 (-380.58,2.763,.583),(-380.381,1.404,.672),(-380.324,.841,.313),
                 (-379.764,.453,.441),(-379.322,-.047,.227),(-378.835,-.644,.246))):
        z=s.z(x,y)
        with p.at(x,y,z,yaw=i*2.4):
            p.oval(0.,0.,size*.213,.434*size,.675*size,.483*size,"smoke",9,6,rng,.716)
            p.oval(.086,.047,.653*size,.464*size,.478*size,.438*size,"stone",8,5,rng,.728)
        c.obstacle(KEY,x,y,.822*size,1.044*size,z-.085,size*1.272,i*2.4)
    p=c.part(KEY,"shrubs",1)
    topiary(p,rng,2)
    for i in range(4):
        x,y=a.station(-1.57,15.014-.587*i)
        c.instance(p,x,y,s.z(x,y),i*2.4,.68-.056*i)
        c.obstacle(KEY,x,y,.617,.832,s.z(x,y)-.19,1.189,a.ANGLE)


def cameras(c):
    at=a.station
    for key,title,eye,to,f in (
        ("","树下站房",(-389.219,1.073,4.19),at(.11,7.392,4.897),22.947),
        ("Road","沿路正看西墙",(-387.217,18.544,4.093),at(.0,9.718,4.317),17.234),
        ("Corner","南端墙脚",at(-3.518,-6.317,4.181),at(2.,.941,4.644),18.638),
        ("Back","东墙推定",at(17.883,6.617,3.323),at(W,10.937,4.822),19.13),
        ("High","坡脚屋面",at(18.424,-11.575,29.098),at(3.387,8.575,4.291),31.469),
        ("Hill","从八舍南侧回看",at(7.841,31.175,7.529),at(2.751,15.478,5.334),21.654)):
        c.camera("PalmStation"+key,"2 号变电所 · "+title,eye,to,f)
    # The fixed elevation layers omit nearby planting and the raised path.
    center=W*.5,D*.5,4.371
    for key,title,v,u in (("West","西",0.,-1.),("East","东",0.,1.),
                          ("North","北",1.,0.),("South","南",-1.,0.)):
        eye=at(center[0]+80.*u,center[1]+80.*v,center[2])
        c.camera("PalmStation"+key,"2 号变电所 · "+title+"立面",eye,at(*center),32.,
                 ortho=23.424 if u else 15.654)


def build(c,s):
    c.group(KEY,"2 号变电所 · 外观估计",ref="NJU campus guide and VR 3-06, 3-01, 3-13, 2-17",
            xy=a.station(W*.5,D*.5),confidence="Optical estimate. Hidden walls and base uncertain.")
    for label,fn in (("shell",wall),("facade",openings)):
        p=c.part(KEY,label)
        with p.at(*a.UNIT[:2],yaw=a.ANGLE):fn(p)
    plinth(c,s)
    planting(c,s)
    cameras(c)
