"""B and D rings. Public passages from both sides of the east-west lane."""
import shapely as sh
from contour import extrude
from two_frame import (part,FRONT,LEFT,INNER_N,INNER_S,BACK,COURT_N,COURT_S,
                       PATH_X,PATH_W,WELL_X,FLOORS,E,ROOF)
from two_skin import ribbon,initials


def court(p,q,gate,end,mouth,far):
    sign=1 if end>gate else -1
    left,right=WELL_X
    a=PATH_X-PATH_W/2
    b=PATH_X+PATH_W/2
    x=E+.13
    shape=sh.box(LEFT,gate,x,end).difference(sh.box(left,mouth,right,far))
    slot=sh.box(a,gate-sign,b,mouth+sign)
    extrude(p,'shell',shape.difference(slot),-.13,FLOORS[1])
    extrude(p,'inside',shape,FLOORS[1],FLOORS[-1]-.284)
    extrude(p,'tar',shape,FLOORS[-1]-.289,FLOORS[-1]+.027)
    # Build in a positive local depth, then reverse the front for B.
    def skin(a,b,**kw):
        ribbon(p,*( (a,b) if sign>0 else (b,a) ),**kw)
    skin((x,end),(LEFT,end))
    skin((LEFT,end),(LEFT,gate))
    skin((x,gate),(x,end))
    skin((left,far),(right,far),inner=True)
    skin((left,mouth),(left,far),inner=True)
    skin((right,far),(right,mouth),inner=True)
    skin((LEFT,gate),(x,gate),first=1)
    skin((right,mouth),(left,mouth),first=1,inner=True)
    skin((LEFT,gate),(a,gate),end=1,cap=False)
    skin((b,gate),(x,gate),end=1,cap=False)
    skin((right,mouth),(b,mouth),end=1,inner=True,cap=False)
    skin((a,mouth),(left,mouth),end=1,inner=True,cap=False)
    p.slab('alum',a,gate,b,mouth,3.98,FLOORS[1]+.083)
    for pos in (a,b):
        p.wall('mist',(pos,gate),(pos,mouth),.012,4.144,.203)
        p.wall('base',(pos,gate),(pos,mouth),.012,.36,.324)
    for t in (gate,mouth):
        p.box('two_silver',PATH_X,t,4.344,PATH_W+.418,.422,.777)
    for j in range(5):
        y=gate+(mouth-gate)*(j+.5)/5
        for h in (-1.,1.):
            p.box('light',PATH_X+h*1.365,y,3.954,.146,2.781,.132)
            p.box('two_slate',PATH_X+h*(PATH_W/2-.138),y,2.049,.24,.452,3.868)
    q.slab('walk',PATH_X-2.492,gate-sign*.544,PATH_X+2.492,mouth+sign*.537,-.144,.029)
    q.slab('step',left-.07,mouth-sign*.179,right+.074,far+sign*.066,-.126,.027)
    if sign>0:
        initials(p,'D',LEFT+2.326,end+.836,22.424,1)


def build(s,q,park):
    for i,(name,gate,end,hole) in enumerate([('D',INNER_N,FRONT,COURT_N[::-1]),
                                            ('B',INNER_S,BACK,COURT_S)]):
        p=part(s,'two_'+name.lower(),name+' 栋及穿廊')
        court(p,q,gate,end,*hole)
        y=sum(hole)/2
        for j,x in enumerate((95.812,118.733)):
            q.cylinder('base',x,y,.017,.366,3.57,27)
            q.cylinder('lawn',x,y,.347,.406,3.289,27)
            park.local(q,'tree',x,y,.387,.515*j+.062*i,k=.871)
            for k in range(4):
                park.local(q,'shrub',x+(k-1.5)*1.074,y+1.871,.393,.454*k,k=.81,conf=2+j)
