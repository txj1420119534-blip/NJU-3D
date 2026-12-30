"""A tensioned hem, side panels and hung net for the two west goal mouths."""
from math import pi,sin
from stand_frame import FIELD
from goal_frame import LINE,X,Y,Z,DEPTH,BASE,POLE,height

ACROSS=68
DEEP=16
HIGH=19


def roof(x,t):
    # Give the roof webbing a little more slack along the side stays.
    drop=4*t*(1-t)*(.127+.064*(x/X)**2)
    return x,LINE+t*DEPTH,Z*(1-t)+height(x)*t-drop


def back(x,t):
    wave=sin(pi*t)
    h=height(x)
    return x,Y+.226*wave*(1.-(x/X)**2),h*(1-t)+BASE*t


def side(s,u,t):
    x,d,h=roof(s*X,u)
    return x+s*.106*sin(pi*u)*sin(pi*t),d,h*(1-t)+BASE*t


def one(s,sign):
    key='s' if sign<0 else 'n'
    p=s.site('06_sport','west_net_'+key,'西运动场 | '+('南' if sign<0 else '北')+'球网',*FIELD,tags=(32,))
    def coords(a):
        x,d,z=a
        return x,sign*d,z
    def line(row,g=.00545,mat='line'):
        pts=[coords(a) for a in row]
        for a,b in zip(pts,pts[1:]):
            p.beam(mat,a,b,g)
    def series(n,k=1):
        return [i/n for i in range(0,n,k)]+[1.]
    # Emit the rear hem first, with its own material for dimensional checks.
    line([back(X*(2*u-1),0.) for u in series(ACROSS)],.012,'net_hem')
    for u in series(ACROSS):
        x=(2*u-1)*X
        line([roof(x,v) for v in series(DEEP,2)])
        line([back(x,t) for t in series(HIGH,3)])
    for v in series(DEEP)[1:-1]:
        line([roof(X*(2*u-1),v) for u in series(ACROSS,4)])
    for t in series(HIGH)[1:]:
        line([back(X*(2*u-1),t) for u in series(ACROSS,4)],.00545 if t<1 else .019)
    for k in (-1.,1.):
        for u in series(DEEP)[1:-1]:
            line([side(k,u,t) for t in series(HIGH,3)])
        for t in series(HIGH)[1:]:
            line([side(k,u,t) for u in series(DEEP,2)],.0054 if t<1 else .018)
        p.cylinder('two_joint',k*POLE,sign*Y,-.042,2.594,.042,10)
        p.cylinder('cherry',k*POLE,sign*Y,2.586,2.648,.044,10)
        line([(k*X,Y,height(k*X)),(k*POLE,Y,2.561)],.0138,'steel')
        p.box('lane_blue',k*(POLE+.011),sign*Y,.059,.295,.336,.159)
        p.box('iron',k*(POLE+.011),sign*Y,.136,.17,.185,.05)
