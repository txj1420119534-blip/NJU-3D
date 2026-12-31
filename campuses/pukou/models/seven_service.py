"""The service entrance and paired lights seen in 3-12 and 3-13.

Keep the parapet in its calibrated position. The band of windows, return
and partly open leaf can be changed without changing the roof or ground.
"""
from math import radians
import seven_east as e
from seven_shell import (room,facade,barrier,breaks,slab,window,
                         CEILING,LEVEL,REAR,LINE,DECK)


def grating(p,f,left,right,lo,hi,count=3):
    x=(left+right)*.5
    w=right-left
    window(p,x,(lo+hi)*.5,w,hi-lo,count,"curtain",.094,bar=.767)
    f.box(x,.164,hi-.302,w-.066,.086,.541,"ink")
    for i in range(9):
        f.box(x,.031,hi-.072-.061*i,w-.104,.031,.023,"chrome_edge")
    for i in range(1,count*3):
        t=left+i*w/(count*3)
        f.cyl(t,.011,lo+.033,.008,hi-lo-.673,"iron",5)
    f.box(x,.007,lo+.693,w,.039,.022,"gunmetal")


def course(p,a,d,z,span):
    p.block(a,d,-.026,.012,z-span*.5,z+span*.5,LINE)


def leaf(p,f,k):
    """An oblique pale blue leaf. Visibility of the jamb is limited.
    The service area remains behind a closed pedestrian boundary.
    """
    a,d,hi=e.DOOR
    x=a+.591
    base=LEVEL+.048
    for t in (a+.039,x,d-.039):
        p.box(t,.062,(base+hi)*.5,.079,.179,hi-base,"gunmetal")
    p.block(a,d,.04,.19,base+2.582,hi,"pane0")
    f.box((a+d)*.5,.006,base+2.576,d-a,.098,.061,"rail")
    f.box((a+d)*.5,.006,hi-.039,d-a,.098,.078,"rail")
    p.block(a+.056,x-.028,.063,.13,base,base+2.555,"pane1")
    k.block(a,d,.224,.284,base,base+2.555,"ink")
    # Threshold on the upper level. The real step height is unknown.
    p.block(a-.055,d+.055,-.421,.298,LEVEL-.177,base,"seven_stair")
    for z in (.284,1.277,2.243):
        f.cyl(x,-.064,base+z,.029,.111,"iron",8)
    with p.at(x,-.053,base,-radians(39.)),f.at(x,-.053,base,-radians(39.)):
        p.block(0.,1.212,-.051,.038,.02,2.542,"service_blue")
        for t in (.051,1.161):
            f.box(t,-.065,1.28,.061,.043,2.451,"service_edge")
        for h in (.136,1.231,2.427):
            f.box(.606,-.065,h,1.119,.042,.054,"service_edge")
        f.tube((.931,-.108,1.084),(1.099,-.108,1.084),.019,"chrome",8)
        for t in (.939,1.096):f.tube((t,-.108,1.084),(t,-.036,1.084),.018,"rail",7)
    p.box(d+.381,-.067,8.394,.512,.236,.124,"chrome_edge")
    k.cyl(d+.51,-.083,7.533,.064,.872,"iron",8)
    p.box(a+.171,-.137,hi+.266,.598,.254,.097,"metal")
    f.box(a+.171,-.213,hi+.211,.486,.142,.057,"beam")


def build(c):
    l,h=e.RETURN
    # One continuous parapet. Do not evaluate the door as a public exit.
    with room(c,"service_wall","service_lights",("grilles",1),"staff_entry",
              ("staff_hardware",1),"service_bands") as (p,g,f,q,k,t):
        with facade(e.uv(0.,e.BAY),e.uv(l,e.BAY),p,g,f,t) as n:
            a,pitch,w,lo,hi=e.PAIR
            slots=[(u,u+w,lo,hi) for u in (a,a+pitch)]
            breaks(p,.0,n,REAR,CEILING,slots,.253+e.BAY)
            for slot in slots:grating(g,f,*slot)
            for z in (8.964,11.858):course(t,-.011,n+.01,z,.191)
        a,d=e.uv(l,e.BAY),e.uv(h)
        with facade(a,d,p,g,f,t) as n:
            u,v,lo,hi=e.VENT
            a1,a2=(u-l)*n/(h-l),(v-l)*n/(h-l)
            breaks(p,.0,n,REAR,CEILING,[(a1,a2,lo,hi)])
            grating(g,f,a1,a2,lo,hi,1)
            # Short rising return at the darker lower edge.
            v=[(x,y,z+w) for w in (-.098,.098)
               for x,y,z in ((-.011,-.026,8.964),(n+.01,-.026,8.703),
                             (n+.01,.012,8.703),(-.011,.012,8.964))]
            t.add(v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],LINE)
            course(t,-.012,n+.012,11.858,.189)
        with facade(e.uv(h),e.END,p,g,f,q,k,t) as n:
            slots=[(a-h,d-h,8.947,11.671) for a,d in e.COVERED]
            for row in slots:grating(g,f,*row)
            a,d,head=e.DOOR
            slots.append((a-h,d-h,LEVEL,head))
            breaks(p,.0,n,REAR,CEILING,slots)
            course(t,d-h,n+.029,8.703,.196)
            course(t,.0,n+.017,11.858,.189)
            for x in (a-h,d-h):t.box(x,.0,8.701,.061,.072,.204,LINE)
        with facade(e.START,e.END,q,k,f) as n:leaf(q,k,f)
        if e.BAY>.0:
            apron=[e.START,e.uv(0.,e.BAY),e.uv(l,e.BAY),e.uv(h)]
            slab(p,apron,CEILING-.023,DECK-.037,"seven_return")
            slab(p,apron,DECK-.037,DECK,"seven_roof")
            with facade(e.uv(0.,e.BAY),e.uv(l,e.BAY),t) as n:
                for z in (8.964,11.858):t.block(-.028,.007,0.,e.BAY,z-.096,z+.096,LINE)
    for a,d in [(e.uv(.0,e.BAY),e.uv(l,e.BAY)),(e.uv(l,e.BAY),e.uv(h)),(e.uv(h),e.END)]:
        barrier(c,a,d,REAR,CEILING,.237,.084)


def views(c):
    def cam(key,title,t,d,z,s,r,h,lens=25.):
        if key!="D7BackAir":z=float(e.y.yard(e.uv(t,d)[0]))+1.66
        c.camera(key,title,(*e.world(t,d),z),(*e.world(s,r),h),lens)
    cam("D7BackDoor","后场 · 蓝门与窗带",12.788,8.338,9.21,8.362,.175,9.906,22.)
    cam("D7BackLight","后场 · 双窗与斜折",.986,6.414,9.21,5.298,.31,9.891,23.)
    cam("D7BackSide","后场 · 西端回望",25.49,5.791,9.451,4.362,.078,9.826,29.)
    cam("D7BackAir","后场 · 后檐轮廓",16.208,8.706,14.963,11.784,.362,10.731,17.5)
