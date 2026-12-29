"""South end of the west-campus lawn and small level transitions. V125."""
from math import atan2,pi,cos,sin
from library_frame import CENTER
from library import part


def flag(m,x,y,h):
    """Single, gently folded cloth with star positions in a 30 by 20 grid."""
    def at(u,v,offset=0.):
        return (x-.115-.103*u, y+.23*sin(.355*u)*(1.-.016*v)+offset,
                h-.103*v-.054*(1.-cos(.316*u))-.0071*u)
    for j in range(60):
        u=j*.5
        m.poly('scarlet',[at(u,0.),at(u,20.),at(u+.5,20.),at(u+.5,0.)])
    for u,v in [(5.,5.),(10.,2.),(12.,4.),(12.,7.),(10.,9.)]:
        r=3. if u==5. else 1.
        a=-pi/2 if r==3. else atan2(5.-v,5.-u)
        for d in (-.012,.012):
            def ray(i):
                t=a+i*pi/5
                R=r*(.381966 if i%2 else 1.)
                return at(u+R*cos(t),v+R*sin(t),d)
            for j in range(10):
                tri=[at(u,v,d),ray(j),ray(j+1)]
                m.poly('yellow',tri if d<0 else tri[::-1])


def south_plaza(s):
    p=s.site('10_places','poles','中轴礼仪广场 | 单杆与石阶',*CENTER)
    x,y=1.91,-185.11
    for i in range(3):
        p.slab('step',x-8.376+.413*i,y-5.45+.413*i,
               x+8.376-.413*i,y+1.243-.413*i,-.093,.161+.151*i)
    p.cylinder('steel',x,y,.463,.748,.47,16)
    p.cylinder('anodized',x,y,.748,1.048,.286,16)
    p.tube('pearl',(x,y,.948),(x,y,13.917),.117,.068,16)
    p.cylinder('brass',x,y,13.89,14.1,.125,12)
    flag(p,x,y,13.727)
    # Approach to the street. Cross the lawn at the existing pavement,
    # with a lip immediately south of the civic plaza.
    g=part(s,'library_seams','草坪与两侧人行衔接')
    for k in (-1,1):
        for X in (0.,39.686):
            if not X and k<0:continue
            a,b=X*k-2.71,X*k+2.71
            g.slab('walk',a,-57.81,b,-48.201,-.116,.051)
            for i in range(6):
                v=-55.104+i*.834
                g.slab('line',a+.56,v-.181,b-.56,v+.181,.044,.057)
            # Vehicle approaches from both directions are gently sloped.
            for u,d in [(a,-1),(b,1)]:
                t=u+d*1.75
                g.inclined('slate',[(u,-55.481),(t,-55.481),(t,-50.392),(u,-50.392)],
                           (.051,-.034,-.034,.051),.17)
        for y in (-110.432,-119.906):
            v=-112.693 if y>-115 else -117.949
            g.inclined('stone',[(k*20.,v),(k*26.,v),(k*26.,y),(k*20.,y)],
                       (.024,.024,-.016,-.016),.124)
    g.inclined('walk',[(-3.61,-87.32),(3.61,-87.32),(3.61,-89.717),(-3.61,-89.717)],
               (.049,.049,-.016,-.016),.128)
