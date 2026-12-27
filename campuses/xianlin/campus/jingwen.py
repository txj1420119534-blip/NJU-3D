"""The three folded wings of the Jingwen Student Centre.

The ground line follows the survey, the asymmetric heights follow resection.py.
Panelisation, stairs and roof plant are photographic reconstructions.
"""
from math import atan2, degrees, cos, sin, pi
from pathlib import Path
import random
import sys

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh import Mesh, vector
from ground import Site, parser
from resection import HEIGHT, fit_plan


def wall_frame(a, b):
    x, y = b[0]-a[0], b[1]-a[1]
    return Mesh((*a[:2], degrees(atan2(y, x)))), np.hypot(x, y)


def curtain(m, a, b, z0, z1, bay=1.33, tint='glass_green', course=3.77, deep=False, seed=2):
    """Oriented bay with matching upper lights, mullion depth and slab returns."""
    g, width = wall_frame(a, b)
    cols, storeys = max(1, round(width/bay)), max(1, round((z1-z0)/course))
    pitch, level = width/cols, (z1-z0)/storeys
    rng = random.Random(seed)
    tones = (tint, tint, tint, 'glass_soft', tint, 'glass')
    for i in range(cols+1):
        g.box('alum', i*pitch, -.012, z0-.041, .078 if i%3 == 0 else .049, .158, z1-z0+.06)
    for j in range(storeys):
        z = z0+j*level
        g.box('alum', width/2, -.006, z, width, .119, .072)
        g.box('frame', width/2, .006, z+level*.72, width, .072, .045)
        g.box('screen' if deep else 'ice', width/2, .057, z+.73*level, width, .066, level*.27-.02)
        if deep:
            for h in (level*.49,level*.81,level*.93):
                g.box('alum',width/2,-.038,z+h,width,.109,.031)
            g.box('ivory', width/2, .89, z+level*.85, max(1., width-5.82), 1.6, .32)
            g.box('frame', width/2, -.01, z+.28*level, width, .115, .052)
        for i in range(cols):
            x = (i+.5)*pitch
            shutter = deep and j > 0 and 0 < i < cols-1 and rng.random() < .047
            g.box('crystal' if j == 0 and deep else rng.choice(tones),
                  x, .052, z+.074, pitch-.015, .031, level*.716-.074)
            if deep and 0 < i < cols-1:
                # Behind the glass the mixture of curtains and recesses varies bay to bay.
                g.box(rng.choice(('blind','room','room','room','cool','room_light')),
                      x, .29 if rng.random() < .19 or min(i,cols-i)<3 else 1.41,
                      z, pitch-.074, .049, level*.85)
                g.box('alum', x, .016, z+.10, .037, .062, level*.62)
                if i%3 == 0 and 0<i<cols-1:
                    g.box('ivory', x-pitch*.5, .43, z, .29, .46, level*.88)
            if shutter:
                top = z+.715*level
                btm = z+.319*level
                g.box('glass', x, -.476, btm, pitch-.14, .047, top-btm, lean=(0, .412))
                for r in [-1, 1]:
                    sx = x+r*(pitch-.09)/2
                    g.bar('frame', (sx,-.476,btm), (sx,-.063,top), .046)
                g.box('frame', x, -.476, btm, pitch-.07, .065, .061)
    g.box('alum', width/2, .018, z1-.072, width, .18, .10)
    m.merge(g)


def inclined(a, b, c):
    v = np.cross(b-a, c-a)
    if abs(v[2]) < 1.e-5:
        raise ValueError('Vertical triangle')
    return lambda x, y: a[2]-((x-a[0])*v[0]+(y-a[1])*v[1])/v[2]


def walls(m, a, b, bottom=0., material='panel', *, score=False):
    g, w = wall_frame(a, b)
    dz = b[2]-a[2]
    def h(x):
        return a[2]+dz*x/w
    g.poly(material, [(0,0,bottom),(w,0,bottom),(w,0,b[2]),(0,0,a[2])])
    g.bar('alum', (0,0,a[2]), (w,0,b[2]), .22, .16)
    if score:
        for x in np.linspace(0., w, max(2, round(w/2.)+1)):
            g.box('lip', x, -.009, bottom, .023, .024, h(x)-bottom)
        for z in np.arange(bottom+1.15, max(a[2], b[2]), 1.15):
            left, right = 0., w
            if z > min(a[2], b[2]):
                u = (z-a[2])/dz*w
                if dz > 0:
                    left = u
                else:
                    right = u
            g.box('lip', (left+right)*.5, -.009, z, right-left, .022, .018)
    m.merge(g)


def switchback(m, a, b, z1, z2, flights):
    """Exterior stair band with short landings and a stepped, solid balustrade."""
    g, w = wall_frame(a, b)
    x0, tread = 0., (w-.3*flights)/(flights*13)
    rise = (z2-z1)/(flights*13)
    g.bar('steel', (0,-.94,z1-.22), (w,-.94,z2-.22), 2.08, .42)
    g.poly('lip', [(0,-1.98,z1-.19), (w,-1.98,z2-.19),
                   (w,-1.98,z2+4.41), (0,-1.98,z1+4.41)])
    for j in range(flights):
        p = j*w/flights
        z = z1+(z2-z1)*j/flights
        g.box('paving', p+.15, -1.02, z, .302, 1.95, .09)
        for k in range(13):
            x0 = p+.3+(k+.5)*tread
            g.box('paving', x0, -1., z+rise*k, tread+.006, 1.91, .26)
        q = p+w/flights
        g.box('panel', (p+q)/2, -1.98, z+.08, q-p-.012, .205, 5.12)
        g.box('alum', (p+q)/2, -1.98, z+5.2, q-p-.008, .249, .081)
        g.bar('alum', (p,-1.22,z+1.17), (q,-1.22,z+1.17+rise*13), .058)
        for h in range(1, 5):
            g.box('lip', p+(q-p)*h/5, -2.089, z+.1, .013, .02, 5.)
    g.box('panel', w-.08, -.98, z2-.26, .214, 2., 5.4-rise*13)
    for j in range(flights):
        x = w*(j+.49)/flights
        z = z1+(z2-z1)*j/flights
        if j%2 == 1:
            g.box('steel',x,-2.095,z+2.71,.55,.024,.96)
            g.box('glass_soft',x,-2.111,z+2.78,.46,.019,.81)
    m.merge(g)


def tower(m, ring):
    a, b, c = ring[5:8]
    d = ring[8]
    hull = sh.Polygon([a,b,c,d])
    for j in range(11):
        m.horizontal('slate' if j==10 else 'ivory', hull.buffer(-.069),
                     j*4.004+.042, j*4.004-.28)
    for i, (p, q) in enumerate(zip([a,b,c,d],[b,c,d,a])):
        curtain(m, p, q, 0., HEIGHT[6], 1.084, 'screen', 4.06, True, 7+i)
    entrance,_ = wall_frame(b,c)
    for j in range(4):
        x = .34+j*3.64
        entrance.box('post',x,-1.06,-.14,.57,.61,4.293)
        entrance.box('lip',x,-1.06,.03,.61,.66,.32)
    entrance.box('post',5.78,-.81,4.01,11.8,1.72,.14)
    for j in range(3):
        x = 2.16+j*3.64
        for sign in (-1.,1.):
            entrance.box('glass_dark',x+.55*sign,-.059,.018,1.07,.105,2.92)
            entrance.box('alum',x+.094*sign,-.134,.77,.031,.038,1.06)
    m.merge(entrance)
    m.horizontal('alum', hull.difference(hull.buffer(-.225)), 40.85, 40.44)
    switchback(m, a, b, 35.0, 29.44, 4)
    switchback(m, b, c, 29.44, 17.31, 7)
    # Plant and lift overrun observed from the south. No equipment layout is surveyed.
    p = Mesh((-235.3,-28.8,3.27), z=1.68)
    p.box('panel', 0., .23, 38.41, 10.52, 4.08, 3.46)
    p.box('alum', 0., .23, 41.87, 10.68, 4.24, .23)
    for i in range(8):
        x, y = -14.48+i*3.66, .02 if i == 0 else 1.47
        for j in range(2):
            v = y-2.16*j
            if i in (3,4,5):
                continue
            p.box('steel', x, v, 38.39, 1.96, 1.48, .38)
            p.box('post', x, v, 38.77, 1.75, 1.41, 1.57)
            for k in [-1, 1]:
                u = x+.421*k
                p.tube('slate', (u,v,40.34), (u,v,40.356), .386, n=16)
                p.tube('cool', (u,v,40.356), (u,v,40.398), .094, n=8)
                for angle in range(4):
                    p.bar('alum',(u-.36*cos(angle*pi/4),v-.36*sin(angle*pi/4),40.38),
                          (u+.36*cos(angle*pi/4),v+.36*sin(angle*pi/4),40.38), .026)
            for r in range(6):
                p.box('steel', x, v-.712, 39.03+r*.141, 1.47, .025, .037)
    for u in (-4.3,-1.,2.3,4.3):
        p.tube('alum',(u,1.3,42.),(u,1.3,45.31),.07,.034)
        p.box('post',u,1.22,43.,.29,.19,1.23)
    m.merge(p)
    for i in range(15):
        p = np.array((-241.55,-50.11))
        # The triangular apron resolves into a fan of broad stone steps.
        f = i/15.
        l = ring[3]+(a-ring[3])*f
        r = p+(b-p)*f
        dr = (b-p)/15
        dl = (a-ring[3])/15
        m.horizontal('treads', sh.Polygon([l,r,r+dr,l+dl]), .087+i*.126, -.14)
        m.bar('stone', (*l,.097+i*.126), (*r,.097+i*.126),.113,.035)
    m.bar('slate', (*ring[3],.087), (*a,1.86), .09, .088)


def node(p, z):
    return np.array([*p,z], dtype='d')


def up(m, mat, a, b, c):
    n = np.cross(b-a,c-a)
    if np.linalg.norm(n) > .00001:
        m.poly(mat, [a,b,c] if n[2] > 0 else [c,b,a])


def mix(a,b,t):
    return a+(b-a)*t


def pleat(m, a,b,c,d, count, depth, *, bend=1., subdivide=6):
    """Double-curved sheet of tapering flutes between two ruled edges.

    Corresponding points on AB and CD form the crests. Valley depth decreases
    towards the ends and thin ridge flashings break the specular highlight.
    A and C (or B and D) can coincide.
    """
    def crest(t,v):
        return mix(mix(a,b,t),mix(c,d,t**bend),v)

    for j in range(count):
        f, g = j/count,(j+1)/count
        for k in range(subdivide):
            old = None
            for y in (k/subdivide,(k+1)/subdivide):
                u,w = crest(f,y),crest(g,y)
                h = depth*min(1.,np.linalg.norm(w-u)/1.32)
                v = mix(u,w,.46)-[0.,0.,h*(.11+.89*sin(pi*y)**.45)]
                if old is not None:
                    p,q,r = old
                    for mat,x0,x1,y0,y1 in [('post',u,v,p,q),('alum',v,w,q,r)]:
                        up(m,mat,x0,x1,y1)
                        up(m,mat,x0,y1,y0)
                    if k == 0:
                        up(m,'alum',p,q,r)
                    if k == subdivide-1:
                        up(m,'lip',u,v,w)
                old = u,v,w
        l,r = crest(f,0.),crest(f,1.)
        if np.linalg.norm(r-l) > .01:
            m.bar('post',l,r,.076,.066)
        # Small seams across standing seam metal.
        for y in np.arange(.096,.99,.105):
            u,w = crest(f,y),crest(g,y)
            h = depth*min(1.,np.linalg.norm(w-u)/1.32)
            v = mix(u,w,.46)-[0.,0.,h*(.11+.89*sin(pi*y)**.45)]
            m.bar('lip',u,v,.022,.042)
            m.bar('lip',v,w,.022,.042)


def seam(m, p,q,w=.245):
    up = np.array([0.,0.,.093])
    m.bar('post',p+up,q+up,w,w*1.31)
    m.bar('alum',p+up*2.55,q+up*2.55,w+.036,.041)


def sloped_glass(m, a,b, pitch=1.17, rows=3.54, mat='glass_soft', base=-.03):
    """Progressive transoms that terminate on the sloping eave."""
    g,w = wall_frame(a,b)
    dz = b[2]-a[2]
    cols = round(w/pitch)
    for j in range(cols):
        x,y = j*w/cols,(j+1)*w/cols
        h,k = a[2]+dz*j/cols,a[2]+dz*(j+1)/cols
        g.poly(mat, [(x,.039,base),(y,.039,base),(y,.039,k),(x,.039,h)])
        g.box('alum',x,-.013,base,.071,.148,h-base)
        if h >= base+2.55 and j%5==1:
            for dr in (-.04,.04):
                g.box('steel',x+dr,-.095,base+.719,.027,.041,1.17)
    g.box('alum',w,-.013,base,.071,.148,b[2]-base)
    for z in np.arange(base+2.57,max(a[2],b[2]),rows):
        l,r = 0., w
        if z>min(a[2],b[2]):
            if dz>0:
                l = (z-a[2])/dz*w
            else:
                r = (z-a[2])/dz*w
        g.box('alum',(l+r)/2,0.,z,r-l,.14,.09)
    g.bar('alum',(0,0,a[2]),(w,0,b[2]),.17,.14)
    m.merge(g)


def junction(r):
    return (node((-257.8,1.2),14.12),node((-266.5,-4.3),14.03),
            node((-246.8,-15.8),14.18),node((-230.5,-8.5),16.42),
            node((-218.5,15.7),18.71),node((-224.5,-12.5),15.88),node(r[8],15.7))


def pavilion(m, ring):
    """West event wing, music room and cut-out light well."""
    a,b,c,d = [node(ring[k],z) for k,z in [(2,HEIGHT[2]),(3,HEIGHT[3]),(5,14.21),(20,HEIGHT[20])]]
    e,f,g,j,h,k,t = junction(ring)
    # The outer edge inclines from 7.8 m to the low lip at the end of the stair.
    pleat(m,a,c,b,c,17,.724,bend=1.34)
    # Series of slender ridges meeting the four inner corners.
    pleat(m,d,e,d,j,13,.644,bend=1.22)
    pleat(m,d,j,h,j,17,.83,bend=.82)
    pleat(m,f,c,g,c,9,.47,bend=.84)
    # Three of these planes meet in a narrow crease near the west corner.
    for u,v,w,mat in [(a,d,e,'panel'),(a,e,f,'panel'),(a,f,c,'cool'),
                      (g,j,k,'alum'),(g,k,t,'cement'),(g,t,c,'alum')]:
        up(m,mat,u,v,w)
        if mat != 'panel':
            continue
        poly = sh.Polygon(np.vstack([u,v,w])[:,:2])
        z = inclined(u,v,w)
        for slope in (-.43,1.34):
            for offset in np.arange(-91,84,7.2):
                cut = poly.intersection(sh.LineString([(-310,offset-slope*39),(-250,offset+slope*21)]))
                if cut.geom_type=='LineString' and cut.length>.18:
                    p,q = [(x,y,z(x,y)+.009) for x,y in cut.coords]
                    m.bar('cement',p,q,.044,.022)
    for p,q in [(a,d),(a,c),(b,c),(a,b),(d,e),(f,c),(d,h),(h,j),(f,g),(g,j),(j,e),(e,f)]:
        seam(m,p,q)
    court = sh.Polygon([p[:2] for p in (f,g,j,e)])
    for p,q in [(f,e),(e,j),(j,g),(g,f)]:
        sloped_glass(m,p,q,1.1,3.75,'glass_green')
    for z in (4.1,8.2,12.14):
        balcony = court.buffer(1.76,join_style='mitre').difference(court.buffer(.13))
        m.horizontal('panel',balcony,z,z-.26)
    sloped_glass(m,a,b,1.22,2.99,'crystal')
    walls(m,b,c,-.066,'ivory',score=True)
    walls(m,d,a,0.,'panel',score=True)
    sloped_glass(m,h,d,1.34,3.7,'glass_soft')
    # The western workshop fronts onto a colonnade under the folds.
    wing = sh.Polygon([p[:2] for p in [a,b,c,t,k,j,h,d]])
    m.horizontal('paving_dark',wing,.046,-.46)
    m.horizontal('paving_light',court,.14,.046)
    face,w = wall_frame(a,b)
    face.box('border',w*.5,.12,.051,w,.18,.211)
    for u in np.arange(1.,w-4.6,4.97):
        height = a[2]+(b[2]-a[2])*u/w-.17
        face.box('post',u,.94,.04,.294,.402,height)
        face.box('lip',u,.94,.053,.323,.434,.327)
    face.box('ivory',17.36,4.84,.04,34.5,.29,5.4)
    for i in range(6):
        x = 2.41+5.18*i
        face.box('oak',x,4.677,.08,1.88,.24,2.72)
        for sign in (-1,1):
            face.box('frame',x+sign*.06,4.53,.76,.042,.088,1.01)
        face.box('bulb',x,4.479,3.01,1.09,.22,.08)
        face.box('ivory',x+2.33,3.94,.065,1.83,.513,.42)
        face.box('bleached',x+2.33,3.94,.485,1.85,.52,.041)
    m.merge(face)
    # North-west slot elevation with the descending diagonal.
    side,w = wall_frame(d,a)
    for l in range(37):
        u = w*l/37.
        top = d[2]+(a[2]-d[2])*u/w
        side.box('glass_soft',u+.7,-.082,1.35,.54,.104,1.16)
        side.box('glass',u+.61,-.074,4.46+.096*(w-u),.53,.137,top*.19)
    side.bar('steel',(.1,-.382,14.01),(w*.91,-.382,.46),1.12,.49)
    side.bar('alum',(.1,-.83,15.31),(w*.91,-.83,1.81),.065,.069)
    m.merge(side)


def auditorium(m, ring):
    """Eastern auditorium is a trapezoidal folded hall with a glazed end."""
    _,_,_,j,h,k,t = junction(ring)
    b,c,d = [node(ring[i],HEIGHT[i]) for i in (11,13,14)]
    e = node(ring[15],21.82)
    # The tapered south fold connects the hall to the entry landing by the tower.
    pleat(m,t,k,b,b,7,.47)
    up(m,'cement',k,b,e)
    up(m,'cement',e,b,d)
    up(m,'cement',d,b,c)
    up(m,'concrete',j,k,e)
    up(m,'cement',h,j,e)
    for p,q in [(b,c),(c,d),(d,e),(e,h),(b,e),(h,j),(b,t)]:
        seam(m,p,q)
    # The solid plane is interrupted by a narrow strip of translucent glass.
    # Use the roof's own edge, so backlit views do not show through a gap.
    low = 6.84
    walls(m,t,b,low,'ivory',score=True)
    g,w = wall_frame(t,b)
    g.box('panel',w/2,.04,-.14,w,.26,1.94)
    for r in range(9):
        g.box('post',w/2,-.15,1.87+r*.603,w,.306,.091)
    for r in np.arange(.45,w,1.31):
        g.box('frame',r,-.031,1.8,.024,.116,low-1.8)
    g.box('ice',w/2,.08,1.8,w,.066,low-1.8)
    m.merge(g)
    curtain(m,b,c,0.,24.53,1.285,'glass_soft',3.76,True)
    walls(m,b,c,24.53,'steel')
    for p,q in [(c,d),(d,e),(e,h)]:
        curtain(m,p,q,0.,4.12,1.26,'glass_soft')
        walls(m,p,q,4.12,'panel',score=True)
    # Stone flanks run down to the end screen, with a recessed line of doors.
    face,w = wall_frame(b,c)
    face.box('post',0,-.05,-.1,.58,.59,26.)
    face.box('post',w,-.05,-.1,.58,.59,25.3)
    for i in range(4):
        x = (i+.5)*2.76+3.22
        for side in (-1,1):
            face.box('glass_dark',x+side*.59,-.101,.018,1.16,.18,3.13)
            face.box('steel',x+side*.116,-.22,1.,.034,.051,1.11)
    m.merge(face)
    m.horizontal('concrete',sh.Polygon([p[:2] for p in [t,b,c,d,e,h,j,k]]),.071,-.56)
    # A strip skylight and a thinner line of extractors, each in its roof plane.
    for p,q,width,count in [(mix(e,d,.15),mix(k,b,.36),.96,4),
                            (mix(h,e,.24),mix(k,e,.23),6.07,18)]:
        direction = vector(np.cross(q-p,[0,0,1.]))
        for l in range(count+1):
            off = direction*width*(l/count-.5)+[0,0,.29]
            m.bar('steel' if count==4 else 'glass_dark',p+off,q+off,width/count-.041,.165)
        for v in np.linspace(0,1,39):
            mid = p+(q-p)*v+[0,0,.409]
            m.bar('alum',mid-direction*width*.5,mid+direction*width*.5,.074,.085)
    # The projecting annexe on the rear, visible on the published plan.
    g,w = wall_frame(e,h)
    g.box('panel',w*.39,-2.56,.02,13.49,5.32,13.03)
    g.box('stone',w*.39,-2.56,13.04,13.68,5.49,.27)
    for dx in (-5.6,0,5.6):
        g.box('glass_dark',w*.39+dx,-5.3,1.03,1.09,.18,9.4)
    m.merge(g)
    u,v = np.array([-215.58,-37.39]),np.array([-220.74,-16.58])
    face,w = wall_frame(u,v)
    for step in range(39):
        face.box('treads',w*(step+.5)/39.,-2.9,-.08,w/39+.01,5.42,step*.154+.183)
    for y in (-.21,-2.91,-5.55):
        face.bar('steel',(0.,y,1.11),(w,y,7.12),.062)
        face.bar('alum',(0.,y,.43),(w,y,6.39),.14,.9)
    m.merge(face)


def build(site, dst):
    outline,_ = fit_plan(site)
    for key, fn in [('Tower',tower),('West',pavilion),('Hall',auditorium)]:
        m = Mesh(z=site.level['w99814435'])
        fn(m,outline)
        info = m.save(dst,'Jingwen_'+key,'Jingwen',note='OSM / 2021-12-19 stereo / design plan · inferred eaves')
        print(key,info['triangles'])


if __name__ == '__main__':
    p = parser(__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--survey',action='store_true',help='Use the aerial and panorama variant in east/')
    p.add_argument('--plaque',type=Path,help='Optional local study tiles for --survey, see east/README.md')
    args = p.parse_args()
    if args.plaque and not args.survey:
        p.error('--plaque requires --survey')
    site = Site(args.vectors,args.library,args.landmarks,args.base)
    if args.survey:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'east'))
        import jingwen_survey
        jingwen_survey.build(site,args.output,args.plaque)
    else:
        build(site,args.output)
