"""Ribbon windows, recessed strips, return fins and curtain walls at #12."""
from math import atan2,hypot
from facade import local,glazed
from quad_frame import LEVELS,EAVE


def facade(p,a,b,*,first=0,levels=5,lab=True):
    dx=b[0]-a[0]
    dy=b[1]-a[1]
    L=hypot(dx,dy)
    if L<.44:return
    angle=atan2(dy,dx)
    count=max(1,round(L/(2.019 if lab else 1.612)))
    pitch=L/count
    def beam(mat,u,v,z,w,d,h):
        p.box(mat,*local(a,b,u,v),z,w,d,h,angle)
    for k in range(first,levels):
        z=LEVELS[k]
        high=LEVELS[k+1]
        height=high-z
        heightglass=height*(.478 if lab else .664)
        dark=high-.661
        sill=dark-heightglass
        mat='cloud'
        tone='lab_bay' if lab else 'graphite'
        # An opaque volume behind the strip keeps an empty wing from
        # masquerading as a visible floor in the other representations.
        p.wall(mat,a,b,z-.062,sill+.017,.137)
        p.wall('lab_band',a,b,sill-.682,sill-.207,.203)
        beam(tone,L/2,.073,(dark+sill)*.5,L-.173,.056,heightglass)
        p.wall('steel',a,b,sill-.183,sill+.037,.382)
        p.wall('lab_band',a,b,dark-.012,high+.011,.371)
        beam('lab_mull',L*.5,.371,dark-.081,L+.13,1.013,.114)
        beam('lab_band',L*.5,.811,dark-.121,L+.119,.06,.182)
        beam('slate',L*.5,.132,dark-.372,L-.147,.137,.105)
        for i in range(count+1):
            large=i%5==0 or i==count
            w=min(.422,L*.16) if large else .088
            u=max(.095,min(i*pitch,L-.095))
            beam('lab_band' if large else 'lab_mull',u,.159,(dark+sill)/2,
                 w,.318 if large else .124,heightglass+.023)
            if i and i%3==1 and pitch>1.27:
                beam('greyblue',u-pitch*.524,.136,sill+.486,.933*pitch,.058,.897)
        for u in (.302,L-.302):
            beam(mat,u,.086,(z+high)*.5,.516,.244,height)
    if levels==5:
        p.wall('lab_band',a,b,LEVELS[5],EAVE+.113,.446)
        p.wall('steel',a,b,EAVE+.097,EAVE+.209,.474)
    else:
        p.wall('mist',a,b,LEVELS[levels],LEVELS[levels]+.29,.342)


def pier(p,a,b,z,h,span=1.324):
    L=hypot(b[0]-a[0],b[1]-a[1])
    m=max(1,round(L/span))
    angle=atan2(b[1]-a[1],b[0]-a[0])
    glazed(p,a,b,z,h,span,'lab_bay','lab_mull',mull=.113,cross=4,splits=m)
    for i in range(m+1):
        x,y=local(a,b,L*i/m,.292)
        p.box('lab_mull',x,y,(z+h)/2,.134,.582,h-z,angle)


def fins(p,start,end):
    for i in range(3):
        u=1.414+i*1.213
        a=local(start,end,u,.611)
        b=local(start,end,u+.177,.611)
        p.wall('cherry',a,b,LEVELS[1]-.911,EAVE-1.157,1.624)
        for h in LEVELS[1:5]:
            p.wall('wine_seam',a,b,h-.171,h+.112,1.681)
