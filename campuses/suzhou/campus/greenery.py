"""Structured groves, planted streets and hill cover. No billboard cut-outs."""
from math import sin,cos,pi,hypot,atan2
import random
import numpy as np
import shapely as sh
from geometry import mapxy,uv,rect,ring
from plants import bulb,COLOURS
from terrain import GRADE,pts,fill


def hedge(m,x,y,w,d,z):
    m.box("box",x,y,z+.32,w,d,.58)
    for k in range(5):
        X,Y=sin((x+y)*.43+k*3.6)*w*.38,cos(k*4+y*.39)*d*.38
        m.tube("gan" if k%2 else "green",(x+X,y+Y,z+.2),(x+X,y+Y,z+.64+.084*sin(k)),
               min(.47,d*.32),.2,6)


def grove(m,conf,compact):
    """Distant crowns share a trunk and three to five overlapping leaf masses."""
    rng=random.Random(219+conf*7)
    a,b,c=COLOURS[conf]
    h=7.61+rng.uniform(-.93,1.42)
    m.tube('bark',(0,0,-.61),(.07,.13,.61*h),.22,.123,5,False)
    count=3 if compact else 5
    for i in range(count):
        t=2*pi*(i+.2)/count
        x=1.89*cos(t);y=1.89*sin(t)
        z=h*(.53+rng.random()*.27)
        bulb(m,(a,a,b),x,y,z,2.49,2.48,2.33,5,3,rng,.212)
    bulb(m,(a,b,b),.05,.12,h*.89,2.67,2.51,2.18,5,3,rng,.231)


def glades(s,t,park):
    # Raised over the base by a few centimetres, flush with the paths.
    p=s.part('08_land','lawns','西区中轴花园与分区草坪')
    for u,v,w,d in [(474,763,94,32),(386,763,57,32),(330,763,53,32),
                    (284,761,36,35),(367,208,70,44),(258,219,62,51),
                    (263,752,17,21),(556,719,22,21)]:
        polygon=sh.Polygon([mapxy(*xy) for xy in rect(u,v,w,d)])
        fill(p,'lawn',polygon,GRADE+.032)
    q=s.site('08_land','garden_axis','西区中轴 | 半圆草坪与竖向细部',424,759)
    q.prism('lawn',ring(0,0,36,23,44),GRADE+.034,GRADE+.051)
    # The axis stays open from the library towards the teaching buildings.
    s.avoid(q,rect(0,0,137,54))
    for x in (-9.1,9.1):
        q.box('stone',x,0,.09,3.51,5.58,.35)
        q.box('fern',x,0,.283,3.29,5.29,.08)
        for y in (-1.46,1.46):park.local(q,'shrub',x,y,.31,0,k=1.12,conf=3)
    for x in (-37.06,37.06):
        for y in (-14,0,14):
            park.local(q,'tree',x,y,GRADE,.62,k=.87,conf=1,mode=0)
    # V125 shows a single pole at the southern end of the lawn.
    # It is part of the library assembly even without scattered vegetation.
    m=s.east('nanyong_yard','南雍楼 | 外缘花台与台阶',tags=(8,))
    # Shallow tiers present the foot of the red elevations to the eastern lane.
    for i in range(2):
        y=-46.8-i*72
        for j in range(3):
            if i:
                for a,b in ((y-23.485,-123.233),(-119.365,y+23.485)):
                    m.box('step',60.4+j*.595,(a+b)/2,.054-.041*j,.64,b-a,.15+.029*j)
            else:m.box('step',60.4+j*.595,y,.054-.041*j,.64,46.97,.15+.029*j)
        for j in (-1,1):
            m.box('fern',63.3,y+14.45*j,-.025,3.07,15.82,.14)
            for n in range(4):
                park.local(m,'shrub',63.3,y+14.45*j-5.81+n*3.51,.037,j+n,
                           k=1.33 if i else 1.091,conf=1+n%2,mode=1 if i else 'spec')
            park.local(m,'tree',63.37,y+13.6*j,.019,i+j,k=.716 if i and j<0 else .89 if i else .845,
                       conf=(i+j)%3,mode=0 if i else 'shore')


def add_vegetation(s,t,net,park):
    rng=random.Random(12714)
    glades(s,t,park)
    def poly(group):
        return sh.union_all([sh.Polygon(v).buffer(0) for v in group])
    # A changed permit decision used to shift the random stream for the
    # rest of the campus. Keep the original field mask for candidate
    # sampling alone. Cull those candidates against the real, turned
    # footprint. The dedicated track-side trees predate this pass.
    track=[v for key,v in s.coverage if key in ('pool','pool_court','east_field','east_basketball','innovation_cafe',
                                                'east_garden','west_garden','link_lower','link_east_loop','link_dorm_mid')
           or key=='research_1' and 'quad_one' in s.meta
           or key=='research_2' and 'quad_two' in s.meta
           or (key.startswith('research_3') or key in ('link_south','link_dining_e','link_lize_w')) and 'quad_three' in s.meta
           or (key.startswith('research_4') or key=='vivarium') and 'quad_four' in s.meta
           or (key.startswith('ring_') or key=='link_west_loop') and 'south_ring' in s.meta
           or key=='lakeside' and 'lize_lodge' in s.meta
           or key.startswith('canteen_19') and 'refectory' in s.meta
           or key=='canteen_17' and 'seventeen' in s.meta
           or key.startswith(('auditorium','hall_')) and 'west_wall' in s.meta
           or key.startswith('lize_bridge') and 'stone_arch' in s.meta
           or key in ('west_basketball','west_tennis') and 'blue_courts' in s.meta
           or key=='services' and 'service_mass' in s.meta
           or key=='activities' and 'club_terrace' in s.meta
           or key=='retail_water' and 'water_street' in s.meta
           or key=='residence_courts' and 'cheng_pitch' in s.meta
           or key in ('bank_hall','bank_shed','bank_site','clinic','clinic_yard',
                      'clinic_annex') and 'bank_silhouettes' in s.meta
           or (key.startswith('gate_48') or key in ('link_north_gate_link','link_clinic',
                              'link_north_apron')) and 'north_entry' in s.meta
           or key.startswith(('dorm_25_','dorm_26_','dorm_27_',
                              'dorm_28_')) and 'dorm_rows' in s.meta
           or key.startswith(('lane_','oval_west_','tech_portico','tech_west','forum_court',
                              'forum_podium','link_forum_','dorm_22_','zhi_'))]
    if track:
        from geometry import wing,rotate,GRID
        from sport import capsule
        legacy=[wing(x-4.5,y-261.45) for x,y in capsule(49.63)]
        ids={id(v) for v in track}
        former=[legacy]
        if 'seventeen' in s.meta:
            from ren_frame import site
            former.extend([[site(*q) for q in run] for run in (
                [(15.73,119.61),(26.12,119.61),(65.16,42.83),(44.71,42.83)],
                rect(22.19,99.66,11.90,35.47))])
        if 'bank_silhouettes' in s.meta:
            a,b=mapxy(526,182)
            former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID)
                           for i,j in rect(0.,0.,29.7,23.7))])
        if 'north_entry' in s.meta:
            a,b=mapxy(417,184)
            former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID+pi)
                           for i,j in rect(0.,0.,40.2,17.))])
        if 'cheng_pitch' in s.meta:
            a,b=mapxy(590,533)
            former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID)
                           for i,j in rect(0.,0.,2*19.45+.94,33.5+.94))])
        if 'water_street' in s.meta:
            a,b=mapxy(435,435)
            former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID)
                           for i,j in rect(1.3,-.4,15.,56.))])
        if 'pu_pair' in s.meta:
            from pu_tower import legacy as pu_old
            former.extend(pu_old())
        if 'qin_annex' in s.meta:
            a,b=mapxy(466,304)
            for spec in [(-19.,-.92,18.47,17.97),(4.04,1.16,27.54,14.032)]:
                former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID) for i,j in rect(*spec))])
        if 'club_terrace' in s.meta:
            a,b=mapxy(256,334)
            former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID)
                           for i,j in rect(0.,0.,85.,92.))])
        if 'service_mass' in s.meta:
            a,b=mapxy(388,327)
            former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID)
                           for i,j in rect(0.,0.,30.7,64.7))])
        if 'blue_courts' in s.meta:
            for u,v,w,h in [(334,333,3*19.45,2*33.5),(363,550,6*17.41,29.27)]:
                a,b=mapxy(u,v)
                former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID)
                               for i,j in rect(0.,0.,w+.94,h+.94))])
        if 'quad_one' in s.meta:
            from quad_frame import previous as west_quads
            former.extend(west_quads())
        if 'quad_two' in s.meta:
            from two_frame import previous as east_quads
            former.extend(east_quads())
        if 'quad_three' in s.meta:
            from three_frame import previous as southern_quads
            former.extend(southern_quads())
        if 'quad_four' in s.meta:
            from four_frame import previous as western_pair
            former.extend(western_pair())
        if 'lize_lodge' in s.meta:
            a,b=mapxy(628,870)
            theta=atan2(13,16)
            for outline in [rect(*rotate(-13.99,0.,theta),21.86,4.52,theta),
                        ring(0.,0.,6.49,6.49,20)]:
                former.append([(a+x,b+y) for x,y in (rotate(*q,GRID) for q in outline)])
        if 'swimming' in s.meta:
            a,b=mapxy(254,539)
            former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID)
                           for i,j in rect(0.,0.,84.,48.))])
        if 'zhi' in s.meta:
            for u,v,w,h,a0 in ((1109,604,23.1,26.8,0.),(1153,649,30.1,19.8,-31.)):
                a,b=mapxy(u,v)
                former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID+a0*pi/180.)
                               for i,j in rect(0.,0.,w,h))])
        if 'garden_pair' in s.meta:
            for u,v in ((1308,870),(1224,892)):
                a,b=mapxy(u,v)
                former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID)
                               for i,j in ring(0.,0.,11.1,9.7,20))])
        if 'forum_court' in s.meta:
            for u,v,w,h in ((1259,933,63.,78.),(1311,929,53.83,61.81),(1220,932,24.,16.)):
                a,b=mapxy(u,v)
                former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID)
                               for i,j in rect(0.,0.,w,h))])
        if 'stone_arch' in s.meta:
            a,b=mapxy(584,793)
            former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID+35*pi/180)
                           for i,j in rect(0.,0.,25.42,4.71))])
        if 'west_wall' in s.meta:
            from hall_frame import CENTRE
            a,b=mapxy(*CENTRE)
            for r in (rect(-2.4,-5.41,69.78,77.12),rect(0.,-42.,58.17,10.88)):
                former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID) for i,j in r)])
        if 'refectory' in s.meta:
            a,b=mapxy(570,848)
            former.append([(a+x,b+y) for x,y in (rotate(i,j,GRID)
                           for i,j in rect(0.,0.,33.,55.))])
        if 'tech_dining' in s.meta:
            a,b=mapxy(1268,782)
            former.append([(a+u,b+v) for u,v in (rotate(x,y,GRID)
                           for x,y in rect(0.,0.,23.9,69.14))])
        if 'tech_courts' in s.meta:
            a,b=mapxy(1087,683)
            former.append([(a+u,b+v) for u,v in (rotate(x,y,GRID+pi/6)
                           for x,y in rect(0.,0.,78.74,67.94))])
        built=poly([v for v in s.exclusion if id(v) not in ids]+former)
        track_buffer=poly(track).buffer(1.48,quad_segs=3)
        sh.prepare(track_buffer)
        previous={key:len(m.transforms) for key,m in park.kind.items()}
    else:
        built=poly(s.exclusion)
    def clear_track():
        if not track:return 0
        trees=0
        for key,m in park.kind.items():
            if key.startswith('leaf_') and key.endswith(('_l0','_l1')):kind='tree'
            elif key.startswith('shrub_'):kind='shrub'
            elif key.startswith('person_'):kind='human'
            else:continue
            a=previous.get(key,0)
            n=len(m.transforms)
            m.transforms[a:]=[p for p in m.transforms[a:]
                              if not sh.contains_xy(track_buffer,p[0],p[1])]
            removed=n-len(m.transforms)
            previous[key]=len(m.transforms)
            if removed:
                park.count[kind]-=removed
                if kind=='tree':trees+=removed
        return trees
    roads=sh.union_all(net.mask)
    exclusion=sh.union_all([built,roads,t.sampling_water])
    clipped=exclusion.buffer(1.48,quad_segs=3)
    wide=exclusion.buffer(2.91,quad_segs=3)
    # The ground under a raised bridge is open. Keep the candidate generator
    # and its random draws intact; only substitute low planting at the bridge.
    decks=poly(s.overhangs)
    shade=decks.buffer(1.48,quad_segs=3)
    sh.prepare(shade)
    fringe=decks.buffer(7.,quad_segs=4)
    sh.prepare(fringe)
    short=smaller=0
    def tree(x,y,z,a,k,conf,mode):
        nonlocal short,smaller
        if sh.contains_xy(shade,x,y):
            park.put('shrub',x,y,z,a,k=min(k,.72),conf=conf%4)
            short+=1
        else:
            inst=park.put('tree',x,y,z,a,k=k,conf=conf,mode=mode)
            if sh.contains_xy(fringe,x,y):
                # Leave the planting spot and seed intact. A low tree can
                # grow under the sill; a taller one must clear it in plan.
                pts=np.frombuffer(inst.xyz,dtype='<f4').reshape(-1,3)
                radius=np.linalg.norm(pts[:,:2],axis=1).max()
                clearance=decks.distance(sh.Point(x,y))-.46
                limit=max(clearance/radius,(4.14-z)/pts[:,2].max())
                if k>limit:
                    inst.transforms[-1]=(x,y,z,a,float(limit))
                    smaller+=1
    for g in [exclusion,clipped,wide,t.hill,built,t.all_water,roads]:
        sh.prepare(g)
    sights=[]
    for k in ['Court','Library','Steps','Arcade','Office','AdminCorner','Hall','HallFront',
              'Shore','Gate','Dining','Village','Gym','Science','KUI','Midway','Roof','EastField','Forum','SouthGate']:
        c=s.cameras.get(k)
        if not c:continue
        a,b=np.array(c['eye'][:2]),np.array(c['target'][:2])
        m=b-a;d=np.linalg.norm(m)
        if d<.01:continue
        n=np.array([-m[1],m[0]])/d
        w=min(24,d*.235) if k!='Shore' else 8.
        if k=='KUI':
            b=a+m*min(1,39./d)
            w=6.66
        sights.append(sh.Polygon([a+n*3,a-n*3,b-n*w,b+n*w]))
    open_space=sh.union_all([*sights,
        sh.Polygon(pts(rect(425,766,123,39))),
        sh.Polygon(pts(rect(424,952,69,146))),
        sh.Polygon(pts(rect(635,665,69,76))),
        sh.Polygon(pts(rect(242,446,147,37))),
        sh.Polygon(pts(rect(635,800,72,27))),
        sh.Polygon(pts(rect(478,482,72,19))),
        sh.Polygon(pts(rect(1187,774,29,197)))])
    sh.prepare(open_space)
    reserve=set()
    def permit(x,y,policy,space=4):
        if sh.contains_xy(policy,x,y) or sh.contains_xy(open_space,x,y):return False
        idx=(round(x/space),round(y/space))
        if idx in reserve:return False
        reserve.add(idx)
        return True

    # Street trees are regular only where a sequence of tree pits is reasonable.
    count=0
    from geometry import AXIS,wing,rotate
    in_bed=avoided=0
    for key,path,width,kind,_,align in net.placement:
        if not align:continue
        gap=9.7 if kind=='drive' else 12.7
        for d in np.arange(7.4,path.length-4,gap):
            X,Y=path.interpolate(d).coords[0];u,v=path.interpolate(d+.92).coords[0]
            a=atan2(v-Y,u-X)
            for sign in (-1,1):
                if rng.random()<.141:continue
                shift=(width/2+3.79+rng.uniform(-.24,.24))*sign
                x=X-sin(a)*shift;y=Y+cos(a)*shift
                if not permit(x,y,clipped):continue
                h=t.ground(x,y)
                turn=a+rng.random()*2
                k=rng.uniform(.64,.94)
                conf=rng.choice([0,0,1,2,3])
                east,north=rotate(x,y,-AXIS)
                trim=58.01<east<62.45 and -148.51<north<-94.31
                if trim and (-127.38<north<-114.13 or min(abs(north+132.4),abs(north+105.2))<3.17):
                    # Omit duplicate pits and keep the leaf canopy off the covered walk.
                    avoided+=1
                    if rng.random()<.27:rng.choice([0,1,4])
                    count+=1
                    continue
                if trim:
                    x,y=wing(63.236,north)
                    h=.043
                    in_bed+=1
                tree(x,y,h-.02,turn,k=min(k,.706) if trim else k,
                     conf=conf,mode='sapling' if trim else 0 if count%5==0 else 1)
                count+=1
                if rng.random()<.27:
                    park.put('shrub',x,y,h-.03,a,k=1.31,conf=rng.choice([0,1,4]))
    s.meta['street_trees']=count-short-clear_track()-avoided
    s.meta['welcome_verge']=dict(moved=in_bed,omissions=avoided)
    # Character areas, intervening open lawns and mixed framing canopies.
    areas=[
        [(167,213),(402,171),(578,184),(545,304),(609,413),(665,590),
         (713,633),(682,788),(690,935),(623,1038),(196,1021)],
        [(634,155),(738,92),(787,107),(895,292),(999,408),(1041,514),
         (1103,607),(1167,686),(1234,689),(1297,776),(1349,961),
         (1271,991),(1113,928),(1051,778),(977,642),(886,535),(753,301)]]
    regions=sh.union_all([sh.Polygon(pts(a)) for a in areas])
    sh.prepare(regions)
    lo,bot,hi,top=regions.bounds
    for x,y in zip(np.random.default_rng(710).uniform(lo,hi,7000),
                   np.random.default_rng(971).uniform(bot,top,7000)):
        if not sh.contains_xy(regions,x,y):continue
        if not permit(x,y,wide):continue
        z=t.ground(x,y)-.021
        if rng.random()<.56:
            tree(x,y,z,a=rng.random()*6.28,k=rng.uniform(.47,1.12),
                 conf=rng.choice([1,0,2,3,4,0,2,6,0,1,3]),mode=1)
        else:
            for j in range(3):
                park.put('shrub',x+1.27*sin(j*3.14),y+1.12*cos(j*3.14),z,
                         a=rng.random()*pi,k=rng.uniform(.74,1.56),conf=rng.choice([0,1,3,4,6]))
    s.meta['bridge_planting']={'decks':len(s.overhangs),'substitutions':short,
                               'size_adjustments':smaller}
    # Separate crown prototypes for the two ridges. Keep walking characters
    # out of the crowns even where old elevation samples have steep fall-off.
    hill_count=0
    lookout=s.meta.get('lookout_xyz')
    for j,y in enumerate(np.arange(t.y[0],t.y[-1],6.62)):
        for x in np.arange(t.x[0],t.x[-1],6.98):
            X=x+rng.uniform(-2.6,2.6);Y=y+rng.uniform(-2.6,2.6)
            if not sh.contains_xy(t.hill,X,Y):continue
            if not permit(X,Y,wide):continue
            if rng.random()<.128:continue
            h=t.ground(X,Y)
            u,v=uv(X,Y)
            cluster=sin(X*.054)*cos(Y*.047)+.33*sin(.14*X+.07*Y)
            if abs(830-u)<51 and abs(822-v)<40 and rng.random()>.15:continue
            c=1 if cluster<-.37 else 4 if cluster<.12 else 0 if cluster<.66 else 3
            if rng.random()<.058:c=5 if rng.random()>.46 else 7
            focal=min(hypot(X-s.cameras[k]['eye'][0],Y-s.cameras[k]['eye'][1]) for k in ('KUI','Midway'))
            a,sc=rng.random()*2*pi,rng.uniform(.74,1.37)
            dist=hypot(X-lookout[0],Y-lookout[1]) if lookout is not None else 1.e6
            if dist<32. and 'wanghu' in s.meta:
                # The foreground descends almost half a metre per metre. Broad
                # distant crowns were crossing the seats and the north cameras.
                park.put('tree',X,Y,h-.094,a,k=sc*(.867 if dist<15. else 1.032),
                         conf=c,mode='sapling' if dist<15. else 0)
            elif focal<62:
                park.put("tree",X,Y,h-.091,a,k=sc*1.16,conf=c,mode='spec' if focal<25 else 0)
            else:
                pr=park.proto(f'leaf_grove_{c}','庄里山 | 混交树冠',2,grove,c,False)
                pr.add(X,Y,h-.14,a,sc)
            hill_count+=1
    s.meta['grove_instances']=hill_count

    # Surrounding planted verges and a distant tree line, not new campuses.
    from surroundings import skyline
    city=skyline(s,t,net,park)
    count=0
    for j in range(7200):
        u=rng.uniform(-97.,1709);v=rng.uniform(-175.,1231)
        X,Y=mapxy(u,v)
        if sh.contains_xy(regions,X,Y) or sh.contains_xy(t.hill,X,Y):continue
        if sh.contains_xy(city,X,Y):continue
        if 130<u<1430 and 67<v<1042 and rng.random()<.64:continue
        if not permit(X,Y,wide):continue
        if rng.random()<.49 and v<1077 and u>124:continue
        c=rng.choice([0,1,3,4])
        pr=park.proto(f'leaf_context_{c}','远景林缘',3,grove,c,True)
        pr.add(X,Y,GRADE-.07,rng.random()*pi*2,rng.uniform(.73,1.39))
        count+=1
    s.meta['outer_groves']=count

    for key,path,width,kind,spacing,trees in net.placement:
        if not spacing or kind=='slope':continue
        for d in np.arange(12.,path.length-4.,46.15):
            if rng.random()<.32:continue
            x,y=path.interpolate(d).coords[0];X,Y=path.interpolate(d+.36).coords[0]
            a=atan2(Y-y,X-x); offset=1 if rng.random()<.5 else -1
            h=width*.5+.713
            x-=sin(a)*h*offset;y+=cos(a)*h*offset
            if sh.contains_xy(built,x,y) or sh.contains_xy(t.all_water,x,y):continue
            # Provisional road datum only. Measure both shoe soles after the
            # frontage, curb and grade corrections in landscape.build.
            park.put('human',x,y,t.ground(x,y)+.145,a+pi*(offset>0),k=rng.uniform(.93,1.07))
    clear_track()
