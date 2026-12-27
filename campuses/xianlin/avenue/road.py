"""Inlaid gate repairs, kerb hardware and short runs of road furniture."""
from math import cos, radians, sin, tau

import numpy as np
import shapely as sh

from mesh import Mesh, xy, pose
from ground import SOUTH, rect
from traffic import centre, world


def cover(m, r, tone):
    """Cast iron cover in a recessed collar with two pick slots."""
    m.tube('grit_4f5150', (0,0,-.052), (0,0,.008), r+.056, n=32)
    m.tube('frame', (0,0,.007), (0,0,.013), r+.019, n=32)
    m.tube(tone, (0,0,.011), (0,0,.017), r, n=32)
    m.tube('steel', (0,0,.016), (0,0,.019), .21*r, n=18)
    for k in range(16):
        a = k*tau/16
        m.box('grit_777775', r*.578*cos(a), r*.578*sin(a), .016, r*.562, .012, .005, k*22.5)
    for sign in (-1,1):
        m.box('dark', sign*.77*r, 0, .019, .036, .089, .004)


def drain():
    m = Mesh()
    m.box('grit_424544', 0,0,-.074,.36,.664,.084)
    m.box('dark',0,0,.008,.322,.621,.004)
    for i in range(11):
        m.box('steel',0,(i-5)*.054,.011,.312,.028,.006)
    m.box('grit_787a78',0,0,.011,.032,.604,.007)
    return m


def gate(site, asphalt, turf, dst):
    # GateDec back-projection against the gate grade. Observed rectangle
    # corners have greater depth uncertainty than their horizontal separation.
    m = Mesh()
    u, v = 12.173, 27.172
    patch = rect(SOUTH,u,v,3.026,7.254)
    asphalt.transfer(m,'grit_535656',[patch],.0027)
    border = [rect(SOUTH,u+s*1.51,v,.041,7.254) for s in (-1,1)]
    border += [rect(SOUTH,u,v+s*3.612,2.99,.037) for s in (-1,1)]
    asphalt.transfer(m,'grit_3e4040',border,.0046)
    for x,y,skin,tone in ((11.974,30.775,asphalt,'grit_91928f'),
                          (-14.125,20.515,turf,'grit_838580'),(12.330,20.506,turf,'grit_838580')):
        p = pose(SOUTH,x,y)
        disc = Mesh(p,float(skin.height(*p[:2])))
        cover(disc,.358,tone)
        m.merge(disc)
    arrow = []
    for x in (-23.51,-19.89):
        arrow.append(rect(SOUTH,x,18.212,.149,1.966))
        arrow.append(sh.Polygon([xy(SOUTH,x+a,b) for a,b in ((-.416,17.372),(.416,17.372),(0.,16.270))]))
    asphalt.transfer(m,'crossing',arrow,.0091)
    # Southbound lane splitter behind Sanjiang Road. Leave both crossings
    # and the camera's flight into the median completely clear.
    line = centre(site,-1)
    rail = []
    for v in np.linspace(36.81,62.72,12):
        u = float(line(v))
        x,y = xy(SOUTH,u,v)
        z = float(asphalt.height(x,y))
        post = Mesh(pose(SOUTH,u,v),z)
        post.box('rubber',0,0,.0,.278,.461,.115,taper=(.71,.84))
        post.box('post',0,0,.109,.089,.089,.713)
        post.box('frame',0,0,.809,.111,.111,.033)
        post.box('paint_729084',0,0,.837,.098,.098,.077,taper=(.87,.86))
        m.merge(post)
        rail.append(np.array([x,y,z]))
    for p,q in zip(rail,rail[1:]):
        for h in (.193,.759):
            m.bar('post',p+[0,0,h],q+[0,0,h],.046)
        for t in np.arange(1,11)/11:
            a = p+t*(q-p)
            m.bar('white',a+[0,0,.191],a+[0,0,.757],.031,.023)
    for p in [rail[0],rail[-1]]:
        for j in range(4):
            m.tube('ruby' if j%2==0 else 'post', p+[0,0,.146*j+.132],
                   p+[0,0,.146*j+.281],.079,.075,n=10)
    m.save(dst,'GateRoadworks','AvenueWalk')


def kerbs(site, asphalt, dst):
    r = np.random.default_rng(401)
    m = Mesh()
    drain().save(dst,'gully_iron','AvenueWalk',prototype=True)
    metal = Mesh()
    cover(metal,.301,'grit_686b6b')
    metal.save(dst,'manhole_iron','AvenueWalk',prototype=True)
    rules = [71.45,128.03,139.6,149.68,202.51,264.77,286.11,336.83]
    for side in (-1,1):
        path = centre(site,side)
        for u in (-3.39,3.39):
            y = np.arange(41.+(u>0)*4.88,335.,13.43)
            y += r.uniform(-.93,.93,len(y))
            y = y[np.min(abs(y[:,None]-rules),axis=1)>4.21]
            a = world(np.column_stack((path(y)+u,y)))
            z = asphalt.height(*a.T)
            for pt,h in zip(a,z):
                if np.isfinite(h):
                    m.instance('gully_iron',*pt,h,radians(SOUTH[2]))
        for y in (84.31,119.21,163.78,215.34,277.76,312.15):
            u = float(path(y)) - side*1.218
            x,w = xy(SOUTH,u,y+side*.337)
            z = float(asphalt.height(x,w))
            if np.isfinite(z):
                m.instance('manhole_iron',x,w,z,r.uniform(0,tau))
    # The yellow-black inset at a crossing is modelled as a thin rumble
    # marking. There is no measured height to justify a suspension impulse.
    ribs, yellow = [], []
    for side in (-1,1):
        path = centre(site,side)
        for y in (121.732,156.148):
            x = float(path(y))
            for i in (-1,1):
                cx = x+i*1.89
                ribs.append(rect(SOUTH,cx,y,3.491,.39))
                for j in range(8):
                    yellow.append(rect(SOUTH,cx+(j-3.5)*.434,y,.189,.372))
    asphalt.transfer(m,'rub_292a2a',ribs,.010)
    asphalt.transfer(m,'yellow',yellow,.013)
    m.save(dst,'Stormwater','AvenueWalk')
