"""Rear notice board and the narrow planting strip along the west stand."""
from math import atan2

import shapely as sh

import inlet as q
import stand_trees as st
from ribbons import cover


def floor(c,s,p):
    # The concrete runs up to the widening of the Xishan Road edge.
    # The boards are outside the whole width of the upper passage.
    left,a,b,_=st.BAY
    lip=sh.Polygon([(left,a),(left,b),(q.start(b),b),(q.start(a),a)])
    cover(s,p,lip,"light_walk",.082)
    s.reserve.append(lip)
    for i in range(6):
        y=a+.942+2.193*i
        p.girder((-363.455,y),(q.west(y)-.193,y),st.Z-.006,st.Z-.001,.014,"edge")


def board(c,s,key):
    z=st.Z-.006
    mid=(st.BOARD_START+st.BOARD_END)/2
    w=st.BOARD_END-st.BOARD_START
    x,y=st.board(mid)
    a=atan2(-.0128,1.)
    cap=st.CAP
    h=st.SILL
    l=cap-.109
    n=6
    with c.part(key,"bulletin").at(x,y,0.,a) as p,c.part(key,"posters",1).at(x,y,0.,a) as d:
        for j in range(n+1):
            v=w*(j/n-.5)
            if j%2==0:
                p.cyl(0.,v,z-.051,.061,cap-z+.121,"chrome",12)
                p.cyl(0.,v,z-.047,.094,.166,"rail",12)
                p.box(0.,v,z+.014,.233,.233,.04,"iron")
            else:d.box(0.,v,(h+l)/2,.103,.069,l-h+.056,"chrome")
        for y0 in (h,l):
            p.box(0.,0.,y0,.148,w+.11,.077,"brushed")
        # Frosted cyan strip, poster rectangles and coloured headers.
        # No copy of the photographs or illegible historical lettering.
        for j in range(n):
            v=w*((j+.5)/n-.5)
            t=w/n-.084
            p.box(0.,v,(h+l)*.5,.076,t,l-h-.016,"canopy_weathered")
            d.box(-.042,v,l-.156,.021,t-.038,.264,"canopy_cyan")
            d.box(.041,v,h+.38,.019,t-.046,.677,"clad")
            d.box(-.047,v,h+.386,.023,t-.052,.646,"paper")
            for i in range(3):
                d.box(-.061,v-.426+i*.417,h+.488,.01,.386,.143,
                      ("marble_cap","canopy_tin","tile_maroon","steel_sheet")[(j+i)%4])
                for k in range(3):
                    d.box(-.063,v-.426+i*.417,h+.311-.047*k,.007,.362-.08*(k==2),.018,"seam")
            d.box(-.051,v,h+.692,.018,t-.071,.054,"tile_maroon" if j%2 else "white")
            d.box(.061,v,h+.817,.023,t-.06,.207,"canopy_cyan")
        p.box(-.047,0.,cap,.689,w+.356,.076,"canopy_tin")
        d.box(-.359,0.,cap-.043,.069,w+.368,.108,"canopy_cyan")
        for j in range(31):
            d.box(-.017,(j-15)*.333,cap+.042,.63,.028,.026,"metal")
        d.box(-.087,0.,cap+.056,.639,w+.361,.009,"sheet_fade")
    c.obstacle(key,x,y,.194,w+.161,z,cap-z+.092,a)
    s.free(x,y,.946,w+.4,a)

def trees(c,s,key):
    # Restore the flat verge at the north-west wing of the stadium.
    # Match the path exactly along its western edge. The two displaced
    # trunks near the board remain on the lower, unraised green.
    left,start,finish,_=st.LAWN
    t=q.cuts(start,finish)
    points=[(left,start),*[(q.start(y),y) for y in t],(left,finish)]
    green=sh.Polygon(points)
    s.reserve.append(green)
    p=c.part(key,"lane")
    p.prism(green,st.Z-.286,st.Z,"turf_straw")
    lip=sh.LineString([(q.start(y)-.069,y) for y in t]).buffer(.065,cap_style="flat")
    d=c.part(key,"rim",1)
    d.prism(lip.intersection(green),st.Z-.022,st.Z+.032,"granite")
    d.girder((left,start),(left,finish),st.Z-.096,st.Z+.061,.153,"slate")


def cycles(c,s,key):
    from bike_street import bicycle
    k=c.part(key,"bikes",1)
    # The tyres and tip of the kickstand all rest on a level slab.
    bicycle(k,"canopy_cyan",grade=0.,stand_end=.00780)
    for x,y,a in ((-360.069,213.938,1.348),(-360.163,213.106,1.19),
                  (-360.921,210.867,1.547),(-360.739,206.209,1.1)):
        c.instance(k,x,y,st.Z-.006-.002231,a)
        c.obstacle(key,x,y,.596,1.847,st.Z-.07,1.223,a)
        s.free(x,y,.584,1.847,a,.35)


def turn(c,s,key):
    from ribbons import lane
    a,b=st.RET
    h=(a+b)*.5
    # The street falls very gently, the grandstand is level. Use
    # ramps with exactly the road height at every grid intersection.
    line=sh.LineString([(st.road_edge(h),h),(q.centre(h),h)])
    shell=sh.Polygon([(st.road_edge(a),a),(q.start(a),a),(q.start(b),b),(st.road_edge(b),b)])
    from ribbons import triangulate,ground
    import numpy as np
    v,faces=triangulate(s,shell)
    def seat(x,y):
        u=st.road_edge(y)
        a=s.z(u,y)+.089
        return a+(st.Z-a)*(x-u)/(q.start(y)-u)
    xyz=np.c_[v,np.array([seat(x,y) for x,y in v])]
    p=c.part(key,"lane")
    p.add(xyz.tolist(),faces.tolist(),"concrete")
    # Only the open edges need vertical faces. At the road and at
    # the terrace there are already foundation triangles.
    edges=faces[:,[0,1,1,2,2,0]].reshape(-1,2)
    _,indices,n=np.unique(np.sort(edges,axis=1),axis=0,return_index=True,return_counts=True)
    base=np.c_[v,ground(s,v)-.14]
    for i,j in edges[indices[n==1]]:
        if abs(v[i,1]-v[j,1])<.0001:p.panel([xyz[i],base[i],base[j],xyz[j]],"foundation")
    lane(s,"看台北端回接",line,b-a)
    detail=c.part(key,"rim",1)
    for x in (-360.292,-358.321,-356.35,-354.379):
        detail.panel([(x+dx,y,seat(x+dx,y)+.0025)
                       for dx,y in ((0,a),(.014,a),(.014,b),(0,b))],"granite")
    c.camera("BankJoin","西山路 · 看台北口向西",
             (q.centre(284.575),284.575,st.Z+1.66),(-362.52,h,4.118),22)
    c.camera("BankReturnEnd","西山路 · 望向看台北口",
             (-365.835,285.394,5.06),(-353.196,h,4.281),22)


def build(c,s,key):
    floor(c,s,c.part(key,"lane"))
    board(c,s,key)
    cycles(c,s,key)
    trees(c,s,key)
    turn(c,s,key)
    c.camera("BankDisplay","西山路 · 主席台后布告栏",(-367.452,213.26,5.08),
             (-358.378,208.17,4.867),24)
    c.camera("BankAisle","西山路 · 看台北段甬道",
             (q.centre(241.735),241.735,st.Z+1.66),(q.centre(267.63),267.63,3.94),26)
    c.camera("BankShade","西山路 · 从北回望主席台",
             (q.centre(240.245),240.245,st.Z+1.66),(-353.277,207.733,4.335),25)
    c.camera("BankBay","西山路 · 布告栏背面",
             (q.centre(200.785),200.785,st.Z+1.66),(-356.225,220.1,4.927),21)
    c.camera("BankWindows","主席台 · 布告栏内侧看后窗",
             (-357.41,209.24,st.Z+1.66),(-353.9,209.17,5.294),13)
