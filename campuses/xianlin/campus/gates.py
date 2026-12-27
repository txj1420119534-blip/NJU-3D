"""Xianlin gate assemblies and the two historic stones, in the shared survey frame."""
from math import cos, sin, pi, radians, tau
from pathlib import Path
import random
import sys

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ground import Site, SOUTH, WEST, EAST, parser, read, rect
from mesh import Mesh, pose, xy, script
from apron import checkpoint
import tablets as stone
import chisel


def light(m, x, y, z, sign=1):
    """Folded safety-lamp bracket and diffusing tube."""
    m.tube('post', (x, y, z), (x, y, z+6.32), .091, .056, 10)
    m.tube('steel', (x, y, z), (x, y, z+.4), .135, .132)
    m.bar('post', (x, y, z+6.08), (x+1.4*sign, y, z+6.08), .063, .072)
    m.bar('post', (x, y, z+5.86), (x+.51*sign, y, z+6.08), .036)
    m.box('post', x+sign*1.44, y, z+5.98, .63, .29, .128, taper=(.82, .91))
    m.box('bulb', x+sign*1.44, y, z+5.945, .55, .228, .05)


def entrance(m, x, y, direction, wide, back=False):
    """Vehicle counter, numbered stripes on a raised boom, loop and speed bump."""
    sign = 1 if direction else -1
    offset = sign*(wide/2-.18)
    roll = -1. if back else 1.
    x0 = x + offset
    m.box('paint', x0, y, -.22, .48, 1.02, .32, taper=(.9, .9))
    m.box('ochre', x0, y, .08, .34, .43, .91)
    m.box('rubber', x0, y-.14*roll, .7, .358, .21, .24)
    m.box('steel', x0, y, .99, .365, .452, .061)
    m.box('signal', x0+.015, y-.261*roll, .76, .175, .02, .075)
    p = (x0-.19*sign, y, .91)
    q = (x0-.36*sign, y, .91+wide*.82)
    m.bar('paint', p, q, .068, .084)
    for i in range(5):
        h, dh = (i+.4)/5., .073
        a, b = np.array(p), np.array(q)
        m.bar('ruby', a+h*(b-a), a+(h+dh)*(b-a), .069, .086)
    x1 = x0-.04*sign
    m.tube('steel', (x1, y+roll*.34, .01), (x1, y+roll*.34, 1.19), .045, .037)
    m.box('rubber', x1, y+roll*.34, 1.185, .225, .179, .16)
    m.tube('glass', (x1, y+.25*roll, 1.26), (x1, y+.19*roll, 1.26), .054)
    n = round(wide/.22)
    for i in range(n):
        m.box(('caution', 'rubber')[i % 2], x+(i+.5-n/2)*(wide-.32)/n, y-roll*3.2,
              -.01, (wide-.32)/n-.008, .285, .055, taper=(.97, .65))


def wickets(m, x, y, n=4):
    for i in range(n):
        u = x+(i-(n-1)*.5)*.961
        m.box('alum', u, y, .006, .207, 1.24, .911)
        m.box('rubber', u, y, .917, .217, 1.25, .054)
        m.box('signal', u, y-.42, .973, .117, .168, .012)
        m.tube('steel', (u, y, .967), (u, y-.14, 1.28), .021)
        m.box('rubber', u, y-.157, 1.272, .16, .08, .155)
        if i+1 < n:
            m.box('ice', u+.274, y, .174, .315, .033, .52)
    m.box('navy', x, y, 2.62, n+1., 2.15, .178)
    for i in (-1, 1):
        for j in (-1, 1):
            m.tube('alum', (x+i*n*.53, y+j*.97, -.18), (x+i*n*.53, y+j*.97, 2.64), .05)
        m.poly('sky', [(x-(n+1)*.5, y, 3.11), (x-(n+1)*.5, y+i*1.085, 2.78),
                       (x+(n+1)*.5, y+i*1.085, 2.78), (x+(n+1)*.5, y, 3.11)])
        m.poly('sky', [(x+i*(n+1)*.5, y-1.085, 2.78), (x+i*(n+1)*.5, y+1.085, 2.78),
                       (x+i*(n+1)*.5, y, 3.11)])


def portal(m, x0, sign, scale, south=False):
    """Layered wings. Backlit milky clerestory behind two offset masonry blades."""
    length = 51.1 if south else 23.5
    x = lambda u: x0+sign*u
    h = 5.32*scale
    m.box('stone_858582', x(length*.5), .36, -.63, length, 1.18, h+.14)
    m.box('stone_858582', x(length*.5+.74), -1.06, -.63, length-1.56, .78, h-.53)
    m.box('stone_858582', x(length*.5+1.12), -1.96, -.63, length-2.25, .53, h-1.08)
    m.box('joint', x(length*.5+1.12), -1.935, h-1.718, length-2.18, .593, .059)
    m.box('stone_858582', x(length*.5+1.12), -1.935, h-1.659, length-2.18, .608, .104)
    for i in range(2, int(length)):
        m.box('reveal', x(i+.48), -2.228, 0, .014, .012, h-1.65)
    for layer in (.78, 1.58, 2.38, 3.18):
        if layer >= h-1.7:
            break
        m.box('reveal', x(length*.5+1.12), -2.228, layer, length-2.25, .012, .011)
    n = 15 if south else 9
    w = .89
    m.box('ice', x(n*w*.5), .12, h-.56, w*n, 1.66, .99)
    m.box('ice', x(.54), -.04, -.21, 1.08, 1.69, h+.59)
    for j in range(n+1):
        m.box('alum', x(j*w), -.71, h-.59, .052, .071, 1.055)
        m.box('alum', x(j*w), .1, h+.42, .052, 1.72, .043)
    for j in range(6):
        m.box('alum', x(.515), -.912, (h-.47)*j/5, 1.105, .062, .048)
    for j in (-.01, 1.045):
        m.box('alum', x(j), -.913, -.17, .044, .075, h-.145)
    m.box('alum', x(n*w*.5), -.725, h+.415, n*w+.085, .137, .074)
    if south:
        # Gate room / post counter on the campus side of each long wing.
        m.box('stone', x(27), 1.96, -.4, 45.8, 2.17, 3.83)
        m.box('lip', x(27), 2., 3.42, 46.27, 2.53, .126)
        m.box('glass', x(27), 3.052, .81, 45.6, .075, 1.81)
        for i in range(39):
            m.box('frame', x(4.21+1.2*i), 3.132, .75, .082, .16, 1.97)
        for i in (10., 23., 39.):
            m.box('frame', x(i), 3.15, -.16, 1.96, .17, 2.87)
            for d in (-1, 1):
                m.box('glass', x(i+.456*d), 3.257, .13, .847, .08, 2.39)
                m.tube('alum', (x(i+.148*d), 3.36, .8), (x(i+.148*d), 3.36, 1.48), .026)
            m.box('steel', x(i), 3.63, 2.8, 3.38, 1.27, .161)


def flower_patch(m, rng, x, y, rx, ry, z, colour, amount):
    for _ in range(amount):
        ang, r = rng.random()*tau, rng.random()**.5
        m.instance(colour, x+rx*r*cos(ang), y+ry*r*sin(ang), z-.013,
                   rng.uniform(-pi, pi), rng.uniform(.72, 1.27))



def rock_face(m,u,x1,x2,front,back,z0,z1,tilt,seed,cut):
    """Bush-hammered, sloping tablet face with actual millimetre-scale relief."""
    rng = np.random.default_rng(seed)
    from scipy.ndimage import gaussian_filter
    nx,nz = 224,212
    xx,zz = np.meshgrid(np.linspace(x1,x2,nx),np.linspace(z0,z1,nz))
    # Rough pits waver across successive passes of the hammer.
    def octave(width):
        n = gaussian_filter(rng.normal(size=(nz,nx)),width)
        return n / max(1.e-9,n.std())
    u0 = (xx-x1)/.067 + .162*octave(5.)
    v0 = (zz-z0)/.059 + .165*octave(7.) + .064*octave(1.35)
    # Stagger the individual impacts. Elliptical dimples replace the
    # two continuous diagonal ridges of a product-of-cosines surface.
    ru=(u0+np.floor(v0)*.46)%1.-.5
    rv=v0%1.-.5
    im=1-(ru+.38*rv)**2/.173-rv**2/.138
    im=im*(1+.232*octave(2.1))
    wall = np.minimum(np.minimum(xx-x1,x2-xx),np.minimum(zz-z0,z1-zz))
    weight = np.clip((wall-.022)/.017,0.,1.)
    offset = (.0134*np.maximum(0.,im)**1.37+.00203*octave(.584)+.00153*octave(1.18))*weight
    xx += np.clip(.0015*rng.normal(size=xx.shape),-.00237,.00237)*weight
    zz += np.clip(.0015*rng.normal(size=xx.shape),-.00237,.00237)*weight
    yy = front+tilt*zz+np.clip(offset,-.006,.018)
    v = np.column_stack([a.ravel() for a in (xx,yy,zz)])
    strip = np.arange(nx*nz).reshape(nz,nx)
    i = strip[:-1,:-1].ravel()
    f = np.vstack([np.stack([i,i+1,i+nx],1),np.stack([i+1,i+nx+1,i+nx],1)])
    # Use the same vertices around front and back. Leave no seam along the rim.
    loop = np.r_[strip[0,:-1],strip[:-1,-1],strip[-1,:0:-1],strip[:0:-1,0]]
    if cut is not None:
        v,f,loop = chisel.carve(v,f,loop,cut)
    w = np.arange(len(v),len(v)+len(loop))
    rear = v[loop].copy()
    rear[:,1] = back
    j = np.roll(loop,-1)
    k = np.roll(w,-1)
    lid = np.full_like(w,len(v)+len(loop))
    triangles = np.vstack([f,np.stack([loop,w,j],1),np.stack([j,w,k],1),np.stack([w,lid,k],1)])
    mats = np.full(len(triangles),m.id('stone_838384'),dtype='H')
    mats[:len(f)] = m.id('bush_hammer')
    vertices = np.vstack([v,rear,[u,back,z1*.5]])
    chisel.confirm(vertices,triangles)
    m.batch(mats,vertices,triangles,np.arange(len(triangles))<len(f))


def tablets(site,dst,slab,names,marks):
    # 2026-12-21 NJU reference. Width of the entire wall is the scale prior.
    # registration/entry.py supplies the tilt, pitches, eye positions and shifts.
    pitch,wide,h,tilt = stone.PITCH,stone.WIDTH,stone.HIGH,stone.TILT
    front, back = stone.FRONT,stone.REAR
    rocks = Mesh(SOUTH,site.level['gate_south'])
    wall = stone.WALL
    cap = stone.CAP
    def row(a,b,near):
        w = b-a
        if w<=.002:
            return
        n = max(1,round(w/2.6))
        for j in range(n):
            x = a+(j+.5)*w/n
            slab.box('gate_wall',x,(near+wall[1])*.5,-.158,w/n-.009,wall[1]-near,cap+.12)
            slab.box('stone_858488',x,(near+wall[1])*.5,cap-.039,w/n-.008,wall[1]-near,.039)
    last = -17.95
    for i,offset in enumerate(stone.X):
        u = (i-1.5)*pitch
        x1,x2=u-wide*.5,u+wide*.5
        row(last,x1,wall[0])
        row(x1,x2,back+.004)
        cut = None if marks is None else chisel.inlay(names,marks['nju'][i],u+offset,stone.BASE[i])
        rock_face(rocks,u,x1,x2,front,back,.043,h,tilt,9115+i,cut)
        last = x2
    row(last,17.95,wall[0])
    rocks.save(dst,'FourTablets','South',note='2026 footage · chiselled face, plan scale prior 35.9 m')


def pansies(bed, rng):
    # Purple mass planting recorded behind the four black floodlights.
    # The surrounding lawn remains open in this planting scheme.
    for j in range(17):
        y = -3.92+.215*j
        xmax=11.82+3.658*(1.-min(1.,((y+.39)/3.68)**2))**.5
        for x in np.arange(-xmax,xmax,.231):
            if y>-1.713 and min(abs(x-(i-1.5)*stone.PITCH) for i in range(4))<1.317:
                continue
            bed.instance('viola' if rng.random()>.237 else 'viola_lilac',
                         x+rng.uniform(-.054,.054),y+rng.uniform(-.052,.052),.136,
                         rng.random()*tau,(1.089,1.019,rng.uniform(1.015,1.353)+.24*(y+3.92)/3.61))
    for x in [-9.786,-3.262,3.262,9.786]:
        bed.box('steel',x,-4.526,.105,.395,.341,.113)
        bed.box('dark',x,-4.471,.217,.549,.163,.248,lean=(0.,-.169))
        bed.box('frame',x,-4.378,.232,.496,.02,.21,lean=(0.,-.144))
        for i in range(2):
            for j in range(8):
                bed.box('bulb',x-.195+.056*j,-4.384-.057*i,.276+.087*i,.041,.031,.037)
        for s in [-1,1]:
            bed.tube('dark',(x+.252*s,-4.571,.181),(x+.252*s,-4.54,.339),.022,n=8)


def south(site, marks, dst, bloom=False):
    z = site.level['gate_south']
    slab, names, street, bed = [Mesh(SOUTH, z) for _ in range(4)]
    rng = random.Random(1902)
    tablets(site,dst,slab,names,marks)
    if not bloom:
        pansies(bed,rng)
    else:
        # Beds are on the raised lawn. The real reference uses massed flowers,
        # low red-green hedging, two sweeps and a small band of groundcover.
        for i in range(77):
            u = (i-38)*.431
            bed.instance(('hedge_copper' if abs(u)<5.8 else 'hedge_ruby'), u,
                         -1.06-.75*cos(u*.24), .125, rng.random()*tau, (.79, .86, .71+rng.random()*.19))
        for i, (x, y, a, b, name) in enumerate([
            (-10.2,-2.48,4.35,1.15,'scarlet'), (10.2,-2.48,4.35,1.15,'scarlet'),
            (0,-3.19,6.1,1.31,'silver'), (-3.8,-7.93,3.6,.93,'scarlet'),
            (3.8,-7.93,3.6,.93,'scarlet'), (0,-6.8,3.13,.59,'silver'),
            (15.6,-6.9,1.55,.94,'marigold'), (-15.6,-6.9,1.55,.94,'marigold')]):
            flower_patch(bed, rng, x, y, a, b, .16, name, int(a*b*24))
        for x in np.arange(-14.5, 14.55, 2.9):
            bed.tube('dark', (x, -1.94, .157), (x, -1.94, .33), .024)
            bed.box('steel', x, -1.945, .296, .207, .103, .092)
            bed.box('bulb', x, -1.936, .382, .179, .073, .016)
    checkpoint(site,dst)
    for direction in (-1, 1):
        portal(street,30.81*direction,direction,1.095,True)
        # In the low winter view only the lip of one planted bowl reaches
        # into the lower right. Back-project against both camera estimates.
        for j in range(8):
            x,y = direction*(15.186-.218*j),-13.687-1.94*j
            street.tube('ivory',(x,y,-.514),(x,y,.04),.279,.258,22)
            street.tube('ivory',(x,y,.04),(x,y,.116),.244,.363,22)
            street.tube('ivory',(x,y,.114),(x,y,.212),.357,.486,22)
            street.tube('stone',(x,y,.206),(x,y,.239),.481,.488,22)
            street.tube('soil',(x,y,.239),(x,y,.243),.448,.448,22)
            for q in range(62):
                theta,diam = rng.random()*tau,rng.random()**.5
                species = rng.choice(['viola','viola_lilac','silver','scarlet','ruby_flower'])
                bed.instance(species,x+.367*diam*cos(theta),y+.363*diam*sin(theta),.22,
                             tau*rng.random(),rng.uniform(.51,.723))
    slab.save(dst, 'SouthGranite', 'South', .017)
    names.save(dst, 'NanjingUniversity', 'South', .004, note='Office standard, individually spaced to match the tilted plinths')
    street.save(dst, 'SouthGatehouse', 'South')
    bed.save(dst, 'EntranceBorders', 'South')


def west(site, marks, dst):
    z = site.level['gate_west']
    # Modern gatehouse behind the historic inscription. The arch itself
    # anchors this frame. Widths estimated from the xl-5-07 aerial.
    import portico
    portico.build(WEST, z, marks, dst)
    side = Mesh(WEST, z)
    for sign in (-1, 1):
        u = sign*15.15
        side.box('stone_858582', u, 18.34, -.62, 7.18, 2.8, 4.83)
        side.box('lip', u, 18.34, 4.195, 7.27, 2.89, .129)
        side.box('reveal', u, 18.34, 4.321, 6.29, 1.9, .01)
        side.box('ice', u-3.35*sign, 18.39, -.25, .94, 3.17, 4.14)
        for col in range(6):
            side.box('stone_858582', u+(col-2.5)*1.19, 16.86, .04, 1.179, .17, 3.98)
        for j in range(4):
            x = sign*(20.34+j*3.18)
            y = 15.93-1.04*j
            side.box('granite', x, y, -.55, 2.95, .62, 3.43)
            side.box('lip', x, y, 2.876, 3.01, .68, .079)
            side.box('stone_bc945e', x, y-.327, 1.01, .62, .049, .62)
            side.instance('hedge', x, y-1.16, .006, 0, (4.9, 2.03, 1.43))
        entrance(side, sign*4.61, 16.84, sign>0, 4.25, sign<0)
        wickets(side, sign*8.91, 18.3, 4)
        # Edge protection around the planting and painted lane arrows.
        for j in range(9):
            side.box('paint', sign*11.31, j*.98+4.9, -.03, .055, .055, .905)
        for h in (.22, .8):
            side.box('paint', sign*11.31, 8.82, h, .05, 7.92, .047)
        direction=sign
        x=sign*9.
        side.box('paint', x,-1.51,.005,.183,2.51,.009)
        for j in (-1,1):
            side.bar('paint', (x+j*.398,-1.51+.74*direction,.009),
                     (x,-1.51+1.54*direction,.009),.168,.01)
    # Rear sign, two guard booths and one central transition to the median.
    side.box('stone_858582', .19, 11.45, -.15, 5.71, 1.08, 2.31)
    side.box('lip', .19, 11.45, 2.15, 5.8, 1.16, .076)
    for x in (-1.42,1.54):
        side.box('frame', x, 16.91, -.16, 1.56, 2.16, 1.17)
        side.box('glass', x, 16.91, .991, 1.53, 2.14, 1.38)
        side.box('navy', x, 16.91, 2.34, 1.72, 2.34, .17)
        for i in (-.74,.74):
            for j in (-1.04,1.04):
                side.box('alum',x+i,16.91+j,1.,.061,.061,1.39)
    side.save(dst, 'WestBoundary', 'West', .008, note='Adjacent guard buildings from xl-5-07. Booth interiors assumed.')


def minor(site, dst):
    z = site.level['gate_east']
    m = Mesh(EAST, z)
    for s in (-1, 1):
        portal(m, 12.*s, s, .98)
        entrance(m, s*4.78, .32, s>0, 3.94, s<0)
        wickets(m, s*9.09, .84)
        light(m, 12.*s, -6.4, 0, -s)
    m.box('granite', 0, .23, -.19, 5.43, .83, 1.52)
    m.box('granite', 0, -5.61, -.2, .919, .671, 3.1)
    m.box('steel', 0, -5.61, 2.83, .955, .731, .13)
    m.box('stone_858582', -1.86, 3.84, -.16, 1.38, 1.68, 1.1)
    m.box('glass', -1.86, 3.84, .91, 1.34, 1.65, 1.44)
    m.box('steel', -1.86, 3.84, 2.34, 1.56, 1.85, .147)
    m.save(dst, 'EastPortals', 'East', .005)
    for k, heading in [('n5769473477', 103.), ('n5770514574', 191.)]:
        x, y = site.geo[k].coords[0]
        b = Mesh((x, y, heading), site.point(x, y))
        for d in (-1, 1):
            b.box('stone_858582', d*5., .2, -.64, .94, 1.46, 3.01)
            b.box('granite', d*5., .2, 2.32, 1.07, 1.56, .164)
            entrance(b, d*1.89, .1, d>0, 3.65)
        b.save(dst, 'Approach_'+k, 'North', note='Access point only. Architectural form provisional.')


def du(site, marks, dst):
    """Five individual metal letters on the east tangent of the southern screen."""
    x, y, z = site.library['plaque']
    frame = (x, y, site.library['projected_azimuth_deg'])
    a = Mesh(frame, z)
    for j in range(5):
        u = (j-2)*1.97
        script(a, marks, 'du', j, (u, -.215, -.06), 1.56, .144, mat='inlay')
        for k in (-1, 1):
            a.tube('steel', (u, -.056, k*.28), (u, .54, k*.28), .022, n=8)
    a.save(dst, 'DuXiaInscription', 'LibrarySigns', .0025)


def build():
    p = parser(__doc__)
    p.add_argument('signs', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--bloom',action='store_true',help='Red and white seasonal garden from the older view')
    args = p.parse_args()
    site = Site(args.vectors, args.library, args.landmarks, args.base)
    marks = None if str(args.signs)=='-' else read(args.signs)
    south(site, marks, args.output, args.bloom)
    west(site, marks, args.output)
    minor(site, args.output)
    if marks is not None:
        du(site, marks, args.output)


if __name__ == '__main__':
    build()
