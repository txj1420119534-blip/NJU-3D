"""Lower quay at Du Xia. Sightlines from the two 2026 films and the 2021 oblique.

This is an observational reconstruction. The joints, planting, pipe work, end
conditions and underwater supports are design interpretations. The road graph
remains separate from these recovered pedestrian details.
"""
from math import ceil, radians, sin, cos, tau
import numpy as np
import shapely as sh

from mesh import Mesh,xy,pose
from shoreline import WALL_X as X, WALL_Y as Y, RETURN_X as W, BOARD_Z as Z, AXIS, WALK, ARC
from hydraulics import emitters, LEVEL
from alignment import OFFSET

WIDTH = 2.47
SPUR = (120.704, -35.08)
NORTH = ((86.62,28.35),(94.59,24.73),(96.33,21.6))
QUAY = ((W,Y-WIDTH/2),(X+WIDTH/2,Y-WIDTH/2),(X+WIDTH/2,47.82))
LOOKOUT = (SPUR,(130.83,-35.08))


def exclude():
    """Shared keep-out strips for reeds, lilies and tall grass."""
    return sh.union_all([sh.LineString([xy(AXIS,*p) for p in line]).buffer(radius)
                         for line,radius in [(QUAY,2.72),(LOOKOUT,2.43),(NORTH,2.36),
                                            (((102.2,-33.),(102.2,6.)),3.46)]])


def light(g,x,y,z):
    # The white square foot sits over a narrow pole and a black lantern.
    g.box('ivory',x,y,z-.12,.361,.361,.275)
    g.tube('paint_dddbcd',(x,y,z+.12),(x,y,z+.712),.104,.062,12)
    g.tube('ivory',(x,y,z+.705),(x,y,z+3.01),.062,.058,12)
    g.tube('frame',(x,y,z+3.),(x,y,z+3.47),.159,.151,12)
    g.tube('bulb',(x,y,z+3.372),(x,y,z+3.426),.161,n=12)
    g.tube('steel',(x,y,z+3.469),(x,y,z+3.543),.168,.065,12)
    g.sphere('ivory',(x,y,z+3.611),(.082,.082,.076),10,6)


def rail(g,a,b,z0=Z,z1=Z,count=None,omit_last=False):
    """Four horizontal tubes under a rectangular cap, as on #018, #023 and #028."""
    n = count or max(1,round(np.linalg.norm(np.subtract(b,a))/2.15))
    pts = np.linspace([*a,z0],[*b,z1],n+1)
    for x,y,z in (pts[:-1] if omit_last else pts):
        g.box('steel',x,y,z-.14,.077,.087,1.172)
        g.box('alum',x,y,z-.009,.14,.145,.036)
        for sign in (-1,1):
            g.tube('dark',(x+.049*sign,y+.047*sign,z+.022),
                   (x+.049*sign,y+.047*sign,z+.036),.009,n=6)
    for a,b in zip(pts,pts[1:]):
        g.bar('steel',a+[0.,0.,1.018],b+[0.,0.,1.018],.103,.067)
        for z in [.198,.409,.605,.811]:
            g.tube('frame',a+[0.,0.,z],b+[0.,0.,z],.021,n=8)


def segment(g,a,b,width=WIDTH,guard=(1,-1),seed=17):
    """Metered board courses following a true centreline with open ends."""
    dx,dy=np.subtract(b,a)
    length=np.hypot(dx,dy)
    direction=np.asarray([dx,dy])/length
    normal=np.asarray([-dy,dx])/length
    rng=np.random.default_rng(seed)
    n=round(length/.146)
    for j in range(n):
        u=j*length/n
        left=np.add(a,direction*(u+.0026))
        right=np.add(a,direction*(u+length/n-.0026))
        tag=rng.choice(['teak_old','teak_old','teak_cool','teak'])
        g.bar(tag,(*left,Z-.039),(*right,Z-.039),width,.078)
        if j%2==0:
            for side in (-1,1):
                p=(left+right)*.5+normal*side*(width*.5-.199)
                g.tube('dark',(*p,Z-.011),(*p,Z+.003),.009,n=6)
    n=max(1,ceil(length/2.75))
    for side in (-1,0,1):
        off=side*(width*.5-.119)*normal
        g.bar('teak_old',(*(a+off),Z-.178),(*(b+off),Z-.178),.18,.219)
        if side:
            off=side*(width*.5-.035)*normal
            g.bar('paint_703d31',(*(a+off),Z-.15),(*(b+off),Z-.15),.064,.251)
            if side in guard:
                rail(g,a+off,b+off)
    for p in np.linspace(a,b,n+1):
        g.bar('steel',(*(p-normal*width*.483),Z-.297),
              (*(p+normal*width*.483),Z-.297),.126,.093)
        for side in (-1,1):
            q=p+side*width*.364*normal
            g.tube('concrete',(*q,LEVEL-1.63),(*q,LEVEL-.19),.171,n=10)
            g.tube('steel',(*q,LEVEL-.29),(*q,Z-.327),.09,n=10)
    return n


def stonework(g):
    """Pale panel divisions, vertical weathering at joints, cap and weep holes."""
    for a,b in [((W,Y),(X,Y)),((X,Y),(X,69.01)),((W,-51.16),(W,Y))]:
        length = np.linalg.norm(np.subtract(b,a))
        direction = np.subtract(b,a)/length
        wet = np.array([direction[1],-direction[0]])
        spans = np.linspace(a,b,round(length/1.46)+1)
        for j,(p,q) in enumerate(zip(spans,spans[1:])):
            p = p+direction*.005
            q = q-direction*.005
            uv = (p+q)/2
            for mat,z,h,depth,reach in [('concrete',-.137,.214,.153,.029),
                                      ('granite',.018,.102,.374,-.084),
                                      ('quay',-2.284,.702,.224,.039)]:
                g.bar(mat,(*(p+reach*wet),z),(*(q+reach*wet),z),depth,h)
            for i in range(5):
                height = 1.682/5
                z = -.247-(i+.5)*height
                # Thin pilot-drawn masonry courses in front of the actual terrain skirt.
                off = (.047+(j%4)*.0007)*wet
                g.bar('stone' if j%9 else 'granite',(*(p+off),z),(*(q+off),z),.067,height-.011)
            for f in (.19,.807):
                v=p*(1-f)+q*f
                for h in (-.446,-1.46):
                    g.tube('grit_908675',(*(v+wet*.079),h),(*(v+wet*.086),h),.019,n=7)
            if j%3==0:
                g.tube('dark',(*(uv+wet*.075),-.616),(*(uv+wet*.21),-.633),.041,n=9)


def west(dst):
    g=Mesh(AXIS)
    stonework(g)
    depth=.369
    count=10
    end=W+count*depth
    y=Y-WIDTH/2
    for i in range(count):
        z=Z*(i+1)/count
        x=W+(i+.5)*depth
        g.box('concrete',x,y,LEVEL-.794,depth,WIDTH-.04,z-LEVEL+.732)
        g.box('granite',x+.016,y,z-.066,depth+.027,WIDTH,.066)
        g.box('paving_dark',x+.154,y,z-.002,.031,WIDTH,.003)
    # Flat, dry landing at the high end. The flights descend toward the lake.
    g.box('paving_dark',W-1.197,y,-.139,2.409,WIDTH,.138)
    rail(g,(W-.113,Y-WIDTH+.048),(end,Y-WIDTH+.048),-.01,Z,3)
    segment(g,(end,y),(X,y),guard=())
    segment(g,(X+WIDTH/2,Y-WIDTH),(X+WIDTH/2,47.82),guard=())
    rail(g,(end,Y-WIDTH+.048),(X+WIDTH-.042,Y-WIDTH+.048))
    rail(g,(X+WIDTH-.043,Y-WIDTH+.049),(X+WIDTH-.043,43.62))
    # A low band of marginal grass outside the timber rail.
    bed=Mesh(AXIS)
    rng=np.random.default_rng(558)
    for y in np.arange(Y-1.9,40.6,.291):
        if sin(y*1.691)+cos(y*.618)<-1.42:
            continue
        w=rng.uniform(.32,1.27)
        x=X+WIDTH+.321
        bed.instance('tufts_green',x+rng.uniform(-.2,.24),y,LEVEL+.006,
                     rng.random()*tau,(1.48,1.394,w*1.66))
        bed.instance('grass_sward',x+.121,y+.163,LEVEL+.025,rng.random()*tau,
                     (.894,.943,.641+w))
    # Finish the junction into the existing arch with an angled, clipped knee.
    g.box('teak_old',X+1.264,47.978,Z-.117,2.52,.662,.12)
    rail(g,(X+.121,48.19),(X+2.45,48.19))
    for y in (-28.73,7.27,39.6):
        light(g,X+WIDTH-.3,y,Z)
    g.save(dst,'Library_Quay','LakeWalk',note='10 risers · reconstructed joints and low quay from 486971 #23')
    bed.save(dst,'Bank_Margins','Wetlands')


def annex(dst):
    g = Mesh(AXIS)
    # #18 winter camera is on the very end of the spur. Leave the way open
    # at the main walkway. The ring is mounted to the last full-width panel.
    segment(g,SPUR,(129.9,SPUR[1]),2.69)
    rail(g,(SPUR[0]+.053,SPUR[1]-1.29),(SPUR[0]+.053,SPUR[1]+1.29))
    light(g,129.14,-36.19,Z)
    angle=np.linspace(0,tau,31)
    for u,v in zip(angle,angle[1:]):
        a=(126.93+.299*cos(u),-33.69,Z+.618+.299*sin(u))
        b=(126.93+.299*cos(v),-33.69,Z+.618+.299*sin(v))
        g.tube('ivory' if int((u+.205)*2/tau*4)%2 else 'paint_ae3534',a,b,.064,n=9)
    # The forward end in #18 sits slightly higher than the winter
    # bridge. Taper back down to meet the main promenade without a step.
    p=np.asarray(g.verts)
    p[:,2]+=np.where(p[:,2]>LEVEL-.1,.169*np.clip((129.9-p[:,0])/7.0,0.,1.),0.)
    g.verts=p.tolist()
    # The small dead end looking south is visible in the 2021 construction view.
    segment(g,NORTH[0],NORTH[1],2.313)
    segment(g,NORTH[1],NORTH[2],2.313)
    g.box('teak_old',*NORTH[1],Z-.082,2.1,2.29,.079)
    d=np.subtract(NORTH[2],NORTH[1])
    r=np.array([-d[1],d[0]])/np.linalg.norm(d)
    rail(g,NORTH[2]+1.136*r,NORTH[2]-1.136*r)
    light(g,95.53,22.68,Z)
    g.save(dst,'Views_From_The_Water','LakeWalk',note='Spur footprints approximate · 2021 construction and 490641 #18')


def trees(dst):
    # Photo-ray estimates from the registered east return. Heights and species
    # describe the canopy rather than claiming measured individual trees.
    from botany import TREES
    row = [(-36.5,8.1),(-32.3,6.4),(-24.7,7.8),(-16.1,7.6),(-8.3,9.),
           (0.,7.2),(8.3,10.),(14.9,8.6),(22.7,10.),(34.9,9.1),
           (39.6,9.5),(48.1,8.6),(63.3,11.)]
    g = Mesh((*OFFSET[:2],9.88))
    rng = np.random.default_rng(4926)
    for j,(x,y,h) in enumerate([(71.1,y,h) for y,h in row]+[(60.5,-44.7,6.),(66.6,-44.7,6.)]):
        family = ['camphor','camphor','maidenhair','camphor','plane','camphor','maidenhair',
                  'camphor','maidenhair','maidenhair','camphor','plane','camphor','camphor','camphor'][j]
        kind = 'tree_'+family+'_high'+('2' if j%3==2 else '')
        size = h/TREES[family][0]
        # Along the library a recessed strip separates pavement and planting.
        g.box('stone',x,y,-.169,2.186,2.14,.278)
        g.box('mud',x,y,.105,1.944,1.917,.023)
        g.instance(kind,x,y,.067,rng.random()*tau,
                   (size*1.056,size*1.136,size*1.022),tilt=rng.uniform(-.03,.03))
        for a in np.linspace(0,tau,8,endpoint=False):
            g.instance('tufts_green',x+.766*cos(a),y+.718*sin(a),.129,
                       rng.random()*tau,(.944,.974,.731))
    for x in [56.56,58.47,62.46,64.54,68.77]:
        g.instance('prune_osmanthus',x,-44.636,-.008,rng.random()*tau,
                   (.897,.89,rng.uniform(1.49,1.82)))
    for y in np.arange(-43.,66.,1.48):
        if 37.9<y<46.6 or -41.5<y<-38.17:
            continue
        g.instance('prune_ilex' if rng.random()>.24 else 'prune_osmanthus',
                   72.047,y,-.031,rng.random()*tau,(.831,.838,rng.uniform(.464,.793)))
    # A second, lower line fills the visible gaps in the early-autumn view.
    for j,y in enumerate([-40.8,-28.7,-20.2,-12.36,-4.36,4.36,11.64,18.73,27.,30.9,53.8]):
        u=70.867 if j%2 else 71.193
        g.box('stone',u,y,-.131,1.837,1.766,.214)
        g.box('mud',u,y,.081,1.651,1.609,.016)
        g.instance('tree_camphor_high2',u,y,.024,rng.random()*tau,
                   (.673,.794,rng.uniform(.466,.736)))
    g.save(dst,'Duxia_Camphors','WaterGardens',note='15 matched crowns · species are visual estimates')


def south_garden(site,dst):
    """Low leaves at the shallow toe, with an overhanging tree to the south."""
    rng=np.random.default_rng(2607)
    g=Mesh(AXIS)
    for j in range(638):
        v=rng.uniform(0.,tau)
        r=np.sqrt(rng.random())
        u=102.71+12.31*r*cos(v)
        y=-59.138+2.812*r*sin(v)
        bias=.273*sin(.591*u-.421*y)+.471*cos(1.241*y)
        if (u>106.7 and y> -59.41) or bias+rng.normal(0.,.24)<-.163:
            continue
        tag='reed_plume' if rng.random()<.082 else 'reed_sedge'
        # 486971 #23: most tips project just above the handrail. A cattail
        # seed head can reach 1.89 m even at unit scale. Keep ca. 1.2 m of
        # growth above the water, in clusters of varying height.
        height=rng.uniform(1.026,1.573)+.161*bias
        if tag=='reed_plume':
            height*=.541
        g.instance(tag,u,y,LEVEL-.032,rng.random()*tau,
                   (.892,.871,height))
    for u,y in [(104.76,-67.84),(116.46,-69.42)]:
        h=site.point(*xy(AXIS,u,y))-.071
        g.instance('tree_camphor_high2',u,y,h,rng.random()*tau,(1.412,1.564,1.075))
    for u,y in [(122.1,-64.79),(125.528,-57.9),(133.12,-40.91)]:
        light(g,u,y,site.point(*xy(AXIS,u,y))-.046)
    g.save(dst,'Reed_Sill','Wetlands')


def pumps(dst):
    g = Mesh()
    prev = None
    for o in emitters(OFFSET):
        x,y,z = o.location
        g.tube('steel',(x,y,z-.373),(x,y,z),.026,.017,10)
        g.tube('alum',(x,y,z-.093),(x,y,z-.064),.057,n=10)
        g.tube('dark',(x,y,z-.002),(x,y,z+.001),.013,n=10)
        g.tube('frame',(x,y,z-.189),(x,y,z-.148),.093,n=12)
        if prev is not None:
            g.tube('steel',prev,(x,y,z-.291),.055,n=8)
        prev=(x,y,z-.291)
        if o.index%3==0:
            g.tube('frame',(x,y,LEVEL-1.422),prev,.064,n=10)
    g.save(dst,'Lake_WaterLine','LakeWalk',note='Nozzle row visible in 486971 #23 · 42 inferred outlets')


def build(site,dst):
    west(dst)
    annex(dst)
    trees(dst)
    south_garden(site,dst)
    pumps(dst)
