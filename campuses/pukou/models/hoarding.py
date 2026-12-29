"""Temporary teaching facade protection seen in the 30 October 2026 photo.

A separate, normally hidden layer, excluded from exchange and walked paths.
Unknown extent beyond the photograph is a display assumption. Transient
banners, event furnishings, and people are intentionally omitted.
"""
from math import radians,tan
import numpy as np

import plaza as s
from forms import Part

NAME="WorksOct"
FILE="works-20261030.npz"
SOURCE="https://pkgwh.nju.edu.cn/ef/81/c64790a847745/page.htm"


def views(c):
    # Fractions and focal length are derived from the steps only.
    # Fit to a 829 x 520 reduction. The exported render is 16:9.
    eye=s.world(0.,-19.85,1.31)
    look=s.world(0.,-1.23,1.31+18.62*tan(radians(2.4)))
    for k,title in ((NAME,"教学楼 · 2026-10-30 防护网示意"),("WorksOpen","教学楼 · 同机位隐藏施工层")):
        c.camera(k,title,eye,look,36.*545.17/829.)
    return dict(file=FILE,view=NAME,source=SOURCE,comparison="WorksOpen",observed="2026-10-30")


def build(root):
    # Vertical screen carried by scaffold standards. Z on the deck is
    # inferred from the lower free edge and visible protection at the sides.
    p=Part("works","screen",0)
    with p.at(s.X,s.Y,s.Z,s.ANGLE):
        y=-1.23
        z=3.218
        w,d=1.214,.884
        count=15
        x0=-count*w*.5
        for i in range(-7,8):
            a,b=(i-.5)*w,(i+.5)*w
            p.block(a,b,y,y+.036,z,z+13*d,"site_mesh")
            for u in (a,b):
                if u==b and i!=7:continue
                floor=s.DECK
                if u<-s.HALF:floor=s.MID
                elif u>s.HALF:floor=s.GROUND
                p.cyl(u,y-.033,floor,.035,z+13*d-floor+.069,"blue",7)
                p.cyl(u,y+.693,floor,.034,z+13*d-floor,"rail",7)
                p.box(u,y+.683,floor+.039,.23,.31,.078,"iron")
                for j in range(7):
                    p.tube((u,y-.036,z+j*2*d),(u,y+.766,z+j*2*d),.021,"rail",6)
            for j in range(13):
                h=z+j*d
                u,v=(a,b) if (i+j)%2==0 else (b,a)
                p.tube((u,y-.047,h),(v,y-.047,h+d),.023,"blue",6)
            p.box((a+b)/2,y+.296,z-.06,w,.667,.082,"rail")
        for j in range(14):
            p.box(0.,y-.031,z+j*d,-2*x0+.063,.064,.043,"blue")
        for u in (-6.721,-3.716,3.618,6.672):
            p.tube((u,y+.132,s.DECK+.053),(u,y+.132,z),.043,"metal",8)
        for u in (-6.92,.86,6.293):
            p.box(u,y-.092,z+.584,.394,.059,.477,"pearl")
            p.box(u,y-.141,z+.693,.321,.052,.106,"red")
        # The small plaque desk at the north side of the top landing.
        with p.at(5.93,-6.116,s.DECK):
            p.box(0.,0.,.05,1.213,.713,.1,"gold")
            p.box(0.,0.,.421,.772,.437,.728,"cool_tile")
            p.box(0.,0.,.833,1.31,.748,.119,"brass")
    with (root/FILE).open("xb") as f:
        np.savez_compressed(f,v=np.asarray(p.vertices,dtype="<f4"),
                            f=np.asarray(p.faces,dtype="<i4"),m=np.asarray(p.materials,dtype="<u2"))
