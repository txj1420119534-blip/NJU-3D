"""紫园 56. Stepped plaster and tiled walls inferred from V124.

Actual openings, inner returns and heads. The unobserved faces, garden
inscription and all latticework are independent, replaceable designs.
"""
from math import cos,sin,pi,hypot
import numpy as np
import shapely as sh
from contour import extrude
from geometry import GRID
from signs import relief
from violet_frame import XW,Z,DOOR,ORIGIN


def part(s,key,title):
    return s.part('10_places',key,'紫园 | '+title,base=(*ORIGIN,0.),theta=GRID,tags=(56,))


def wall(p,a,b,h,*,port=0.,windows=(),hatch=False,moon=False,wide=.468):
    """Work in a vertical local plane. Reverse neither the rings nor
    the caps when the section changes direction."""
    u,v=np.subtract(b,a)
    length=hypot(u,v)
    e,f=u/length,v/length
    def place(x,z,w):
        return a[0]+e*x+f*w,a[1]+f*x-e*w,z
    body=sh.box(-.053,-.186,length+.053,h-.137)
    holes=[]
    mid=length*.5
    if moon:
        opening=sh.Point(mid,1.373).buffer(1.921,quad_segs=20)
        holes.append(opening)
        outer=opening.buffer(.155)
        frame=outer.difference(opening).intersection(sh.box(0.,Z,length,h-.283))
        extrude(p,'grey_tile',frame,-wide*.5-.065,wide*.5+.065,place=place)
    if port:
        hole=sh.box(mid-port,-.237,mid+port,3.935)
        holes.append(hole)
        border=hole.buffer(.202,join_style='mitre').difference(hole)
        extrude(p,'grey_tile',border.intersection(body),-.31,.31,place=place)
    for axis,r in windows:
        z=1.913 if hatch else 1.688
        poly=sh.Point(axis,z).buffer(r,quad_segs=2 if hatch else 10)
        holes.append(poly)
        extrude(p,'base',poly.buffer(.151,join_style='mitre').difference(poly),
                -wide*.5-.036,wide*.5+.036,place=place)
        # Lattice struts follow the actual boundaries, with a small
        # embedded end. Preserve a clear circular centre in every opening.
        for i in range(10):
            t=i*pi/5.
            def at(radius,turn=0.):
                return place(axis+radius*cos(t+turn),z+radius*sin(t+turn),0.)
            p.beam('coalbrick',at(r*.366),at(r+.029),.044,.049)
            p.beam('coalbrick',at(r*.366),at(r*.366,pi/5),.061,.063)
            p.beam('walnut',at(r*.744),at(r*.744,pi/5),.051,.051)
    solid=body.difference(sh.union_all(holes))
    extrude(p,'cloud',solid,-wide*.5,wide*.5,place=place)
    base=solid.intersection(sh.box(-.061,-.13,length+.061,.437))
    extrude(p,'grey_tile',base,-wide*.5-.051,wide*.5+.051,place=place)
    # Two shallow tile planes meet above a projecting drip course.
    for k in (-1,1):
        def q(x,w,z):return place(x,z,k*w)
        u=wide*.5+.136
        p.beam('slate',q(-.071,u-.113,h-.264),q(length+.071,u-.113,h-.264),.131,.097)
        p.beam('coalbrick',q(-.074,u-.085,h-.211),q(length+.074,u-.085,h-.211),.156,.071)
        t=[q(-.071,.0,h-.014),q(length+.071,.0,h-.014),
           q(length+.071,u,h-.154),q(-.071,u,h-.154)]
        p.inclined('tile',[pt[:2] for pt in t],[pt[2] for pt in t],.078)
        # Cover tiles at a regular spacing on the accessible faces.
        for j in np.linspace(0.,length,max(2,int(length/.223)),endpoint=False):
            p.tube('roof',q(j,0.,h-.016),q(j,u+.034,h-.141),.047,.066,6,False)
    p.beam('slate',place(-.087,h-.024,0.),place(length+.087,h-.024,0.),.177,.083)


def curved(p,path,h):
    from terrain import chaikin
    q=chaikin(path,3)
    for a,b in zip(q,q[1:]):wall(p,a,b,h,wide=.389)


def boundary(s):
    p=part(s,'violet','西墙、漏窗和门额')
    south,north=DOOR-6.203,DOOR+6.203
    wall(p,(XW,-.71),(XW,south),3.09,windows=[(2.467,.714),(5.663,.714)])
    wall(p,(XW,south),(XW,north),6.176,port=3.167,wide=.533)
    # Level threshold with an exposed outer corner at the door foot.
    p.box('slate',XW,DOOR,Z-.041,.62,6.334,.09)
    wall(p,(XW,north),(XW,29.347),2.966,windows=[(7.424,.681)],hatch=True)
    wall(p,(XW,29.347),(XW,38.61),4.237,windows=[(4.827,.917)])
    wall(p,(XW,38.61),(XW,42.42),3.342,windows=[(1.984,.621)],hatch=True)
    p.box('slate',XW-.306,DOOR,4.842,.139,2.417,.804)
    p.box('charcoal',XW-.39,DOOR,4.842,.049,2.246,.698)
    k=len(p.xyz)//3
    relief(p,'ivory','violet',.449,.0,.0,.059,1.19,.914,source='garden-signs.json')
    t=np.frombuffer(p.xyz,dtype='<f4').reshape(-1,3)[k:]
    t[:,:2]*=-1.
    t+=[XW,DOOR,4.842]
    p=part(s,'violet_screen','曲墙、月洞和北墙')
    curved(p,[(XW,42.42),(-59.17,42.977),(-56.413,45.073),(-55.473,49.34),
              (-57.331,52.049),(-54.874,53.117)],3.314)
    wall(p,(-54.874,53.117),(-42.124,56.945),3.343,windows=[(4.568,.812),(9.16,.812)])
    wall(p,(-42.124,56.945),(-31.934,60.127),4.241)
    wall(p,(-31.934,60.127),(-10.294,68.179),3.46,windows=[(12.621,.75),(17.641,.75)])
    curved(p,[(-10.294,68.179),(-6.907,69.52),(-1.357,71.452),(4.653,70.217),
              (8.629,68.751),(11.04,63.684),(11.347,57.16),(8.943,53.837),
              (3.423,53.093)],3.347)
    wall(p,(3.423,53.093),(-10.714,51.819),3.492,windows=[(6.24,.821),(9.624,.821)])
    wall(p,(-10.714,51.819),(-13.46,47.836),3.037)
    wall(p,(-13.46,47.836),(-13.46,40.12),4.127,moon=True)
    wall(p,(-13.46,40.12),(-11.723,33.717),3.342,windows=[(3.783,.761)])
    wall(p,(-11.723,33.717),(-10.804,23.894),3.879,windows=[(2.739,.627),(6.648,.75)])
    wall(p,(-10.804,23.894),(-28.54,23.894),3.461)
    wall(p,(-28.54,23.894),(-28.54,15.36),3.743)
    wall(p,(-28.54,15.36),(-41.57,15.36),3.149,windows=[(2.31,.821),(9.836,.712)])
    wall(p,(-41.57,15.36),(-41.57,-.71),3.622,windows=[(7.147,.786)])
    wall(p,(-41.57,-.71),(XW,-.71),3.148)
    # A second stepped wall separates the rockery from the pavilion.
    wall(p,(-18.03,55.41),(-7.187,58.197),3.34)
    wall(p,(-7.187,58.197),(4.354,59.142),4.374)
    wall(p,(4.354,59.142),(9.98,59.693),4.386)
    wall(p,(-40.663,41.541),(-41.476,47.663),3.447,moon=True)
    wall(p,(-41.476,47.663),(-38.386,54.394),3.317,windows=[(3.523,.637)])
    wall(p,(-38.386,54.394),(-34.81,59.271),3.91)
