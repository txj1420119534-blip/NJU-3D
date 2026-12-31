"""Drive the browser's actual collision code along several measured local walks."""
import argparse
import json
from math import hypot,pi
from pathlib import Path
import subprocess
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pack import pack_assets,terse,BASE
from geometry import wing,mapxy,AXIS,GRID,rotate,arc
from ridge import height,trail
from dining import CENTRE,DEG


def tests(cameras,walk=None,parts=(),trails=None,marsh=None,river=None,porch=None):
    keys={p['key'] for p in parts}
    def track(key,points,stop=False,contact=None):
        poses=[]
        for i,(a,b) in enumerate(zip(points,points[1:])):
            n=int(hypot(b[0]-a[0],b[1]-a[1])/.2)+1
            for u in np.linspace(0.,1.,n,endpoint=False):
                p=[q*(1-u)+r*u for q,r in zip(a,b)]
                poses.append([*wing(*p[:2]),p[2]+1.63])
        poses.append([*wing(*points[-1][:2]),points[-1][2]+1.63])
        test=dict(key=key,poses=poses,stop=stop)
        if contact is not None:
            # A route blocked too early must not validate a distant barrier.
            assert stop and contact[2]>0
            test['contact']=[*wing(*contact[:2]),contact[2]]
        return test
    from arcwalk import LOW,HIGH
    import bamboowalk
    cases=[
        track('threshold',[(0,2.,.015),(0,-29.,0)]),
        track('roof',[(trail(d),-d,height(d)+.055) for d in np.arange(129.8,5.,-.67)]),
        track('classroom',[(8.44,-33.4,0),(8.44,-32.77,0),(8.44,-20.,5.25),(8.44,-15.1,5.25)]),
        track('av_studio',[(-11.42,-49.66,5.2),(-.33,-49.66,5.25),(10.55,-49.66,4.55)]),
        track('curved_stair',LOW+HIGH),
        track('lower_garden',[(14.43,-67.45,0),(14.43,-70,0),(14.43,-80.3,-4.91),
                              (14.43,-85.9,-4.91)]),
        track('foyer_west',[(-6.08,-21.44,0),(-6.08,-34.21,0)]),
        track('west_1',[(-7.58,-31.,0),(-47.7,-31.,0)]),
        track('west_2',bamboowalk.bypass(1) if 'bamboo_bed' in keys
              else [(-7.58,-67.,0),(-47.7,-67.,0)]),
        track('west_3',[(-7.58,-103.,0),(-47.7,-103.,0)]),
        track('east_1',[(13.13,-49.,0),(40.5,-49.,0)]),
        track('east_2',[(13.13,-121.,0),(40.5,-121.,0)]),
        track('west_lecture_a',[(-45.,-13.21,0),(-50.45,-13.21,0),(-50.45,-16.41,0),
                                (-53.46,-16.41,0)]),
        track('west_lecture_b',[(-45.,-85.2,0),(-51.,-85.2,0),(-51.,-80.65,0),
                                (-55.46,-80.65,0)]),
        track('west_deck',[(-46.8,-49.21,5.25),(-51.46,-49.21,5.25),
                           (-51.46,-58.54,5.25),(-58.21,-58.54,5.25)]),
        track('east_wall',[(0,-6.,0),(20.,-6.,0)],True),
        track('mirror_pool',[(31.,48.,.025),(17.,48.,.025)],True)]
    if 'Court' not in cameras:cases=[]
    if 'bamboo_bed' in keys:
        cases.extend(bamboowalk.cases(track))
    if 'oval_pool' in keys:
        from hillwalk import pool as pool_cases
        cases.extend(pool_cases(track))
    if 'court_shell' in keys:
        # Enter below the concept classroom, then turn out to the sheltered
        # east walk. The other door opens directly to the ground-floor bar.
        through=[(0.,-5.,0.),(0.,1.924,.015),(21.928,1.924,0.),
                 (21.928,-15.339,0.),(27.544,-15.339,0.)]
        wall=[(49.114,-14.86,0.),(49.114,-29.814,.013),(50.716,-29.814,.013),
              (50.716,-49.012,0.),(32.071,-49.012,0.)]
        for key,path in [('porch_hall',through),('porch_screen',wall)]:
            cases.extend([track(key,path),track(key+'_back',path[::-1])])
        cases.extend([
            track('porch_pier',[(27.511,6.333,0.),(27.511,1.04,0.)],True,(27.511,4.537,.834)),
            track('porch_brick',[(54.,-17.643,0.),(54.,-23.836,0.)],True,(54.,-21.681,.818))])
    if 'MoonShift' in cameras:
        from arcwalk import court
        cases.extend(court(track,'link_east_loop' in keys))
        from atriumwalk import cases as atrium_cases
        cases.extend(atrium_cases(track))
    if 'WaterShift' in cameras:
        from gateway import cases as gateway_cases
        cases.extend(gateway_cases(track))
    elif 'Court' in cameras:
        cases.append(track('colonnade',[(-16.8,16.,0),(-16.8,33.,0)]))
    if 'WalkLink' in cameras:
        from links import cases as link_cases
        cases.extend(link_cases(track,keys))
    if 'FieldA13' in cameras:
        from standwalk import cases as stand_cases
        cases.extend(stand_cases(track))
    if 'lane_stripes' in keys:
        from lanewalk import cases as lane_cases
        cases.extend(lane_cases(track,'link_east_inner' in keys))
    if 'tech_c' in keys or 'tech_lines' in keys:
        from techwalk import cases as tech_cases
        cases.extend(tech_cases(track,'tech_c' in keys,'tech_lines' in keys))
    if 'dorm_22_c_inside' in keys:
        from zhiwalk import cases as zhi_cases
        cases.extend(zhi_cases(track,keys))
    if 'forum_link' in keys:
        from conferencewalk import cases as conference_cases
        cases.extend(conference_cases(track,keys))
    if 'east_garden_bridge' in keys and 'link_forum_w' in keys:
        from gardenwalk import cases as garden_cases
        cases.extend(garden_cases(track,keys))
    if 'mountain_screen' in keys:
        from westroom import cases as westroom_cases
        cases.extend(westroom_cases(track))
    if 'foothill_107' in keys:
        from hillwalk import cases as hill_cases
        cases.extend(hill_cases(track))
    if 'oval_north_seats' in keys:
        from ovalwalk import cases as oval_cases
        cases.extend(oval_cases(track))
    if 'report_seats' in keys:
        from reportwalk import cases as report_cases
        cases.extend(report_cases(track))
    if 'garage_shell' in keys:
        from garagewalk import cases as garage_cases
        cases.extend(garage_cases(track))
    if 'garage_drive' in keys:
        from drivewalk import cases as drive_cases
        cases.extend(drive_cases(track))
    if 'huqiu_apron' in keys:
        from huqiuwalk import cases as huqiu_cases
        cases.extend(huqiu_cases(track))
        if trails:
            if 'scholar' in trails:
                from scholarwalk import cases as grove_cases
                cases.extend(grove_cases(track,trails))
            if 'rim' in trails:
                from rimwalk import cases as rim_cases
                cases.extend(rim_cases(track,trails,walk))
            spine=trails['spine']
            cases.extend([track('huqiu_south',spine),track('huqiu_south_back',spine[::-1])])
            for side,points in trails.get('sides',{}).items():
                cases.extend([track('huqiu_steps_'+side,points),track('huqiu_down_'+side,points[::-1])])
            for flight in trails.get('steps',[]):
                j=flight['end']
                a,b=np.array(spine[j-1][:2]),np.array(spine[j][:2])
                middle=a*.384+b*.616
                for sign in (-1,1):
                    normal=(b-a)[::-1]*[-sign,sign]/np.linalg.norm(b-a)
                    def sample(d):return (*(middle+normal*d),flight['top'])
                    cases.append(track(f'huqiu_guard_{j}_{sign}',[sample(.03),sample(1.65)],
                                       True,(*sample(1.19)[:2],.24)))
    if 'tram_roof_50' in keys:
        from tramwalk import cases as tram_cases
        cases.extend(tram_cases(track))
    if 'gate_47_walk' in keys:
        from sidewalk import cases as side_cases
        cases.extend(side_cases(track))
    if 'violet_hall' in keys:
        from violetwalk import cases as violet_cases
        cases.extend(violet_cases(track))
    if 'lab_station' in keys:
        from labwalk import cases as teaching_cases
        cases.extend(teaching_cases(track))
    if 'meet_shell' in keys:
        from meetwalk import cases as meeting_cases
        cases.extend(meeting_cases(track))
    if 'tier_seats' in keys:
        from tierwalk import cases as tier_cases
        cases.extend(tier_cases(track))
    if 'welcome_desk' in keys:
        from welcomewalk import cases as river_cases
        cases.extend(river_cases(track,'link_east_loop' in keys))
    if 'lawn_terraces' in keys:
        from lawnwalk import cases as lawn_cases
        cases.extend(lawn_cases(track))
    if 'ForumPhoto' in cameras:
        from forum import cases as forum_cases
        cases.extend(forum_cases(track,porch))
    if 'RenPhoto' in cameras:
        from renwalk import cases as housing_cases
        cases.extend(housing_cases(track))
    if 'canteen_17_steps' in keys:
        from meal17 import cases as halls
        cases.extend(halls(track))
    if 'ren_paths' in keys:
        from renlane import cases as lanes
        cases.extend(lanes(track))
    if 'east_service' in keys and 'yong_post' in keys:
        from residencewalk import cases as frontages
        cases.extend(frontages(track,'link_upper' in keys))
    if 'OfficeShift' in cameras:
        from civicwalk import office
        cases.extend(office(track))
    if 'TeachingLobby' in cameras:
        from schoolwalk import cases as teaching_cases
        cases.extend(teaching_cases(track,'TeachingGate' in cameras,'teaching_crossing' in keys))
    if 'LibraryShade' in cameras:
        from librarywalk import cases as library_cases
        cases.extend(library_cases(track,'library_bridges' in keys,'SouthHigh' in cameras))
    def at(key,u,v,deg,line):
        x,y=mapxy(u,v)
        pts=[]
        for U,V,z in line:
            X,Y=rotate(U,V,GRID+deg*pi/180)
            pts.append((*rotate(x+X,y+Y,-AXIS),z))
        return track(key,pts)
    if 'Village' in cameras:
        def west(name,uv,stop=False):
            points=[(*rotate(*mapxy(u,v),-AXIS),0.) for u,v in uv]
            return track(name,points,stop)
        cases.extend([
            west('village_gate',[(511.19,493.46),(525.35,493.46)]),
            west('village_north',[(520.44,493.46),(528.09,493.46),(530.26,484.16),
                                  (533.47,483.88),(537.65,485.73),(542.66,486.63),(544.5,490.77),
                                  (544.89,493.54),(558.37,493.54)]),
            west('village_south',[(520.44,493.46),(525.55,493.46),(529.87,498.26),
                                  (538.51,501.09),(543.22,500.46),(545.1,496.32),
                                  (545.11,493.54),(558.37,493.54)]),
            west('village_desk',[(554.81,493.54),(561.48,493.54)],True),
            west('cheng_b',[(596.51,516.4),(596.51,500.1)]),
            west('cheng_a',[(532.35,548.5),(532.35,531.01)]),
            at('canteen',*CENTRE,DEG,[(.0,-64.48,0.),(.0,-43.7,0.),(.0,-24.01,0.),
                                        (.0,24.01,0.),(.0,36.22,0.)]),
            at('cafe_door',*CENTRE,DEG,[(.3,-14.041,0),(13.62,-14.041,0)]),
            at('village_wings',555,493.54,-90,[(-7.74,-1.61,0),(7.86,-1.61,0)])])
        for k in (-1,1):
            cases.append(at('dining_stair_'+('n' if k>0 else 's'),*CENTRE,DEG,
                       [(-7.71*k,6.24*k,.028),(-5.319*k,6.24*k,.036),
                        (5.319*k,6.24*k,5.44),(7.87*k,6.24*k,5.44)]))
        if 'PuYard' in cameras:
            cases.extend([west('pu_lodge',[(446.41,439.4),(537.04,439.4)]),
                          west('pu_edge',[(475.74,422.09),(475.74,454.44)])])
        if 'dorm_26_a_foyer' in keys:
            from puwalk import cases as pu_cases
            cases.extend(pu_cases(track))
        if 'dorm_25_a_public' in keys:
            from dormwalk import cases as dorm_cases
            cases.extend(dorm_cases(track))
        if 'residence_seat' in keys:
            from chengwalk import cases as small_cases
            cases.extend(small_cases(track))
        if 'dorm_27_a_ridge' in keys:
            from qinwalk import cases as north_cases
            cases.extend(north_cases(track))
        if 'link_north_apron' in keys:
            from northwalk import cases as bank_cases
            cases.extend(bank_cases(track))
        if 'quay_spans' in keys:
            from quaywalk import cases as quay_cases
            cases.extend(quay_cases(track))
        if 'WestPass' in cameras:
            from weststand import cases as tribune_cases
            cases.extend(tribune_cases(at))
    if 'gym_lobby' in keys:
        from gymwalk import cases as gym_cases
        cases.extend(gym_cases(track,keys))
    if 'pool_tank' in keys:
        from swimwalk import cases as swim_cases
        cases.extend(swim_cases(track))
    if 'quad_hall' in keys:
        from quadwalk import cases as quad_cases
        cases.extend(quad_cases(track))
    if 'two_link' in keys:
        from twowalk import cases as two_cases
        cases.extend(two_cases(track))
    if 'research_3_terrace' in keys:
        from threewalk import cases as three_cases
        cases.extend(three_cases(track))
    if 'canteen_19_hall' in keys:
        from diningwalk import cases as dining_cases
        cases.extend(dining_cases(track))
    if 'research_4_lobby' in keys:
        from fourwalk import cases as four_cases
        cases.extend(four_cases(track))
    if 'ring_plaza' in keys:
        from ringwalk import cases as ring_cases
        cases.extend(ring_cases(track))
    if 'west_net_s' in keys:
        from goalwalk import cases as ball_cases
        cases.extend(ball_cases(track))
    if 'west_hoops' in keys:
        from westcourt import cases as blue_cases
        cases.extend(blue_cases(track))
    if 'oval_west_light' in keys:
        from westoval import cases as lap_cases
        cases.extend(lap_cases(track))
    if 'service_short' in keys:
        from servicewalk import cases as ops_cases
        cases.extend(ops_cases(track))
    if 'club_stairs' in keys:
        from clubwalk import cases as club_cases
        cases.extend(club_cases(track))
    if 'HallPlaza' in cameras:
        from hallwalk import cases as hall_cases
        cases.extend(hall_cases(track))
    if 'lize_bridge_curve' in keys:
        from archwalk import cases as arch_cases
        cases.extend(arch_cases(track,keys))
    elif 'lize_bridge' in keys:
        cases.append(at('north_bridge',584,793,35,[(-13.13,0.,-.109),(0,0,.04),(13.13,0.,-.109)]))
    if {'library_crossing','teaching_crossing'}.issubset(keys):
        from platformwalk import avenue
        cases.extend(avenue(cases))
    if walk:
        from lize_pavilion import LEN,LEVEL,deck
        # The M1 symbol at (628,870) is offset from the V125 pavilion.
        # Exercise both edges of the built boards and protect against
        # a sideways step through the rail. Coordinates are in deck axes.
        def landing(d,y,h):
            return *rotate(*deck(d,y,h)[:2],-AXIS),h
        for i,side in enumerate((.0,.914,-.914)):
            key='west_pier' if not i else f'west_pier_edge_{i}'
            path=[landing(d,side,h) for d,h in [(-LEN-.703,.055),(-LEN+2.352,.073),
                                               (-LEN*.55,.073),(-4.281,.073)]]
            # End posts and the first bench narrow the available width.
            path.extend([landing(-3.019,.67*side,.073),landing(-1.224,.67*side,LEVEL)])
            path.append(landing(.337,0.,LEVEL))
            for suffix,row in [('',path),('_back',path[::-1])]:
                case=track(key+suffix,row)
                case['stepFree']=True
                cases.append(case)
        for sign in (-1,1):
            end=landing(-LEN*.73,sign*1.434,.073)
            cases.append(track('west_pier_rail_'+str(sign),
                               [landing(-LEN*.73,0.,.073),landing(-LEN*.73,sign*2.731,.073)],
                               True,(*end[:2],.546)))
        cases.extend([
            at('hill_down',951,828,0,walk),
            at('hill_up',951,828,0,list(reversed(walk))),
            at('east_pier',680,884,0,[(13.9,0,.006),(8.41,0,.096),(-7.7,0,.096)]),
            at('kui_pier',1073,922,0,[(14.63,0.,-.109),(10.83,0.,.112),(-10.33,0.,.112)])])
    if 'wet_approach' in keys and marsh:
        from wetwalk import cases as bank_cases
        cases.extend(bank_cases(track,marsh))
    if 'lookout_timber' in keys and walk:
        from pinewalk import cases as pine_cases
        cases.extend(pine_cases(track,walk))
    if river and 'paths' in river:
        from jiuwalk import cases as bank_tests
        cases.extend(bank_tests(track,river))
    if 'At01' in cameras:
        from arrivals import POINTS
        for i,(_,_,_,_,base) in POINTS.items():
            c=cameras[f'At{i:02d}']
            x,y,z=c['eye']
            a,b,_=c['target']
            d=hypot(a-x,b-y)
            # Advance, return, retreat slightly and return again without
            # snapping between legs. Do not bypass intermediate obstacles.
            n=18
            v=[0,*range(1,n+1),*range(n-1,-3,-1),-1,0]
            poses=[[x+.17*t*(a-x)/d,y+.17*t*(b-y)/d,z] for t in v]
            for suffix in ('','_roll'):
                cases.append(dict(key=f'arrival_{i:02d}'+suffix,poses=poses,
                                  base=base,stepFree=bool(suffix)))
    if not cases:raise ValueError('No test area available in model')
    return cases


def main(args):
    meta,raw=pack_assets(args.model,contacts_only=True)
    props=json.loads((args.model/'campus.json').read_text())['meta']
    suites=tests(meta['cameras'],props.get('lookout_walk'),meta['parts'],
                 props.get('south_hill'),props.get('kuixing'),props.get('jiu'),props.get('porch'))
    index={t['key']:t for t in suites}
    if len(index)!=len(suites):
        raise ValueError('Non-unique route keys')
    if getattr(args,'porch',False):
        if 'porch' not in props or args.keys:raise ValueError('expected porch site and no key filter')
        suites=[t for t in suites if t['key'].startswith(
            ('wenzheng_', 'colonnade', 'gate_', 'brick_pier', 'tianshu_', 'mirror_pool',
             'porch_turn', 'porch_through', 'porch_edge', 'porch_wing', 'porch_upper',
             'porch_column_', 'porch_glass_', 'porch_bank_', 'porch_step_', 'garden_',
             'arrival_09', 'arrival_10', 'arrival_44'))]
    if args.keys:
        if len(set(args.keys))!=len(args.keys):
            raise ValueError('Duplicate keys requested')
        suites=[index[key] for key in args.keys]
    spec=terse(dict(meta=meta,tests=suites)).encode('utf8')
    src='\n'.join((BASE/(n+'.js')).read_text() for n in ('reflection','draw','walk','test_stream','inspect'))
    out=subprocess.run(['node','-e',src],input=len(spec).to_bytes(4,'little')+spec+raw,
                       stdout=subprocess.PIPE,check=True)
    results=json.loads(out.stdout)
    if args.report:
        with args.report.open('x') as f:json.dump(results,f,indent=2,ensure_ascii=False)
    for q in results['checks']:print(q)
    print('walkable starts',len(results['starts']))
    if not args.explore:
        assert all(q['ok'] for q in results['checks'])


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--report',type=Path)
    ap.add_argument('--keys',nargs='+',help='Run named cases only, e.g. during clearance studies')
    ap.add_argument('--explore',action='store_true')
    ap.add_argument('--porch',action='store_true',help='Check the north entrance workset only')
    main(ap.parse_args())
