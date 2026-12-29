"""GLO-30 x guide grade, water edges, physical cuts for sunken rooms."""
from math import ceil,sin,cos,pi,hypot
import json
import numpy as np
import shapely as sh
from scipy.ndimage import map_coordinates,spline_filter
from geometry import SURVEY,wing,mapxy,PLACES,GRID,ring,rect,arc,ccw,rotate
from gates import pavilion

GRADE=-.109
LAKE=-.738
HILL=[
    (629,190),(675,200),(703,221),(752,302),(801,377),(850,482),
    (894,553),(947,617),(1002,682),(1041,760),(1047,839),(1017,908),
    (983,972),(953,1026),(826,1035),(682,1034),(665,1014),(702,941),
    (713,884),(701,799),(708,755),(726,692),(723,651),(699,610),
    (662,567),(638,467),(618,410),(585,350),(578,290),(598,220)]
LIZE=[
    (542,740),(555,725),(570,724),(581,735),(574,754),(581,780),
    (588,797),(614,811),(643,807),(661,807),(673,818),(678,830),
    (672,847),(681,869),(679,893),(682,925),(666,960),(653,965),
    (652,938),(651,904),(630,902),(620,894),(616,878),(604,873),
    (601,844),(592,817),(580,793),(558,784),(543,775)]
KUI=[
    (1068,837),(1078,853),(1079,881),(1071,900),(1066,918),
    (1078,930),(1085,941),(1071,951),(1054,948),(1048,962),
    (1056,980),(1048,992),(1029,988),(1009,971),(1006,959),
    (1021,942),(1015,929),(1022,906),(1045,899),(1058,885)]
RIVER_NE=[
    (791,70),(827,89),(848,139),(869,172),(876,235),(906,285),
    (941,319),(959,346),(1023,367),(1045,423),(1067,463),(1100,481),
    (1129,479)]
RIVER_E=[
    (1218,535),(1279,593),(1306,610),(1334,654),(1351,724),(1350,777),
    (1370,818),(1397,878),(1419,966)]
WEST_BANK=[
    (1391,966),(1363,871),(1330,793),(1318,734),(1303,664),(1280,632),
    (1220,614),(1178,590),(1143,574),(1109,553),(1072,518),(1036,461),
    (1010,405),(990,381),(963,348),(930,320),(893,292),(866,249),
    (848,211),(840,173),(802,101),(748,81),(702,68)]


def pts(a):return [mapxy(*v) for v in a]


def chaikin(a,times=2,closed=False):
    """Quadratic Chaikin refinement; fixed endpoints on open paths."""
    v=np.array(a,float)
    for _ in range(times):
        x=v if closed else v[:-1]
        y=np.roll(v,-1,axis=0) if closed else v[1:]
        pairs=np.stack((.75*x+.25*y,.25*x+.75*y),axis=1).reshape(-1,2)
        v=pairs if closed else np.concatenate((v[:1],pairs,v[-1:]))
    return v.tolist()


def water_shapes():
    l=sh.Polygon(chaikin(pts(LIZE),2,True))
    island=sh.Polygon([(x,y) for x,y in ring(*mapxy(664.2,858.1),4.13,9.86,24)])
    l=l.difference(island)
    k=sh.Polygon(chaikin(pts(KUI),2,True))
    from surroundings import water_extension,geo
    perimeter=(pts(RIVER_NE)+geo([(391,352),(399,345),(415,349),(429,341),
        (434,351),(437,363),(445,371),(434,371),(419,365),(410,359),(397,361),(390,365)])
        +pts(RIVER_E)+geo([(415,410),(424,408),(427,414),(417,416),(410,417)])
        +pts(WEST_BANK))
    river=sh.Polygon(chaikin(perimeter,2,True))
    canal=sh.LineString(chaikin(pts([(154,273),(355,271),(475,267),(517,266),
        (529,262),(549,231),(573,180),(605,143),(651,92),(705,67),(754,57)]),2))
    river=water_extension(river.buffer(0),canal.buffer(10.14,quad_segs=5))
    return {'lize':l,'kui':k,'river':river}


def polygons(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':yield g
    elif hasattr(g,'geoms'):
        for h in g.geoms:yield from polygons(h)


def fill(m,mat,geom,z):
    """Triangulate all contours and holes explicitly. Top side points up."""
    for shape in polygons(geom):
        tris=sh.constrained_delaunay_triangles(shape)
        for f in tris.geoms:
            pts=list(f.exterior.coords)[:-1]
            if len(pts)!=3 or f.area<2.e-6:continue
            m.poly(mat,[(x,y,z) for x,y in ccw(pts)])


class Terrain:
    def __init__(self):
        self.water=water_shapes()
        self.all_water=sh.union_all(list(self.water.values()))
        self.hill=sh.Polygon(chaikin(pts(HILL),2,True))
        data=json.loads((SURVEY/'height.json').read_text())
        self.origin=np.array([data['x'],data['y']])
        self.incr=data['pitch']
        self.base=np.array(data['z'],float)
        self.step=5.
        a,b,c,d=self.hill.bounds
        self.x=np.arange(a-15,c+15,self.step)
        self.y=np.arange(b-15,d+15,self.step)
        X,Y=np.meshgrid(self.x,self.y,indexing='xy')
        dist=sh.distance(self.hill.exterior,sh.points(X,Y))
        k=np.minimum(dist/44.,1.)
        one=sh.contains_xy(self.hill,X,Y)
        sample=map_coordinates(self.base,[(Y-self.origin[1])/self.incr,
                                 (X-self.origin[0])/self.incr],order=3)
        z=k*k*(3-2*k)*np.maximum(.33,sample)
        self.h=np.where(one,GRADE+z,GRADE-.16)

    def ground(self,x,y):
        u=(x-self.x[0])/self.step;v=(y-self.y[0])/self.step
        if not (0<=u<len(self.x)-1 and 0<=v<len(self.y)-1):return GRADE
        i,j=int(u),int(v);u-=i;v-=j
        q=self.h
        h0=q[j,i];h1=q[j+1,i+1]
        if u>v:h=(1-u)*h0+(u-v)*q[j,i+1]+v*h1
        else:h=(1-v)*h0+(v-u)*q[j+1,i]+u*h1
        return float(max(GRADE,h))

    def terrain(self,s):
        m=s.part('08_land','ground','校园地面 | 场坪与地下开口')
        domain=sh.box(-4500,-4500,4500,4500)
        cuts=[sh.Polygon([wing(*q) for q in s.meta['well']]),
              sh.Polygon([wing(*q) for q in rect(.155,-146.84,25.95,34.38)])]
        field=domain.difference(sh.union_all([*cuts,self.all_water]))
        fill(m,'moss',field,GRADE)
        p=s.part('08_land','zhuangli','庄里山 | 双峰与山腰洼地',tags=(58,))
        # Keep independent 5 m strips. Terrain heights use these exact two
        # diagonal planes when planting and setting the paths.
        h=self.h; num=len(self.x)
        v=p.verts(((x,y,h[j,i]) for j,y in enumerate(self.y) for i,x in enumerate(self.x)))
        for j,y in enumerate(self.y[:-1]):
            for i,x in enumerate(self.x[:-1]):
                a=i+j*num
                A=h[j,i];B=h[j,i+1];C=h[j+1,i+1];D=h[j+1,i]
                if max(A,B,C,D)<GRADE:continue
                mat='hill' if max(A,B,C,D)<28 else 'woods'
                p.index(v,[(a,a+1,a+1+num),(a,a+1+num,a+num)],mat)
        j,i=np.unravel_index(h.argmax(),h.shape)
        s.meta.update(grade=GRADE,water_level=LAKE,terrain_peak=[self.x[i],self.y[j],h[j,i]],
                      terrain_grid=dict(step=self.step,origin=[self.x[0],self.y[0]],
                                        z=np.round(h,3).tolist()))

    def lakes(self,s,park):
        allrings=[]
        for i,(key,title,id) in enumerate([('lize','丽泽湖',52),('kui','魁星湖',53),('river','九曲河与北渠',59)]):
            p=s.part('08_land',key,title,tags=(id,))
            level=LAKE if i<2 else -1.38
            fill(p,'lake' if i<2 else 'water',self.water[key],level)
            for shape in polygons(self.water[key]):
                for curve in [shape.exterior,*shape.interiors]:
                    coords=list(curve.coords)
                    if i<2 or curve.distance(sh.Point(0,0))<690:
                        allrings.append(dict(key=key,z=level,pts=coords[:-1]))
                    for a,b in zip(coords,coords[1:]):
                        p.poly('base' if i==0 else 'earth',[(*a,level-.13),(*b,level-.13),(*b,GRADE+.011),(*a,GRADE+.011)])
                        if i==0:p.wall('stone',a,b,GRADE-.19,GRADE+.096,.34,.106)
                    if i<2:
                        for d in np.arange(0,curve.length,.89):
                            if .25<sin(d*.067)+.4*sin(d*.31)<1.42:
                                x,y=curve.interpolate(d).coords[0]
                                park.put('reed',x,y,level+.05,k=1.07+.21*cos(d*.96))
        s.meta['shores']=allrings
        q=s.site('10_places','lakeside','丽泽湖 | 水亭与桥',628,870,tags=(52,))
        pavilion(q,0,0,-.014,5.13)
        for i in range(6):
            x=4.61*cos(pi*i/3);y=4.61*sin(pi*i/3)
            q.cylinder('slate',x,y,-1.42,.02,.373,8)
        q.wall('cedar',(-16,-13),(0,0),-.28,.088,3.54)
        for i in (-1,1):q.rail((-16-i,-13+i,.084),(-i,i,.084),1.08,2.21,'teak')
        k=s.site('10_places','kui_pier','魁星湖 | 木栈道',1073,922,tags=(53,))
        k.box('teak',0,0,-.11,22.,4.91,.21)
        for j in range(80):
            k.box('cedar',-10.91+j*.276,0,.052,.261,4.81,.11)
        for i in (-1,1):
            k.rail((-10.98,i*2.29,.126),(10.89,i*2.29,.126),1.04,1.59,'teak')
            for x in (-9.8,-2.6,4.6,8.9):
                k.cylinder('teak',x,2.11*i,-1.1,.114,.16,7)
        s.avoid(k,rect(0,0,23.,5.62))
        # The narrow end can also be crossed on foot.
        q=s.site('10_places','lize_bridge','丽泽湖南北两汊间小桥',584,793,deg=35,tags=(52,))
        q.box('walk',0,0,-.146,24.31,4.38,.37)
        for i in (-1,1):
            q.rail((-11.01,2.04*i,.04),(11.01,2.04*i,.04),1.1,1.67,'steel')
        for x in (-5.55,5.55):q.box('base',x,0,-.553,.81,3.85,.92)

    def hill_sites(self,s,park):
        for id,key,u,v,title in [(51,'scholars',817,830,'院士林'),(57,'lookout',951,828,'望湖亭')]:
            x,y=mapxy(u,v)
            z=self.ground(x,y)
            p=s.site('10_places',key,title,u,v,z,tags=(id,))
            if id==57:
                # A short retained terrace allows the shelter to stand plumb.
                heights=[self.ground(x+7*cos(i*pi/16),y+7*sin(i*pi/16)) for i in range(32)]
                pad=max(heights)+.06-z
                p.cylinder('stone',0,0,min(heights)-z-.17,pad,6.61,28)
                pavilion(p,0,0,pad,4.83,8)
                p.stair('walk',-12.,0,-.18,6.03,3.4,pad+.44,max(2,ceil((pad+.44)/.18)))
                s.avoid(p,ring(0,0,8.,8.,24))
                s.meta['lookout_xyz']=(x,y,z+pad+.31)
            else:
                for j in range(24):
                    x1,y1=mapxy(u-27+(j%8)*7.54,v-11.+(j//8)*8.51)
                    h=self.ground(x1,y1)
                    p.box('slate',x1-x+1.73,y1-y,h-z+.226,.69,.42,.922)
                    park.put('tree',x1,y1,h-.02,conf=(3*j)%6,k=.9,mode=1)
                s.avoid(p,rect(0,0,67.48,34.6))
        for key,u,v,id in [('east_garden',1308,870,54),('west_garden',1224,892,55),('violet',595,597,56)]:
            p=s.site('10_places',key,{54:'东园',55:'西园',56:'紫园'}[id],u,v,tags=(id,))
            p.circlewall('step',0,0,11.,9.,1.49,GRADE-.06,.018,n=34)
            p.cylinder('moss',0,0,GRADE-.035,.009,6.5,31)
            for i in range(8):
                t=i*pi/4
                park.local(p,'tree',7.64*cos(t),6.44*sin(t),-.063,
                           t,k=.61,conf=6 if id==56 else (i%4),mode=1)
            for i in range(3):park.local(p,'bench',-4.+4*i,0,.012,0)
            s.avoid(p,ring(0,0,11.1,9.7,20))
