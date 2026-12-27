"""Screen walls and the roofline facing the old plum orchard."""
from math import cos, sin
import numpy as np
import shapely as sh

from architecture import WALL, BASALT, ASHTRIM, flush_board
from mesh import Mesh, flat, script
from tiles import ROOF, EDGE, CAP, LIME, panel, stack, path, crest, ridge_end


def canopies(g):
    """Dark shallow roof over the projecting south gallery, three stepped ridges."""
    def run(f, w, d, h, rise, pitch, lift, shoulder=0.):
        def surface(u, v):
            x = 2.*u-1.
            curve = (np.abs(x)**11)*(1.-v)**2
            return stack(x*(w*.5-shoulder*v), d*v-.92-.12*curve, h+rise*v**1.42+lift*curve)
        panel(f, surface, w, d, pitch=pitch)
        ridge = surface(np.linspace(0,1,31),1.)+(0.,0.,.097)
        crest(f, ridge, .119)
        for i in (-1,1):
            end = int(i>0)
            p = surface(end,np.linspace(1,0,13))
            crest(f, p+(0.,0.,.045), .087)
            ridge_end(f, ridge[-1 if i>0 else 0], i, 0.)
        f.box(BASALT, 0., d/2-.93, h-.364, w-.9, d, .229)
        f.box(EDGE, 0., d-.965, h-.031, w-shoulder*2., .087, rise)
    run(g, 26.454, 2.358, 14.147, 1.171, .218, .784, .361)
    f = Mesh((0.,.978,0.))
    run(f, 21.227, 1.993, 15.177, .858, .233, .553, .394)
    g.merge(f)
    f = Mesh((0.,-.518,0.))
    run(f, 8.258, 2.168, 14.735, .852, .209, .471, .304)
    g.merge(f)
    f = Mesh((12.612,9.59,90.))
    run(f, 19.447, 2.249, 14.148, 1.164, .213, .759, .208)
    g.merge(f)


def relief(g, z):
    """Original low-relief mountains, trees and a lakeside tower, kept in stone."""
    g.box('stone_9a9896', 0., -.253, z, 4.821, .076, 1.46)
    rng = np.random.default_rng(785)
    for j in range(4):
        X = np.linspace(-2.35, 2.35, 63)
        y = -.292-j*.013
        Z = z+.93-j*.122+.127*np.sin(3.1*X+2*j)+rng.normal(.0,.058,len(X))
        if j>1:
            Z -= .296*np.exp(-1.63*(X-.58)**2)
        for i in range(len(X)-1):
            vertices = [(X[i],y,z+.055),(X[i+1],y,z+.055),
                        (X[i+1],y,Z[i+1]),(X[i],y,Z[i])]
            g.patch('stone_a4a09e' if j%2 else 'stone_878786', vertices)
        path(g, 'stone_aca9a2', [(x,y,h) for x,h in zip(X,Z)],.012,4)
    for k in range(4):
        y = -.349
        h = z+.572+k*.113
        g.box('stone_969390', -.921, y, h, .214-k*.015, .059, .105)
        g.box(BASALT, -.921, y, h+.091, .318-.024*k, .072, .056, taper=(.684,.826))
    for k in range(16):
        x = rng.uniform(-2.271,2.12)
        h = z+.142+.434*rng.random()
        for u in [-1.,.0,1.]:
            p = (x,-.349,h)
            q = (x+.068*u,-.35,h+.118+.032*rng.random())
            g.bar(BASALT,p,q,.014)
            g.sphere('stone_9b9b98', q,(.041,.018,.058),6,4)


def screen(g, data=None, *, forecourt=True):
    """Freestanding fretted screen facing the lecture block and its west companion."""
    for x,w,h in [(0.,7.491,3.362),(-4.95,2.415,2.805),(4.95,2.415,2.805)]:
        g.box(WALL,x,0.,-.984,w,.439,h+.984)
        g.box(ASHTRIM,x,0.,-.117,w+.072,.526,.339)
        g.box(BASALT,x,0.,h-.298,w+.071,.487,.304)
        g.box(EDGE,x,0.,h-.034,w+.164,.612,.107)
        g.box(ROOF,x,0.,h+.067,w+.252,.808,.126)
        n = round(w/.193)
        for j in range(n+1):
            u = x+w*(j/n-.5)
            g.tube(CAP,(u,-.472,h+.191),(u,.472,h+.191),.088,n=7)
            g.tube(EDGE,(u,-.475,h+.191),(u,-.463,h+.191),.058,n=6)
        g.box(EDGE,x,0.,h+.238,w+.244,.261,.115)
        g.box(ROOF,x,0.,h+.482,w+.263,.217,.063)
        for j in range(n):
            u = x+w*((j+.5)/n-.5)
            for sign in (-1.,1.):
                g.bar(EDGE,(u-.091,sign*.023,h+.311),(u+.091,sign*.023,h+.493),.038)
                g.bar(EDGE,(u+.091,sign*.023,h+.311),(u-.091,sign*.023,h+.493),.038)
        for sign in (-1.,1.):
            ridge_end(g,(x+sign*w/2,0.,h+.357),sign,.0)
    for y in [-.237,.237]:
        g.box(ASHTRIM,0.,y,.978,5.198,.071,1.726)
        for sign in (-1.,1.):
            g.box('stone_acbdb0',sign*3.064,y,.793,.683,.049,1.909)
            g.box(BASALT,0.,y,.962+1.694*(sign+1)/2,5.15,.128,.072)
    if forecourt:
        relief(g,1.108)
        flush_board(g, data if data and 'forecourt' in data else None, 'forecourt',
                    1.113,.344,0.,-.309,3.012,.0,'leaf_gold',BASALT,EDGE)
    else:
        g.box('stone_7e9990',0.,-.292,1.082,4.934,.063,1.499)


def standing_stone(g, data):
    """Pitted limestone behind Xiaofeihong. The large opening is cut through."""
    shape = sh.Polygon([
        (-.71,.0),(-.832,.481),(-.952,.726),(-.923,1.004),(-.721,1.126),
        (-.86,1.261),(-.712,1.664),(-.826,1.799),(-.586,1.925),(-.047,1.937),
        (.302,2.219),(.523,2.223),(.458,2.124),(.841,2.096),(.963,1.963),
        (.508,1.723),(.738,1.57),(.783,1.128),(.628,.826),(.621,.566),(.769,.0)],
        holes=[[(.24,.951),(.321,1.207),(.247,1.346),(.432,1.477),(.452,1.31),
                (.596,1.139),(.418,1.123),(.37,.927)],
               [(-.346,1.618),(-.211,1.679),(-.087,1.591),(-.176,1.531)]])
    v,f = flat(shape)
    face = np.column_stack([v[:,0],np.zeros(len(v)),v[:,1]])
    g.batch('stone_c6b39e',face,f)
    g.batch('stone_ac927d',face+(0.,.47,0.),f[:,::-1])
    for ring in [shape.exterior,*shape.interiors]:
        pts = list(ring.coords)
        for i,((x,z),(u,w)) in enumerate(zip(pts,pts[1:])):
            g.patch('stone_ab9483',[(x,0.,z),(x,.47,z),(u,.47,w),(u,0.,w)])
            if z>.2 and i%3==0:
                g.sphere('stone_bda995',(x,.113,z),(.194,.135,.092),9,4)
    if data and 'stele' in data:
        script(g,data,'stele',0,(-.131,-.009,.187),.68,.011,mat=BASALT)


def garden_walls(g, p, data):
    f = Mesh((-30.011,-93.635,90.),p.z(-30.011,-93.635))
    screen(f,forecourt=False)
    g.merge(f)
    f = Mesh((-10.413,-75.964,179.82),p.z(-10.413,-75.964))
    screen(f,data)
    g.merge(f)
    f = Mesh((-19.837,15.015,39.16),p.z(-19.837,15.015)+.761)
    standing_stone(f,data)
    scree(f)
    g.merge(f)
    f = Mesh((-10.848,-66.621,-.228),p.entry)
    canopies(f)
    g.merge(f)


def scree(g):
    """Horizontal beds below and beside the carved face."""
    rng = np.random.default_rng(5294)
    for x,y,height,width in [(-1.733,.697,2.15,1.91),(-.861,.421,1.421,1.226),
                              (1.246,.564,1.722,1.533),(2.371,.951,1.417,2.198),
                              (-.017,-.132,.878,1.475),(-.987,-.319,.655,1.111)]:
        for j in range(5):
            a = rng.uniform(-.126,.117)
            row = np.arange(13)*np.pi*2/13+a
            r = width*rng.uniform(.392,.632)
            pts = []
            for k in range(3):
                for t in row:
                    fac = (1.-.145*abs(k-1))*r*rng.uniform(.734,1.229)
                    pts.append((x+fac*cos(t), y+.711*fac*sin(t),
                                height*(j+.649*k+rng.uniform(-.104,.139))*.2-.796))
            faces = [(u,v,v+13,u+13) for u in range(26) for v in [(u+1)%13+(u//13)*13]]
            faces.extend([list(range(12,-1,-1)),list(range(26,39))])
            g.poly(['stone_b19e89','stone_ab9688','stone_b8a796'][j%3],pts,faces)
