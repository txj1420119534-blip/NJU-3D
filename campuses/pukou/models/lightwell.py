"""Double-height lobby and translucent hip lantern, 1-24 and 209-2."""
from math import pi,sqrt,hypot,atan2
import shapely as sh
import octagon as o
from octagon import M,HEIGHT
from octagon_shell import (local,diamond,edges,barrier,ALL,cross,seam,SOFFIT,
                            TILES,TOP,HIGH)
from details import sign


def decks(c,area):
    well=diamond(o.WELL,o.CLIP)
    with local(c,"terrazzo") as p,local(c,"scoring",1) as q:
        lower=area.difference(sh.box(o.RAMP_START,-.02,3*M+.1,M+.02))
        p.prism(lower,-.374,0.,"terrazzo")
        seam(q,lower.buffer(-.062,join_style=2),0.,1.502,pi/4,"smoke",.008)
        gallery=area.difference(well)
        p.prism(gallery,HEIGHT-.195,HEIGHT,"gallery_stone")
        p.prism(well.difference(well.buffer(-.009,join_style=2)),
                HEIGHT-.201,HEIGHT+.003,"pearl")
        seam(q,gallery.buffer(-.071,join_style=2),HEIGHT,1.502,pi/4,"smoke",.008)
        # The lower false ceiling ends at the glazed corridor. Keep
        # separate vertical faces between soffit, slab and dwarf wall.
        p.prism(gallery,SOFFIT,HEIGHT-.195,"pearl")
        seam(q,gallery.buffer(-.048,join_style=2),SOFFIT+.002,.739,0.,"pearl",.003)
        p.prism(diamond(o.GUIDE+.013,o.CLIP).difference(diamond(o.WELL+.119,o.CLIP)),
                HEIGHT,HEIGHT+.629,"pearl")

    with local(c,"rail") as p,local(c,"fastenings",1) as f:
        rail=o.RAIL-o.FLOOR
        # This radius is defined at the virtual intersection of the long
        # rails, before trimming each to the short corner piece.
        points=list(sh.orient_polygons(diamond(o.GUIDE-o.CLIP,o.CLIP)).exterior.coords)[:-1]
        for a,b in edges(points):
            d=hypot(b[0]-a[0],b[1]-a[1])
            p.girder(a,b,rail-.047,rail+.009,.082,"mahogany")
            p.tube((*a,rail-.006),(*b,rail-.006),.044,"timber",10)
            p.cyl(a[0],a[1],rail-.045,.045,.075,"timber",10)
            p.girder(a,b,HEIGHT+.623,HEIGHT+.641,.086,"cast_oxide")
            barrier(c,p,a,b,HEIGHT-.031,rail,.386)
            if d<.5:continue
            with f.at(a[0],a[1],0.,atan2(b[1]-a[1],b[0]-a[0])):
                for k in range(7):
                    x=.044+k*(d-.088)/6
                    for dx in (-.029,.029):
                        f.cyl(x+dx,0.,HEIGHT+.636,.011,rail-HEIGHT-.667,"brushed",7)
                        f.cyl(x+dx,0.,HEIGHT+.638,.016,.018,"brass",7)
                # Viewed from below, on the face towards the opening.
                y=(o.GUIDE-o.WELL-.119-o.CLIP)/sqrt(2.)
                f.box(d/2,y+.004,HEIGHT+.441,.441,.016,.112,"red")
                sign(f,"请勿攀爬",d/2,y+.015,HEIGHT+.441,.076,"cloth",pi,spacing=1.21,thick=.005)


def tile_light(p,x,y,z,hanging):
    p.cyl(x,y,z-.023,.106,.025,"chrome",12)
    p.cyl(x,y,z-.035,.094,.017,"dark",12)
    if hanging:
        p.cyl(x,y,z-.103,.076,.077,"ivory",12)
        p.cyl(x,y,z-.111,.069,.011,"tube_light",12)
    else:
        p.cyl(x,y,z-.055,.059,.025,"tube_light",10)


def ceiling(c,area):
    outer=diamond(M+.216,.181)
    inner=diamond(M-.19,.143)
    with local(c,"coffers") as p,local(c,"lamps",1) as q:
        p.prism(area.difference(inner),HIGH+.341,TILES-.359,"paint")
        p.prism(outer.difference(inner),HIGH,HIGH+.341,"pearl")
        p.prism(diamond(M,.063).difference(inner),TILES-.36,TILES+.138,"pearl")
        for i in ALL:
            with p.at(0.,0.,0.,o.at_angle(i)),q.at(0.,0.,0.,o.at_angle(i)):
                p.block(-.161,.161,M+.216,8.93,HIGH,HIGH+.342,"porcelain")
                k=.5*(M+.216+.181)
                p.girder((k,k),(3.596,3.596),HIGH,HIGH+.342,.273,"pearl")
                for x,y in [(-1.503,3.765),(1.171,3.86)]:
                    q.cyl(x,y,HIGH+.302,.064,.044,"brass",10)
                    q.cyl(x,y,HIGH+.259,.047,.055,"brass",10)
                    q.oval(x,y,HIGH+.233,.049,.049,.036,"tube_light",10,4)
                for j,y in enumerate((3.978,6.679,9.714)):
                    tile_light(q,-1.76 if j else -.886,y,SOFFIT,j!=1)
                    if j:tile_light(q,-1.76,y,HIGH+.341,True)
                p.box(-M/2,7.121,HIGH+.151,M,.318,.387,"pearl")
                p.box(-M/2,3*M-.116,HIGH+.151,M,.232,.388,"pearl")


def lantern(c):
    # Six spans in each of two directions, broken at the four hips.
    # In a quarter roof, b=x+y, a=x-y. A straight line on the plane
    # remains straight in 3D. Put secondary members below the pane.
    edge=TILES+.193
    def xyz(a,b,dz=0.):return ((b+a)/2,(b-a)/2,TOP+(edge-TOP)*b/M+dz)
    with local(c,"lantern") as p,local(c,"mullions",1) as f:
        p.cyl(0.,0.,TOP-.133,.152,.219,"rail",12)
        p.cyl(0.,0.,TOP+.062,.161,.048,"metal",12)
        for i in ALL:
            with p.at(0.,0.,0.,i*pi/2),f.at(0.,0.,0.,i*pi/2):
                a,b=(M,0.),(0.,M)
                p.panel([(0.,0.,TOP),(*a,edge),(*b,edge)],"curtain")
                p.girder(a,b,TILES+.041,edge+.018,.166,"rail")
                p.tube((0.,0.,TOP-.039),(*a,edge-.039),.058,"iron",10)
                f.tube((0.,0.,TOP+.004),(*a,edge+.004),.031,"rail",8)
                for j in (1,2):
                    k=M*j/3
                    f.tube(xyz(-k,k,-.021),xyz(k,k,-.021),.027,"rail",8)
                for j in range(-2,3):
                    k=M*j/3
                    f.tube(xyz(k,abs(k),-.019),xyz(k,M,-.019),.023,"iron",8)
                    f.tube(xyz(k,abs(k),.006),xyz(k,M,.006),.012,"rail",6)


def well(c):
    area=cross()
    decks(c,area)
    ceiling(c,area)
    lantern(c)
