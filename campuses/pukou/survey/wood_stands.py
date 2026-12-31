"""One reproducible seasonal illustration for the Bamboo Hill envelope."""
from collections import defaultdict
from math import floor,hypot,cos,sin,tau
from random import Random
import numpy as np
import shapely as sh

import hillwood as a
import ridge_steps as r
import yun_lane as y
import banks
import sentry_site as yard
import wood_pole


def clearings():
    # Keep the pole, annex and access roads out of the sample. Allow
    # headroom for two walks as well as a shoe-width off-centre line.
    west=sh.LineString(r.TRAIL+[r.start()])
    climb=sh.LineString([r.start(),*[v[:2] for v in r.flight()]])
    arc=sh.LineString([r.flight()[-1][:2],banks.LINE[0]])
    hospital=sh.LineString([(-641.,112.),(-564.,112.),(-555.,72.),(-537.,51.)])
    return sh.union_all([
        y.join().buffer(3.18),sh.LineString(r.LINK).buffer(1.33),
        west.buffer(r.PATH*.5+.04),climb.buffer(r.WIDTH*.5+.056),
        arc.buffer(2.77),sh.LineString(banks.LINE[:2]).buffer(banks.WIDTH/2+.13),
        sh.LineString(yard.WAY).buffer(3.97),hospital.buffer(1.61),
        sh.Point(*r.LAMP).buffer(.553),
        sh.Point(wood_pole.X,wood_pole.Y).buffer(6.91)])


def specimens():
    """(family, X, Y, height, heading) before rotating the campus."""
    area=a.belt()
    cuts=clearings()
    sh.prepare(area)
    sh.prepare(cuts)
    rows=[]
    bank=defaultdict(list)
    r0=Random(570002)

    def plant(kind,x,y,h,d,buffer,angle=None):
        if not sh.contains_xy(area,x,y):return False
        x,y=round(x,3),round(y,3)
        if sh.contains_xy(cuts,x,y) or sh.Point(x,y).distance(cuts)<buffer:return False
        if kind in ("bramble","shade"):
            # Both shrub models spread by at most .692 of their height.
            # Clip the size to the available soil, including the outer
            # foliage, rather than checking just the stem at eye level.
            h=min(h,(sh.Point(x,y).distance(cuts)-.139)/.716)
        i,j=floor(x/7.),floor(y/7.)
        for k in range(i-2,i+3):
            for l in range(j-2,j+3):
                for u,v,reach in bank[k,l]:
                    if hypot(u-x,v-y)<(reach+d)*.5:return False
        bank[i,j].append((x,y,d))
        rows.append((kind,x,y,round(h,3),round(r0.uniform(0.,tau) if angle is None else angle,5)))
        return True

    for i,(x,y) in enumerate(a.TREES):
        if not plant(("spire","sparse")[i%2],x,y,a.PAIRS[i][-1],6.,.353):
            raise ValueError(("Fitted stem blocked",i))
    # More distant vertical accents estimated from the three skylines.
    for x,y,h in ((-610.58,149.81,22.47),(-603.21,153.23,18.57),(-593.863,144.218,21.46),
                  (-589.37,150.48,22.39),(-580.36,143.77,23.74),(-550.33,140.02,21.26),
                  (-533.24,158.32,27.61),(-535.67,170.56,26.49),
                  (-565.77,174.05,25.781),(-568.22,195.38,27.32),
                  (-573.53,185.922,24.03),(-578.78,207.03,28.91)):
        plant(r0.choice(("spire","sparse")),x,y,h,6.4,.757)
    for i in range(23):
        x=-614.43+5.265*i
        y=180.3+(x+614.)*.532+6.187*sin(x*.142)
        plant(r0.choice(("spire","sparse")),x+r0.uniform(-1.,1.),y,r0.uniform(17.3,24.6),6.3,.613)

    # Dark trunks frame the north of the crest. The green mass visible
    # left of the lamp in 3-11 belongs mainly on the opposite bank.
    for x,y in [(-530.88,124.84),(-528.17,124.43),(-525.27,124.188),
                (-522.581,124.957),(-519.227,126.719)]:
        plant(r0.choice(("winter","winter","lean")),x,y,r0.uniform(8.72,11.872),2.137,.687)
    # Northern edge in the two winter views. Continue down the southern
    # slope along the high-NDVI belt, with lighter tips above the surface.
    def flush(x,y,h):
        near=sh.Point(x,y).distance(cuts)
        kind=r0.choice(("jade","straw")) if near<5.21 else "brake"
        return plant(kind,x,y,h,2.91 if kind=="brake" else 2.56,1.42)
    for x,y,h in a.LIMITS:flush(x,y,h)
    xs,ys,hs=np.array(a.LIMITS).T
    for j in range(2741):
        x=r0.uniform(-621.,-495.)
        y=r0.uniform(63.5,130.61)
        edge=float(np.interp(x,xs,ys))
        if y>edge or x< -556. and y<114.77:continue
        height=float(np.interp(x,xs,hs))
        flush(x,y,r0.uniform(.73,1.043)*height)

    # Bare roadside stems frame oblique views from the courts. Keep
    # one bend open rather than screening the upper lamp with a leaf ball.
    for i,row in enumerate(r.flight()):
        x,y,_,az=row
        for sign in (1,-1):
            if (i+(1 if sign==1 else 4))%6:continue
            d=r0.uniform(2.232,3.553)*sign
            plant("lean" if i%4 else "winter",
                  x-sin(az)*d,y+cos(az)*d,r0.uniform(8.43,12.03),2.37,.77)
    for j in range(2563):
        x=r0.uniform(-631.,-487.)
        y=r0.uniform(70.,248.)
        if y<float(np.interp(x,xs,ys))-1.37:continue
        near=sh.Point(x,y).distance(cuts)
        if near<2.59:
            k=r0.choice(("lean","winter","lean","ash"))
            plant(k,x,y,r0.uniform(6.72,12.13),3.65,.761)
        elif x>-528.6 and y<141. or y<118.:
            plant(r0.choice(("winter","lean","green")),x,y,r0.uniform(6.21,11.27),4.03,1.648)
        elif y>167. and x<-609.:
            plant(r0.choice(("ash","green","winter")),x,y,r0.uniform(7.66,13.2),5.264,1.58)
        else:
            k=r0.choices(("ash","green","brown","winter"),(3,3,4,2))[0]
            plant(k,x,y,r0.uniform(7.825,14.701),4.672,1.456)
    # A loose lower stratum. No filler in the dense southern bamboo.
    for j in range(869):
        x=r0.uniform(-629.,-490.)
        y=r0.uniform(101.,240.)
        if y<float(np.interp(x,xs,ys))-.1:continue
        plant(r0.choice(("bramble","shade")),x,y,r0.uniform(1.22,3.512),1.49,1.57)
    # The dark, leafless second screen below the mast breaks at the
    # step fan. Keep a pocket of light around the stone run.
    for j in range(622):
        x=r0.uniform(-534.,-490.)
        y=r0.uniform(94.,143.)
        if y<float(np.interp(x,xs,ys))+1. or 125.<y<135. and x>-514.:continue
        plant("winter",x,y,r0.uniform(5.285,10.875),2.082,1.472)
    if sh.Point(*a.CORNER[:2]).distance(cuts)<1.47:raise ValueError("Corner tree")
    rows.append(("winter",*a.CORNER))
    # Exclude candidates only *after* generating all the old poses.
    # This preserves the measured groups above the clinic.
    import vine_walk
    return [row for row in rows if not vine_walk.renew(row[1],row[2])]
