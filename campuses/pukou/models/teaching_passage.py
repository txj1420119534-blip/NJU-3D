"""Glazed walkways and undercroft details seen behind the statue at 1-02."""
from math import pi
import plaza as s
from foresteps import local,obstacle


def lights(f,a,b,v,low,high,out):
    # The photograph shows seven strong verticals and a continuous
    # rail below the top lights. The reverse side is inferred.
    w=(b-a)/7.
    for j in range(8):
        f.box(a+j*w,v,(low+high)*.5,.063,.139,high-low,"iron")
    rail=high-.552
    for z in (low+.03,rail,high-.022):
        f.box((a+b)/2,v,z,b-a+.032,.132,.061,"iron")
    for j in range(7):
        x=a+w*(j+.5)
        f.wall(x,v+.013*out,(low+high)*.5,w-.04,high-low-.061,"curtain")
        if j%2==0:
            f.box(x+.186,v-.017*out,(low+rail)*.5,.029,.112,rail-low,"dark")
    f.box((a+b)/2,v-.069*out,low-.016,b-a+.057,.248,.051,"stone")


def door(p,f,side,v,z,w,dark):
    # Closed against the return masonry. Keep the narrowing explicit
    # for collisions. The reverse of each opaque door is not accessible.
    u=side*s.INSIDE
    with p.at(u,v,z,-side*pi/2),f.at(u,v,z,-side*pi/2):
        p.box(0.,-.068,1.238,w+.117,.15,2.477,"white_tile")
        p.box(0.,-.158,1.202,w,.044,2.404,"timber")
        for i in range(2):
            x=w*(i-.5)*.5
            f.box(x,-.187,1.062,w/2-.071,.037,2.014,"door_ochre" if dark else "cast_oxide")
            f.box(x,-.207,.452,w/2-.147,.026,.628,"timber")
            f.box(x,-.207,1.433,w/2-.162,.025,.873,"pane0")
            f.box(x,-.207,2.231,w/2-.081,.028,.198,"pane1")
            for y in (1.224,1.663):
                f.box(x,-.229,y,w/2-.11,.034,.038,"iron")
            f.cyl((i-.5)*.179,-.265,.92,.022,.478,"brass",9)
        for i in (-1,1):
            f.box(i*(w/2-.017),-.202,1.181,.036,.056,2.365,"copper")
        f.box(0.,-.112,2.637,.423,.044,.159,"guide_blue")
        f.box(0.,-.145,2.637,.314,.027,.008,"ivory")
        p.box(0.,-.171,.039,w+.226,.388,.078,"stone")


def portals(c):
    with local(c,"portico") as p,local(c,"portico_trim",1) as f:
        for side in (-1,1):
            a,b=sorted((side*s.CENTER,side*s.INSIDE))
            base=s.UNDERPASS.z2 if side<0 else s.YARD_DECK
            for lower,upper in ((4.644,8.423),(8.423,12.241)):
                for v,out in ((s.REAR+.624,1.),(s.FAR-.179,-1.)):
                    lights(f,a+.152,b-.152,v,lower+1.917,upper,out)
                    for u in (a+.074,b-.074):
                        p.box(u,v,(lower+1.895+upper)*.5,.183,.353,upper-lower-1.88,"white_tile")
                for v in (s.REAR+2.013,s.FAR-2.11):
                    f.box((a+b)/2,v,upper-.058,1.21,.201,.13,"cool_tile")
                    f.box((a+b)/2,v,upper-.129,1.074,.152,.024,"tube_light")
            # Slim safety rail around the roof. Leave the top open.
            for v in (s.REAR+.619,s.FAR-.17):
                f.tube((a,v,14.603),(b,v,14.603),.022,"rail",8)
                for j in range(7):
                    f.cyl(a+.032+(b-a-.064)*j/6,v,14.134,.018,.473,"rail",7)
            u=side*(s.INSIDE-.084)
            f.cyl(u,s.REAR+.168,base-.013,.062,13.91-base,"metal",10)
            for j in range(11):
                f.cyl(u,s.REAR+.168,base+.166+j*1.095,.071,.064,"stone",9)
            for v,w in ((s.REAR+2.031,1.667),(s.FAR-3.933,1.395)):
                door(p,f,side,v,base,w,side<0)
                obstacle(c,side*(s.INSIDE-.149),v,.36,w+.24,base,2.71)
            with f.at(side*s.INSIDE,s.REAR+4.463,base,-side*pi/2):
                f.box(.0,-.041,2.302,.832,.109,.572,"stone")
                f.box(.0,-.097,2.302,.761,.056,.51,"ink")
                for j in range(7):f.box(.0,-.133,2.102+.067*j,.73,.035,.034,"metal")
                f.box(0.,-.026,.114,8.614,.088,.227,"weatherbar")
            for v in (s.REAR+3.071,s.FAR-2.267):
                f.box((a+b)/2,v,4.57,1.218,.237,.148,"cool_tile")
                f.box((a+b)/2,v,4.478,1.103,.169,.047,"tube_light")
            # Two seams across the width, without checkerboard tiling.
            for j in range(4):
                f.top((a+b)/2,s.REAR+2.401+j*2.739,base+.004,b-a-.072,.012,"seam")
