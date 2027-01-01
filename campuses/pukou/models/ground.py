"""Draped lanes, engineered plateaux and retained hills in the avenue frame."""
from math import pi,cos,sin,hypot,atan2,ceil
import numpy as np
from scipy.ndimage import map_coordinates
from shapely import contains_xy, distance, points
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import unary_union
from frame import HERE,load
from axis import GATE,STAR,LOW,PARK,ENTRY,axis_level
from aster import X as CENTRE
import northeast
import star_lane

# Limit on-road gradients at each plate. Model z, not absolute elevation.
PADS=[
    # x minimum, x maximum, y minimum, y maximum, z, blend width
    (-45,45,-37,94,LOW,30),(-122,-19,-121,-65,PARK,23),
    (-171,116,-311,-175,-3.55,17),(-153,140,-460,-365,ENTRY,45),
    (-245,-132,-33,67,-2.91,25),(-423,-222,97,319,-.82,22),
    (-383,-252,-122,62,2.37,32),(-477,-420,-61,120,3.72,33),
    (-618,-560,-313,109,2.6,28),(-744,-678,-112,60,2.6,38),
    (-744,-682,147,191,2.7,21),(-485,-421,-186,-100,4.13,21),
    (-485,-351,-312,-199,2.02,26),(-357,-270,-197,-127,1.82,32),
    (-490,-421,-369,-332,-.23,28),(-780,-676,-393,-186,1.93,46),
    (-365,-187,-382,-330,-2.02,23),(-560,-375,300,419,2.15,32),
    (-451,-360,-34,57,3.13,26),
    (-396,-331,-310,-282,2.02,20),(-482,-410,-46,21,3.13,10),
    (-384,-207,-95,19,2.39,19),(-459,-350,46,90,3.4,12),
    (-547,-404,284,385,2.15,19),(-399,-351,329,397,2.15,17),
    (-484,-429,143,278,1.26,9),(-344,-83,80,121,-.82,22),
    (-415,-364,130,282,-.82,16),(-483,-423,93,118,3.5,14),
    (-776,-665,-187,-112,2.32,16),(-758,-644,151,207,2.78,19),
    (-229,-143,-45,-9,-2.91,17),(-789,-640,-439,-380,1.07,18),
    (-265,-179,-382,-331,-2.02,20),(-478,-370,210,284,1.26,10),
    (-425,-365,188,290,-.82,12),
    (-263,-216,-75,-50,2.39,11),(-249,-137,-14,61,-2.91,16),
    (-257,-173,-16,22,-2.91,6),(-375,-230,79,314,-.82,16),
    (-293,-186,68,105,-.82,12),(-490,-426,134,266,1.26,12),
    (-752,-670,-409,-340,1.91,12),(-711,-638,-309,65,2.6,13),
    # Initial rise at the northeast road. The surveyed stretch is
    # re-graded after the neighbouring terraces.
    (45,62,79,96,-2.587,17),
    # Forecourt, low west wing and outdoor training square. The higher
    # basketball terrace ends at the fence instead of inside the building.
    (-425,-364,114,290,-.82,4.55),
    # Field terrace and the five south courts. Keep the relief at
    # the rear of Siyuan outside the hard court level.
    (-348,-222,101,310,-.82,8),
    (-285,-187,63,101,-.82,4),
    (-285,-252,59,68,-.82,4),
    (-519,-420,276,378,2.15,9),
    (-548,-508,298,354,2.15,9),
    # Ground below the separate stone apron. The reading level is reached
    # only at the head of the 35-step flight.
    (-251,-114,-43,57,-.90372,9.),
    # Behind the solid courtyard ledge. A short fall toward the service
    # lane, clear of the auditorium floor in the next court.
    (-167,-104,-296,-244,-.304,11.5),
    # Jinling Avenue and the forecourts. The six entrance slopes are
    # modelled slabs and start at the two measured drain lines.
    (-754,-550,-111,58,2.6,9.),
    # 3-08. The camera faces east across an unbroken paved apron.
    # Carry the plateau to the north side of the two clinic wings.
    (-667,-560,55,113,2.6,8.),
    (-672,-555,-315,-101,2.6,6.),
    # Xiping, drying ground and the lower gate apron. Relative levels only.
    (-756,-662,-276,-137,2.60,9.),
    (-778,-675,-413,-291,1.91,8.),
    (-675,-628,-454,-382,1.076,5.),
]


def ramp(x):
    a=np.clip(x,0.,1.)
    return a*a*(3-2*a)


def flush(points_):
    return [[round(float(n),4) for n in v] for v in points_]


class Site:
    def __init__(self,c,vec,step=4):
        self.c=c;self.vec=vec;self.boundary=vec[89782182][1]
        if getattr(c,"stadium",False):
            from lanshan import perimeter
            import yun_edge
            self.boundary=yun_edge.perimeter(perimeter(self.boundary))
        self.water=[];self.lakes={};self.reserve=[];self.routes=[];self.zones=[]
        self.markings=[]
        self.grid=load(HERE/"elevation.json")
        self.step=step
        self.X=np.arange(-1024,416+1,step,dtype=float);self.Y=np.arange(-640,640+1,step,dtype=float)
        x,y=np.meshgrid(self.X,self.Y)
        self.xx,self.yy=x,y
        idx=np.array([(y-self.grid["y"])/self.grid["step"],(x-self.grid["x"])/self.grid["step"]])
        self.zz=map_coordinates(np.array(self.grid["z"]),idx,order=3)
        # Keep the forested spines. Increase only the small hillocks identified by the guide.
        for a,b,w,d,height in [(-534,84,37,136,3.64),(-227,-227,34,51,5.03),(-219,-115,34,31,3.84),
                              (89,-94,37,77,4.6),(-75,50,28,62,3.2)]:
            self.zz+=height*np.exp(-((x-a)/w)**2-((y-b)/d)**2)
        def level(x0,x1,y0,y1,h,width):
            d=np.hypot(np.maximum(0,np.maximum(x0-x,x-x1)),np.maximum(0,np.maximum(y0-y,y-y1)))
            self.zz+=(h-self.zz)*ramp(1-d/width)
        for spec in PADS:level(*spec)
        if getattr(c,"gables",False):
            import gables
            gables.grade(self)
        # Preserve a continuous grade on the south approach to Jinling
        # Avenue, following the measured seaming instead of the DEM dip.
        level(-666,-636,-389,-306,1.076+1.524*ramp((y+382.)/70.),7.)
        import orchard
        import hillside
        import lawn
        hillside.grade(self,level)
        orchard.grade(self,level)
        lawn.grade(self,level)
        import kongzi
        kongzi.grade(self)
        import meadow
        meadow.grade(self)
        import twin
        twin.grade(self,level)
        import xingzhi
        xingzhi.grade(self)
        import backcourt
        backcourt.grade(self,level)
        import laneway
        laneway.grade(self,level)
        import green
        green.grade(self)
        if getattr(c,"gables",False):
            import student_paths
            gables.south_cut(self)
            student_paths.grade(self)
            import lixing
            lixing.grade(self)
            import upper
            upper.grade(self)
            import palm
            palm.grade(self)
            import terraces
            terraces.valley(self)
            import banks
            banks.grade(self)
            import bath
            bath.grade(self)
            import seven_rise
            seven_rise.grade(self)
            import seven_yard
            seven_yard.grade(self)
            import seven_east
            seven_east.grade(self)
            if getattr(c,"stadium",False):
                import poly_site
                poly_site.grade(self)
                import net_site
                net_site.grade(self)
                import sentry_site
                sentry_site.grade(self)
                import wood_pole
                wood_pole.grade(self)
                import eight_lane
                eight_lane.grade(self)
        line=np.array([axis_level(y0) for y0 in self.Y])[:,None]
        level(-30,30,-464,90,line,19)
        import lion_site
        lion_site.hill(self,ramp)
        import bend_site
        bend_site.grade(self,ramp)
        import xuefu
        xuefu.grade(self,ramp)
        # Lake shoreline overrides. Water is horizontal. Banks drop below the shoreline.
        import yun_edge
        for i,z in [(1525414332,-1.96),(89782241,-6.12),(593198433,-6.12),(89782243,yun_edge.WATER)]:
            g=vec[i][1].intersection(self.boundary.buffer(-1.3)).buffer(0)
            if i==89782243 and getattr(c,"stadium",False):
                g=yun_edge.bank()
            self.basin(g,z,"w"+str(i))
        if getattr(c,"stadium",False):
            self.yun_water=yun_edge.guide(self.lakes[yun_edge.LAKE])
            yun_edge.grade(self,ramp)
            import yun_lane
            yun_lane.grade(self,ramp)
            import ridge_steps
            ridge_steps.grade(self,ramp)
        self.basin(Point(-130,96).buffer(12).simplify(.35),-2.18,"stage")
        if getattr(c,"xinghu",False):
            from lake_edges import lower_bank
            lower_bank(self)
        else:
            import jinling_lane
            jinling_lane.embankment(self)
        from lotus_garden import drain,support
        if getattr(c,"minghu",False):
            drain(self)
            if getattr(c,"northeast",False):
                # The outer drain buffer reaches the west footway. Seat
                # its subgrade on the axis and keep the adjacent wet
                # vertices submerged at the easternmost bend of the lake.
                level(-20.,-16.,-376.,-324.,line,1.)
                wet=(x==-24.)&(y>=-364.)&(y<=-332.)&(self.zz< -6.48)
                self.zz[wet]=np.minimum(self.zz[wet],-6.82)
        support(self)
        if getattr(c,"minghu",False):
            import rear_lane
            rear_lane.grade(self)
            import refectory_east
            refectory_east.grade(self)
            import trail
            trail.grade(self)
            import vine_walk
            vine_walk.grade(self,level)
        if getattr(c,"northeast",False):
            northeast.grade(self)
            star_lane.grade(self)
            # The bicycle hardstand in 1-05 spans the abrupt change
            # in the old 30 m grid. Ease the drop south of the road.
            level(42.,110.,-322.,-284.,-3.55,10.)
            # Both corners of each ramp cell must use the toe datum.
            # The 8 m draft can reach west to X=40 at the first turn.
            level(40.,56.,-300.,-280.,-3.55,4.)
            # A mown field in 1-05 d. Spread the change of grade over
            # the open lawn, with no change to the kerb or gate levels.
            lawn_z=-3.55+(ENTRY+3.55)*ramp((-322.-y)/43.)
            level(42.,106.,-365.,-316.,lawn_z,12.)
            import humanities
            # Keep the two entrances level. No change on the axis beyond
            # x=-16. The last two grid intervals blend into the lawn.
            level(-112.,-24.,-128.,-64.,humanities.GROUND,8.)
        self.root=c.group("land","地形、湖岸与道路","terrain","GLO-30 · OSM · 2024 map",
                          (-300,-50),"graded")
        self.p=c.part(self.root,"tracks")
        self.paths=c.part(self.root,"walkways")
        self.grades=c.part(self.root,"marks",1)

    def basin(self,g,z,key):
        minx,miny,maxx,maxy=g.bounds
        use=(self.xx>=minx-25)&(self.xx<=maxx+25)&(self.yy>=miny-25)&(self.yy<=maxy+25)
        xy=points(self.xx[use],self.yy[use])
        inside=contains_xy(g,self.xx[use],self.yy[use])
        d=distance(xy,g.boundary)*np.where(inside,-1.,1.)
        # A sloping bank and a lower lake bed meet at the input outline.
        target=z+.19*np.clip(d,-5,5)
        if key=="w89782243" and getattr(self.c,"stadium",False):
            # Straight 4 / 8 m DEM diagonals otherwise cut the inner
            # corners of the rounded shore above the water plane.
            target-=(.147 if self.step==4 else .382)*np.clip((10.-d)/6.,0.,1.)
        self.zz[use]+=(target-self.zz[use])*ramp(1-np.maximum(0,d-5)/15)
        self.water.append(g)
        self.lakes[key]=(g,z)
        self.reserve.append(g.buffer(2.9))

    def z(self,x,y):
        # Exact barycentric interpolation on the rendered grid, same diagonal as mesh().
        a=(x-self.X[0])/self.step;b=(y-self.Y[0])/self.step
        i=max(0,min(int(a),len(self.X)-2));j=max(0,min(int(b),len(self.Y)-2))
        u=a-i;v=b-j;q=self.zz
        if u>=v:return float(q[j,i]*(1-u)+q[j,i+1]*(u-v)+q[j+1,i+1]*v)
        return float(q[j,i]*(1-v)+q[j+1,i]*(v-u)+q[j+1,i+1]*u)

    def bed(self,x,y):
        # On a coarse preview the last submerged vertex at -376 must
        # not pull the adjoining paved edge under the forecourt.
        z=self.z(x,y)
        if -177.<x<-11. and -394.58<y<-382.29:
            t=min(1.,(x+177.)/19.)
            return z+(ENTRY-z)*t*t*(3.-2.*t)
        return z

    def mesh(self):
        t=self.c.part(self.root,"terrain")
        n=len(self.X)
        p=list(zip(self.xx.ravel().tolist(),self.yy.ravel().tolist(),self.zz.ravel().tolist()))
        # Broad natural colour bands. Microtexture is a renderer concern.
        from materials import MAT
        tx=(self.xx[:-1,:-1]+self.step*.5);ty=(self.yy[:-1,:-1]+self.step*.5)
        color=np.clip(np.rint(2+.7*np.sin(tx*.046+ty*.031)+.55*np.sin(ty*.072-tx*.047)
                               +.46*np.cos(tx*.22-ty*.095)),0,4).astype(int)
        color+=MAT["turf0"]
        # The lawn is continuous through the survey grid. Keep mowing
        # and soil variations in the surface shader instead of 4 m squares.
        import meadow
        color[meadow.grass(tx,ty)]=MAT["turf1"]
        if getattr(self.c,"northeast",False):
            color[(tx>12.)&(tx<119.)&(ty<-273.)&(ty>-384.)]=MAT["turf1"]
        if getattr(self.c,"gables",False):
            color[(tx>-433.)&(tx<-357.)&(ty>-9.)&(ty<83.)]=MAT["turf1"]
        outside=~contains_xy(self.boundary,tx,ty)
        fields=np.clip(np.rint(1.63+.91*np.sin(tx*.024-ty*.046)+.47*np.sin(tx*.061+ty*.038)),0,4).astype(int)
        color[outside]=(MAT["turf0"]+fields)[outside]
        if getattr(self.c,"stadium",False):
            color[(tx>=-792.)&(tx<-617.)&(ty>71.)&(ty<334.)]=MAT["turf1"]
            # The west hillside and the open sight line across Xishan.
            color[(tx>=-642.)&(tx<-404.)&(ty>58.)&(ty<252.)]=MAT["turf1"]
            color[(tx>=-434.)&(tx<-162.)&(ty>127.)&(ty<462.)]=MAT["turf1"]
            # The same continuous field reaches down to the dormitory 8
            # fence and the turn onto the south side of Siyuan.
            color[(tx>=-434.)&(tx<-283.)&(ty>41.)&(ty<=127.)]=MAT["turf1"]
        for g in self.water:
            if hasattr(self,"yun_water") and g is self.lakes["w89782243"][0]:
                # A cell with its centre underwater may extend well
                # past the narrow rim at a corner of the lake.
                g=g.buffer(-self.step*.709)
            color[contains_xy(g,tx,ty)]=MAT["peat"]
        t.vertices=p
        for j in range(len(self.Y)-1):
            for i in range(n-1):
                k=j*n+i
                t.faces.extend([(k,k+1,k+1+n),(k,k+n+1,k+n)])
        t.materials=color.ravel().repeat(2).tolist()
        if getattr(self.c,"stadium",False) and self.step in (4,8):
            from ovalfield import footing
            footing(self,t)
        if getattr(self.c,"minghu",False):
            from back_lane import terrain_cut
            terrain_cut(self,t)
        self.pools()

    def pools(self):
        p=self.c.part(self.root,"water")
        for k,(g,z) in self.lakes.items():
            if k=="w89782243" and hasattr(self,"yun_water"):
                import yun_margin
                yun_margin.pond(self.c,self)
                continue
            if k=="w1525414332" and getattr(self.c,"xinghu",False):continue
            if k in ("w89782241","w593198433") and getattr(self.c,"minghu",False):continue
            for a in getattr(g,"geoms",[g]):
                p.prism(a.buffer(.39,quad_segs=2),z-.23,z,"water")
                coords=list(a.exterior.coords)
                for v,w in zip(coords,coords[1:]):
                    p.girder(v,w,z-.18,z+.18,.33,"rock")

    def free(self,x,y,w,d,angle=0,margin=1):
        from shapely.affinity import rotate
        self.reserve.append(rotate(box(x-w/2,y-d/2,x+w/2,y+d/2),angle,origin=(x,y),use_radians=True).buffer(margin))

    def strip(self,p,a,b,width,mat,offset=.052,spacing=2.5):
        x0,y0=a;x1,y1=b
        length=hypot(x1-x0,y1-y0)
        if mat in {"paint","yellow"}:
            # Defer stripes until all underlying road surfaces are present.
            # A wide zebra stripe should never acquire a vertical skirt.
            self.markings.append((p,LineString([a,b]).buffer(width/2,cap_style="flat"),mat))
            return
        steps=max(1,ceil(length/spacing))
        across=max(1,ceil(width/spacing))
        ux=(x1-x0)/length;uy=(y1-y0)/length
        v=[];f=[]
        for j in range(steps+1):
            k=j/steps
            for i in range(across+1):
                u=(i/across-.5)*width
                x=x0+(x1-x0)*k-uy*u
                y=y0+(y1-y0)*k+ux*u
                v.append((x,y,self.bed(x,y)+offset))
                if i and j:
                    q=len(v)-1
                    f.append((q-across-2,q-1,q,q-across-1))
        # Fold the exposed four edges into the ground to avoid floating aprons.
        # Narrow ground joints intentionally have no raised edge.
        if width>.245:
            stride=across+1
            ring=([i*stride for i in range(steps+1)]+[steps*stride+i for i in range(1,stride)]+
                  [i*stride+across for i in range(steps-1,-1,-1)]+list(range(across-1,0,-1)))
            base=len(v)
            v.extend((v[i][0],v[i][1],v[i][2]-offset-.29) for i in ring)
            for i,k in enumerate(ring):
                j=(i+1)%len(ring)
                f.append((k,base+i,base+j,ring[j]))
        p.add(v,f,mat)

    def road(self,name,coords,width=7,mat="service",curb=True,record=True,offset=.061,openings=None):
        if getattr(self.c,"northeast",False) and name.startswith("文科"):
            # Only the nursery sees these older lanes. Replace them after
            # the illustrative road and street tree sampling has finished.
            old=LineString(coords)
            self.reserve.append(old.buffer(width*.5+1.15))
            self.c.lanes.append(dict(name=name,width=width,points=coords))
            self.routes.append(old)
            return
        if getattr(self.c,"northeast",False) and name in star_lane.PROFILES:
            star_lane.seed(self,name,coords,width)
            return
        if getattr(self.c,"northeast",False) and name in northeast.LEGACY:
            # The lane soles and margins are triangulated in hall_grove.
            # Only the sampler needs the previous plant exclusion strip.
            northeast.seed(self,name)
            return
        p=self.p if width>3.8 else self.paths
        route=LineString(coords)
        self.reserve.append(route.buffer(width/2+1.15))
        if record:
            self.c.lanes.append({"name":name,"width":width,"points":flush(coords)})
            self.routes.append(route)
        if getattr(self.c,"northeast",False) and name=="中央大道":
            import avenue_surface
            avenue_surface.field(self)
            return
        if getattr(self.c,"northeast",False) and name=="孔子路" and coords[0][0]>-184.:
            # 1-14 right: the verge opposite the turn is unbroken.
            # Retain the former reservation for the seeded nursery.
            import minghu
            coords=minghu.CROSS
            openings=box(-36.62,-327.,2.,-298.)
        if getattr(self.c,"northeast",False) and name=="南段步道":
            # 1-14 left. At the west corner the short path finishes on
            # Kongzi Road. Beyond it the plaza bed reaches the car bays.
            # Keep only the nursery reservation to avoid resampling the
            # rest of the campus when changing this junction.
            import minghu
            x=coords[0][0]
            width=2.284
            if x<0.:
                x=-18.075
                end=LineString(minghu.CROSS).intersection(LineString([(x,-363.),(x,-308.)]))
                coords=((x,-382.67),(x,-322.63),(x,end.y))
            else:
                coords=((18.5,-382.67),(18.5,-335.1),(18.05,-334.02),
                        (17.,-333.143),(15.23,-332.581),(13.062,-332.214))
            self.c.lanes[-1]["points"]=flush(coords)
            self.c.lanes[-1]["width"]=width
            if x<0.:
                from ribbons import cover
                def pavement(xy,z):
                    return np.array([axis_level(y)+offset for x,y in xy])
                shape=LineString(coords).buffer(.5*width,cap_style="flat")
                i=len(p.faces)
                cover(self,p,shape,mat,1.18,adjust=pavement)
                xyz=np.asarray(p.vertices,dtype="f4")[np.asarray(p.faces[i:])].astype(float)
                up=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])[:,2]>1.e-8
                self.c.avenue_paths=xyz[up].reshape(-1,9).round(6).tolist()
                return
        if getattr(self.c,"northeast",False) and name==star_lane.LINK:
            # The western approach ends in a shared brick crossing.
            # Leave the old reservation in place until planting ends.
            self.routes[-1]=LineString(star_lane.SPUR)
            coords=star_lane.SPUR
        if getattr(self.c,"minghu",False) and name=="孔子路" and coords[0][0]<-618.:
            # The street climbs over the Xing Lake bank. Cut at every
            # terrain edge to avoid a diagonal across the steep verge.
            from ribbons import cover
            import rear_lane as rear
            import dining as d
            top=route.buffer(.5*width,cap_style="flat")
            cover(self,p,top,mat,offset)
            lip=top.difference(route.buffer(.5*width-.24))
            east=LineString([d.world(rear.SPINE[0][0],y) for y in (-175.,-161.)])
            mouth=east.buffer(.5*rear.WIDTH+.42)
            cover(self,self.grades,lip.difference(mouth),"edge",offset+.029)
            return
        if getattr(self.c,"gables",False) and name in {
                "宿舍环道","宿舍环道南段","力行馆北","西山路","西环道","器材区南步道","运动馆西侧",
                "器材区东步道","器材区北步道","器材区西步道","器材区横道","器材区东北口","运动馆南通道",
                "运动馆绿岛西侧","体育场内环","体育场南门","运动馆东入口","馆后横道"}:
            # Clip to each DEM triangle, including on the inside of
            # the hairpin. A centre fan can cut through the hillside.
            from ribbons import cover
            top=route.buffer(width*.5,cap_style="flat")
            if name=="力行馆北":
                from bank_road import build
                return build(self,route,p,top,width,offset,openings)
            if name=="体育场内环":
                from fieldwalk import end
                return end(self,p,top,openings)
            adjust=None
            if name=="宿舍环道南段":
                from bath import feather
                adjust=feather
            if name=="西山路":
                import seven_yard
                strip=seven_yard.strip()
                cover(self,p,top.intersection(strip),"asphalt",offset)
                cover(self,p,top.difference(strip),mat,offset)
                if getattr(self.c,"minghu",False):
                    import trail
                    import dining as d
                    for u,v,w in trail.MOUTHS:
                        slot=LineString([d.world(u+i,v) for i in (-3.8,2.25)]).buffer(.5*w+.127)
                        openings=slot if openings is None else openings.union(slot)
            else:cover(self,p,top,mat,offset,adjust=adjust)
            if curb:
                rim=top.difference(route.buffer(width*.5-.24))
                if openings is not None:rim=rim.difference(openings)
                cover(self,self.grades,rim,"edge",offset+.029,adjust=adjust)
            return
        for a,b in zip(coords,coords[1:]):
            u=b[0]-a[0];v=b[1]-a[1];n=hypot(u,v)
            if n<.01:continue
            self.strip(p,a,b,width,mat,offset,2.13 if width>5 else 1.96)
            if curb:
                for i in [-1,1]:
                    r=i*(width/2-.12)
                    x,y=-v/n*r,u/n*r
                    p0,p1=(a[0]+x,a[1]+y),(b[0]+x,b[1]+y)
                    if openings is None:
                        self.strip(self.grades,p0,p1,.24,"edge",offset+.029,2.0)
                    else:
                        from shapely import get_parts
                        for edge in get_parts(LineString([p0,p1]).difference(openings)):
                            if edge.length>.001:
                                self.strip(self.grades,edge.coords[0],edge.coords[-1],.24,"edge",offset+.029,2.0)
        for a in coords[1:-1]:
            # A draped centre fan avoids tall cylindrical ends on the slopes.
            ring=[(a[0]+.5*width*cos(i*pi/10),a[1]+.5*width*sin(i*pi/10)) for i in range(20)]
            v=[(*a,self.bed(*a)+offset+.011)]+[(x,y,self.bed(x,y)+offset+.011) for x,y in ring]
            self.paths.add(v,[(0,i+1,(i+1)%20+1) for i in range(20)],mat)

    def hard(self,x,y,w,d,mat="concrete",offset=.074):
        self.strip(self.paths,(x-w/2,y),(x+w/2,y),d,mat,offset,2.85)
        self.free(x,y,w,d)

    def islands(self):
        """Two grass panels, crosswalks and the paved podium from 1-08_d."""
        east=[(11.46,-149),(13.37,-140),(13.09,-125),(12.18,-96),
              (11.70,-84),(11.65,-62),(12.43,-38)]
        west=[(-4.13,-149),(-3.27,-140),(-4.05,-125),(-6.1,-96),
              (-6.19,-84),(-6.22,-62),(-6.13,-38)]
        self.hard(1.45,-148.21,38.4,16.50,"concrete",.076)
        self.hard(4.41,-123.25,20.6,4.12,"concrete",.106)
        self.road("中央大道西侧道",[(-14.1,-162),(-10.22,-140),(-10.52,-125),
                  (-12.10,-96),(-12.12,-38)],10.1,"concrete",offset=.071)
        self.road("中央大道东侧道",[(15.01,-162),(17.13,-140),(17.11,-125),
                  (16.97,-96),(16.13,-84),(16.04,-62),(16.7,-38)],6.72,"concrete",offset=.072)
        for side,line in ((1,east),(-1,west)):
            self.road("花带东步道" if side>0 else "花带西步道",line,1.86,"walk",False,offset=.083)
            if getattr(self.c,"northeast",False):continue
            for (x,y),(u,v) in zip(line,line[1:]):
                self.strip(self.grades,(x-.884*side,y),(u-.884*side,v),.127,"stone",.106,1.27)
                self.strip(self.grades,(x+.83*side,y),(u+.83*side,v),.112,"slate",.102,1.27)
        if getattr(self.c,"northeast",False):
            import star_verge
            star_verge.pavement(self)
        # Parked bays are temporary. Only the white edge and dividers are
        # modelled. The markings are projected onto the actual draped road.
        self.strip(self.grades,(-7.842,-139.67),(-8.48,-125.36),.095,"paint")
        for j in range(6):
            y=-139.67+j*2.862
            x=-7.842-.1276*j
            self.strip(self.grades,(x,y),(x+2.25,y+.098),.087,"paint")
        self.hard(CENTRE,STAR-.73,19.61,17.38,"plaza",.075)
        self.hard(CENTRE,-89.27,10.39,12.08,"plaza2",.079)

    def paths_main(self):
        # Main street from w89782137 and guide. The monument is slightly
        # east of the glass entrance on the north end of the axis.
        self.road("中央大道",[(-.71,-431),(-.71,-156)],23.93,"concrete",offset=.058)
        from regional import frontage
        import xuefu
        xuefu.road(self,frontage())
        self.hard(0,-394,66.4,23,"concrete",.095)
        if getattr(self.c,"northeast",False):self.free(0,-267,56,46)
        else:self.hard(0,-267,56,46,"concrete",.078)
        # The two entrances on the east side use the local grades and
        # paving joints in labcourt.floors rather than a single terrace.
        for s in (-1,1):
            self.road("南段步道",[(s*14.9,-379),(s*14.9,-289)],3.1,"walk",False,offset=.075)
            if getattr(self.c,"northeast",False):continue
            for y in range(-375,-330,3):
                self.strip(self.grades,(s*7.64-.69,y),(s*11.91-.69,y),.067,"paint",.122)
            self.strip(self.grades,(s*7.64-.69,-375),(s*7.64-.69,-333),.093,"paint",.117)
        self.islands()
        self.hard(2,-21,51.6,22,"plaza",.098)
        self.hard(0,-3.8,55,12.2,"plaza2",.102)
        self.hard(8.3,89.03,51.87,12.42,"concrete",.097)
        # The service apron and the link to the eastern lane are estimates.
        self.road("会堂北侧暂定通道",[(-16,93.67),(34,93.67),(49,92.68),(55,91.1),(55,85)],
                  4.51,"service",offset=.113)
        self.road("会堂西侧步径暂定",[(-27.17,-7.24),(-27.17,-21.44),(-21.372,-27.74),(-12.901,-30.041)],
                  3.48,"walk",False,offset=.107)
        self.road("会堂东侧步径暂定",[(43.36,-7.24),(43.36,-21.78)],
                  3.48,"walk",False,offset=.107)
        self.free(8.1,43.2,75.96,102.4)
        self.road("文科北支",[(-161,-53),(-87,-53),(-15.1,-53)],6.2,"service",offset=.085)
        self.road("会堂前横道",[(-15.4,-35.52),(14,-35.52),(38,-35.52),(57,7),(60,85)],6.8,"walk",offset=.093)
        self.road("文科东侧",[(-26,-155),(-26,-53)],4.5,"walk",offset=.096)
        self.road("文科西侧",[(-128,-158),(-128,-62),(-155,-62)],6,"service",offset=.067)
        if getattr(self.c,"northeast",False):
            self.free(-73,-124,65,12)
            import quad_site
            quad_site.paving(self)
        else:self.hard(-73,-124,65,12,"plaza",.1)
        import west_road
        west_road.streets(self)
        self.road("东北通道",[(-161,-44),(-136,-41.4),(-107,-36),(-35,-36),(16,-36)],6.5,"concrete",offset=.086)
        # w89782185. A straight approximation cut through the substation.
        east=((-183.49,-322.52),(-4.03,-326.53),(114,-325))
        if getattr(self.c,"minghu",False) or getattr(self.c,"northeast",False):
            import minghu
            east=minghu.SEED_CROSS
        import kongzi
        from ribbons import lane
        for route in (kongzi.WEST,east):
            self.road("孔子路",route,kongzi.RETURN_WIDTH,"service",record=False,offset=.086)
        line=LineString([*kongzi.WEST[:-1],*kongzi.axis().coords,*east[1:]])
        lane(self,"孔子路",line,kongzi.WIDTH)
        import gate_house
        # The transverse junction lies on the campus side of both gatehouses.
        # Keep the avenue clear of continuous curb strips across the forecourt.
        south_cross=box(-33.2,-393.,33.2,-380.)
        east_open=south_cross
        if getattr(self.c,"northeast",False):
            east_open=south_cross.union(box(114.,-323.98,119.,-317.42))
        self.road("东环路",gate_house.EAST_ROAD,5.4,offset=.063,openings=east_open)
        self.road("翠坪路",gate_house.WEST_ROAD,7.4,offset=.083,openings=south_cross)
        if not getattr(self.c,"minghu",False):
            self.road("明湖小径",[(-152,-326),(-112,-332),(-74,-332),(-33,-345),(-21,-365)],2.52,"walk",False,offset=.084)
        self.road("名人园",[(17,-111),(43,-104),(57,-78),(45,-31),(20,-24)],2.95,"walk",False,offset=.091)
        self.road("共青亭",[(17,-36),(-67,-24),(-89,-4),(-91,29),(-106,55)],2.31,"walk",False,offset=.078)
        self.road("思源东", [(-113,-37.35),(-111.62,4),(-111.52,34),(-114.9,55),
                          (-143,70),(-173,75),(-183,81.32)],6.4,"concrete",offset=.083)
        if not getattr(self.c,"gables",False):
            self.road("思源南", [(-161,-44),(-215,-45),(-244,-26),(-273,22),(-305,79),(-343,96),(-380,100)],7.13,"service",offset=.078)
        import lion_site
        from ribbons import cover,lane
        trail=LineString(lion_site.TRAIL)
        lane(self,"桃花山小径（推定）",trail,lion_site.PATH_WIDTH)
        cover(self,self.paths,trail.buffer(lion_site.PATH_WIDTH/2,cap_style="flat"),"walk",.061)
        import banks
        athletic=None
        if getattr(self.c,"gables",False):
            athletic=Point(-380,100).buffer(5.417)
            for pos,radius in ((banks.LINK,5.225),(banks.KNOT,5.377),(banks.INLET,4.372),
                               (banks.OUTLET,3.236),((-365.92,132.93),3.167)):
                athletic=athletic.union(Point(pos).buffer(radius))
        self.road("体育场内环",banks.RING,banks.LANE,"concrete",offset=.089,
                  openings=athletic)
        self.road("东侧看台",[(-183,81.32),(-183.2,98.61),(-191,102.54),
                           (-205,105.37),(-218.7,115),(-217.62,225)],4.81,"walk",offset=.091)
        if not getattr(self.c,"gables",False):
            for y in (-45,-4,43):
                self.road("宿舍支路",[(-392,y-12),(-316,y-13),(-266,y-16)],3.43,"walk",False,offset=.066)
        openings=None
        west=None
        west_tie=[(-493,123),(-487,122.63)]
        if getattr(self.c,"gables",False):
            import student_lanes
            openings=student_lanes.knot()
        ring=[(-380,100),(-392,97),(-396,75),(-397,-22)]
        rear=[(-487,122.63),(-435,122.19),(-429,120.24),
              (-425,115.46),(-420,106.55),(-413,103.48),(-402,102),(-380,100)]
        if getattr(self.c,"gables",False):
            import lixing,banks
            ring=lixing.RING
            rear=lixing.BACK
            west_tie=[(-497.,130.522),rear[0]]
            west=LineString([west_tie[0],rear[0],rear[1]]).buffer(3.46)
            import upper
            openings=openings.union(Point(*ring[0]).buffer(5.131)).union(upper.intersection())
            import palm
            openings=openings.union(palm.openings())
            import terraces
            west=west.union(terraces.openings())
        if getattr(self.c,"stadium",False):
            import eight_lane
            openings=openings.union(eight_lane.outline().buffer(.069))
        import bath
        if getattr(self.c,"gables",False):
            bath.divide(self,ring,openings)
        else:
            self.road("宿舍环道",bath.old_ring(ring),7.3,offset=.083,openings=openings)
        end=LineString([(-493,-322),(-490,-198),(-489,-44),(-487,108),(-489,252)])
        links=lixing.junctions().union(palm.openings()) if getattr(self.c,"gables",False) else None
        if getattr(self.c,"gables",False):
            import sentry_site
            end=LineString(sentry_site.WAY)
        if getattr(self.c,"stadium",False):
            import bays
            bell=bays.turn().buffer(.242)
            west=west.union(bell)
            links=links.union(end.buffer(sentry_site.WIDTH*.5+.12)).union(bays.tie().buffer(.072)).union(bell)
        if getattr(self.c,"gables",False):
            import seven_yard
            west=west.union(seven_yard.breaks())
        self.road("力行馆北",rear,banks.WIDTH if west is not None else 6.3,offset=.088,
                  openings=links)
        self.road("西山路",list(end.coords),7.2,
                  offset=.098,openings=west)
        import bamboo_lane
        bamboo_lane.uphill(self)
        if getattr(self.c,"minghu",False):
            import trail
            trail.corridors(self)
        import century_road
        century_road.roads(self)
        from great_lawn import paving
        paving(self)
        import dining
        import jinling_lane as jl
        jl.south(self)
        import lanshan
        branch=getattr(self.c,"stadium",False)
        tail=[lanshan.TURN] if branch else [lanshan.TURN,(-288,344)]
        entries=None
        if branch:
            from poly_yard import openings
            entries=openings()
        import clinic
        cut=clinic.curb_opening()
        entries=cut if entries is None else entries.union(cut)
        if branch:
            import north_entrance
            import yun_drive,yun_lane
            import end_path
            yun_drive.avenue(self,tail,entries.union(end_path.gate()))
            north_entrance.avenue(self)
            from wood_steps import build as stone_trail
            stone_trail(self,yun_lane.join(),yun_drive.middle())
        else:
            jl.north(self,[(-654,141),(-618,224),(-550,259),*tail],entries,
                     11.,.077,continue_to_gate=True)
            trace=[(-653.566,142),(-619,121),*west_tie]
            gate=Point(*west_tie[-1]).buffer(5.131) if west is not None else None
            self.road("西环道",trace,6.1,offset=.067,openings=gate)
        # The utility lane ends at the pump and the flat-roof building.
        import service_green as lawn
        self.road("西平北支",[dining.world(lawn.TURN+4.66,lawn.LANE),dining.world(jl.WEST+.05,lawn.LANE)],
                  3.6,"walk",False,offset=.084)
        # Only the initial distribution of background trees still uses
        # this legacy reservation. Their positions are filtered further.
        self.reserve[-1]=LineString([dining.world(-105.14,-34.32),
                                     dining.world(jl.WEST+.05,-34.32)]).buffer(1.8+1.15)
        self.road("西平入口",[dining.world(-57.1,-81.98),dining.world(jl.WEST+.05,-81.98)],3.823,
                  "concrete",False,offset=.086)
        for y in ((-101.2,) if branch else (-101.2,24.11,66.3)):
            self.road("学生公寓通道",[(-752,y),(-651,y)],3.8,"walk",False,offset=.074)
        rear=getattr(self.c,"minghu",False)
        if rear:
            from back_lane import drive
            drive(self)
        else:
            for y in (-100.5,24.49,52.):
                self.road("学生公寓东侧",[(-651,y),(-551,y)],3.8,"walk",False,offset=.074)
        # The centre of a court is interrupted by a porch, and sometimes
        # an annex. Reach the gates via the two outside service roads.
        import residence
        for i in residence.PAIRS:
            x,y,side,*_=residence.survey_portal(i)
            if rear and side<0:continue
            a,b=(-751.,-755.) if side==1 else (-550.,-556.)
            self.road("学生公寓后门",[(a,dining.world(0.,y)[1]),dining.world(b-dining.X,y)],
                      2.46,"walk",False,offset=.074)
        if branch:
            import end_lane
            end_lane.road(self)
            end_lane.cameras(self.c)
        else:
            self.road("学生公寓西路",[(-751,-117),(-751,64)],4.22,offset=.084)
        if not rear:self.road("学生公寓东路",[(-550,-314),(-550,64)],4.4,offset=.083)
        self.road("场外小径",[dining.world(-154.1,-175.6),dining.world(-133.1,-176.8),
                  dining.world(-106.219,-178.736),dining.world(-78.23,-180.839),dining.world(-43.8+jl.shift(-180.54),-180.54)],
                  2.377,"walk",False,offset=.076)
        if not branch:
            self.road("北场网球场",[(-448,293.83),(-451.72,302.18),(-464.04,336.75),(-474.21,365.1)],4.4,offset=.079)
            self.road("球场外路",[(-408.4,306.11),(-412.6,315.54),(-422.3,342.2),(-433.37,373.3)],4.42,offset=.082)
        # The hall asset owns its 600 mm grid and off-axis inlay.
        self.free(0,-274,66,42)
        self.free(0,-72,29,82)
        self.free(0,-121,22,61)
        self.free(-49,-271,58,46)
        self.free(5,-393,81,31)
