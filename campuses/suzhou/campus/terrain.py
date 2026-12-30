"""GLO-30 x guide grade, water edges, physical cuts for sunken rooms."""
from math import sin,cos,pi
import json
import numpy as np
import shapely as sh
from scipy.ndimage import map_coordinates
from geometry import SURVEY,wing,mapxy,ring,rect,ccw,rotate,AXIS,GRID
import waterside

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


def canal_line():
    return sh.LineString(chaikin(pts([(154,273),(355,271),(475,267),(517,266),
        (529,262),(549,231),(573,180),(605,143),(651,92),(705,67),(754,57)]),2))


def water_shapes(legacy=False):
    l=sh.Polygon(chaikin(pts(LIZE),2,True))
    island=sh.Polygon([(x,y) for x,y in ring(*mapxy(664.2,858.1),4.13,9.86,24)])
    l=l.difference(island)
    if not legacy:
        from three_garden import bank
        from arch_frame import shore
        l=shore(bank(l))
    k=sh.Polygon(chaikin(pts(KUI),2,True))
    if not legacy:
        from wetland_frame import outline
        k=outline()
    from surroundings import water_extension,geo
    context=geo([(391,352),(399,345),(415,349),(429,341),
        (434,351),(437,363),(445,371),(434,371),(419,365),(410,359),(397,361),(390,365)])
    tail=geo([(415,410),(424,408),(427,414),(417,416),(410,417)])
    if legacy:
        perimeter=pts(RIVER_NE)+context+pts(RIVER_E)+tail+pts(WEST_BANK)
    else:
        from jiu_frame import shoreline
        perimeter=shoreline(RIVER_NE,RIVER_E,WEST_BANK,context,tail)
    river=sh.Polygon(chaikin(perimeter,2,True))
    from north_bend import channel
    canal=canal_line().buffer(10.14,quad_segs=5) if legacy else channel(canal_line())
    river=water_extension(river.buffer(0),canal,legacy)
    if not legacy:
        from west_street import water
        river=river.union(water())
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
    def __init__(self,grade_grove=True):
        from lake_bay import coast,BASE
        # A sub-metre change to the old, coarsely simplified canal can
        # alter the seed progression of every following tree placement.
        sample=water_shapes(legacy=True)
        self.sampling_water=sh.union_all(list(sample.values()))
        self.sampling_lize=sample['lize']
        self.sampling_kui=sample['kui']
        self.face_skip=set()
        self.water=water_shapes()
        self.bay=coast()
        # The distant Taihu crop has already been rounded to 1 cm. Reset
        # its GEOS precision model before combining it with the unrounded
        # campus cuts, otherwise the whole shore acquires slivers and gaps.
        near=sh.set_precision(self.bay.intersection(BASE),0.)
        self.water['river']=self.water['river'].difference(near)
        self.all_water=sh.union_all(list(self.water.values()))
        self.all_water=sh.union_all([self.all_water,near])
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
        from scholar_frame import level
        if grade_grove:level(self,X,Y)

    def ground(self,x,y):
        if hasattr(self,'scholar_limits'):
            a,b,c,d=self.scholar_limits
            if a<x<c and b<y<d and sh.contains_xy(self.scholar_patch,x,y):
                from scholar_seat import height
                return float(height(x,y))
        u=(x-self.x[0])/self.step;v=(y-self.y[0])/self.step
        if not (0<=u<len(self.x)-1 and 0<=v<len(self.y)-1):return GRADE
        i,j=int(u),int(v);u-=i;v-=j
        q=self.h
        h0=q[j,i];h1=q[j+1,i+1]
        if u>v:h=(1-u)*h0+(u-v)*q[j,i+1]+v*h1
        else:h=(1-v)*h0+(v-u)*q[j+1,i]+u*h1
        return float(max(GRADE,h))

    def terrain(self,s):
        from gardens import cut
        m=s.part('08_land','ground','校园地面 | 场坪与地下开口')
        domain=sh.box(-4500,-4500,4500,4500)
        cuts=[sh.Polygon([wing(*q) for q in s.meta['well']]),
              sh.Polygon([wing(*q) for q in rect(.155,-141.165,25.95,45.73)])] if 'well' in s.meta else []
        if 'west_drive' in s.meta:
            from scholar_seat import patch
            patch(s,self)
            cuts.append(sh.Polygon([wing(*q) for q in s.meta['west_drive']['opening']]))
        if 'swimming' in s.meta:
            cuts.append(sh.Polygon(s.meta['swimming']['opening']))
        if 'south_ring' in s.meta:
            cuts.extend(sh.Polygon(v) for v in s.meta['south_ring']['openings'])
        if 'north_colonnade' in s.meta:
            from river_ground import footprint
            cuts.append(footprint())
        for lift in s.meta.get('lifts',[]):
            cuts.append(sh.Polygon(rect(*lift['xy'],2.36,2.68,lift['angle'])))
        cuts.extend(cut(side) for side in ('west','east'))
        from jiu import graded
        cuts.append(graded(s,self))
        field=domain.difference(sh.union_all([*cuts,self.all_water]))
        fill(m,'moss',field,GRADE)
        p=s.part('08_land','zhuangli','庄里山 | 双峰与山腰洼地',tags=(58,))
        # Keep independent 5 m strips. Terrain heights use these exact two
        # diagonal planes when planting and setting the paths.
        h=self.h; num=len(self.x)
        from scholar_frame import cut as pond_cut
        from glen import PALE
        v=p.verts(((x,y,h[j,i]) for j,y in enumerate(self.y) for i,x in enumerate(self.x)))
        for j,y in enumerate(self.y[:-1]):
            for i,x in enumerate(self.x[:-1]):
                a=i+j*num
                A=h[j,i];B=h[j,i+1];C=h[j+1,i+1];D=h[j+1,i]
                if max(A,B,C,D)<GRADE:continue
                mat='hill' if max(A,B,C,D)<28 else 'woods'
                # Carry the meadow finish up to the planted edge. Previously
                # the intersection of the two ground planes bisected the turf.
                if mat=='hill' and 'west_drive' in s.meta:
                    X,Y=rotate(x+.5*self.step,y+.5*self.step,-AXIS)
                    if -188.<Y<24. and X>float(PALE(np.clip(-Y,47.,124.)))-5.36:
                        mat='moss'
                if pond_cut(self,p,x,y,mat):continue
                p.index(v,[(a,a+1,a+1+num),(a,a+1+num,a+num)],mat)
        j,i=np.unravel_index(h.argmax(),h.shape)
        s.meta.update(grade=GRADE,water_level=LAKE,terrain_peak=[self.x[i],self.y[j],h[j,i]],
                      terrain_grid=dict(step=self.step,origin=[self.x[0],self.y[0]],
                                        z=np.round(h,3).tolist()))

    def lakes(self,s,park):
        from lake_bay import terrain
        from arch_frame import passages
        avoid=passages()
        skipped=0
        terrain(s,self.bay)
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
                    if i==1:
                        from wetland import waterline
                        waterline(s,self.water[key],level)
                        continue
                    for a,b in zip(coords,coords[1:]):
                        if key=='river' and (a,b) in self.face_skip:continue
                        p.poly('base' if i==0 else 'earth',[(*a,level-.13),(*b,level-.13),(*b,GRADE+.011),(*a,GRADE+.011)])
                    if i==0:waterside.bank(p,coords)
            if i<2:
                # Preserve reed spacing and the shared random sequence.
                # Only move points on the small, corrected lakeshore.
                edge=self.water[key].boundary
                sample=self.sampling_lize if not i else self.sampling_kui
                for shape in polygons(sample):
                    for curve in [shape.exterior,*shape.interiors]:
                        for d in np.arange(0,curve.length,.89):
                            if .25<sin(d*.067)+.4*sin(d*.31)<1.42:
                                q=curve.interpolate(d)
                                if i:
                                    park.rng.random()
                                    continue
                                if not i and edge.distance(q)>.01:
                                    q=edge.interpolate(edge.project(q))
                                if not i and avoid.contains(q):
                                    park.rng.random()
                                    skipped+=1
                                    continue
                                x,y=q.coords[0]
                                park.put('reed',x,y,level+.05,k=1.07+.21*cos(d*.96))
        s.meta['shores']=allrings
        if 'side_entries' in s.meta:
            from west_street import water
            allrings.append(dict(key='west_canal',z=-1.38,
                                 pts=list(water().exterior.coords)[:-1]))
        waterside.piers(s,park)
        s.meta['stone_arch']['reeds_removed']=skipped

    def hill_sites(self,s,park):
        for id,key,u,v,title in [(51,'scholars',817,830,'院士林'),(57,'lookout',951,828,'望湖亭')]:
            x,y=mapxy(u,v)
            z=self.ground(x,y)
            p=s.site('10_places',key,title,u,v,z,tags=(id,))
            if id==57:
                waterside.lookout(s,p,self,park)
            else:
                # Preserve the old planting mask and random sequence.
                for _ in range(24):park.rng.random()
                from scholar import marker
                marker(p,z)
                s.avoid(p,rect(0,0,67.48,34.6))
        import gardens
        gardens.build(s,park)
        from violet_frame import views
        views(s)
        # Keep the original garden in the planting exclusion mask only.
        x,y=mapxy(595.,597.)
        reserve=[(x+u,y+v) for u,v in (rotate(a,b,GRID) for a,b in ring(0,0,11.1,9.7,20))]
        s.exclusion.append(reserve)
        s.coverage.append(('violet',reserve))
