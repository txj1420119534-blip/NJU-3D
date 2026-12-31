"""Visible anchors and clearance reservations for the western hill.

Metres in dining.world. The ray / terrain candidates in glade_fit are
adjusted to the local grade, object radii, bin pad and road kerbs. These
are image-period details, not a measured tree inventory.
"""
from math import hypot
import numpy as np

import dining as d
import trail
import bamboo_edge

WOOD="hillBamboo"
YARD="hillGarden"
STREET="hillEdge"

# Name, base, height above soil. Heights inferred from the two ends in a
# single photo are sensitive to reading the exact foot. Tall rods include
# a simplified group of fixtures. No functional devices are modelled.
LAMPS=[
    ("path",81.968,-60.81,2.283),("path",98.75,-60.276,2.278),
    ("path",111.96,-62.423,2.285),("path",81.951,166.27,2.819),
    ("lane",67.937,-73.312,3.793),("lane",67.152,-50.051,4.061),
    ("lane",68.307,32.08,3.724),("lane",69.164,52.031,4.214),
    ("lane",69.981,88.19,4.142),("lane",70.184,125.82,4.118),
    ("lane",69.32,159.757,4.256),
    ("post",67.287,-54.382,4.474),("post",68.542,43.192,4.213),
    ("post",70.631,167.211,4.964)]
COATS=[(68.138,-61.067),(68.348,-59.972),(67.838,-61.963)]
CASES=[(77.447,-45.383,1.819,.913,1.984), (70.616,40.163,.935,.508,.908),
       (72.447,170.186,.637,.528,1.016)]
MIRROR=(66.239,172.887,3.056)
MARKS=[(78.753,-60.544,.525),(88.666,-63.988,.627),(59.1,-57.232,.558)]
BOARDS=[(79.806,44.703),(76.331,167.901)]
# Fastigiate canopy, thinner saplings and the row of whitewashed
# trunks on the verge across from the blue doors.
TREES=[
    ("winter",60.709,-66.774,12.148,1.11),("winter",59.962,-59.891,13.416,4.32),
    ("winter",68.954,-71.793,13.118,2.1),("winter",68.61,-83.87,12.794,5.18),
    ("winter",68.9,-98.575,13.423,1.29),("winter",68.832,-114.231,13.39,2.62),
    ("winter",67.521,-40.741,11.79,2.47),("winter",67.975,-31.138,11.323,3.127),
    ("winter",68.257,-15.412,10.717,4.219),("winter",68.862,-1.554,11.713,.952),
    ("winter",69.112,14.337,11.902,3.64),("winter",58.851,32.23,11.69,2.754),
    ("spire",89.24,-64.718,17.676,3.324),("spire",95.873,-65.281,14.731,.844),
    ("spire",81.279,39.073,15.438,4.808),("spire",83.56,51.311,12.989,1.043),
    ("winter",71.277,162.035,12.66,3.78),("spire",74.311,168.683,13.344,5.364),
    ("lean",60.243,164.413,4.857,2.39),("lean",38.524,165.344,4.863,5.648),
    ("lean",71.35,157.882,5.016,3.153),("lean",68.492,174.621,5.007,5.261),
    ("winter",72.423,175.352,9.01,.33),
    ("plum",46.291,192.623,4.84,3.215),("plum",51.497,188.016,4.331,.229),
    ("young",57.831,193.263,3.588,4.781),("plum",71.097,204.108,4.748,2.099),
    ("plum",67.527,210.94,4.364,5.339)]
for i,(x,y,h) in enumerate([
        (70.061,-68.679,3.413),(71.661,-68.755,3.227),
        (73.727,-68.936,3.582),(75.523,-68.806,3.199),
        (75.79,-66.583,2.371),(77.354,-66.934,2.868),
        (78.783,-67.661,3.135),(80.221,-67.571,2.743),
        (81.963,-66.692,2.991),(72.276,36.375,5.01),(71.46,37.721,3.357)]):
    TREES.append(("young" if y<0. else "scrub",x,y,h,2.397*i))
TREES.extend(bamboo_edge.TRUNKS)


def paving():
    """Margins of the masonry, retaining the changing width at the mouth."""
    import shapely as sh
    import bamboo_lane as ridge
    import rear_lane as street
    paved=[]
    for rows in trail.guide(trail.profiles())["slabs"].values():
        q=np.asarray(rows)
        left=q[:,:2]+q[:,3:]
        right=q[:,:2]-q[:,3:]
        paved.append(sh.Polygon(np.vstack((left,right[::-1]))).buffer(0))
    paved.extend([sh.LineString([d.local(x,y) for x,y in ridge.RIDGE]).buffer(1.33),
                  sh.LineString(street.AXIS).buffer(.5*street.WIDTH),
                  sh.LineString(street.CAP).buffer(2.35),
                  sh.LineString(street.CROSS).buffer(2.54),
                  sh.LineString(street.SPUR).buffer(1.34)])
    return sh.union_all(paved)


def fixtures():
    for name,x,y,h in LAMPS:yield name,x,y,.173
    for x,y,w,l,h in CASES:yield "box",x,y,.5*hypot(w,l)
    for x,y in COATS:yield "bins",x,y,.413
    for x,y,_ in MARKS:yield "stake",x,y,.102
    for x,y in BOARDS:yield "marker",x,y,.417
    for x,y,_,_ in bamboo_edge.RED:yield "wrap",x,y,.316
    yield "mirror",*MIRROR[:2],.236
    for k,x,y,h,angle in TREES:
        yield k,x,y,.235 if k in ("spire","winter","scrub") else .177


class Grade:
    """Exact triangle interpolation of both terrain and local soil fill."""
    def __init__(self,s):
        self.s=s
        self.grids=tuple(s.hill_ground.values())

    @staticmethod
    def interpolate(height,a,b):
        i=np.floor(a).astype(int)
        j=np.floor(b).astype(int)
        u=a-i
        v=b-j
        z00=height[i,j]
        z11=height[i+1,j+1]
        z01=height[i,j+1]
        z10=height[i+1,j]
        return (1.-np.maximum(u,v))*z00+np.minimum(u,v)*z11+np.maximum(u-v,0.)*z10+np.maximum(v-u,0.)*z01

    def points(self,u,v):
        s=self.s
        a,b=d.world(u,v)
        h=self.interpolate(s.zz.T,(a-s.X[0])/s.step,(b-s.Y[0])/s.step)-d.Z
        for q in self.grids:
            x=q[:,0,0]
            # Columns slide laterally along the path but retain constant
            # spacing within each section. Undo that shear before picking
            # the triangle on the 00-to-11 diagonal.
            i=(u-x[0])*((len(x)-1)/(x[-1]-x[0]))
            j=(v-np.interp(u,x,q[:,0,1]))/.247
            mask=(i>=0)&(i<len(x)-1)&(j>=0)&(j<q.shape[1]-1)
            if np.any(mask):
                soil=self.interpolate(q[:,:,2],i[mask],j[mask])
                h[mask]=np.maximum(h[mask],soil)
        return h

    def __call__(self,u,v):
        return float(self.points(np.array([u]),np.array([v]))[0])


def renew(x,y):
    """Replace only the old illustrative stock in the three forest belts."""
    if not -588.<x<-493. or not -268.32<y<64.88:return False
    u,v=d.local(x,y)
    if 44.1<u<83. and 170.93<v<207.38:return True
    if 69.45<u<85. and -108.655<v<156.822:return True
    if not 66.<u<119.3:return False
    return (-79.956<v<-47.09 or
            u<110.85 and 30.08<v<70.91 or
            u<99.89 and 152.77<v<177.84)


# Individual plants below are an interpretation of the *edges* of
# stands seen from 2-11, 2-12 and 3-10, not surveyed stem locations.
# Offsets are from path centre, positive toward the northern bank.
PATCHES=[
    # Path, start, end, side, near edge, outer edge, nominal spacing.
    ("South",75.62,91.3,1,3.92,14.9,1.537),
    ("South",82.52,102.7,1,2.31,4.55,1.217),
    ("South",91.1,117.71,1,2.15,12.2,1.729),
    ("South",68.42,89.2,-1,9.23,16.86,1.739),
    ("South",89.3,117.71,-1,2.33,14.44,1.697),
    ("Bend",73.68,109.5,1,2.28,12.37,1.633),
    ("Bend",75.37,109.5,-1,2.21,13.98,1.619),
    ("Bend",72.41,83.94,-1,8.94,15.68,1.603),
    ("North",73.03,96.85,1,2.11,12.31,1.514),
    ("North",73.11,96.78,-1,2.08,11.28,1.611)]

def stands():
    from math import tau
    from random import Random

    import shapely as sh
    from rear_lane import TREES as avenue

    bed=trail.guide(trail.profiles())["banks"]
    def centre(k,x):
        rows=np.array(bed[k])
        return np.interp(x,rows[:,0],rows[:,1])
    r=Random(663391)
    reserve=paving()
    sh.prepare(reserve)
    roots=[(x,y,rad) for _,x,y,rad in fixtures()]
    roots.extend((x,y,.46) for x,y in avenue)
    cells={}
    result=[]
    def plant(name,x,y,high,rad):
        cell=int(x),int(y)
        if sh.dwithin(reserve,sh.Point(x,y),rad+.254):return
        if any(hypot(x-u,y-v)<s+rad+.202 for u,v,s in roots):return
        i,j=cell
        for a in range(i-2,i+3):
            for b in range(j-2,j+3):
                for u,v,s in cells.get((a,b),()):
                    if hypot(x-u,y-v)<s+rad:return
        cells.setdefault(cell,[]).append((x,y,rad))
        result.append((name,x,y,high,r.uniform(0,tau),rad))

    # Selected points near faces of the panoramas. Taller behind,
    # with green bare culms near the lamp and a low golden screen at 19.
    for x,y,h in ((77.38,-56.96,10.69),(78.12,-58.63,11.71),
                  (79.54,-58.67,10.34),(80.87,-59.58,10.78),
                  (82.77,-59.75,11.37),(83.52,-60.149,9.711)):
        plant("jade",x,y,h,.614)
    for side,x0,x1 in ((-1,73.91,81.52),(1,71.16,82.27)):
        for j in range(3):
            for x in np.arange(x0,x1,.855):
                x+=r.uniform(-.212,.212)
                v=centre("Bend",x)+side*(2.342+j*.883+r.uniform(-.32,.29))
                h=r.uniform(3.2,5.)*(1.+j*.131)
                plant("gold" if side==1 else "hedge",x,v,h,.391)
    # A staggered grid with local jitter. The first row has closer
    # node spacing and smaller leaves than the silhouettes behind it.
    for k,x0,x1,sign,d0,d1,gap in PATCHES:
        for j,a in enumerate(np.arange(d0,d1,gap*.891)):
            for xi in np.arange(x0+.47*gap*(j%2),x1,gap):
                x=xi+gap*r.uniform(-.334,.367)
                step=a+gap*r.uniform(-.312,.45)
                y=centre(k,x)+sign*step
                if k=="North" and x>92. and y>171.9:continue
                if k=="South" and sign<0 and x<91. and step<5.5:continue
                if k=="South" and sign==1 and x<79. and y<(-.45*x-22.49):continue
                h=r.uniform(9.476,12.271)+.087*step
                if k=="North":h+=.644
                if k=="Bend" and x<77.05 and step<7.:h*=.784
                detailed=step<=4.501 or (k=="South" and x<87.688 and sign>0 and step<7.4)
                if detailed:
                    kind=r.choice(("jade","old","jade","ash") if k!="North"
                                  else ("ash","old","cold","cold"))
                else:kind=r.choice(("deep","deep","screen"))
                plant(kind,x,y,h,.642 if detailed else .618)
    # Extra screen peeping from the side, but keep the orchard open.
    for j in range(62):
        plant("screen",r.uniform(75.1,80.25),r.uniform(173.24,196.87),
              r.uniform(9.3,12.21),.634)
    # Clumps with a woody base, deliberately asymmetrical on the two steps.
    for k,x0,x1,side,n in (("North",75.,89.,1,8),("North",74.,87.,-1,17),
                            ("South",78.,95.,1,39),("South",90.,103.,-1,19),
                            ("Bend",78.,99.,-1,53),("Bend",73.,98.,1,47)):
        for j in range(n):
            x=r.uniform(x0,x1)
            y=centre(k,x)+side*r.uniform(1.92,5.895)
            plant("fern" if j%3 else "frost",x,y,r.uniform(.419,1.785),.332)
    # The two small plaques are visible through a gap at eye level.
    # Reserve that line of sight, including the area behind the pole.
    corridors=[sh.LineString([eye,board]) for eye,board in
               zip(((62.225,42.166),(64.568,165.637)),BOARDS)]
    def visible(k,x,y,h,a,radius):
        if k in ("fern","frost") and 75.44<x<80.4 and -61.7<y<-58.4:return False
        return all(line.distance(sh.Point(x,y))>.922 for line in corridors)
    result=bamboo_edge.limits(result,roots,reserve)
    return [item for item in result if visible(*item)]


def windows():
    import clinic
    import rear
    views=trail.windows()
    cameras=list(clinic.sensor_cameras())
    def add(key,slot,face,pose,n,x,y,w,h,zoom):
        deck,left,top,right,bottom=[round(k*zoom) for k in (n,x,y,x+w,y+h)]
        views[key]=slot,face,pose,deck,left,top,right-left,bottom-top
    hill=d.campus(rear.EYE["3-10"])
    add("HillEastEnd","3-10","l",hill,5120,647,1785,1410,665,.74)
    add("HillWard","3-13","f",cameras[3],8704,296,5740,1411,916,.71)
    add("HillGarden","2-17","b",cameras[4],8704,732,6664,1060,891,.69)
    add("HillCurtain","2-12","r",d.campus(rear.EYE["2-12"]),2560,0,0,2560,2560,.36)
    return views
