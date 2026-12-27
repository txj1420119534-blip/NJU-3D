"""Observatory, weather station and the pavilion on Meiling.

Based on ADINJU project 92 and 93 (two sides each), and campus photo 66.
Roof equipment is a visual study. No scientific instrument specs are implied.
"""
from math import atan2, ceil, cos, degrees, pi, sin, tau
from pathlib import Path
import random
import sys

import numpy as np
from scipy.spatial import ConvexHull
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ground import Site, parser, rect
from jingwen import curtain, wall_frame
from mesh import Mesh, lines, vector


def railing(m, points, z, h=1.32, n=5):
    for a, b in zip(points, points[1:]):
        w = np.linalg.norm(b-a)
        if w < .04:
            continue
        for pt in np.linspace(a,b, max(1,ceil(w/1.48)), endpoint=False):
            m.tube('alum', (*pt,z), (*pt,z+h), .034)
        for t in np.linspace(.246, h, n):
            m.tube('alum', (*a,z+t), (*b,z+t), .037 if t==h else .017, n=6)
    m.tube('alum', (*points[-1],z), (*points[-1],z+h), .034)


def geodesic(m, centre, radius, cut, freq, relief=False):
    """Subdivide the 20 faces of an icosahedron, trim on the drum plane."""
    x,y,z = centre
    seed = [(0,0,1),(0,0,-1)]
    for i in range(10):
        u = i*pi/5
        seed.append((.894427*cos(u),.894427*sin(u),.447214*(-1)**i))
    seed = np.array(seed)
    rng = random.Random(721)
    for face in ConvexHull(seed).simplices:
        a, b, c = seed[face]
        if np.dot(a,np.cross(b-a,c-a)) < 0:
            b,c = c,b

        def vertex(i,j):
            return centre+radius*vector(a*(freq-i-j)+b*i+c*j)

        def facet(p,q,r):
            points = [p,q,r]
            if max(k[2] for k in points) <= cut:
                return
            path = []
            for u,v in zip(points,[q,r,p]):
                if u[2] >= cut:
                    path.append(u)
                if (u[2]<cut) != (v[2]<cut):
                    path.append(u+(v-u)*(cut-u[2])/(v[2]-u[2]))
            if len(path)<3:
                return
            values = ['stone_adafaf','stone_a2a5a5','stone_adafaf','stone_a8abab','stone_989c9e'] if not relief else ['post','ice','alum']
            tone = rng.choice(values)
            if not relief:
                m.poly(tone,path)
            else:
                mid = np.mean(path,axis=0)
                tip = mid+vector(mid-centre)*.113
                for u,v in zip(path,path[1:]+path[:1]):
                    m.poly(tone,[u,v,tip])
            for u,v in zip(path,path[1:]+path[:1]):
                if tuple(u)<tuple(v) and np.linalg.norm(v-u)>.012:
                    m.tube('cool' if relief else 'steel',u,v,.011,n=4)
        for i in range(freq):
            for j in range(freq-i):
                p,q,r = vertex(i,j),vertex(i+1,j),vertex(i,j+1)
                facet(p,q,r)
                if i+j+2<=freq:
                    facet(q,vertex(i+1,j+1),r)


def optical(m, x, y, z):
    """Rotating slit cover with three arched steel guide ribs."""
    dome = Mesh((x,y,13.1),z)
    def sph(t, h, r):
        return (r*sin(t),r*cos(t)*cos(h),r*cos(t)*sin(h))
    r = 3.44
    for lo,hi,R,mat in [(0.,.52,r,'ivory'),(.52,1.95,r+.156,'post'),(1.95,pi,r,'ivory')]:
        t0 = np.linspace(-pi/2,pi/2,49)
        h0 = np.linspace(lo,hi,25)
        v = [(0.,0.,0.)]
        for j,t in enumerate(t0):
            for k,h in enumerate(h0):
                v.append(sph(t,h,R))
                if j*k == 0:
                    continue
                a,b = len(v)-1-25,len(v)-1
                if j>1:
                    dome.poly(mat,[v[a-1],v[b-1],v[a]],smooth=True)
                if j<len(t0)-1:
                    dome.poly(mat,[v[a],v[b-1],v[b]],smooth=True)
    for h in (.52,1.95,2.57):
        arc = [sph(t,h,r+.16) for t in np.linspace(-pi/2,pi/2,39)]
        for a,b in zip(arc,arc[1:]):
            dome.bar('frame',a,b,.121,.133)
    for sign in (-1,1):
        dome.tube('alum',(sign*3.33,0.,0.),(sign*3.8,0.,0.),.316,n=24)
    m.merge(dome)


def skyway(site,dst):
    # The southeast edge and entrance face the mapped terrace. The exposed
    # lower storey is on the newly cut northwest ground profile, not at the entry.
    m = Mesh(z=site.level['w188142630'])
    centres = np.float64([(33.85,888.8),(42.59,906.25),(23.44,905.97)])
    tri = sh.Polygon(centres)
    deck = tri.buffer(6.36,quad_segs=24)
    inner = tri.buffer(4.01,quad_segs=20)
    for z in [-3.58,.92,5.13,9.31]:
        m.horizontal('cement', deck, z-.06, z-.41)
        m.horizontal('alum',deck.difference(deck.buffer(-.13)),z,z-.36)
        m.horizontal('slate',deck.buffer(-.13), z,z-.07)
        if z < 0:
            continue
        rail = deck.buffer(-.278).exterior
        if z<9:
            step = rect((43.53,893.84,63.39),0.,-1.,19.77 if z<5 else 12.06,6.27)
            rail = rail.difference(step)
        for portion in lines(rail):
            railing(m,sh.get_coordinates(portion),z,1.31)
    m.horizontal('frame',tri.buffer(1.45),9.28,-4.1)
    for j, (x,y) in enumerate(centres):
        b = 12.67 if not j else 11.47
        m.tube('flint',(x,y,-7.97),(x,y,b),4.,n=48)
        for z in np.arange(-3.4,b,.47):
            m.tube('joint',(x,y,z),(x,y,z+.024),4.018,n=44,caps=False)
        for z in [-3.58,.92,5.13,9.31]:
            if j and z==9.31:
                continue
            for k in range(13):
                t = k*tau/13.+.34
                g = Mesh((x+4*cos(t),y+4*sin(t),degrees(t)+90))
                g.box('room',0.,0.,z+.28,.61,.11,2.32)
                g.box('glass_soft',0.,-.066,z+.36,.445,.042,2.13)
                g.box('steel',0.,-.094,z+1.9,.52,.042,.042)
                m.merge(g)
        m.tube('alum',(x,y,b),(x,y,b+.45),4.16,n=62)
        if j==0:
            m.tube('ivory',(x,y,b+.45),(x,y,b+1.12),3.47,n=44)
            optical(m,x,y,b+1.10)
        else:
            geodesic(m,(x,y,b+2.12),4.42,b+.415,7)
    for j in range(3):
        p,q = centres[j],centres[(j+1)%3]
        g,w = wall_frame(p,q)
        length = w - 7.7
        for z in [-3.58,.92,5.13]:
            projection = 5.79 if (z>.9 and not j) or (z==.92 and j==2) else 3.67
            frame = Mesh((w/2, -projection,0.))
            frame.box('plaster',0.,2.13,z+.013,length+2.71,3.77,.12)
            frame.box('frame',0.,.919,z+3.61,length+.063,1.98,.396)
            frame.box('glass_soft',0.,.121,z+.068,length,.071,3.69)
            frame.box('blind',0.,1.87,z+.21,length,.097,3.51)
            cols = 15 if j==0 else 13
            for i in range(cols+1):
                u = length*(i/cols-.5)
                frame.box('steel',u,0.,z,.192 if i%4==0 else .063,.313,3.991)
                if i<cols:
                    x = u+length/cols*.5
                    if z>4 or j!=0:
                        frame.box('frame',x,-.01,z+3.03,length/cols,.112,.069)
                        frame.box('slate',x,.022,z,length/cols,.09,.96)
                    elif i not in (5,6,7,8,9):
                        frame.box('glass_soft',x,.05,z+.24,length/cols*.95,.07,3.18)
                    else:
                        frame.box('steel',x,.032,z+3.06,length/cols,.15,.087)
                        frame.tube('alum',(x-.26,-.15,z+.79),(x-.26,-.15,z+1.55),.024)
            for sign in (-1,1):
                x = sign*(length/2+.37)
                frame.box('flint',x,1.88,z,.67,4.04,3.98)
                frame.box('steel',x,-.086,z,.7,.18,3.98)
            g.merge(frame)
        g.box('steel',w/2,-.66,9.31,length+2.84,3.43,1.97)
        if j==0:
            for k in range(6):
                g.box('treads',w/2,-9.677+k*.574,-1.,10.84,.583,1+(k+1)*.153)
            g.box('paving_light',w/2,-6.24,.026,10.84,1.77,.89)
            for s in [-1,1]:
                x = w/2+s*6.9
                g.box('flint',x,-7.21,-.48,2.91,2.4,1.4)
                for y in [-6.,-8.23]:
                    railing(g,np.array([(x-1.41,y),(x+1.41,y)]),.92,1.26)
            g.box('flint',w/2,-5.741,-.87,w+8.24,1.19,1.73)
            for u in (w/2+7.82,w/2+5.7):
                g.bar('alum',(u,-13.97,1.16),(u,-8.1,2.06),.073)
                for t in np.linspace(0,1,6):
                    g.tube('alum',(u,-13.97+5.87*t,.92*t),(u,-13.97+5.87*t,1.16+.9*t),.035)
            g.bar('paving',(w/2+6.76,-13.97,-.1),(w/2+6.76,-8.1,.82),2.32,.21)
        m.merge(g)
    x, y = 14.07, 883.07
    m.tube('cement',(x,y,-8.1),(x,y,-.67),2.16,n=28)
    m.tube('joint',(x,y,-.71),(x,y,1.97),5.78,n=50)
    m.tube('alum',(x,y,1.97),(x,y,2.21),5.98,n=58)
    geodesic(m,(x,y,2.22),5.74,2.192,6,True)
    m.horizontal('slate',site.geo['w448907853'],.917,.57)
    for a,b in [(0,1),(3,4)]:
        pts = sh.get_coordinates(site.geo['w448907853'])
        railing(m,pts[[a,b]],.917,1.22)
    result = m.save(dst,'ZuoDijiang_Observatory','Meiling',note='ADINJU 92 · front terrace and lower northwest level')
    print('Observatory',result['triangles'])


def weather(site, dst):
    m = Mesh((-224.52,498.34,46.51),site.level['w187494656'])
    # L-shaped off-white walls, two suspended boxes and a raised corner void.
    m.box('granite',0.,-.28,-4.72,14.38,9.66,9.58)
    m.box('plaster',.384,4.82,3.06,17.46,6.412,5.24)
    m.box('steel',.384,4.82,8.3,17.6,6.51,.168)
    m.box('panel',5.61,.21,-3.98,7.55,16.04,7.07)
    m.box('plaster',-6.26,.27,-3.6,3.44,16.06,6.83)
    m.box('joint',1.13,-3.41,3.15,16.32,4.62,4.16)
    m.box('post',-5.15,-7.62,.13,9.77,2.94,7.36)
    m.box('post',-5.15,-7.12,-4.57,8.35,3.18,4.86)
    curtain(m,(-9.81,6.),(-9.81,-7.3),-1.88,2.69,1.11,'glass_soft')
    m.box('concrete',-9.51,-1.78,-2.13,3.19,6.56,1.04)
    m.box('granite',-8.66,1.49,2.72,4.62,11.43,5.83)
    curtain(m,(-.34,-5.97),(8.92,-5.97),3.3,6.87,1.065,'glass')
    curtain(m,(9.51,-6.73),(9.51,4.56),.32,3.23,1.32,'glass_soft')
    curtain(m,(6.58,8.22),(-2.69,8.22),3.15,7.74,1.46)
    for x in (.28,7.81,9.41):
        m.box('ivory',x,-6.67,2.83,.93,3.33,4.91)
    m.box('ivory',4.97,-7.21,7.41,10.64,1.95,1.48)
    m.box('alum',4.97,-7.21,8.89,10.71,2.017,.08)
    for x in np.arange(-9.81,-.3,.585):
        m.box('concrete',x,-9.104,.14,.022,.018,7.11)
    m.box('slate',-1.19,-9.107,1.07,.61,.23,5.26)
    for x in (-8.07,-6.7,-4.16):
        m.box('glass_dark',x,-8.742,-3.33,.58,.347,2.82)
    m.save(dst,'Chunpu_Weather','Meiling',note='ADINJU 93 · envelope and slope study')


def pavilion(site,dst):
    m = Mesh((-414.69,515.6,16.4),site.level['w914244288'])
    n = 6
    def hexagon(r,z):
        return [(r*cos(i*tau/n),r*sin(i*tau/n),z) for i in range(n)]
    for i in range(3):
        m.tube('stone',(0.,0.,i*.169-.42),(0.,0.,(i+1)*.169),5.59-i*.265,n=n)
    for i,(x,y,_) in enumerate(hexagon(4.32,0.)):
        m.tube('stone',(x,y,.51),(x,y,.91),.36,.301,14)
        m.tube('vermillion',(x,y,.91),(x,y,4.29),.241,.215,n=16)
        for j in range(3):
            m.box('wood',x,y,3.79+j*.15,.47+j*.31,.48,.15,i*60.)
        a,b = hexagon(4.32,3.73)[i-1],(x,y,3.73)
        m.bar('maroon',a,b,.229,.471)
        if i in (1,4):
            continue
        m.bar('wood',(*a[:2],1.),(x,y,1.),.52,.119)
        m.bar('vermillion',(*a[:2],1.63),(x,y,1.63),.118,.131)
        for j in range(13):
            u,v = (np.array(a[:2])*(13-j)+np.array([x,y])*j)/13
            m.tube('maroon',(u,v,.54),(u,v,1.65),.053,n=6)
    for z0,z1,r0,r1 in [(4.28,6.29,5.89,1.53),(5.89,7.94,3.15,.237)]:
        for j in range(6):
            a, b = np.array(hexagon(r0,0.)[j-1]),np.array(hexagon(r0,0.)[j])
            def locate(f,t):
                vec = (a+(b-a)*f)*(1.-t+t*r1/r0)
                vec[2] = z0+(z1-z0)*t**1.42+.66*abs(2*f-1)**3.6*(1-t)**3
                return vec
            prev = None
            for i in range(27):
                f = i/26
                path = [locate(f,t) for t in np.linspace(0,1,9)]
                for k in range(8):
                    m.tube('slate',path[k],path[k+1],.087 if i==0 else .048,n=6)
                    if prev is not None:
                        m.poly('charcoal',[prev[k],path[k],path[k+1],prev[k+1]])
                if prev is not None:
                    m.bar('wood',prev[0],path[0],.123,.19)
                    m.bar('maroon',prev[0]-[0,0,.105],prev[-1]-[0,0,.15],.062)
                prev = path
    m.tube('slate',(0.,0.,7.76),(0.,0.,8.58),.33,.117,12)
    m.sphere('brass_old',(0,0,8.45),(.194,.194,.24))
    m.save(dst,'Chunpu_Pavilion','Meiling',note='six bays on OSM ring, roof form inferred from photo 66')


if __name__=='__main__':
    p = parser(__doc__)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    site=Site(args.vectors,args.library,args.landmarks,args.base)
    for fn in [skyway, weather, pavilion]:
        fn(site,args.output)
