"""Approach slabs, handrails and an illustrative common entrance.

The measured street and roof axes are in yun.py and yun_lane.py.
Steps, metalwork, door positions and all fittings are replaceable.
"""
from math import pi

from details import sign
import yun as u
import yun_steps as st


def barrier(c,num,label,x0,x1,y0,y1,h=3.1,z=-.471):
    centre=st.world(num,(x0+x1)*.5,(y0+y1)*.5)
    c.obstacle(label,*centre,x1-x0,y1-y0,st.TOP+z,h,st.turn(num))


def floor(c,key,num,p):
    n,r=st.TOE,st.HEAD
    plate=.056 if num<28 else .073
    # Meet the top of the actual plinth at its outer edge. Avoid
    # coplanar faces underneath the raised nosing.
    for lo,hi,z in ((n,r,-st.RISE),(r,-plate,.0)):
        p.block(-st.HALF,st.HALF,lo+.026,hi,-.578,z,"yun_step")
        p.block(-st.HALF,st.HALF,lo,lo+.026,-.578,z-.058,"yun_step")
        p.box(.0,lo+.013,z-.029,st.HALF*2+.006,.026,.058,"granite_wet")
        for v in (.077,.112):
            p.box(.0,lo+v,z+.0003,st.HALF*2-.236,.013,.0032,"seam")
    for side in (-1.,1.):
        x=side*(st.HALF-.119)
        for y,z in ((n+.184,-st.RISE),(r+.298,.0),(-.245,.0)):
            p.box(x,y,z+.011,.124,.126,.025,"yun_rail")
            p.tube((x,y,z+.019),(x,y,z+.871),.028,"yun_silver",8)
        for z in (.439,.887):
            p.tube((x,n+.034,z-st.RISE-.036),(x,r+.311,z),.031,"chrome",8)
            p.tube((x,r+.311,z),(x,-.138,z),.031,"chrome",8)
        barrier(c,num,key,x-.063,x+.063,n+.015,-.077,h=1.4)
    # Thin leading edge of the projecting canopy. The back edge ends
    # at the existing concrete slab on the building.
    p.block(-2.244,2.244,-1.592,-.996,2.612,2.817,"yun_edge")
    p.box(.0,-1.606,2.706,4.56,.053,.221,"yun_pale")
    p.box(.0,-1.62,2.799,4.602,.092,.033,"yun_rail")
    for s in (-1,1):
        p.box(s*2.217,-.763,2.704,.063,1.679,.219,"yun_cap")
        p.tube((s*1.989,-.032,2.109),(s*1.989,-1.206,2.621),.034,"rail",8)
        p.box(s*1.989,.023,2.317,.091,.161,.622,"yun_sash")
        p.box(s*.794,-.787,2.593,.412,.165,.044,"porcelain")
        p.box(s*.794,-.787,2.566,.362,.126,.019,"beam")
    # Paler reveal above the doors and a removable identification plate.
    p.box(.0,-.146,2.521,2.694,.101,.143,"yun_rail")
    p.box(.0,-1.66,2.668,.722,.063,.393,"guide_blue")


def leaf(p,half,opened):
    # Hinges at ±1.099. The inward leaves in the open study turn
    # clear of the walking line. The other entrances remain closed.
    angle=-half*pi*.5 if opened else .0
    with p.at(half*(1.058 if opened else 1.097),.14,.018,angle):
        t=-half
        p.box(.544*t,.0,1.163,1.013,.026,2.056,"curtain" if opened else "yun_glass")
        for y in (.031,1.062):
            p.box(t*y,.0,1.193,.063,.091,2.386,"yun_silver")
        for z,h in ((.091,.182),(.91,.053),(2.334,.112)):
            p.box(t*.548,.0,z,1.093,.093,h,"yun_sash")
        for s in (-1,1):
            for z in (.821,1.353):
                p.tube((t*.947,.0,z),(t*.947,s*.108,z),.016,"brushed",7)
            p.tube((t*.947,s*.106,.769),(t*.947,s*.106,1.416),.021,"brushed",8)
        p.box(t*.219,.06,2.298,.29,.071,.063,"silver")


def common(c,key,p,q,n):
    reach,back=st.REACH,st.DEPTH
    # Finish and ceiling already have a structural slab in the host
    # asset. The new lining stops before the rear room and the stairs.
    p.box(.0,back+.109,1.465,2*reach+.337,.219,2.93,"yun_pale")
    p.box(.0,back-1.88,2.836,2*reach+.1,3.88,.143,"pearl")
    p.box(.0,.59,2.663,2*reach,.164,.346,"yun_soffit")
    for direction in (-1,1):
        x=direction*reach
        p.box(x+.101*direction,2.163,1.464,.202,4.121,2.928,"yun_pale")
        p.box(x,2.146,.578,.059,3.851,1.156,"yun_edge")
        p.box(x-direction*.024,2.165,.074,.093,3.848,.148,"granite_wet")
        p.box(direction*2.246,.236,.255,2.447,.138,.501,"yun_pale")
        p.box(direction*2.246,.293,.514,2.514,.316,.054,"yun_cap")
        for y in (1.19,2.691):
            p.box(direction*1.627,y,2.754,1.073,.296,.062,"metal")
            p.box(direction*1.627,y,2.719,1.012,.262,.033,"beam")
        with q.at(direction*2.411,back,.0):
            q.box(.0,-.047,1.207,1.431,.167,2.413,"yun_shade")
            q.box(.0,-.122,1.131,1.267,.069,2.262,"satin_wood")
            q.box(.0,-.156,1.556,1.048,.051,.539,"yun_frost")
            q.box(.419,-.204,.891,.168,.086,.034,"brushed")
    for i in range(-5,6):
        q.box(i*.621,2.166,.001,.011,3.682,.004,"seam")
    for j in range(6):
        q.box(.0,.594+j*.623,.0007,2*reach,.011,.003,"seam")
    # Shallow timber seat and a notice rack. No resident information.
    q.box(.0,back-.039,1.619,2.269,.089,1.048,"timber")
    q.box(.0,back-.093,1.622,2.159,.045,.941,"slate")
    for j in range(5):
        q.box((j-2)*.379,back-.125,1.696-.044*(j%3),.304,.022,
              .437+.033*(j%2),"paper" if j%2==0 else "yun_frost")
    for i in (-1,0,1):
        q.box(i*1.007,back-.281,.214,.116,.416,.428,"iron")
    for i in range(4):
        q.box(.0,back-.111-.134*i,.457,2.357,.119,.068,"oak")
    barrier(c,n,key,-1.171,1.171,back-.577,back,h=1.016)
    barrier(c,n,key,-reach,reach,back-.222,back+6.827,h=u.RIDGE)


def porch(c,key,n):
    base=st.world(n,.0,.0)
    angle=st.turn(n)
    p=c.part(key,"entrance")
    q=c.part(key,"fittings",1)
    with p.at(*base,st.TOP,angle),q.at(*base,st.TOP,angle):
        floor(c,key,n,p)
        sign(q,str(n),.0,-1.696,2.681,.259,"porcelain",spacing=.714,thick=.015)
        for s in (-1.,1.):
            leaf(p,s,n==st.OPEN)
        if n==st.OPEN:
            common(c,key,p,q,n)
            for lo,hi in ((u.entry(n)+.096,-st.REACH),(st.REACH,u.entry(n)+u.LENGTH-.096)):
                barrier(c,n,key,lo,hi,-.158,10.927,h=u.RIDGE)
            for s in (-1,1):
                barrier(c,n,key,s*2.357-1.325,s*2.357+1.325,-.025,.449)
                barrier(c,n,key,s*1.064-.117,s*1.064+.117,.077,1.252)
    if n==st.OPEN:c.glazing(key)
    def camera(name,label,q,t,h,u0,v0,w0,lens):
        c.camera(name,"云湖北 · "+label,(*st.world(n,q,t),st.TOP+h),
                 (*st.world(n,u0,v0),st.TOP+w0),lens)
    camera("JinDoor"+str(n),str(n)+" 幢入口",1.053,-6.333,1.436,-.231,.0,1.587,23)
    if n==st.OPEN:
        camera("JinStep","26 幢台阶",-3.823,-3.164,1.436,-.793,-.965,.816,23)
        camera("JinFoyer","26 幢门厅示意",-.238,.814,1.66,.364,3.244,1.428,16.5)
        camera("JinSeat","26 幢回望",.742,2.962,1.66,.149,-3.257,1.325,19)
        camera("JinWindow","26 幢门窗构造",-2.826,2.017,1.66,1.348,.246,1.338,20)
