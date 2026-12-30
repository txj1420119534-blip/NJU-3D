"""Road geometry, sidewalk grades, visible bridges and calibrated path links.

Base road alignments © OpenStreetMap contributors. Coordinates and inferred
adjustments are licensed under ODbL 1.0, see ../survey/NOTICE.txt.
"""
from math import sin,cos,pi,hypot,atan2,ceil
import json
import numpy as np
import shapely as sh
from geometry import mapxy,rotate,uv,GRID,AXIS,wing,rect,lerp,FIT,SURVEY,SCALE
from terrain import GRADE,chaikin,pts
from road_frame import HALF,SIDE,line

WAYS=json.loads((SURVEY/'roads.json').read_text())['ways']


def observed(id):
    return [(x-FIT['E0'],y-FIT['N0']) for x,y in WAYS[str(id)]['p']]


def adjusted(id,axis=None,plan=None):
    a=observed(id)
    for i,p in (axis or {}).items():a[i]=wing(*p)
    for i,p in (plan or {}).items():a[i]=mapxy(*p)
    return a


def station_points(points,step,pins=()):
    """Arc length along the untrimmed centreline. Tangents by symmetric chord."""
    path=sh.LineString(points)
    length=path.length
    stations=[0.,*(path.project(sh.Point(p)) for p in pins),length]
    chunks=[]
    for lo,hi in zip(stations,stations[1:]):
        assert hi>lo
        n=max(2,ceil((hi-lo)/step))
        chunks.extend(np.linspace(lo,hi,n,endpoint=False))
    d=np.array([*chunks,length])
    A=sh.get_coordinates(sh.line_interpolate_point(path,d))
    delta=np.gradient(A,axis=0)
    delta/=np.maximum(.0001,np.linalg.norm(delta,axis=1))[:,None]
    return path,d,A,np.column_stack((-delta[:,1],delta[:,0]))


class Network:
    def __init__(self,s,t,park):
        self.s=s;self.t=t;self.park=park
        self.routes=[]
        self.placement=[]
        self.mask=[]
        self.count=0
        self.adjustments=[]
        self.info=[]
        self.trim={}

    def from_road(self,id,key,label,width,axis=None,plan=None,kind='drive',**kw):
        a=adjusted(id,axis,plan)
        b=observed(id)
        self.add(key,label,a,width,kind,source=id,**kw)
        if key=='se_gate_link' and 'side_entries' in self.s.meta:
            a=b
        if key=='west_loop' and 'south_ring' in self.s.meta:
            path=self.routes[-1][1]
            for i in (*range(33,44),*range(46,52)):
                a[i]=path.interpolate(path.project(sh.Point(b[i]))).coords[0]
        if key=='east_loop':
            path=self.routes[-1][1]
            ren=range(44,54) if 'ren_lane' in self.s.meta else ()
            for i in (*range(24,31),*range(38,43),*ren):
                a[i]=path.interpolate(path.project(sh.Point(b[i]))).coords[0]
        if key=='north_gate_link' and 'north_entry' in self.s.meta:
            # The old plan point is retained only in the vegetation mask.
            path=self.routes[-1][1]
            a[1]=path.interpolate(path.project(sh.Point(b[1]))).coords[0]
        edits=[(i,round(hypot(p[0]-q[0],p[1]-q[1]),2))
               for i,(p,q) in enumerate(zip(a,b)) if p!=q]
        if edits:self.adjustments.append(dict(osm=id,corrections=edits))

    def add(self,key,label,pts,width,kind='walk',smooth=1,source=None,lamps=0,trees=False,pins=()):
        s,t=self.s,self.t
        self.count+=1
        # Chaikin cuts through internal shared nodes. Fair each interval
        # separately, then also include the node in the sampled road mesh.
        indices=[0,*pins,len(pts)-1]
        way=[]
        for i,j in zip(indices,indices[1:]):
            way.extend(chaikin(pts[i:j+1],smooth)[:-1])
        way.append(pts[-1])
        shoulder=1.57 if kind=='drive' else 2.4 if kind=='main' else .31
        mountain=key=='east_inner'
        redway=key=='east_wood'
        if mountain or redway:shoulder=.178
        vehicle=kind in ('drive','main','lane')
        hill=kind in ('slope','trail')
        controls=[pts[i] for i in pins]
        path,d,A,N=station_points(way,1.49 if hill else 3.61 if vehicle else 3.09,controls)
        # Preserve the planting sampler outside the local adjustment. Its
        # random draws are shared by all four quadrants of the site.
        self.placement.append((key,path,width,kind,lamps,trees))
        self.mask.append(path.buffer(width*.5+shoulder+.18,quad_segs=3))
        if 'tram' in s.meta and key=='east_gate_bridge':
            # Real plate and balustrades are built with the turning area.
            return
        p=s.part('09_roads','link_'+key,label)
        flanks='side_entries' in s.meta
        if flanks:
            if key=='west_main':
                from west_street import arterial
                return arterial(self,p)
            if key=='se_gate_link':
                from flanks import link
                return link(self,p,key,label)
        if 'tram' in s.meta and key in ('east_main','south_main','tram_a','tram_b'):
            from tram_road import route
            return route(self,p,key,label)
        north='north_entry' in s.meta
        if north and key=='clinic':
            from north_lane import CLINIC,site_xy
            width=6.217
            shoulder=.876
            way=chaikin([mapxy(*site_xy(*q)) for q in CLINIC],2)
            path,d,A,N=station_points(way,1.534)
            s.avoid(p,list(path.buffer(4.843,quad_segs=3).exterior.coords))
        if key=='north_gate_link' and 'north_entry' in s.meta:
            from north_frame import site_xy
            # Retain the OSM endpoints. Match the straight street at the
            # inclined portico and join the arterial's southern sidewalk.
            way=[pts[0]]+[mapxy(*site_xy(x,y)) for x,y in
                    [(194.211,268.866),(194.211,285.512),(194.211,308.526),
                     (192.832,317.002),(186.015,329.548)]]+[pts[-1]]
            way.extend([mapxy(*site_xy(176.624,349.935))])
            path,d,A,N=station_points(chaikin(way,1),1.78)
            s.avoid(p,list(path.buffer(5.684,quad_segs=3).exterior.coords))
        material={'drive':'asphalt','main':'asphalt','lane':'slate','slope':'walk',
                  'walk':'walk','trail':'earth','bridge':'step','rail':'base'}[kind]
        grade=.066+.00127*(self.count%7)
        if not vehicle:grade-=.021
        if kind=='main':grade+=.019
        if mountain:grade=.066
        if hill:grade=.136
        lw=width*.5
        curb_z=.009 if mountain or redway else .083 if vehicle else .035
        west='west_drive' in s.meta
        if 'stone_arch' in s.meta and key in ('lize_n','hall_e'):
            # The two walks meet just before the water path returns to land.
            grade=(.034 if key=='lize_n' else .037)-GRADE
            curb_z=.006
        if 'refectory' in s.meta and key=='library_n':
            lift=np.clip((d-d[-1]+21.44)/10.2,0.,1.)
            grade=grade*(1.-lift)+(.036-GRADE)*lift
            curb_z=.006
        if 'quad_three' in s.meta and key in ('south','dining_e','lize_w'):
            from three_garden import streets
            path,d,A,N=streets(self,key,path,width,shoulder,p)
            grade={'south':.041,'dining_e':.039,'lize_w':.038}[key]-GRADE
            curb_z=.007
        if 'quad_four' in s.meta and key=='platform':
            lift=np.clip((114.76-d)/12.23,0.,1.)
            grade=grade*(1.-lift)+(.042-GRADE)*lift
            curb_z=.006
        if west and key=='n_lake':
            from trail_frame import centre,record
            path,d,A,N=station_points(centre(self),1.312)
            record(s,A,t)
        if west and key in ('s_lake','crest'):
            from knoll_frame import roads as hill_roads
            path,d,A,N=hill_roads(self)[key]
            label='庄里山南环步道' if key=='s_lake' else '魁星湖南岸步道'
            p.label=label
        if key=='lower':
            from zhi_road import LANE,xyz,CENTER
            way=chaikin([xyz(CENTER,x,y,0.)[:2] for x,y in LANE],2)
            path,d,A,N=station_points(way,1.59)
            grade=.044-GRADE
            curb_z=.005
            for x,y in (way[0],way[-1]):
                p.cylinder('step',x,y,GRADE-.016,.048,1.834,32)
            s.avoid(p,list(path.buffer(width*.5+shoulder+.117,quad_segs=3).exterior.coords))
        if key in ('forum_e','forum_w'):
            # The old sketched footpath crossed the east_loop traffic
            # lane twice. Keep that sampling mask but build the walk
            # between the field of doors and the existing inner kerb.
            from civic import xyz
            from tech_frame import CENTER
            from conference_floor import EAST_PATH
            from garden_frame import APPROACH
            way=[xyz(CENTER,x,y,0)[:2] for x,y in (EAST_PATH if key=='forum_e' else APPROACH)]
            controls=way[1:-1]
            path,d,A,N=station_points(way,1.926,controls)
            grade=.046-GRADE
            curb_z=.009
            s.avoid(p,list(path.buffer(width*.5+shoulder+.124,quad_segs=3).exterior.coords))
        if key=='dorm_mid':
            # Guide-map path. Ease the elbow around the east return of
            # Pu B. Retain both endpoints and the original sampling mask.
            way=chaikin(pts[:2]+[mapxy(504,388.68)]+pts[3:],1)
            path,d,A,N=station_points(way,3.09)
            s.avoid(p,list(path.buffer(width*.5+shoulder+.124,quad_segs=3).exterior.coords))
        if key=='dorm_s':
            # Meet the two paved aprons. Taper the water-street end.
            lift=np.clip((d-14.)/11.,0.,1.)
            grade=grade*(1.-lift)+(.045-GRADE)*lift
            curb_z=.007
        if key in ('upper','upper3') and 'seventeen' in s.meta:
            # Ease from the western junction into the residential court.
            t0=np.clip((d-1.73)/10.24,0.,1.)
            grade=grade*(1.-t0)+((.016 if key=='upper' else .012)-GRADE)*t0
            curb_z=.006
        if key in ('clinic','dorm_n','qin_e','pu_e','pu_n','cheng_s','north_service','food'):
            # Earlier footways sat on the lawn at -0.06 m. Ease each end
            # into the public lobbies instead of leaving a single high step.
            lift=np.ones(len(d))
            if key in ('clinic','cheng_s','north_service'):
                lift=np.clip(np.minimum(d,d[-1]-d)/9.,0.,1.)
            if key=='dorm_n':
                lift=np.clip(d/9.,0.,1.)
            if key=='food':
                lift=np.clip((d-13.)/8.,0.,1.)
            if key=='north_service':
                x=np.array([uv(*q)[0]-253. for q in A])*SCALE
                lift=np.minimum(lift,np.clip((x-197.3)/11.,0.,1.))
            grade=grade*(1.-lift)+(.044-GRADE)*lift
            curb_z=.008
        if key=='dorm':
            # The stretch in V272.70 is a light shared apron. No readable
            # centre marking in front of the low roofs. Keep the rest.
            quay=(452.-np.array([uv(x,y)[1] for x,y in A]))*SCALE
            curb_z=.011
        if key=='north_gate_link' and 'north_entry' in s.meta:
            rise=np.clip(np.minimum(d+4.,d[-1]-d)/10.,0.,1.)
            grade=grade*(1.-rise)+(.032-GRADE)*rise
            curb_z=.012
        if north and key=='clinic':
            from north_lane import lift as grade_clinic
            grade=grade_clinic(d,.046)
        paving=adjustment=None
        shoulders=shoulder
        if north and key=='dorm':
            import north_lane
            shoulders=north_lane.shoulder(quay,shoulder)
            rise=np.clip(np.minimum(quay-177.9,245.512-quay)/12.61,0.,1.)
            grade=grade*(1.-rise)+(.036-GRADE)*rise
        gym_span=None
        if key=='west_loop' and 'gym_envelope' in s.meta:
            import gym_lane
            path,d,A,N,gym_span=gym_lane.realign(path,d,A,N)
        ring=key=='west_loop' and 'south_ring' in s.meta
        if ring:
            import ring_road
            path,d,A,N=ring_road.realign(s,p,A,N)
        carriage=lw
        undivided=set()
        if key=='east_loop':
            from river_ground import realign,road_profile
            import zhi_road
            path,d,A,N,local=zhi_road.realign(path,d,A,N)
            s.avoid(p,list(local.buffer(4.924,quad_segs=3).exterior.coords))
            unadjusted=len(A)
            path,d,A,N,span=realign(path,d,A,N)
            shoulders=zhi_road.verge(A,shoulder)
            grade,edge_z,paving,adjustment=road_profile(A,span,grade,curb_z)
            if 'seventeen' in s.meta:
                import ren_lane
                path,d,A,N,carriage,undivided=ren_lane.realign(
                    self,p,path,d,A,N,lw,shoulders,grade,edge_z)
            self.s.meta['lawn_road']={'range':list(span),'spacing':1.171,
                'nodes':[list(rotate(x,y,-AXIS))+[float(z+GRADE),float(e)]
                         for (x,y),z,e,on in zip(A,grade,edge_z,adjustment) if on]}

        import huqiu
        skip=set()
        if west and key in huqiu.ROADS:
            A,left,right,side,skip,self.trim[key]=huqiu.approach(key,A,N,lw,shoulder)
            path=sh.LineString(A)
            if redway:grade=.066
        else:
            left,right=A+N*carriage,A-N*carriage
            side={sign:A+N*(carriage+shoulders)*sign for sign in (-1,1)}
        def uphill(X):
            # The OSM crossing here is at grade. Drop the raised edges
            # and taper in the hillside grade beyond the forest path.
            return np.clip((-X[:,0]*cos(AXIS)-X[:,1]*sin(AXIS)-(110.4 if skip else 107.6))/8.66,0.,1.)
        def sample(X):
            z=np.array([t.ground(x,y) for x,y in X])
            if key=='cross_hill':
                low=.066 if skip else .069
                return np.c_[X,z+low+uphill(X)*(grade-low)]
            return np.c_[X,z+grade]
        left=sample(left)
        right=sample(right)
        center=sample(A)
        water=sh.contains_xy(t.all_water,A[:,0],A[:,1])
        for sign in (-1,1):
            side[sign]=sample(side[sign])
        replaced=set()
        if gym_span is not None:
            replaced=gym_lane.lay(self,center,left,right,side,gym_span)
        if west and key=='n_lake':
            from trail_steps import build as climb
            replaced=climb(s,A,N,center,left,right,side,lw,shoulder)
        if west and key in ('s_lake','crest'):
            from knoll_steps import build as rim
            replaced=rim(self,key,p,A,N,center,left,right,side,lw,shoulder)
        length=path.length
        data=dict(key=key,label=label,source=source,width=width,kind=kind,
                  length=round(length,2),points=np.round(center[::3],3).tolist())
        if undivided:data['variable_width']='ren_lane.nodes'
        if skip and redway:
            data.update(width=huqiu.GREY+huqiu.RED,original_width=width,
                        section='local d=16..128. Red-grey seam. Taper to original beyond.')
        if controls:
            keep=set(range(0,len(center),3))
            keep.update(int(np.argmin(np.linalg.norm(A-p,axis=1))) for p in controls)
            data['points']=np.round(center[sorted(keep)],3).tolist()
        if data['points'][-1]!=center[-1].tolist():data['points'].append(center[-1].tolist())
        self.info.append(data)
        self.routes.append((key,path,width,kind,lamps,trees))
        if key!='east_loop':
            edge_z=.009+.026*uphill(A) if key=='cross_hill' else np.full(len(A),curb_z)
        if north and key=='west_wood':
            from north_frame import site_xy
            dist=np.linalg.norm(A-mapxy(*site_xy(381.257,242.051)),axis=1)
            edge_z=np.minimum(edge_z,.011+.024*np.clip((dist-4.2)/4.7,0.,1.))
        if north and key=='west_loop':
            from north_frame import site_xy
            dist=np.linalg.norm(A-mapxy(*site_xy(367.883,247.541)),axis=1)
            edge_z=np.minimum(edge_z,.006+.077*np.clip((dist-4.86)/6.31,0.,1.))
        if ring:edge_z=np.where(ring_road.crossings(A),.005,edge_z)
        if key=='admin':
            from violet_frame import DOOR,pos
            dist=np.linalg.norm(A-np.array(pos(-70.5,DOOR)[:2]),axis=1)
            edge_z=np.minimum(edge_z,.006+.077*np.clip((dist-5.4)/5.6,0.,1.))
        if west and key=='n_lake':
            for i in (225,240):edge_z[i-3:i+4]=.006
        if flanks and key in ('west_loop','west_avenue','east_loop'):
            from flanks import opening
            replaced.update(opening(self,key,center,left,right,side,edge_z))
        for j in range(len(d)-1):
            if j in skip or j in replaced:continue
            # Left and right ribbons split at the centre so a curved road
            # follows the same height surface as the environmental samples.
            a,b,c,d0=left[j],left[j+1],right[j],right[j+1]
            e,f=center[j],center[j+1]
            over_water=water[j] or water[j+1]
            # A11 looks south. OSM's east_wood also runs southward so
            # the red strip is the right (hill) half of that path.
            surface='walk' if paving is not None and paving[j] else material
            shared=key=='dorm' and -46.4<(quay[j]+quay[j+1])*.5<154.2
            if shared:surface='step'
            if skip and key=='cross_hill':surface='asphalt'
            p.poly('jog' if redway else surface,[c,d0,f,e])
            p.poly('asphalt' if redway else surface,[e,f,b,a])
            if skip and key=='cross_hill':
                from huqiu_marks import return_lanes
                return_lanes(p,j-len(skip),a,b,c,d0,e,f)
            for sign,u,v in [(-1,c,d0),(1,a,b)]:
                # Leave an open mouth to the trails at all four intersections.
                if west and key=='s_lake' and (j<3 or j>=len(d)-4 or
                              sign<0 and abs(j+.5-self.south_loop['stair'])<2):continue
                if west and key=='crest' and j>=len(d)-4:continue
                x,y=side[sign][j:j+2]
                lift=np.array([0.,0.,edge_z[j]])
                far=np.array([0.,0.,edge_z[j+1]])
                line=[u+lift,v+far,y+far,x+lift]
                if sign<0:line.reverse()
                p.poly('cloud' if j in undivided else 'step' if vehicle else 'stone',line)
                p.poly('base',[u-[0,0,.17],v-[0,0,.17],v+far,u+lift])
                p.poly('base',[x-[0,0,.16],y-[0,0,.16],y+far,x+lift])
                if over_water:
                    p.rail(x+lift,y+far,1.12,1.7,'steel')
                    p.beam('base',x-[0,0,.23],y-[0,0,.23],.32,.62)
            if over_water:
                spanwidth=width+2*shoulder
                if north and key=='dorm':spanwidth=width+float(shoulders[j,0]+shoulders[j+1,0])
                p.beam('base',e-[0,0,.43],f-[0,0,.43],spanwidth,.62)
                if j%4==1:p.box('base',*e[:2],-1.,1.35,1.35,1.61)
            if adjustment is not None and adjustment[j] and paving[j]:
                if j%2==0:
                    p.beam('base',a+[0,0,.004],c+[0,0,.004],.016,.004)
            elif mountain or redway or (adjustment is not None and adjustment[j]):
                # One asymmetric continuous white line (A11, A12).
                # Share the boundary station coordinates around each bend.
                marks=[(.978,.042),(-.978,.042)]
                if mountain or redway:marks.insert(0,(0 if redway else SIDE/lw-1,.053))
                if skip and redway:
                    # Keep the separator on the actual seam, even where
                    # asphalt and the red strip have unequal widths.
                    p.beam('line',e+[0,0,.004],f+[0,0,.004],.096,.004)
                    marks=marks[1:]
                for k,r in marks:
                    def edge(U,V,t):return (U+V)*.5+(U-V)*.5*t+[0.,0.,.006]
                    h=r/lw
                    p.poly('line',[edge(a,c,k-h),edge(b,d0,k-h),
                                   edge(b,d0,k+h),edge(a,c,k+h)])
            elif vehicle and width>5.48 and not shared and j not in undivided:
                original=j+unadjusted-len(A) if adjustment is not None and j>span[1] else j
                if gym_span is not None and j>=gym_span[1]:original=j+gym_span[2]
                if original%3==1:
                    p.beam('line' if kind!='main' else 'ochre',e+[0,0,.012],f+[0,0,.012],.105,.009)
                if kind=='main':
                    p.beam('ochre',e+[0,0,.015],f+[0,0,.015],.231,.009)
                    for k in (1,-1):
                        D=np.r_[N[j]*(width*.35*k),.019]
                        p.beam('line',e+D,f+D,.111,.009)
            if kind=='rail':
                for k in (-1,1):
                    for z in (-1,1):
                        L=np.r_[N[j]*(k*4.12+z*.717),.091]
                        H=np.r_[N[j+1]*(k*4.12+z*.717),.091]
                        p.beam('steel',e+L,f+H,.136,.13)
        return p

    def sampled(self,key,title,points,w,kind='walk',**kw):
        return self.add(key,title,pts(points),w,kind,**kw)

    def roads(self):
        from crossing import school
        from south_frame import PLAN,INDEX
        school(self.s)
        from ren_frame import east,site
        def north(points):return {i:east(*p) for i,p in points.items()}
        # The three OSM routes share a single junction below Yong A. Keep its
        # three occurrences coincident when moving the road off the building.
        join=(-145.42,64.94)
        # Western perimeter and drainage drive follow the frozen OSM survey.
        self.from_road(1596831415,'west_loop','西区环路',7.1,lamps=31,trees=True,
                       axis=north({0:join,1:(-156.8,61.51)}),plan=PLAN,pins=(24,44,45))
        self.from_road(1597405505,'north_service','北苑路',6.2)
        self.from_road(1597405509,'west_avenue','西门主路',8.1,lamps=26,trees=True,pins=(2,))
        self.from_road(1596831423,'west_wood','庄里山西麓步道',3.58,kind='walk')
        branch=line(130.401)
        self.from_road(1596831422,'cross_hill','两区山腰联络道',5.19,kind='slope',lamps=26,
                       axis={0:branch},pins=(1,))
        self.from_road(1596831418,'east_wood','庄里山东麓步道',3.79,kind='walk',pins=(13,),
                       axis={7:(-88,202),8:(-93,163),9:(-91,117),10:(-86,67)})
        self.from_road(1597405504,'east_inner','东区沿山路',2*HALF,lamps=32,trees=True,
            axis={14:(-90.18,-143.39),15:branch,16:line(70),17:line(16),
                  18:(-76,55),19:(-81,118),20:(-83,169),
                  **north({21:(-25.5,-30.5),22:(-36.8,2.6),23:(-58.14,34.2),
                           24:(-69.1,47.8),25:(-87.65,57.3),26:(-108.1,62.5),
                           27:(-127.,64.1),28:join})},pins=(15,17))
        self.from_road(1596831414,'east_loop','东区环路与科创外环',6.23,lamps=31,trees=True,pins=(59,),
            axis={26:(44,-347),27:(40,-336),28:(43,-326),29:(50,-304),
                  40:(64,7),41:(59,27),42:(38,104),47:(64,245),48:(68,265),
                  **north({53:(-13.6,156.8),54:(-53.2,153.3),55:(-91.,140.28),
                           56:(-127.28,119.6),57:(-151.62,99.14),58:(-158.4,78.31),59:join})})
        self.from_road(1596831419,'southeast_path','科创西南通道',4.05,kind='lane')
        self.from_road(1596831420,'southeast_arc','科创南段',4.8,kind='lane',
                       plan={5:(1192,861),6:(1198,862),7:(1273,861)})
        self.from_road(1596831421,'court_link','内院十字通道',3.31,kind='walk')
        self.from_road(1596831416,'north_track','东区看台前步道',4.03,kind='walk',
                       axis={0:(-91.27,-168),1:(66,-168)})
        self.from_road(1596831417,'north_science','科创北段',4.07,kind='lane',
                       axis={0:(57,-440),1:(-69,-437)})
        self.from_road(1596831413,'se_gate_link','东南门入口',5.4,
                       plan={0:(1313,1024),1:(1307,974)})
        self.from_road(1597405506,'north_gate_link','北门入口',6.66,plan={1:(418,205)})
        self.from_road(INDEX[44],'south_gate_e','南门东侧入口',6.15,
                       plan={0:(PLAN[44][0],1083),1:PLAN[44]})
        self.from_road(INDEX[45],'south_gate_w','南门西侧入口',6.15,
                       plan={0:PLAN[45],1:(PLAN[45][0],1083)})
        # North-south axis, laboratory streets and foot links are inferred
        # independently of the map labels. Keep drives out of the main lawn.
        western=[
            ('quad','图书馆北草坪步道',[(424,787),(424,695),(424,632),(424,577)],5.4,'walk'),
            ('dorm','商业水街通道',[(424,576),(424,453),(424,286),(424,239)],6.13,'lane'),
            ('gym_w','文体中心东路',[(304,569),(300.41,514),(300.41,391),(304,281),(304,240)],4.32,'walk'),
            ('south','科研综合体北路',[(330,887),(364,887),(543,887),(599,887)],5.3,'lane'),
            ('platform','公共科研平台西路',[(319,885),(319,826),(319,785),(317,741),(317,575)],4.1,'lane'),
            ('library_n','图书馆北庭',[(197,783),(309,783),(456,783),(544,783),(580,800)],5.62,'lane'),
            ('lecture_w','西教学楼环路',[(192,737),(341,737),(467,737),(538,737)],5.05,'lane'),
            ('admin','行政楼西路 · 通下广场',[uv(*observed(1597405509)[2]),
                (575.14,594.61),(575.26,635.07),(575.24,687.48),(575.46,702.41),
                (577.37,708.03),(581.82,710.69),(586.88,710.71)],5.01,'lane'),
            ('hall_e','大礼堂东缘',[(708,719),(676,757),(678,811)],3.25,'walk'),
            ('yard_n','科研院北横街',[(187,650),(366,650),(439,649)],3.55,'walk'),
            ('clinic','门诊步道',[(418,181),(475,194),(533,197),(549,197),(569,223)],3.39,'walk'),
            ('dorm_n','宿舍北径',[(425,326),(529,326),(563,326)],3.2,'walk'),
            ('dorm_mid','水街北径',[(425,380),(488,380),(504,391),(593,391)],3.2,'walk'),
            ('dorm_s','水街南径',[(425,486.7),(495,486.7),(508,493.46),(521.26,493.46)],3.2,'walk'),
            ('food','社区步道',[(500,568),(499.2,533),(498.5,512),(510,493.4),
                                 (512.8,464.1),(528.,463.41),(536.63,462.61),
                                 (536.63,451.87),(536.63,416.66),(535.71,410.11),
                                 (512.91,409.72),(507.83,384),(511.51,355.5),
                                 (511.51,326)],3.5,'walk'),
            ('qin_e','勤园北场',[(511.51,355.5),(540,355.5),(557,355),(564,348),
                                  (564,334),(560,326)],2.6,'walk'),
            ('pu_e','朴园东径',[(514,462),(527,463),(552,462),(596,462),(617,450)],3.1,'walk'),
            ('pu_n','朴园北径',[(511,409),(535,408),(577,408),(598,397)],2.6,'walk'),
            ('cheng_s','诚园南径',[(498,552),(551,552),(567,546),(565,515),(598,515),
                                      (621,515),(630,523)],3.1,'walk'),
            ('dining_e','湖岸西路',[(551,814),(551,885),(577,886)],3.8,'walk'),
            ('lize_n','大礼堂前滨水路',[(592,787),(607,793),(634,800),(656,798),(678,802)],3.08,'walk'),
            ('lize_w','丽泽湖亭前路',[(600,887),(606,888),(611,884)],3.12,'walk'),
            ('southwalk','南门中轴',[(424,1090),(424,998)],10.8,'walk'),
            ('sportswalk','球场环路',[(302,367),(420,367)],3.1,'walk'),
        ]
        for key,title,a,w,k in western:
            # Keep the low, signed lawn visible across the carriageway.
            self.sampled(key,title,a,w,k,lamps=33 if len(a)>2 and key!='admin' else 0,
                         trees=k=='lane' and key!='admin')
        eastern=[
            ('lower','知园支路',[(1094,623),(1113,634),(1135,672)],3.5,'walk'),
            ('forum_e','交流中心东路',[(1307,974),(1347,968),(1349,912),(1331,878)],3.65,'walk'),
            ('forum_w','交流中心西路',[(1198,967),(1201,898),(1224,889),(1319,882)],4.2,'walk'),
            ('axis','科创大道',[(1187,683),(1188,853)],5.6,'walk'),
            ('east_court','科创园环路',[(1107,859),(1091,792),(1116,718),(1156,686)],3.15,'walk'),
            ('n_lake','望湖亭山径',[(886,539),(847,591),(796,653),(809,732),(855,785),(811,841),(824,899),(785,936)],2.12,'trail'),
            ('s_lake','庄里山南径',[(702,894),(732,844),(800,804),(849,792),(904,811),(931,827),(934,828),(935,828),(937,819),(950,812),(966,815),(992,836),(1044,877)],2.24,'trail'),
            ('n_forest','庄里山北径',[(589,277),(651,272),(693,339),(727,388),(776,375),(816,402),(793,454),(702,484),(700,522),(736,571),(768,597)],2.28,'trail'),
            ('crest','山脊支径',[(1087,934),(991,946),(890,957),(876,927),(903,852),(934.4,828)],2.22,'trail'),
        ]
        for key,title,a,w,k in eastern:self.sampled(key,title,a,w,k,smooth=3 if k=='trail' else 1)
        self.add('upper2','焕庸路 | 元和楼北侧',[site(-32.33,-11.),site(97.8,-11.)],
                 6.45,'lane',smooth=0)
        self.add('upper','诒徵路 | 勇园南侧',[site(x,y) for x,y in
                 [(-134.,64.8),(-121.,71.23),(-95.16,94.42),(-69.22,107.88),
                  (-42.14,116.62),(-11.81,116.62)]],4.04,'walk')
        # Reach the north kerb of the hillside road. The old starting
        # section left 1.33 m of grass and a drop between the two paths.
        self.add('upper3','勇园支路',[site(x,y) for x,y in
                 [(-95.55,62.19),(-91.7,77.53),(-91.7,96.62)]],3.93,'walk')
        self.add('east_gate_bridge','东门桥', [wing(54,57),wing(75,57),wing(93,57)],13.2,'drive')
        # Trams and arterial roads frame the two public approaches.
        self.sampled('south_main','太湖大道',[(13,1060),(355,1084),(648,1084),(905,1059),(1220,1029),(1453,1014)],23.6,'main',smooth=2)
        self.sampled('north_main','北侧道路',[(59,199),(400,149),(612,88),(709,29),(887,-88)],17.2,'main',smooth=2)
        self.sampled('west_main','西侧道路',[(159,1104),(147,479),(155,170)],17.4,'main')
        self.sampled('east_main','东门外道路',[(949,305),(1052,244),(1228,138),(1409,37)],16.5,'main')
        self.sampled('tram_a','太湖大道有轨电车',[(87,1068),(253,1074),(513,1083),(849,1057),(1452,1014)],12.3,'rail')
        self.sampled('tram_b','东门站有轨电车',[(937,304),(978,280),(1099,209),(1381,41)],12.3,'rail')
        if self.trim:
            from huqiu import junction
            junction(self)
        if 'side_entries' in self.s.meta:
            from flanks import apron
            for i in (45,47):apron(self,i)
        if 'ren_lane' in self.s.meta:
            from ren_lane import paving
            paving(self)
        self.s.meta.update(routes_xy=self.info,road_edits=self.adjustments)
        if 'north_entry' in self.s.meta:
            from north_lane import install
            install(self.s,self.park)

    def paint(self):
        p=self.s.part('10_places','crosswalks','人行横道与导向柱')
        for u,v,deg in [(425,575,0),(317,575,0),(221,575,0),(543,575,0),(388,887,0),
                        (458,887,0),(575,887,0),(320,737,0),(425,737,0),
                        (424,783,0),(710,709,71),(1245,977,0)]:
            if 'quad_three' in self.s.meta and v==887:continue
            base=mapxy(u,v);a=GRID+deg*pi/180.
            for j in range(8):
                x,y=rotate(0,.91*j-3.16,a)
                p.box('line',base[0]+x,base[1]+y,-.009,4.22,.377,.012,a)
        # Keep highway furniture simple at this stage.
        for key,path,w,k,spacing,trees in self.placement:
            if not spacing:continue
            if 'quad_three' in self.s.meta and key in ('south','dining_e','lize_w'):
                path=next(q[1] for q in self.routes if q[0]==key)
            if key=='clinic' and 'north_entry' in self.s.meta:
                from north_lane import LIGHTS,site_xy
                for j,u in enumerate(LIGHTS):
                    x,y=mapxy(*site_xy(*u))
                    if sh.contains_xy(self.t.all_water,x,y):
                        raise ValueError(('lamp over canal',j))
                    self.park.put('light',x,y,self.t.ground(x,y)+.044,GRID+(-1)**j*pi/2,k=.91)
                continue
            count=round(path.length/spacing)
            if count<1:continue
            for j in range(count):
                d=(j+.5)*path.length/count
                x,y=path.interpolate(d).coords[0];u,v=path.interpolate(d+.8).coords[0]
                a=atan2(v-y,u-x)
                if key=='east_loop':
                    from zhi_road import skip_light
                    if skip_light(x,y):continue
                    if 'ren_lane' in self.s.meta:
                        from ren_lane import in_bend
                        if in_bend(x,y):continue
                if key=='west_loop' and 'south_ring' in self.s.meta:
                    from ring_road import light
                    if light(x,y):continue
                if key=='east_inner' and -137<rotate(x,y,-AXIS)[1]<-7:continue
                side=(-1 if j%2 else 1)
                if key=='lize_w' and 'lize_lodge' in self.s.meta:
                    # The east verge is now the pavilion landing.
                    side=-1
                x-=sin(a)*side*(w/2+1.18);y+=cos(a)*side*(w/2+1.18)
                if key=='south' and 'quad_three' in self.s.meta:
                    # Leave both walks on the library axis clear.
                    from library_frame import CENTER
                    east,n=rotate(x-mapxy(*CENTER)[0],y-mapxy(*CENTER)[1],-GRID)
                    if abs(abs(east)-39.686)<3.15:
                        x+=4.151*cos(a)
                        y+=4.151*sin(a)
                    elif abs(east)<39. and abs(n+45.381)<1.943:
                        x-=2.335*sin(GRID)
                        y+=2.335*cos(GRID)
                if key=='dorm' and 'north_entry' in self.s.meta:
                    from north_lane import lamps
                    x,y=lamps(x,y)
                if sh.contains_xy(self.t.all_water,x,y):continue
                if abs(uv(x,y)[0]-913)<16 and abs(uv(x,y)[1]-321)<16:continue
                z=self.t.ground(x,y)+(0 if key=='east_inner' else .141 if k=='drive' else .044)
                self.park.put('light',x,y,z,a-side*pi/2,k=1.33 if k=='drive' else .91)
