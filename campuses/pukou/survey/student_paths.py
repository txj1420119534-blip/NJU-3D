"""Student paths below the upper terraces.

Local avenue coordinates. The guide supplies topology. N6, W5, N4,
S3 and several fragments beside 1 and 2 also have optical constraints,
see student_check.py. Elevations are interpolated design estimates.
Each row has a width, surface, name, and a list of (east,north,subgrade).
"""
from functools import lru_cache
import numpy as np
import shapely as sh
from verge import spline
import green
import gables as g

KEY="studentpaths"
LEVEL=.094
GATE=(-275.426,3.724,.418)
SEVEN=(-281.332,22.93,.194)
CROSS=(-309.471,-15.686,1.956)
FORK=(-309.447,-45.753,2.61)
WALL=(-309.552,-63.345,2.429)
FOUR=(-332.778,-97.042,3.419)
EAST=(-258.072,-69.627,1.951)
CORNER=(-254.424,-45.689,1.981)

PATHS={
    "siyuan":(6.18,"asphalt","思源南",[
        (-161.,-44.,-.904),(-194.66,-44.065,-.904),(-205.18,-43.741,-.777),
        (-213.97,-40.212,-.509),(-230.913,-26.191,-.043),(-247.113,-17.33,.104),
        (-261.28,-5.982,.311),(-268.655,.029,.42),GATE,
        (-279.028,8.983,.36),(-280.8,15.091,.26),SEVEN,(-284.754,39.347,-.172),
        (-290.322,54.45,-.731),(-297.474,67.988,-.82),(-305.,79.,-.82),
        (-318.87,88.019,-.818),(-343.,96.,-.82),(-380.,100.,-.812)]),
    "n6":(4.21,"walk","六舍北弯道",[
        (-397.,-22.193,2.916),(-375.,-22.058,2.811),(-363.,-22.126,2.637),
        (-352.073,-22.741,2.429),(-343.175,-22.538,2.312),(-334.938,-21.673,2.286),
        (-317.827,-18.787,2.163),CROSS,(-303.337,-12.812,1.784),
        (-294.836,-7.813,1.345),(-287.471,-3.872,.927),(-280.458,.788,.61),GATE]),
    "n7":(3.136,"aggregate","七舍北径",[
        (-356.86,5.744,.14),(-356.647,11.729,.117),(-354.077,15.31,.083),
        (-345.39,19.904,.033),(-338.071,22.72,.004),(-326.172,23.05,.008),
        (-306.,22.847,.006),(-289.18,22.939,.141),SEVEN]),
    "n4":(2.887,"walk","四舍北径",[
        (-401.204,-97.029,4.382),(-384.,-97.061,3.476),(-361.417,-97.115,3.523),
        FOUR,(-309.82,-97.1,3.853)]),
    "w5":(3.026,"deck_brick","四五舍东山墙",[
        (-333.038,-115.494,3.441),(-332.984,-108.864,3.517),FOUR,
        (-332.402,-86.16,3.21),(-332.144,-76.425,3.031),
        (-332.238,-71.477,3.013),(-335.106,-69.341,3.033),
        (-347.953,-69.149,3.052),(-369.068,-69.114,3.06),
        (-384.196,-69.118,3.141),(-399.665,-69.13,3.902)]),
    "spine":(3.477,"aggregate","六舍与三舍之间",[
        (-309.872,-106.832,4.912),(-309.82,-97.1,3.853),(-309.662,-82.24,2.633),
        WALL,FORK,(-309.472,-29.484,2.491),(-309.517,-21.245,2.234),CROSS]),
    "n3":(3.42,"aggregate","三舍北径",[
        (-309.494,-24.475,2.418),(-295.23,-24.365,1.933),(-270.566,-24.711,1.931),
        (-261.037,-25.776,1.899),(-256.711,-28.44,1.867),(-254.231,-32.288,1.846),
        CORNER]),
    "s3":(2.971,"deck_brick","三舍南砖径",[
        FORK,(-300.719,-45.695,1.976),(-288.433,-45.96,1.967),
        (-278.903,-45.784,1.981),(-261.984,-45.782,1.958),CORNER]),
    "n1":(2.815,"walk","一舍北径",[
        CORNER,(-250.995,-45.774,1.991),(-244.305,-46.471,2.021),
        (-238.984,-45.992,2.012),(-232.01,-46.155,1.977),(-226.671,-46.851,1.927)]),
    "n2":(3.102,"walk","二舍北径",[
        WALL,(-299.199,-63.262,1.966),(-286.11,-63.091,1.821),
        (-270.61,-63.546,1.795),(-263.71,-64.12,1.835),(-260.3,-66.423,1.887),EAST]),
    "s1":(3.096,"walk","一舍南径",[
        EAST,(-253.376,-69.11,1.953),(-242.08,-68.842,1.982),
        (-231.558,-68.661,2.018),(-222.61,-68.741,2.128)]),
    "e2":(3.928,"asphalt","二舍东 · 接育英路",[
        (*green.LIMB[-1],4.467),(-261.388,-109.231,3.947),(-257.787,-103.414,3.336),
        (-256.319,-96.737,2.703),(-255.322,-82.418,2.037),
        (-255.806,-76.892,1.911),(-256.953,-72.33,1.88),EAST])
}

@lru_cache(maxsize=2)
def network(extended=False):
    from shapely.ops import substring
    roads={k:spline([p[:2] for p in controls],.5)
           for k,(_,_,_,controls) in PATHS.items()}
    if not extended:
        # The 3-09 fence closes both walks on the dormitory side of
        # the retaining bank. Keep the curve beyond the ends only for
        # grade interpolation and deterministic planting seeds.
        for name,pt in (("n4",(-383.718,-97.061)),("w5",(-383.774,-69.118))):
            line=roads[name]
            t=line.project(sh.Point(*pt))
            roads[name]=substring(line,t,line.length) if name=="n4" else substring(line,0.,t)
    return roads


def edge(name,side):
    line=network()[name]
    if side==0:return line
    if name!="n6":return line.offset_curve(side*PATHS[name][0]*.5)
    # The pale pavement fans out under the trees and tightens to the
    # east. Width readings are weaker in the leafless crowns to the west.
    pts=sh.get_coordinates(line.segmentize(.47))
    vectors=np.gradient(pts,axis=0)
    normals=np.c_[-vectors[:,1],vectors[:,0]]/np.linalg.norm(vectors,axis=1)[:,None]
    widths=np.interp(pts[:,0],[-365.,-352.,-343.,-335.,-320.,-311.,-302.,-292.,-280.],
                     [4.918,5.274,5.511,6.14,5.52,5.212,4.24,4.378,4.21])
    return sh.LineString(pts+normals*(side*.5*widths[:,None])).simplify(.006)


@lru_cache(maxsize=2)
def patches(extended=False):
    """Return a single junction mesh with disjoint top surfaces."""
    shapes={}
    for k,line in network(extended).items():
        w,mat,_,_=PATHS[k]
        shape=line.buffer(w*.5,cap_style="round" if k=="e2" else "flat")
        if k=="n6":shape=sh.Polygon([*edge(k,1).coords,*edge(k,-1).coords[::-1]])
        if not shape.is_valid:raise ValueError("Path crosses itself "+k)
        shapes[mat]=shapes[mat].union(shape) if mat in shapes else shape
    full=sh.union_all(list(shapes.values())).buffer(.93).buffer(-.93).simplify(.008)
    top={}
    rest=full
    for k in ("asphalt","deck_brick","aggregate"):
        top[k]=rest.intersection(shapes[k].buffer(.011))
        rest=rest.difference(top[k])
    top["walk"]=rest
    return full,top


def grade(s):
    """Fit a smooth surface to plinths and road profiles on the native DEM.

    A constant-height rectangular apron across these roads would put
    the road above the southern windows of 7 and under the doors of 6.
    Keep sport, library, Yuying Rd, the bicycle bays and upper terraces.
    """
    from scipy.sparse import diags,kron,eye
    from scipy.sparse.linalg import spsolve
    from scipy.interpolate import PchipInterpolator
    k=(s.xx>=-414)&(s.xx<=-148)&(s.yy>=-120)&(s.yy<=112)
    x,y=s.xx[k],s.yy[k]
    ny,nx=len(np.unique(y)),len(np.unique(x))
    old=s.zz[k].copy()
    # Fix the outer two rows. Most slope correction is in the unmeasured
    # yards, never in the indoor or fixed stair grids.
    def unit(a):return np.clip(a,0.,1.)
    w=unit((x+408.)/14.)*unit((-x-202.)/15.)*unit((y+116.)/12.)
    w*=unit((72.-y)/18.)
    w*=np.maximum(unit((-x-247.)/11.),unit((-y-7.)/14.))
    w*=np.maximum(unit((x+307.)/9.),unit((35.-y)/12.))
    w*=np.maximum(unit((-x-223.)/16.),unit((y+96.)/19.))
    w*=np.maximum(unit((x+299.)/16.),unit((y+107.96)/9.))
    w*=np.maximum(unit((x+341.)/9.),unit((y+102.)/8.))
    w*=np.maximum(unit((-x-282.)/11.),unit((59.-y)/7.))
    w*=np.maximum(unit((x+312.)/10.),unit((64.-y)/8.))
    points=sh.points(x,y)
    mass=np.full(len(x),.083)
    rhs=mass*old
    dx,dy=np.diff(x.reshape(ny,nx)),np.diff(y.reshape(ny,nx),axis=0)
    if np.any(dx!=s.step) or np.any(dy!=s.step):raise ValueError("Irregular grid")
    cells=sh.polygons(np.stack((x,y),-1).reshape(ny,nx,2)[:-1,:-1].reshape(-1,1,2)
                      +np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])*s.step)
    strength=np.zeros((ny-1,nx-1))
    gradients=np.zeros((2,ny-1,nx-1))
    for name,line in network(extended=True).items():
        width,_,_,ref=PATHS[name]
        if name=="n6":width=6.14
        c=np.asarray(ref)
        stations=sh.line_locate_point(line,sh.points(c[:,:2]))
        t=sh.line_locate_point(line,points)
        elevation=PchipInterpolator(stations,c[:,2])
        h=elevation(np.clip(t,0.,stations[-1]))
        d=sh.distance(line,points)
        reach=unit((width/2+1.21*s.step-d)/s.step)
        power=reach**2*(9.5 if name=="n1" else 8.19 if name=="siyuan" else 3.333)
        # Sample at cell centres. Include both edges of a grid cell on
        # bends, where a road shoulder can be much steeper than its axis.
        t=sh.line_locate_point(line,sh.centroid(cells))
        b=sh.get_coordinates(sh.line_interpolate_point(line,np.minimum(t+.47,line.length)))
        u=sh.get_coordinates(sh.line_interpolate_point(line,np.maximum(t-.47,0.)))
        f=(b-u)/np.linalg.norm(b-u,axis=1)[:,None]
        G=sh.dwithin(cells,line,width*.5+.105)*26.1
        gradients+=(f.T*(G*elevation(t,1))).reshape(gradients.shape)
        strength+=G.reshape(strength.shape)
        zone=unit((width/2+9.21-d)/3.351)
        if name=="n4":
            zone*=np.maximum(unit((y+104.)/3.4),unit((y+111.)/4.)*unit((-x-380.)/8.))
        if name=="spine":zone*=unit((y+108.)/4.)
        if name=="w5":zone*=unit((y+120.)/4.)*np.maximum(unit((x+341.)/4.),unit((y+97.)/8.))
        if name=="siyuan":
            zone*=unit((107.-y)/3.)*unit((-x-151.)/5.)
            zone*=np.maximum(unit((60.-y)/4.),unit((-x-284.)/4.))
        if name=="e2":zone*=unit((y+116.)/4.)
        w=np.maximum(w,zone)
        mass+=power
        rhs+=power*h
    for i in range(1,8):
        u,v=g.local(i,x,y)
        for j in range(g.count(i)):
            a,b,_=g.offset(i,j)
            dx=abs(u-a-.5*g.WIDTH)-.5*g.WIDTH-1.18
            dy=abs(v-b-5.005)-7.518
            d=np.hypot(np.maximum(0.,dx),np.maximum(0.,dy))
            power=31.*unit(1.-d/(.746*s.step))**2
            mass+=power
            rhs+=power*(g.plinth(i,j)-.412)
    # Penalize changes of slope, including across the cell diagonal.
    def diff(n,d):
        return diags(([-1.,1.] if d==1 else [1.,-2.,1.]),np.arange(d+1),
                     shape=(n-d,n),format="csr")
    dx,dy=kron(eye(ny),diff(nx,1)),kron(diff(ny,1),eye(nx))
    dxx,dyy=kron(eye(ny),diff(nx,2)),kron(diff(ny,2),eye(nx))
    dxy=kron(diff(ny,1),diff(nx,1))
    edge=(1.-w)**5*5.1
    H=diags(mass+edge)+.108*(dx.T@dx+dy.T@dy)
    H+=.798*(dxx.T@dxx+dyy.T@dyy+2.*dxy.T@dxy)
    for D,grad,axis in zip((dx,dy),gradients,(0,1)):
        def edge_sums(values):
            return (np.insert(values,0,0.,axis=axis)+np.insert(values,values.shape[axis],0.,axis=axis)).ravel()
        H+=D.T@diags(edge_sums(strength))@D
        rhs+=D.T@(edge_sums(grad)*s.step)
    # The grade at the end of the spine follows the bench in front of
    # the bicycle bay. Avoid a drop across the seam between the DEMs.
    q=unit((y+113.)/4.)*unit((-y-80.)/6.)*unit((6.415-abs(x+310.))/2.68)
    target=np.interp(y,[-112.,-108.,-104.,-100.,-96.,-92.,-88.,-84.,-80.],
                     [4.965,5.023,4.574,4.126,3.71,3.252,2.827,2.466,2.369])
    weight=q*65.
    H+=diags(weight)
    rhs+=weight*target
    # The last narrow section of the first path is bounded on the
    # south by the apron and on the north by a separate planted slope.
    q=unit((y+52.)/2.)*unit((-y-40.)/4.)*unit((x+246.)/7.)*unit((-x-220.)/4.)
    target=np.interp(x,[-246.,-233.,-228.,-224.],[2.018,1.939,1.813,1.624])
    H+=diags(39.*q)
    rhs+=39.*q*target
    value=spsolve(H.tocsc(),rhs+edge*old)
    # Cut the narrow bank immediately below the two eastern balconies,
    # retaining the curb at the junction with the Siyuan service road.
    q=unit((x+306.)/5.94)*unit((-x-285.7)/6.993)
    value-=q*unit(1.-abs(y)/4.)*np.maximum(0.,value+.026)
    if s.step==8:
        # A single coarse cell also spans the street and the terrace at
        # block 3. Preserve the east landing here instead of letting the
        # north bank cut obliquely through the bottom riser.
        q=unit((x+304.)/16.)*unit((-x-248.)/16.)
        t=unit((y+40.)/8.)*unit((-y-16.)/8.)
        shelf=np.interp(x,[-296.,-264.,-256.],[1.868,1.793,1.694])
        value+=q*t*np.maximum(0.,shelf-value)
        # The coarse diagonal can span both 7's south balcony and a
        # piece of the N6 path. Give the two windows on the low wing
        # precedence over the photographic street gradient here.
        q=unit((x+352.)/15.)*unit((-x-295.)/9.)
        value-=q*unit(1.-abs(y)/8.)*np.maximum(0.,value+.243)
    s.zz[k]+=w*(value-old)
