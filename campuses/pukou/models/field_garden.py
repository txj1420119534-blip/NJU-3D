"""Trees, two clipped shrub sizes and the small lantern at the gym junction."""
from math import pi,cos,sin,tau
from random import Random

import numpy as np
import shapely as sh

from arbor import topiary
from ball_grove import bare
from court_tree import crown
from ribbons import cover
from training import fan
import fieldgarden as f
import inlet as q


def lantern(p):
    # Circular shoe and anchor nuts, tapered mast, ringed neck,
    # shallow frosted bowl, four brackets and a nearly flat dark cap.
    p.cyl(0,0,-.15,.129,.16,"foundation",16)
    p.cyl(0,0,0.,.123,.028,"iron",24)
    for j in range(4):
        a=pi*.5*j
        p.cyl(.101*cos(a),.101*sin(a),.014,.012,.051,"rail",6)
    p.frustum(0,0,.013,.086,.069,.737,"iron",16)
    p.cyl(0,0,.731,.085,.054,"metal",16)
    p.frustum(0,0,.765,.069,.041,3.138,"slate",16)
    p.frustum(0,0,3.868,.059,.109,.074,"rail",16)
    p.cyl(0,0,3.939,.119,.056,"iron",16)
    p.frustum(0,0,3.983,.102,.334,.339,"bright_gold",24)
    p.cyl(0,0,4.31,.345,.036,"iron",28)
    p.frustum(0,0,4.343,.349,.059,.039,"slate",28)
    p.cyl(0,0,4.38,.064,.017,"metal",16)
    for j in range(4):
        a=tau*(j+.25)/4
        p.tube((.096*cos(a),.096*sin(a),3.977),
               (.329*cos(a),.329*sin(a),4.327),.015,"iron",7)


def templates(c):
    def mesh(name):return c.part(f.KEY,name)
    blocks={}
    for i,k in enumerate((0,2,1)):
        p=mesh("green"+str(i))
        crown(p,936021+i,False,k)
        # Leave sufficient clear stem for the outer paving and the
        # small clipped hedge. Do not stretch the whitewash.
        p.vertices=[(x,y,z+.93*max(0.,min(1.,(z-1.135)/1.631))) for x,y,z in p.vertices]
        blocks["green",i]=p
    for i,k in enumerate((0,1)):
        p=mesh("bush"+str(i))
        topiary(p,Random(139740+i),k)
        for j in range(i,3,2):blocks["clip",j]=blocks["bush",j]=p
    for young,key in ((True,"twig"),(False,"trunk")):
        p=mesh(key)
        bare(p,139343+int(young),young)
        for j in range(3):blocks[key,j]=p
    p=mesh("palm")
    fan(p)
    p.vertices=[(x,y,z+.919*max(0.,min(1.,z/3.164))) for x,y,z in p.vertices]
    t=mesh("lamp")
    lantern(t)
    t.vertices=[(x,y,z+(f.HEIGHT-4.397)*max(0.,min(1.,(z-.77)/3.))) for x,y,z in t.vertices]
    for i in range(3):
        blocks["palm",i]=p
        blocks["lamp",i]=t
    return blocks


def shoulders(c,s):
    # The edge of the 3-03 left panel runs through an opening to the
    # training mat. Keep the second strip clear of both tiled landings.
    patch=c.part(f.KEY,"soil")
    lane=[]
    for strip in (s.p,s.paths):
        v=np.asarray(strip.vertices)[np.asarray(strip.faces)]
        x,y,_=v.transpose(2,0,1)
        t=v[(x.min(1)<-373.)&(x.max(1)>-425.)&(y.min(1)<212.)&(y.max(1)>132.)]
        cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        lane.extend(sh.polygons(t[cross[:,2]>1.e-8,:,:2]))
    hard=sh.union_all(lane).buffer(.01)
    bed=sh.LineString(q.WEST).buffer(3.414,single_sided=True).intersection(
        sh.box(-382.24,138.91,-378.021,159.15))
    border=sh.LineString(q.CRIMP).buffer(3.227,single_sided=True)
    for area in (bed,border):
        a=area.difference(hard)
        for piece in sh.get_parts(a):
            if piece.area>.117:
                cover(s,patch,piece,"turf_straw",f.LOW)


def island(c,x,y):
    # The island is a long slab between the two kerbs. Its surface
    # interpolates the heights of the four corners, not the DEM cells.
    from forms import MAT
    p=c.parts["gym_verge"][0]
    v=np.asarray(p.vertices)
    for face,m in zip(p.faces,p.materials):
        if m!=MAT["turf3"]:continue
        a,b,d=v[list(face)]
        n=np.cross(b-a,d-a)
        if n[2]>1.e-8 and sh.intersects_xy(sh.Polygon([a[:2],b[:2],d[:2]]),x,y):
            return float(a[2]-(n[0]*(x-a[0])+n[1]*(y-a[1]))/n[2])
    raise ValueError(("Outside island",x,y))


def build(c,s):
    c.group(f.KEY,"运动馆 · 树列、棕榈与甬道灯","veg","VR 3 · 3-03 · 3-05",
            (-378.229,164.437),confidence="Optical offsets, species and obscured bases estimated.")
    shoulders(c,s)
    plants=templates(c)
    offsets={"edge":f.LOW,"verge":f.LOW,
             "low":q.BED,"high":q.BED+q.UP,"earth":0.}
    r=Random(406060)
    for i,(x,y,label,size,bank) in enumerate(f.row()):
        if bank=="terrace":
            import stand_trees
            z=stand_trees.Z
        else:z=island(c,x,y) if bank=="isle" else s.z(x,y)+offsets[bank]
        p=plants[label,i%3]
        c.instance(p,x,y,z,0. if label=="lamp" else r.uniform(-pi,pi),size)
        width={"twig":.245,"lamp":.243,"bush":1.812,"clip":1.873,"palm":.48}.get(label,.442)
        height=1.38 if label in ("bush","clip") else 3.223
        c.obstacle(f.KEY,x,y,width*size,width*size,z-.086,height*size)
        s.free(x,y,1.39,1.39)
