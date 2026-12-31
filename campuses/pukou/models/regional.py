"""OSM exterior network and reversible low-detail urban fabric.

Districts that lack mapped buildings use plausible context massing only.
Avoid putting any guessed building inside or across the campus boundary.
"""
from collections import Counter, defaultdict
from math import atan2, cos, pi, sin, hypot
from random import Random

import numpy as np
import shapely as sh
from shapely.geometry import box,Point,LineString,Polygon

from district import context, WIDTH, LOCAL
from drape import Field
from horizon import outside
from materials import MAT

EXTENT=box(-2640,-2624,2144,2608)
FOREGROUND=box(-1020,-638,410,638)
ACCESS=box(-34,-444,35,-433).union(box(-670,-446,-636,-428))
RIM={"侨康路","永固路","兰山路","高新北路","龙山南路","永强路","永安路","高科五路","高科七路"}
COLOR={"industrial":"grid","commercial":"far","residential":"plaza2","retail":"far",
       "university":"porcelain","college":"cool","school":"stone","pitch":"turf",
       "park":"woodland","wood":"ridge","forest":"ridge","orchard":"outer","farmland":"base"}


def parts(g):
    if g.is_empty:return
    if hasattr(g,"geoms"):
        for item in g.geoms:yield from parts(item)
    else:yield g


def frontage():
    lines=[]
    for _,tags,g in context():
        if tags.get('name')=='学府路' and 'highway' in tags:
            shape=FOREGROUND.intersection(g)
            if shape.length>0:lines.append(shape)
    joined=sh.line_merge(sh.union_all(lines))
    if joined.geom_type!="LineString":raise ValueError(joined.wkt)
    points=list(joined.coords)
    return points if points[0][0]<points[-1][0] else points[::-1]


def map_layers(c,s):
    groups=defaultdict(list)
    blocks=[];lots=[];avenues=[]
    edge=s.boundary.buffer(-.51)
    roads=0;length=0;count=Counter()
    for way,tags,g in context():
        if not g.intersects(EXTENT) or g.is_empty:continue
        kind=tags.get("highway")
        name=tags.get("name","")
        if kind or "railway" in tags or "waterway" in tags:
            # Campus footpaths and streets are authored in ground.py.
            if way in s.vec and kind and name not in RIM|{"学府路"} and g.distance(edge)<8:continue
            geom=g.intersection(EXTENT).difference(edge)
            if way==884840076 and getattr(c,"northeast",False):
                # The old campus polygon crossed the near carriageway and
                # clipped out 31 m of asphalt. The visible wall now has
                # a setback from the lane. Keep the source shape intact.
                from northeast import infill
                infill(s,g,edge,LOCAL.get(name,WIDTH[kind]),way)
            if name=="学府路":geom=geom.difference(FOREGROUND.buffer(-.74))
            if "waterway" in tags:geom=geom.difference(ACCESS)
            for line in parts(geom):
                if line.geom_type!="LineString" or line.length<2.5:continue
                if kind:
                    w=LOCAL.get(name,WIDTH[kind])
                    if kind in ("trunk","motorway") and tags.get("oneway")!="yes":w*=1.63
                    v=line.buffer(w/2,quad_segs=2,join_style="round")
                    groups["streets"].append(v)
                    roads+=1;length+=line.length
                    if "bridge" in tags and tags["bridge"]!="no":
                        count["bridge"]+=1
                    if kind in ("tertiary","secondary","primary","motorway","trunk") or name in LOCAL:
                        avenues.append((line,w))
                    if not line.intersects(FOREGROUND):continue
                    # Preserve near traffic corridors for vegetation and QA.
                    for piece in parts(line.intersection(FOREGROUND)):
                        if piece.geom_type!="LineString" or piece.length<2:continue
                        coords=[[round(x,3),round(y,3)] for x,y in piece.coords]
                        c.lanes.append(dict(name=name or f"校外通道 {way}",width=w,points=coords,way=way))
                        s.reserve.append(piece.buffer(w/2+.9))
                elif "waterway" in tags:
                    width={"侨谊河":12.2}.get(name,{"river":27,"stream":3.8,"canal":5.9,"drain":2.3}.get(tags["waterway"],3))
                    canal=line.buffer(width/2,quad_segs=2)
                    if way in (582799603,1148356775):
                        from xuefu import centreline,WIDTH as ROAD_WIDTH
                        # The rounded approximate end caps previously
                        # reached beneath both the apron and the asphalt.
                        canal=canal.difference(box(-45.88,-446.,45.88,-432.64))
                        canal=canal.difference(centreline(frontage()).buffer(ROAD_WIDTH/2+.23))
                    if not canal.is_empty:groups["channels"].append(canal)
                else:
                    groups["tracks"].append(line.buffer(1.61,quad_segs=2))
        elif "building" in tags:
            if not EXTENT.contains(g) or s.boundary.intersects(g):continue
            for model in parts(g):
                if model.geom_type=="Polygon" and model.area>12:blocks.append((way,tags,model))
        elif g.geom_type in ("Polygon","MultiPolygon"):
            nature=tags.get("natural")
            if nature=="water" or tags.get("landuse")=="reservoir":
                if way not in s.vec:
                    groups["channels"].append(g.intersection(EXTENT).difference(s.boundary.buffer(1)))
            else:
                land=next((tags[k] for k in ["landuse","amenity","leisure","natural"]
                           if tags.get(k) in COLOR),None)
                if not land:continue
                for lot in parts(g.intersection(EXTENT).difference(s.boundary.buffer(1.4))):
                    if lot.geom_type=="Polygon" and lot.area>121:lots.append((way,land,lot))
    count.update(road_segments=roads,road_length_m=round(length),lots=len(lots),
                 outlines=len(blocks),water=len(groups["channels"]))
    return groups,blocks,lots,avenues,count


def paint_lots(c,s,hills,lots):
    # Only the context layer is coloured. It can be switched off at any time.
    groups=[]
    for way,land,lot in sorted(lots,key=lambda q:-q[2].area):
        groups.append((lot,COLOR[land]))
    pts=np.asarray(hills.vertices,dtype=float)[np.asarray(hills.faces[:-2],dtype=int)].mean(axis=1)
    m=np.asarray(hills.materials,dtype=np.uint16)
    for lot,material in groups:
        x0,y0,x1,y1=lot.bounds
        i=np.where((pts[:,0]>x0)&(pts[:,0]<x1)&(pts[:,1]>y0)&(pts[:,1]<y1))[0]
        if len(i):m[i[sh.contains_xy(lot,pts[i,0],pts[i,1])]]=MAT[material]
    hills.materials=m.tolist()


def build(c,s,group,block):
    hills=c.part(group,"hills")
    outside(hills,s)
    groups,outlines,lots,avenues,stats=map_layers(c,s)
    print("Exterior map",dict(stats),flush=True)
    paint_lots(c,s,hills,lots)
    field=Field(s,hills,EXTENT)
    for key,mat,offset in [("channels","water",.051),("tracks","shade",.091),("streets","asphalt",.116)]:
        patches=groups[key]
        if key=="streets" and hasattr(s,"lanshan_join"):
            import east_road
            pair=east_road.profile()
            s.lanshan_median=pair[-1]
            patches=patches+[s.lanshan_join[1],s.lanshan_median]
            east_road.lanes(c,s,group,pair)
        n=field.mark(c.part(group,key),patches,mat,offset)
        stats[key+"_faces"]=n
        print(key,n,flush=True)
    urban(c,s,group,field,groups,outlines,lots,avenues,stats,block)
    print("Exterior built",dict(stats),flush=True)
    s.context_stats=dict(stats)


def eaves(p,r,w,d,z,h,m):
    # Simplified local eaves. Long block front and rear receive a floor line.
    p.box(0,0,(h+z)/2,w,d,h-z,m)
    p.box(0,0,h+.07,w+.46,d+.46,.24,"far")
    if h<23 and d<22:
        tile=r.choice(("rust","terra","brick","tile"))
        for i in (-1,1):
            p.panel([(-w*.51,d*.536*i,h+.24),(w*.51,d*.536*i,h+.24),
                     (w*.421,0,h+2.04),(-w*.421,0,h+2.04)],tile)
            p.panel([(i*w*.51,-d*.536,h+.24),(i*w*.51,d*.536,h+.24),(i*w*.421,0,h+2.04)],tile)
    else:p.top(0,0,h+.21,w-.43,d-.43,"slate")
    for side in (-1,1):
        with p.at(0,(d/2+.047)*side,0,0 if side<0 else pi):
            for j in range(1,round(h/3.1)):p.wall(0,0,j*3.1,w-.88,1.28,"slate")
            for j in range(max(2,round(w/9))):
                p.box(w*((j+.52)/max(2,round(w/9))-.5),-.05,h*.5,1.31,.53,h+.22,m)


def bounds(field,g,high):
    # No guessed floating buildings over residual DSM roofs.
    values=[field.at(x,y) for x,y in list(g.exterior.coords)[:-1]]
    x,y=g.centroid.coords[0]
    base=field.at(x,y)
    lo=min(base,min(values))-.81
    top=max(base+high,max(values)+min(3.,high*.48))
    return x,y,base,lo,top


def mapped(c,s,field,items,p,r,block,stats):
    import frontscreen
    # Never square off the outlines of the mapped housing or manufacturing blocks.
    for w,t,g in items:
        b=t["building"]
        if t.get("building:levels","").isdigit():
            floors=int(t["building:levels"])
            stats["entered_levels"]+=1
        elif b=="industrial" or g.area>2600:floors=r.choice([2,3,4])
        else:floors=r.choice([4,5,6])
        m=r.choice(("grid","far","cool","far_shade"))
        h=floors*(2.96 if floors>7 else 3.39)
        if t.get("height","").replace(".","").isdigit():
            h=float(t["height"])
        x,y,base,lo,top=bounds(field,g,h)
        if w==frontscreen.MAPPED and frontscreen.KEY in c.groups:
            # This outline now lives in the independent opposite frontage.
            # Keep the same preceding random draws for all later parcels.
            stats["opposite_gate"]+=1
            continue
        p.prism(g,lo-.3,top,m)
        if top-base<6:continue
        close=hypot(x+302,y)<1460
        if close or floors>=10:
            p.prism(g,top,top+.37,"slate")
            ring=list(sh.orient_polygons(g).exterior.coords)
            # Project split window strips onto the longest original façades.
            for (a,b0),(u,v) in zip(ring,ring[1:]):
                d=hypot(u-a,v-b0)
                if d<5.4:continue
                if not close and d<16:continue
                with p.at((a+u)/2,(b0+v)/2,base,atan2(v-b0,u-a)):
                    step=(top-base)/floors
                    for j in range(floors):
                        p.wall(0,-.073,(j+.57)*step,d-.61,step*.447,"slate")
                    if close:
                        for j in range(1,max(1,round(d/4.6))):
                            p.box(-d/2+j*d/round(d/4.6),-.12,(top-base)/2,.61,.37,top-base,m)
            if floors>10:
                # Retain the mapped outline, bearing and eaves height. The
                # rooftop detail is synthetic, seeded separately per building.
                draw=Random(w)
                corners=list(g.minimum_rotated_rectangle.exterior.coords)
                a,b,u,v=max([(*a,*b) for a,b in zip(corners,corners[1:])],
                             key=lambda q:hypot(q[0]-q[2],q[1]-q[3]))
                bearing=atan2(v-b,u-a)
                centre=g.buffer(-4)
                if centre.is_empty:continue
                core=centre.representative_point()
                with p.at(core.x,core.y,top+.37,bearing):
                    w1=draw.uniform(4.2,6.3);height=draw.uniform(2.1,4.3)
                    p.box(0,0,height*.5,w1,4.01,height,m)
                    p.box(0,0,height+.14,w1+.47,4.32,.29,"stone")
                    for k in range(4):p.wall(0,-2.025,height-.5-k*.22,w1*.73,.15,"rail")
                    if draw.random()<.68:
                        p.cyl(w1*.24,.88,height+.24,.048,draw.uniform(2.23,4.19),"iron",6)
                    if close:
                        p.box(-.68,.416,height+.61,2.17,1.697,.689,"slate")
                        p.cyl(.48,-1.1,height+.29,.46,.61,"chrome",8)

        else:p.prism(g,top,top+.21,"slate")


def urban(c,s,group,field,groups,items,lots,avenues,stats,block):
    r=Random(44622)
    mapped(c,s,field,items,c.part(group,"mapped"),r,block,stats)
    estate=c.part(group,"estates")
    remote=c.part(group,"distant")
    measured=[g for w,t,g in items]
    roads=groups["streets"]+groups["tracks"]
    waters=groups["channels"]
    forb=sh.STRtree(measured+roads+waters+[s.boundary.buffer(4)])
    extra=[];placed=defaultdict(list)
    def add(lot,land,x,y,w,d,a,n):
        # Rotate the corners in the same basis as the authoring mesh.
        cs=cos(a);sn=sin(a)
        g=Polygon([(x+i*cs-j*sn,y+i*sn+j*cs) for i,j in
                   [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]])
        if not lot.contains(g) or len(forb.query(g,predicate="dwithin",distance=2.71)):return False
        cell=(int(x//160),int(y//160))
        for i in (-1,0,1):
            for j in (-1,0,1):
                for past in placed.get((cell[0]+i,cell[1]+j),()):
                    if past.distance(g)<5.3:return False
        close=hypot(x+304,y)<1130.
        _,_,base,lo,top=bounds(field,g,n*2.96)
        if close and n>=11:
            with estate.at(x,y,base,a):
                block(c,estate,0,0,0,w,d,n,r)
                if lo<base-4:estate.box(0,0,(lo-base-2.77)/2,w,d,base-lo-2.77,"far_shade")
        else:
            color=r.choice(("sand","far","grid","cool","plaza2"))
            if close:
                with estate.at(x,y,base,a):eaves(estate,r,w,d,lo-base,top-base,color)
            else:
                with remote.at(x,y,base,a):
                    remote.box(0,0,(lo+top)/2-base,w,d,top-lo,color)
                    remote.top(0,0,top-base+.037,w,d,r.choice(("slate","far","shade")))
                    if n>=9:
                        for side in (-1,1):
                            with remote.at(0,d*side*.5,0,0 if side<0 else pi):
                                for j in range(2,n,2):remote.wall(0,-.14,2.96*j,w-1,2,"slate")
        extra.append(g);placed[cell].append(g)
        stats["inferred_"+land]+=1
        return True

    # Distant housing draws its support from a mapped parcel, never arbitrary
    # rows in a park, lake, construction site or across a road.
    for way,land,lot in sorted(lots,key=lambda rec:rec[0]):
        if land not in ("residential","industrial","commercial","school","college","retail"):continue
        if lot.area<1320:continue
        close=lot.distance(Point(-304,0))<1030
        # Two recognizable towers behind the west residences (3-04_l).
        if way==319367100:
            for x,y,n in [(-930,-84,27),(-938,-35,30),(-892,-103,17),(-903,-212,19)]:
                add(lot,land,x,y,27.1,16.4,-.025,n)
        if way==590302861:
            for x,y,w,d in [(-112,238,92,17),(-66,208,17,53),(-43,269,104,23),
                            (-90,294,147,18),(-30,322,81,18),(-156,404,17,74)]:
                add(lot,land,x,y,w,d,-.023,5)
        x0,y0,x1,y1=lot.bounds
        if land=="residential":
            tower=way not in (1423480614,664312228,1423478872) and lot.area>7800
            w,d=(35,16) if tower else (42,12.3)
            stride=(68,57) if tower else (59,31)
            heights=r.choice([(13,17,19),(16,19,23),(19,24,28),(14,18,26)]) if tower else (5,6,7)
            if way in (319367100,1289577537,1289577539,1180381192):heights=(18,23,26,29)
        elif land=="industrial":
            tower=False;w,d=79,47;stride=(107,81);heights=(3,4,5)
        else:
            tower=False;w,d=57,19;stride=(89,57);heights=(4,5,6)
        # Housing clusters keep a coherent direction. Small deviations in
        # unmeasured blocks follow parcel orientation, avoiding a single grid.
        angle=r.uniform(-.047,.042)
        if land=="residential":
            corners=list(lot.minimum_rotated_rectangle.exterior.coords)
            bearing=atan2(corners[1][1]-corners[0][1],corners[1][0]-corners[0][0])
            angle+=max(-.182,min(.182,((bearing+pi/4)%(pi/2)-pi/4)*.64))
        draw=Random(way)
        for j in range(1+int((y1-y0)/stride[1])):
            y=y0+d/2+7+j*stride[1]
            for i in range(1+int((x1-x0)/stride[0])):
                x=x0+w/2+8+i*stride[0]+j%2*9
                if not close and r.random()<.14:continue
                add(lot,land,x+r.uniform(-4,4),y+r.uniform(-3,3),w*r.uniform(.81,1.12),d,
                    angle+(draw.uniform(-.018,.018) if tower else 0),
                    r.choice(heights)+(draw.choice((-2,-1,0,0,1,2)) if tower else 0))
    tree_line(c,s,group,field,measured+roads+waters+extra,avenues,lots,stats)


def tree_line(c,s,group,field,omit,avenues,lots,stats):
    r=Random(89288)
    reserved=sh.STRtree(omit+[s.boundary.buffer(2)])
    g=c.part(group,"roadside")
    def tree(x,y,scale):
        a=Point(x,y)
        if not EXTENT.contains(a) or len(reserved.query(a,predicate="dwithin",distance=1.32)):return
        z=field.at(x,y)
        col=r.choice(("ridge","leaf0_2","woodland","leaf2_1","leaf0_1"))
        if hasattr(s,"lanshan_median") and s.lanshan_median.contains(a):
            # Reject the one old sapling in the centre of the carriageway
            # while preserving every subsequent procedural placement.
            for _ in range(10):r.random()
            stats["median_trees_skipped"]+=1
            return
        # Three clipped crown rings, separate trunk, no alpha or billboards.
        g.frustum(x,y,z-.48,.27*scale,.14*scale,4.03*scale,"bark",4)
        g.oval(x,y,z+5.76*scale,3.24*scale,2.97*scale,3.69*scale,col,5,3,r,.16)
        stats["exterior_trees"]+=1
    for line,w in avenues:
        if line.distance(Point(-304,0))>1670:continue
        step=12.73 if line.distance(Point(-304,0))<880 else 24.4
        for j in range(1,int(line.length/step)):
            u=line.interpolate(j*step);v=line.interpolate(j*step-1)
            for side in (-1,1):
                if r.random()<.17:continue
                a=side*(w*.5+r.uniform(2.13,4.47))
                tree(u.x+(u.y-v.y)*a,u.y-(u.x-v.x)*a,r.uniform(.78,1.56))
    for way,kind,lot in lots:
        if lot.distance(Point(-304,0))>1790:continue
        if kind not in ("wood","forest","park","residential","school"):continue
        low=kind in ("school","residential")
        a,b,x,y=lot.bounds
        for _ in range(min(int((x-a)*(y-b)/(1700 if low else 192)),360)):
            u=r.uniform(a,x);v=r.uniform(b,y)
            if lot.contains(Point(u,v)):tree(u,v,r.uniform(.84,1.88))

    # Terrain-guided woodland clusters near the northern ridge. Tentative
    # vegetation only, avoiding mapped water, roads and building outlines.
    before=stats["exterior_trees"]
    for j in range(164):
        x=r.uniform(-1210,-182);y=r.uniform(476,1480)
        if field.at(x,y)<24:continue
        for _ in range(r.randrange(3,9)):
            u=r.gauss(x,18);v=r.gauss(y,14)
            if field.at(u,v)>20:tree(u,v,r.uniform(1.18,2.1))
    stats["ridge_trees"]=stats["exterior_trees"]-before
