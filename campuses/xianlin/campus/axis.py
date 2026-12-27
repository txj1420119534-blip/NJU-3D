"""Eryuan Square, inscriptions, flag court and the patterned axis planting beds."""
from math import atan2, cos, degrees, pi, radians, sin, tau
from pathlib import Path
import random
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from ground import Site, parser, read, rect, SOUTH, PAVED
from cartography import CENTRAL, LAKE_FOOT
from mesh import Mesh, xy, pose, script, vector
from gates import flower_patch
import forecourt


def patina(m, x,y,z, s=1.):
    """Round-bodied ceremonial vessel with three feet, hollow mouth, twin handles.

    Reconstruct the silhouette seen in the plaza, not the sculpture's detailed
    ornamental relief. Ridges, incised bands and channels are interpretive.
    """
    g = Mesh((x,y,0.),z)
    g.box('slate',0.,0.,0.,3.96,3.81,.13)
    g.box('granite',0.,0.,.124,3.575,3.575,.172)
    g.box('reveal',0.,0.,.297,3.38,3.38,.511)
    g.box('stone',0.,0.,.804,3.471,3.46,.073)

    def turn(seq, tag, n=80):
        vertices = [(r*cos(i*tau/n),r*sin(i*tau/n),z) for r,z in seq for i in range(n)]
        faces = []
        for j in range(len(seq)-1):
            for i in range(n):
                a,b = j*n+i,j*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
        g.poly(tag,vertices,faces,smooth=True)

    for h in (0.,tau/3.,tau*2/3.):
        p = np.array([sin(h),cos(h)])
        for z0,z1,r0,r1 in [(0.88,1.28,.157,.186),(1.28,1.64,.186,.204),(1.64,2.13,.204,.321)]:
            g.tube('bronze',(*(.966*p),z0),(*(.966*p),z1),r0,r1,n=18)
        g.sphere('bronze',(*(.996*p),1.916),(.292,.283,.352),18,10)
        for h1 in (-.17,.17):
            f = np.array([sin(h+h1),cos(h+h1)])
            g.tube('verdigris',(*(.984*f),1.12),(*(1.182*f),2.09),.022,.04,8)
    turn([(.006,1.775),(.72,1.79),(1.1,1.94),(1.27,2.1),(1.358,2.35),(1.394,2.59),
          (1.348,2.82),(1.285,3.107),(1.271,3.306),(1.419,3.32),(1.419,3.411),
          (1.118,3.422),(1.112,3.23),(1.17,2.85),(1.204,2.61),(1.108,2.22),
          (.75,2.072),(.007,2.066)],'bronze')
    for z0,r in [(2.623,1.406),(2.7,1.392),(3.157,1.306),(3.251,1.288),(3.387,1.437)]:
        turn([(r-.021,z0-.027),(r,z0-.017),(r+.002,z0+.021),(r-.046,z0+.036)],'verdigris')
    for i in range(24):
        c = tau*i/24.
        def tip(q,h):
            r = 1.382-(h-2.72)*.179
            return (r*cos(c+q),r*sin(c+q),h)
        for sign in (-1.,1.):
            knots=[(0.,2.762),(.106,2.762),(.106,3.089),(.018,3.089),(.018,2.85),(.067,2.85),(.067,3.004)]
            points = [tip(q*sign,h) for q,h in knots]
            for p,q in zip(points,points[1:]):
                g.bar('verdigris',p,q,.029,.033)
    for sign in (-1.,1.):
        x0 = sign*1.258
        for y0 in [-.332,.332]:
            g.bar('bronze',(x0,y0,3.411),(x0*1.17,y0,4.087),.115,.189)
        g.bar('bronze',(x0*1.17,-.399,4.063),(x0*1.17,.399,4.063),.2,.141)
        for z0 in (1.86,2.05,2.22):
            g.tube('bronze',(x0*.864,0.,z0),(x0*1.101,0.,z0+.329),.059,.036,8)
    for angle in np.arange(0.,tau,tau/8):
        a = np.array([2.49*cos(angle),2.49*sin(angle)])
        g.tube('frame',(*a,.016),(*(a*.922),.204),.128,.173,n=12)
        g.tube('inlay',(*(a*.922),.204),(*(a*.907),.231),.16,n=14)
    m.merge(g)


def square(site,marks,dst):
    z = site.level['w458031317']
    m = Mesh(CENTRAL,z)
    bed = Mesh(CENTRAL,z)
    rng = random.Random(2719)
    # VR xl-1-04 shows a dry central channel. The shallow basin in earlier
    # photographs is not continuous with the canal north of the square.
    m.box('paving',0,-15.84,-.178,34.07,36.24,.211)
    m.box('paving_dark',0,-15.88,.035,23.26,25.18,.038)
    m.box('paving_light',0,-15.88,.068,21.61,23.54,.021)
    m.box('paving',0,-15.88,.084,17.92,19.75,.02)
    m.box('plaza',0,-15.88,.096,16.1,17.92,.019)
    # Stainless returns, slot drains and a dark grid of small pavers.
    for side in [-1,1]:
        for j in range(49):
            for u,v,dx,dy in [(side*8.51,(j-24)*.351,.508,.343),
                              ((j-24)*.339,side*9.443,.33,.498)]:
                m.box('alum',u,-15.88+v,.092,dx,dy,.028)
        m.box('channel',8.838*side,-15.88,.093,.061,18.99,.021)
        m.box('channel',0.,-15.88+9.742*side,.093,17.82,.069,.027)
        for i in range(27):
            for j in range(3 if i%4 else 4):
                u = (i-13)*.214
                y = -15.88+side*(2.1+.202*j)
                m.box('slate',u,y,.118,.207,.198,.031)
                m.box('granite',y+15.88,-15.88+u,.118,.197,.209,.03)
        for along in (-1,1):
            # Retaining walls frame both landings. Ground in the reconstruction
            # is level here, so the north return rises above the apron.
            m.box('stone',side*9.88,-15.88+along*13.18,.015,11.04,3.11,.614)
            m.box('soil',side*9.86,-15.88+along*13.18,.619,10.79,2.86,.071)
            for x in np.arange(4.91,15.11,.734):
                for y in np.arange(-1.03,1.21,.683):
                    bed.instance('hedge',side*x,-15.88+along*13.18+y,.664,
                                 rng.random()*tau,(.89,.95,rng.uniform(.63,.75)))
            for u in (4.42,15.17):
                x,y = side*u,-15.88+along*13.18
                m.box('granite',x,y,.37,.623,.924,.661)
                m.box('ivory',x,y,1.03,.758,1.047,.153)
                m.box('signal',x,y-along*.468,.726,.235,.058,.243)
        for x in (12.57,16.23):
            m.box('granite',side*x,-15.88,-.016,.264,25.03,.429)
        m.box('soil',14.5*side,-15.88,.042,3.602,23.12,.325)
        for y in np.arange(-27.,-4.,.648):
            bed.instance('hedge',13.01*side,y,.327,rng.random()*tau,1.021)
        for y in np.arange(-25.,-4.1,7.4):
            bed.instance('tree_plane_mid' if y<-13 else 'maple_green',15.14*side,y,.291,
                         rng.random()*tau,rng.uniform(.81,1.06))
    for i in range(3):
        y = -1.15-.417*i
        m.box('paving_light',0.,y,.037,8.04,.423,(3-i)*.15)
        m.box('lip',0.,y-.215,.047+(2-i)*.15,8.1,.061,.13)
    m.box('plaza',0.,10.74,-.081,34.32,23.29,.557)
    m.box('paving_dark',0.,10.86,.474,7.88,23.51,.024)
    m.box('paving_light',0.,10.85,.496,7.42,23.49,.021)
    m.box('reveal',0.,-.036,.503,2.13,.735,.296)
    # The bronze vessel is not a building; place separately for comparison.
    patina(m,0.,-15.91,.119)
    # Two historic gate stones face south. The source reads right-to-left,
    # so stored left-to-right geometry is already in the correct visual order.
    for sign,key,count in [(-1,'jin',4),(1,'central',6)]:
        cx,cy = sign*9.96,26.44
        patch = Mesh((cx,cy,-sign*8.37))
        patch.box('granite',0.,0.,.108,6.35,1.042,1.83,lean=(0.,.279),taper=(.984,.839))
        patch.box('slate',0.,0.,.163,6.56,1.55,.268)
        for ix in range(count):
            u = (ix-(count-1)*.5)*(.822 if count>4 else 1.171)
            script(patch,marks,key,ix,(u,-.407,1.152),.814 if count>4 else .874,.079,.193)
        m.merge(patch)
        for k in range(28):
            t = k/27.
            a = pi*(.33+t*.831)
            x = cx+sign*6.12*cos(a)
            y = 26.96+4.15*sin(a)
            if abs(x) < 16.68:
                bed.instance('hedge_ruby' if k%7 else 'hedge_copper',x,y,.163,rng.random()*tau,.78)
        for color,y in [('scarlet',23.86),('marigold',23.27)]:
            flower_patch(bed,rng,cx,y,5.48,.53,.172,color,139)
        for i in range(5):
            u = cx-4.8+i*2.4
            bed.instance('hedge',u,30.58,.139,.37*i,(1.82,1.47,.76))
        bed.instance('maple_green',cx+sign*1.02,31.56,.139,1.68*sign,.79)
        for x in (17.08,):
            for y in np.arange(2.,22.,2.33):
                m.tube('stone',(sign*x,y,.432),(sign*x,y,1.021),.18,.145,12)
                m.tube('slate',(sign*x,y,.946),(sign*x,y,1.022),.151,.147,12)
    # Shallow paved ramp returning to the north crossing.
    top = lambda x,y:.527-(y-22.268)*.0348
    m.horizontal('paving_light',sh.box(-2.64,22.268,2.64,35.76),top,-.148)
    m.save(dst,'Eryuan_Square','Axis',note='2021 registration / VR xl-1-04 · interpreted bronze silhouette')
    bed.save(dst,'Eryuan_Beds','AxisGardens')


def flag_mesh(site,dst):
    loc = pose(LAKE_FOOT,*forecourt.POLE)
    z = site.point(*loc[:2])+.027
    pole = Mesh(loc,z)
    for h,dx,dy,mat in [(0.,7.213,4.86,'granite'),(.145,6.43,4.32,'paving_dark'),(.29,5.82,3.86,'ivory')]:
        pole.box(mat,0.,0.,h-.362,dx,dy,.51)
    pole.box('stone',0.,0.,.431,1.02,1.21,.417)
    pole.tube('alum',(0.,0.,.831),(0,0,17.61),.177,.068,24)
    pole.tube('steel',(0.,0.,.832),(0,0,2.91),.196,.174,20)
    pole.sphere('gilt',(0.,0.,17.687),(.129,.129,.123),18,10)
    for y in (-.092,.092):
        pole.tube('paper',(.11,y,1.191),(.103,y,17.554),.005,n=6)
    for dx in (-2.29,2.29):
        for dy in (-1.33,1.33):
            pole.tube('steel',(dx,dy,.419),(dx,dy,.611),.095,n=10)
            pole.tube('bulb',(dx,dy,.611),(dx,dy,.616),.083,n=10)
    forecourt.court(pole)
    pole.save(dst,'Flag_Platform','Axis')
    # National flag construction grid (30 x 20). Separate material domains,
    # not decals. Small stars point to the centre of the large star.
    stars = []
    for x,y,r in [(5,5,3),(10,2,1),(12,4,1),(12,7,1),(10,9,1)]:
        rot = pi/2 if r==3 else atan2(y-5,5-x)
        star = []
        for k in range(10):
            a = rot+k*pi/5
            d = r*(.38196601125 if k%2 else 1.)
            star.append((x+d*cos(a),20-y+d*sin(a)))
        stars.append(sh.Polygon(star))
    cloth = Mesh(pose(loc,0,0,18.21),z)
    mask = sh.union_all(stars)
    # Intersect with a regular grid so that the folds continue through stars.
    from land import tessellate
    for mat,g in [('cloth_cc1823',sh.box(0.,0.,30.,20.).difference(mask)),('cloth_ffdd28',mask)]:
        p,tri = tessellate(g,.693)
        u = p[:,0]/30.
        v = p[:,1]/20.
        x = u*2.88+.135
        y = (.039+.168*u)*np.sin(u*11.5+v*2.1)+.081*np.sin(u*6.17-v*4.74)*u
        h = 15.586+1.92*v-.446*u**1.37+.063*np.cos(u*7.35+v*1.476)*u
        cloth.batch(mat,np.column_stack([x,y,h]),tri,True)
    cloth.save(dst,'Banner','Axis',note='30 by 20 grid · breeze represented by a shared deformation')


def axis(site,dst,layers):
    """Two diagonal gardens and an arrival lawn with repeated plane trees.

    The asymmetric path and the gap at the classroom crossing are held out of
    each planting mass. The electronic strip is unlit (message varies by day).
    """
    rng = np.random.default_rng(352)
    seed = random.Random(124)
    m = Mesh()
    turf = layers['lawns']
    sh.prepare(turf)
    def surface(x,y):
        return site.height(x,y)+.012

    def fill(mask,kind,pitch,height,span=1.):
        x0,y0,x1,y1 = mask.bounds
        x,y = np.meshgrid(np.arange(x0,x1,pitch),np.arange(y0,y1,pitch*.971))
        x[1::2] += pitch*.51
        x += rng.uniform(-.056,.056,x.shape)
        y += rng.uniform(-.057,.057,y.shape)
        k = sh.contains_xy(mask,x,y)&sh.contains_xy(turf,x,y)
        for u,v,z in zip(x[k],y[k],surface(x[k],y[k])):
            m.instance(kind,u,v,z,rng.random()*tau,(span,span*.995,height*rng.uniform(.855,1.123)))

    for i,key in enumerate(('w188116870','w188116871')):
        zmin,zmax = ((73.11,124.64),(152.23,258.153))[i]
        green = site.geo[key].buffer(-.41)
        centre = -.65 if i else -.87
        path = site.geo[('w188134098','w118862436')[i]]
        green = green.difference(path.buffer(1.273))
        inner = rect(SOUTH,centre,(zmin+zmax)/2,25.746,zmax-zmin)
        bed = green.intersection(inner)
        m.horizontal('soil',bed,surface,step=1.2)
        # Two superposed values of line width produce the stripes of red
        # loropetalum and green privet. Leave the perimeter clear for trunks.
        for j in range(11 if i else 5):
            y = zmin+5.9+j*(9.374 if i else 10.17)
            c = pose(SOUTH,centre,y,(-1 if j%2 else 1)*(14.13 if i else 10.96))
            shape = rect(c,0.,0.,37.,2.16+(j%3)*.44).intersection(bed)
            if shape.area<.1:
                continue
            fill(shape,'low_ruby' if (j%4)!=0 else 'shrub_gloss',.618,
                 .88 if j%4 else .435,.972)
        fill(bed,'low_green',.649,.527,.876)
        for j in (1,-1):
            for x in [10.89*j+centre,14.43*j+centre]:
                for y in np.arange(zmin+1.151,zmax-1.,6.51):
                    u,v = xy(SOUTH,x+rng.uniform(-.5,.5),y)
                    if sh.contains_xy(green,u,v) and sh.contains_xy(turf,u,v):
                        m.instance('shrub_gloss' if rng.random()>.34 else 'shrub',
                                   u,v,site.point(u,v),rng.uniform(0,tau),
                                   (rng.uniform(1.27,2.15),rng.uniform(1.23,1.89),rng.uniform(.94,1.82)))
            # Low, continuous side hedges partially screen the kerb.
            edge = rect(SOUTH,centre+j*16.71,(zmin+zmax)/2,.973,zmax-zmin)
            fill(green.intersection(edge),'hedge',.616,.739,.83)
    # The street-level display, retaining stone and planted crescents
    # project to y 63.4 +/- 0.5 in the independently calibrated gate frame.
    z = site.point(*xy(SOUTH,-.17,64.21))
    terrace = Mesh(SOUTH,z)
    terrace.box('stone_858582',-.13,64.692,-.256,29.76,.692,1.054)
    terrace.box('stone',-.13,64.692,.79,29.95,.761,.051)
    terrace.box('frame',-.16,64.172,.186,14.873,.45,1.121)
    terrace.box('rub_382124',-.16,63.928,.257,14.64,.057,.977)
    for i in range(6):
        terrace.box('dark',-.16+(i-2.5)*2.337,64.19,-.23,.094,.19,.59)
    for s in [-1,1]:
        for u in np.arange(8.15,14.3,.51):
            terrace.instance('hedge',s*u,64.13,.0,rng.uniform(0,tau),(1.01,1.03,1.12))
        for j in range(6):
            x = s*(7.611+.62*j)
            y = 56.538+j*.551
            u,v = xy(SOUTH,x,y)
            h = site.point(u,v)
            m.instance('shrub_red',u,v,h,rng.random()*tau,(1.46,1.07,.43))
            flower_patch(m,seed,u,v,.51,.413,h+.378,'marigold' if j%3==0 else 'scarlet',8)
        for x in [11.1,15.52]:
            for y in [56.,61.15]:
                u,v = xy(SOUTH,s*x,y)
                m.horizontal('soil',sh.Point(u,v).buffer(1.113,quad_segs=12),surface,step=.51)
        u,v = xy(SOUTH,s*16.51,51.73)
        m.instance('mall_lamp',u,v,site.point(u,v))
    # Three stone bollards per position. Keep the west row outside the
    # drift of the red-brick path. Leave room for the parking bays, tree
    # collars and existing lights. All coordinates use the entrance frame.
    guards = [
        (-28.9,50.5), (-37.,49.), (-28.7,129.), (-37.4,129.),
        (-28.7,149.), (-37.4,149.), (-28.7,265.), (-36.4,265.),
        (28.7,50.), (36.4,49.), (28.7,130.5), (36.4,129.),
        (28.7,150.), (36.4,149.), (28.7,265.), (36.4,265.)
    ]
    for x,y in guards:
        for i in range(3):
            u,v = xy(SOUTH,x,y+i*.923)
            if sh.contains_xy(layers['main'],u,v):
                raise ValueError('Stone post in lane')
            h = site.point(u,v)
            m.tube('concrete',(u,v,h-.09),(u,v,h+.496),.214,.195,n=10)
            m.sphere('granite',(u,v,h+.447),(.21,.21,.13),n=10,m=5)
    terrace.save(dst,'Median_LED','AxisGardens',note='Display dark · content and season vary')
    m.save(dst,'Median_Strokes','AxisGardens')

if __name__=='__main__':
    p = parser(__doc__)
    p.add_argument('signs',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--notice',type=Path,help='Optional local 421661 message transcription')
    args = p.parse_args()
    site = Site(args.vectors,args.library,args.landmarks,args.base)
    square(site,None if str(args.signs)=='-' else read(args.signs),args.output)
    from cartography import load
    axis(site,args.output,load(args.base))
    flag_mesh(site,args.output)
    forecourt.canal(site,args.output,read(args.notice) if args.notice else None)
