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
            values = ['paint_afbbbd','paint_a3afb0','alum','paint_acb9b9','paint_9facaf'] if not relief else ['post','ice','alum']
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
    r = 3.33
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


def panel_dome(m, centre, r, cut, bays, shutter=False):
    """Pale segmented metal covers in the latest views. One service panel
    is modelled on the north-east cover. Do not confuse the south slit
    enclosure or the older faceted covers with these."""
    x,y,z = centre
    a = np.arcsin((cut-z)/r)
    phi = np.linspace(a,pi/2,25)
    def vertex(t,h,off=0.):
        radius = (r+off)*cos(h)
        return x+radius*cos(t),y+radius*sin(t),z+(r+off)*sin(h)
    for i in range(bays):
        t0,t1 = i*tau/bays,(i+1)*tau/bays
        colour = ('paint_f4f4ec','paint_e9eae7','paint_ebefed','paint_f4f4ec')[i%4]
        for j,(p,q) in enumerate(zip(phi,phi[1:])):
            m.poly(colour,[vertex(t0,p),vertex(t1,p),vertex(t1,q)]+
                   ([vertex(t0,q)] if j<23 else []),smooth=True)
            if j<23:
                m.tube('alum',vertex(t0,p,.008),vertex(t0,q,.008),.014,n=5,caps=False)
            if j in (0,5,14):
                m.tube('alum',vertex(t0,p,.014),vertex(t1,p,.014),.024,n=6,caps=False)
    m.tube('post',(x,y,z+r-.015),(x,y,z+r+.022),.183,n=24)
    if shutter:
        p,q = 1.071,1.59
        for t in (p,q):
            for t0,t1 in zip(phi[:17],phi[1:18]):
                m.bar('alum',vertex(t,t0,.054),vertex(t,t1,.054),.094,.09)
        for j in (1,5,15):
            m.bar('steel',vertex(p,phi[j],.054),vertex(q,phi[j],.054),.069,.092)


def receiving_dish(m):
    base = Mesh((42.43,910.92,156.),8.29)
    base.tube('steel',(0.,0.,0.),(0.,0.,2.01),.107,n=12)
    for sign in (-1.,1.):
        base.bar('alum',(0.,0.,1.29),(sign*.61,.23,.167),.126)
    # A small offset feed and its three struts on the north gallery.
    axis = vector([0.,-.651,.773])
    origin = np.array([0.,0.,1.926])
    def pt(t,r):
        return origin+[r*cos(t),r*axis[2]*sin(t),-r*axis[1]*sin(t)]+axis*(.387*r*r)
    for i in range(32):
        a,b = i*tau/32,(i+1)*tau/32
        base.poly('ivory',[pt(a,0.),pt(a,.21),pt(b,.21)],smooth=True)
        for j in range(1,5):
            u,v = .21*j,.21*(j+1)
            base.poly('ivory',[pt(a,u),pt(a,v),pt(b,v),pt(b,u)],smooth=True)
        base.tube('alum',pt(a,1.05),pt(b,1.05),.027,n=5)
    for t in (0.,pi,pi*1.5):
        base.bar('alum',pt(t,.956),origin+axis*1.12,.035)
    base.tube('alum',origin+axis*.96,origin+axis*1.215,.127,.073,n=12)
    m.merge(base)


def west_room(m):
    # The southwest dome has its own slim column. The covered link and
    # smooth replacement shell are absent from the early architect's images.
    x,y = 14.11,881.34
    m.tube('cement',(x,y,-9.87),(x,y,.143),2.46,n=44)
    m.tube('stone_817772',(x,y,-.741),(x,y,2.16),5.91,n=80)
    m.tube('alum',(x,y,2.16),(x,y,2.41),6.09,n=90)
    m.tube('flint',(x,y,2.41),(x,y,3.19),5.608,n=88)
    m.tube('alum',(x,y,3.19),(x,y,3.34),6.014,n=90)
    panel_dome(m,(x,y,4.33),6.03,3.26,60)
    # Windows on the slender, roofed access bridge. Its ends overlap
    # the circular service room and the main plate.
    g,w = wall_frame((15.963,886.34),(25.12,893.33))
    g.box('slate',.5*w,0.,-.41,w,2.983,.371)
    g.box('dark',.5*w,0.,2.857,w,3.024,.275)
    g.box('alum',.5*w,0.,3.124,w+.155,3.251,.126)
    for sign in (-1.,1.):
        y = sign*1.428
        g.box('glass_soft',.5*w,y,-.042,w,.024,2.924)
        for z in (.214,.873,2.789):
            g.box('steel',.5*w,y,z,w,.122,.059)
        for x in np.linspace(.061,w-.061,11):
            g.box('alum',x,y,-.164,.069,.131,3.212)
    m.merge(g)


def skyway(site,dst):
    # Three-centre fit from the calibrated north obliques. All ordinates
    # here are local to one estimated and adjustable platform.
    m = Mesh(z=site.level['w188142630'])
    centres = np.float64([(33.02,889.14),(42.71,907.34),(22.16,907.18)])
    tri = sh.Polygon(centres)
    deck = tri.buffer(6.11,quad_segs=24)
    floors = (-2.49,.92,4.56,8.29)
    for z in floors:
        m.horizontal('cement',deck,z-.06,z-.367)
        m.horizontal('stone_d1cbbc',deck.difference(deck.buffer(-.148)),z,z-.291)
        m.horizontal('slate',deck.buffer(-.148),z,z-.07)
        rail = deck.buffer(-.31).exterior
        if z<8:
            step = rect((43.53,894.46,61.97),0.,-1.33,19.85 if z<3 else 12.33,5.99)
            rail = rail.difference(step)
        if z<1.:
            rail = rail.difference(rect((24.63,892.87,37.38),0.,0.,8.5,3.66))
        for portion in lines(rail):
            railing(m,sh.get_coordinates(portion),z,1.186,5)
    m.horizontal('frame',tri.buffer(1.45),8.264,-6.97)
    for j, (x,y) in enumerate(centres):
        b = (10.81,11.19,11.24)[j]
        radius = (3.87,3.73,3.77)[j]
        m.tube('stone_817974',(x,y,-7.97),(x,y,b),radius,n=84)
        for z in np.arange(-3.4,b,.473):
            m.tube('joint',(x,y,z),(x,y,z+.018),radius+.008,n=84,caps=False)
        for z in floors:
            for k in range(13):
                t = k*tau/13.+.34
                g = Mesh((x+radius*cos(t),y+radius*sin(t),degrees(t)+90))
                g.box('room',0.,0.,z+.382,.507,.11,1.784)
                g.box('glass_soft',0.,-.066,z+.469,.334,.042,1.598)
                g.box('steel',0.,-.094,z+1.671,.456,.042,.044)
                for side in (-1.,1.):
                    g.box('alum',side*.192,-.103,z+.425,.042,.047,1.718)
                m.merge(g)
        m.tube('alum',(x,y,b-.317),(x,y,b+.084),radius+.116,n=82)
        if j==0:
            m.tube('ivory',(x,y,b),(x,y,12.055),3.312,n=88)
            optical(m,x,y,12.02)
        elif j==1:
            panel_dome(m,(x,y,13.73),4.28,11.19,48,True)
        else:
            geodesic(m,(x,y,13.67),4.08,11.24,6)
    for j in range(3):
        p,q = centres[j],centres[(j+1)%3]
        g,w = wall_frame(p,q)
        length = w-7.672
        for z,z1 in zip(floors,floors[1:]):
            height = z1-z-.29
            project = 5.75 if (z>.9 and not j) or (z==.92 and j==2) else 3.67
            frame = Mesh((w/2,-project,0.))
            frame.box('plaster',0.,2.13,z+.013,length+2.71,3.77,.12)
            frame.box('frame',0.,.919,z+height-.172,length+.063,1.98,.254)
            frame.box('blind',0.,1.87,z+.21,length,.097,height-.254)
            cols = 15 if j==0 else 13
            for i in range(cols+1):
                u = length*(i/cols-.5)
                frame.box('alum',u,0.,z,.186 if i%4==0 else .063,.27,height+.053)
                if i==cols:
                    continue
                x = u+length/cols*.5
                door = j==0 and z==.92 and 5<=i<=9
                frame.box('crystal' if door else 'glass_soft',x,.049,z+.146,length/cols-.037,.052,height-.219)
                frame.box('frame',x,-.01,z+height*.783,length/cols,.112,.069)
                if door:
                    for h in (.76,1.682):
                        frame.box('alum',x-.26,-.076,z+h,.036,.179,.038)
                    frame.tube('alum',(x-.26,-.15,z+.748),(x-.26,-.15,z+1.718),.021)
                elif z>4 or j!=0:
                    frame.box('slate',x,-.034,z,length/cols,.09,.486)
            for sign in (-1,1):
                x = sign*(length/2+.37)
                frame.box('flint',x,1.88,z,.67,4.04,height+.05)
                frame.box('steel',x,-.086,z,.7,.18,height+.05)
            g.merge(frame)
        g.box('steel',w/2,-.66,8.29,length+2.84,3.43,2.41)
        if j==1:
            curtain(g,(3.661,-2.803),(w-3.661,-2.803),8.335,10.86,.87,'glass_soft')
            g.box('alum',w/2,-.738,10.831,length+.513,4.573,.141)
            g.box('frame',w/2,-.695,10.97,length+.392,4.476,.186)
            for u in np.arange(3.838,w-3.82,.716):
                g.bar('alum',(u,-5.522,9.254),(u,-2.808,9.254),.042)
        if j==0:
            for k in range(6):
                g.box('treads',w/2,-9.677+k*.574,-1.,10.84,.583,1+(k+1)*.153)
            g.box('paving_light',w/2,-6.24,.026,10.84,1.77,.89)
            for side in [-1,1]:
                x = w/2+side*6.9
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
    west_room(m)
    receiving_dish(m)
    result = m.save(dst,'ZuoDijiang_Observatory','Meiling',
                    note='ADINJU 92, re-fit from three university 2026 views · relative terrace')
    print('Observatory',result['triangles'])


def weather(site, dst):
    """Recessed courtyard and four turned roof plates, following the
    December 2026 vertical view. Facade reveals follow ADINJU 93."""
    frame = (-224.52,498.34,46.51)
    z = site.level['w187494656']
    m = Mesh(frame,z)
    m.box('granite',-.08,-.31,-4.91,14.97,10.41,8.54)
    m.box('joint',.46,-1.1,3.61,13.31,8.17,.11)
    # South-west split-level wing and the narrow vertical lights.
    m.box('post',-6.99,-6.38,.087,7.11,4.914,6.955)
    m.box('slate',-6.99,-6.38,-4.68,6.824,4.86,4.783)
    for x in np.arange(-10.36,-3.44,.43):
        m.box('concrete',x,-8.851,.14,.019,.024,6.93)
    m.box('glass_dark',-6.089,-8.849,1.072,.634,.081,4.206)
    for x in (-9.25,-7.02,-5.52):
        m.box('glass_dark',x,-8.883,-3.36,.58,.16,2.898)
    m.box('cement',-8.712,-1.807,-3.985,3.304,7.86,2.29)
    m.box('flint',-9.797,-1.628,-2.104,1.67,5.27,.494)
    curtain(m,(-10.29,1.858),(-10.29,-4.12),-1.513,2.849,.98,'glass_soft')
    m.box('post',-8.677,-1.15,2.88,3.363,7.27,4.16)
    for y in (-3.88,-.08):
        m.box('glass',-10.39,y,3.412,.132,.782,2.881)
    # The other two elevations have recessed glazing, shadowed slab ends
    # and slender white supports. Retain an open corner under the canopy.
    m.box('stone_625d56',6.167,2.04,-5.153,4.38,10.736,8.47)
    curtain(m,(8.385,-3.55),(8.385,8.32),-.118,3.695,1.27,'glass_soft')
    m.box('granite',-3.773,4.295,-3.69,10.676,4.28,7.21)
    curtain(m,(.981,6.494),(-8.765,6.494),-.21,3.421,1.501,'glass')
    m.box('stone_47474a',6.332,-4.257,3.022,8.811,2.45,4.837)
    curtain(m,(2.366,-5.533),(9.864,-5.533),3.246,7.171,1.121,'glass')
    m.box('panel',7.335,-6.38,2.774,6.41,4.195,.441)
    for x in (1.99,8.067,10.491):
        m.box('ivory',x,-6.078,2.934,.764,2.624,4.976)
    m.box('ivory',6.316,-6.742,7.061,9.312,1.203,.847)
    wings = [(-4.3,4.0,11.8,4.9,'grate'),(6.0,4.1,4.8,8.9,'grate'),
             (6.3,-4.8,9.3,4.9,'dark'),(-2.7,-5.,4.9,9.3,'glazing')]
    for k,(x,y,dx,dy,roof) in enumerate(wings):
        if k!=2:
            m.box('panel',x,y,3.561,dx-.291,dy-.302,4.259)
        if k==0:
            curtain(m,(1.483,6.442),(-9.891,6.442),3.654,7.68,1.364,'glass_soft')
            curtain(m,(-4.802,1.546),(1.511,1.546),3.653,7.781,.927,'glass')
        if k==1:
            curtain(m,(8.384,-.296),(8.384,8.478),3.71,7.714,1.236,'glass')
        if k==3:
            curtain(m,(-.279,-9.506),(-.279,-.536),3.867,7.616,1.212,'glass_soft')
        m.box('alum',x,y,7.812,dx,dy,.264)
        m.box('glass_dark' if roof=='glazing' else 'stone_574a4b',
              x,y,8.077,dx-.341,dy-.31,.092)
        for side in (-1.,1.):
            m.box('post',x+side*(dx/2-.071),y,8.055,.137,dy,.325)
            m.box('post',x,y+side*(dy/2-.07),8.051,dx-.271,.142,.331)
        if roof=='grate':
            for u in np.arange(-dx*.5+.263,dx*.5-.126,.241):
                m.box('alum',x+u,y,8.164,.042,dy-.29,.134)
            for v in np.arange(-dy*.5+.172,dy*.5-.19,.156):
                m.box('ivory',x,y+v,8.267,dx-.261,.067,.043)
        elif roof=='glazing':
            for u in np.linspace(-dx*.5+.228,dx*.5-.228,6):
                m.box('alum',x+u,y,8.156,.054,dy-.39,.061)
            for v in np.linspace(-dy*.5+.145,dy*.5-.149,5):
                m.box('steel',x,y+v,8.167,dx-.271,.045,.053)
            for i in (-2.,0.,2.):
                m.box('white',x+i*.423,y+2.646,8.189,.412,.942,.113)
        else:
            for u in np.arange(-dx*.5+.242,dx*.5-.181,.479):
                m.box('steel',x+u,y,8.151,.047,dy-.331,.056)
    for x,y,w,d in [(2.614,4.311,2.146,3.495),(5.267,-1.26,3.064,2.25)]:
        m.box('glass_green',x,y,3.611,w,d,3.883)
        m.box('crystal',x,y,7.494,w,d,.058)
        for u in np.linspace(-w/2,w/2,4):
            m.box('alum',x+u,y,7.551,.076,d,.074)
        for v in np.linspace(-d/2,d/2,4):
            m.box('steel',x,y+v,7.544,w,.081,.073)
    # The mapped path's last straight run aligns with the raised link.
    # Height and the access ramp are inferred, not an accessibility survey.
    approach = np.asarray(site.geo['w448907824'].coords)
    entry = approach[-2]
    h = site.point(*entry)+.044
    link,w = wall_frame(entry,approach[-1])
    h1 = z+3.642
    for sign in (-1.,1.):
        v = sign*.934
        link.bar('post',(0.,v,h-.251),(w,v,h1-.251),.123,.629)
        for u in np.linspace(0.,w,22):
            t0 = h+(h1-h)*u/w
            link.box('steel',u,v,t0-.141,.053,.051,1.323)
        for level in (.294,.558,.783,1.156):
            link.bar('alum',(0.,v,h+level),(w,v,h1+level),.061)
    link.bar('dark',(0.,0.,h-.142),(w,0.,h1-.142),1.828,.292)
    for i in range(101):
        u = i*w/101
        link.box('slate',u,0.,h+(h1-h)*u/w,.021,1.731,.037)
    link.box('plaster',w+.54,0.,h1-.384,1.48,2.181,.394)
    link.save(dst,'Chunpu_Link','Bridges',note='mapped 24.65 m segment, rise interpreted from site')
    m.save(dst,'Chunpu_Weather','Meiling',note='ADINJU 93 · four wings from a vertical view, low court')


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
