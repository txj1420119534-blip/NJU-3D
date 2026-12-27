"""Small-format paving, campus cycle parking and library forecourt joints."""
from functools import cache
from math import cos, pi, radians, sin

import numpy as np
import shapely as sh
from scipy.spatial.transform import Rotation

from cartography import LAKE_FOOT
from ground import SOUTH, rect
from mesh import Mesh, pose, xy
from traffic import world
from transit.build import cycle, scooter


# SOUTH coordinates in metres. The camphor and plane rows are already planted.
SECTIONS = ((29.17,132.76),(144.89,261.36))
HALF = 1.725
DRIFT = .0052


def column(side, v):
    return side*34.26 - DRIFT*v


def top(site, x, y):
    return site.height(x,y)+.117


def panel(side, a, b, l, h):
    pts = [(column(side,v)+off,v) for off,v in ((l,a),(h,a),(h,b),(l,b))]
    return sh.Polygon(world(pts))


def pavement(site, m, side, lo, hi, rng):
    # The new surfaces have kerbs and vertical returns to the original grass.
    # Keep the previous triangular surface below the paving for easy removal.
    def slab(tag,left,right,offset):
        g = panel(side,lo,hi,left,right)
        m.horizontal(tag,g,lambda x,y: top(site,x,y)+offset,
                     lambda x,y: site.height(x,y)-.249,step=.404)
    slab('grit_554643',-HALF,HALF,-.007)
    for u in (-1,1):
        slab('granite',u*HALF,u*(HALF+.128),.002)
    palette = np.array([m.id(tag) for tag in ('grit_8f5f59','grit_91625e','grit_865956',
                                               'grit_895957','grit_946561','grit_826261')])
    rows = np.linspace(lo,hi,round((hi-lo)/.209)+1)
    for parity in (0,1):
        # Stagger the short ends and close the row with actual half units.
        du = 2*HALF/9.
        xcuts = np.arange(-HALF+.5*du*parity,HALF-.001,du)
        xcuts = np.r_[(-HALF if parity else []),xcuts,HALF]
        starts = rows[:-1][parity::2]
        l,x = np.meshgrid(xcuts[:-1]+.004,starts+.004)
        h,y = np.meshgrid(xcuts[1:]-.004,rows[1:][parity::2]-.004)
        us = np.stack([l,h,h,l],axis=2).ravel()
        vs = np.stack([x,x,y,y],axis=2).ravel()
        p = world(np.column_stack((column(side,vs)+us,vs)))
        xyz = np.column_stack((p,top(site,*p.T)))
        triangles = np.array([[0,1,2],[0,2,3]])[None]+np.arange(0,len(p),4)[:,None,None]
        ids = rng.choice(palette,size=len(p)//4,p=(.36,.20,.12,.14,.11,.07))
        m.batch(np.repeat(ids,2),xyz,triangles.reshape((-1,3)))
    return panel(side,lo,hi,-HALF-.128,HALF+.128)


def blue_plate():
    # A small enamel cycle-parking marker. No operator artwork.
    m = Mesh()
    m.tube('steel',(0,0,-.231),(0,0,2.093),.036,n=10)
    m.tube('white',(0,-.074,1.823),(0,.028,1.823),.294,n=28)
    for side in (-1,1):
        y = -.023+side*.055
        m.tube('paint_1a6893',(0,y-side*.013,1.823),(0,y,1.823),.272,n=28)
        m.box('white',side*.077,y+side*.004,1.688,.035,.008,.289)
        m.box('white',side*.039,y+side*.004,1.948,.091,.008,.031)
        m.box('white',side*.039,y+side*.004,1.814,.091,.008,.031)
        for j in range(10):
            phi = -pi/2+pi*j/10
            a,b = [(-side*(.006+.068*cos(t)),y+side*.007,1.896+.068*sin(t))
                   for t in (phi,phi+pi/10)]
            m.tube('white',a,b,.016,n=6)
    return m


def green_cycle():
    m = Mesh()
    cycle(m,3)
    # Reuse the model and all authored wheel detail. Only the paint changes.
    m.mats = {('paint_239b86' if mat=='paint_4fa5c5' else mat): idx for mat,idx in m.mats.items()}
    for y in (-.043,.043):
        m.tube('steel',(.390,y,.748),(.402,y,.672),.008,n=6)
    m.tube('dark',(.409,0,.686),(.473,0,.686),.032,n=10)
    m.tube('white',(.469,0,.686),(.480,0,.686),.026,n=10)
    return m


@cache
def tyres(name):
    """Find the bottom tread vertices on the two authored wheel profiles."""
    model = Mesh()
    if name == 'park_jade':
        model = green_cycle()
    elif name == 'bike_1':
        cycle(model, 1)
    else:
        scooter(model, int(name[-1]))
    v = model.arrays()[0]
    contacts = v[v[:,2]<.002].astype(float)
    if len(contacts) != 4 or len(np.unique(contacts[:,0])) != 2:
        raise ValueError('Check cycle tread geometry '+name)
    return contacts


def fit_cycle(slab, name, pos, yaw, tilt):
    """Solve the two contact heights on the *triangulated* parking apron."""
    v, faces, _, _ = slab.arrays()
    t = v[faces].astype(float)
    n = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    t = t[n[:,2]>1.e-8]
    xy = np.column_stack((t[:,:,:2].reshape((-1,2)),np.ones(t.size//3)))
    inv = np.linalg.inv(xy.reshape((-1,3,3)))
    tread = tyres(name)
    pitch = 0.
    for _ in range(5):
        pts = Rotation.from_euler('xyz',(tilt,pitch,yaw)).apply(tread)
        p = np.column_stack((pts[:,:2]+pos[:2],np.ones(len(pts))))
        weights = p @ inv
        inside = weights.min(axis=2)>=-1.e-8
        if not inside.any(axis=0).all():
            raise ValueError('Tyre outside parking apron')
        tri = inside.argmax(axis=0)
        z = (weights[tri,np.arange(len(pts))]*t[tri,:,2]).sum(axis=1) - pts[:,2]
        rear,front = (z[sign*tread[:,0]>0].max() for sign in (-1,1))
        if abs(front-rear)<1.e-6:
            return max(front,rear), pitch
        pitch -= (front-rear)/np.ptp(tread[:,0])
    raise ValueError('Check parking apron slope')


def parking(site, m, items, side, first, last, rng):
    """Short bays occupy the unplanted gaps just outside the through path."""
    off = side*3.056
    def line(t):
        return column(side,t)+off
    shape = panel(side,first,last,off-1.195,off+1.195)
    slab = Mesh()
    slab.horizontal('grit_806563',shape,z=lambda x,y: top(site,x,y),
                    bottom=lambda x,y: site.height(x,y)-.194,step=.31)
    m.merge(slab)
    def point(h,v):
        x,y = xy(SOUTH,line(v)+h,v)
        return x,y,top(site,x,y)
    for h in (-1.134,1.134):
        a,b = point(h,first+.04),point(h,last-.04)
        m.bar('chalk',np.array(a)+[0,0,.005],np.array(b)+[0,0,.005],.056,.008)
    for v in (first+.073,last-.073):
        a,b = point(-1.137,v),point(1.137,v)
        m.bar('chalk',np.array(a)+[0,0,.005],np.array(b)+[0,0,.005],.056,.008)
    for i,v in enumerate(np.arange(first+.636,last-.445,.978)):
        if i and rng.random()<.187:
            continue
        pos = point(rng.uniform(-.067,.060),v+rng.uniform(-.078,.078))
        theta = radians(SOUTH[2]+rng.uniform(-7.52,7.19)) + (pi if side<0 else 0.)
        name = rng.choice(['park_jade','park_jade','park_jade','bike_1','ebike_1','ebike_2'])
        tilt = rng.uniform(-.029,.017)
        z,pitch = fit_cycle(slab,str(name),pos,theta,tilt)
        items.instance(str(name),*pos[:2],z,theta,tilt=tilt,pitch=pitch)
    items.instance('cycle_bay_sign',*point(side*1.122,first+.249),radians(SOUTH[2]))
    return shape


def walks(site, ground, trees, poles, dst):
    paths, bays, items = Mesh(), Mesh(), Mesh()
    rng = np.random.default_rng(920)
    stems = np.vstack([trees,poles])
    limits = []
    lanes = []
    blue_plate().save(dst,'cycle_bay_sign','AvenueWalk',prototype=True)
    green_cycle().save(dst,'park_jade','AvenueWalk',prototype=True)
    for side in (-1,1):
        for lo,hi in SECTIONS:
            path = pavement(site,paths,side,lo,hi,rng)
            if path.intersection(ground['road']).area>.04:
                raise ValueError('Unexpected road crossing')
            if np.any(sh.contains_xy(path.buffer(.28),*stems.T)):
                raise ValueError('Walk conflicts with a trunk or lamp')
            lanes.append(path)
        for y0 in (30.1,38.7,90.,115.,166.,223.6):
            for j in range(11):
                a = y0+j*.45
                b = a+(4.38 if j else 5.04)
                offset = side*3.056
                g = panel(side,a,b,offset-1.195,offset+1.195)
                if np.any(sh.contains_xy(g.buffer(.762),*stems.T)):
                    continue
                if g.intersection(ground['road']).area>.02 or g.intersection(ground['buildings']).area>.01:
                    continue
                if any(g.distance(h)<1.05 for h in limits):
                    continue
                limits.append(parking(site,bays,items,side,a,b,rng))
                break
    paths.save(dst,'RedWalks','AvenueWalk')
    bays.save(dst,'BicycleAprons','AvenueWalk')
    items.save(dst,'BicycleRows','AvenueWalk')
    return lanes,limits


def arrivals(m, skin):
    # Pale running joints visible in VR xl-1-02. Retain existing step
    # geometry, library base and all previously allocated parking positions.
    planes = []
    for j in range(46):
        y = -43.141+.201*j
        planes.append(rect(LAKE_FOOT,-5.44,y,39.71,.012))
        for k in range(32):
            u = -24.561+1.242*k+.624*(j%2)
            planes.append(rect(LAKE_FOOT,u,y+.100,.011,.189))
    skin.transfer(m,'grit_777875',planes,.0031)
    for i in range(20):
        u = -4.73+(i-9.5)*2.657
        for sign in (-1,1):
            v = pose(LAKE_FOOT,u+sign*.766,-47.934)
            h = float(skin.height(*v[:2]))
            if not np.isfinite(h):
                continue
            g = Mesh(v,h)
            g.box('rubber',0,0,.0,.451,.146,.077,taper=(.917,.63))
            for d in (-1,1):
                g.box('caution',d*.113,0,.074,.082,.081,.006)
            m.merge(g)
