"""Combined two-precinct terrain and circulation."""
from terrain import Terrain
from transport import Network
from geometry import mapxy,wing


def shots(s,t,net):
    import garden_frame
    from jiu import LOOK
    garden_frame.views(s)
    def point(u,v,z):return (*mapxy(u,v),z)
    views=[
        ('All','全校鸟瞰',(751,1742,1050),(748,686,3),26.6),
        ('EastHills','庄里山与东区',(408,1045,326),(1006,503,8),35),
        ('NorthAir','两区北望',(720,-448,705),(724,605,8),25),
        ('Hilltop','峰顶望西区',(841,744,104),(431,772,4),39),
        ('Shore','丽泽湖东岸',(675,884,1.726),(622,862,3.27),28),
        ('LakeWide','丽泽湖北岸',(654,803,1.521),(608,906,6.61),21),

        ('WaterLodge','丽泽湖水亭',(614.6,880.9,1.72),(628,870,2.93),26),
        ('Reeds','亭中远眺',(627.5,870.06,1.926),(638,751,13.28),32),
        ('LakeBridge','丽泽湖小桥',(576,799,1.67),(595,784,3.),24),
        ('ShoreAir','丽泽湖畔',(714,981,81.7),(622,843,2.2),37),
        ('LizePath','礼堂前的步道',(632,799,1.57),(678,797,1.84),31),
        ('KUI','魁星湖',(1067,922,1.76),(951,826,33.1),26),
        ('River','九曲河岸',(1021,371,2.41),(876,409,10.21),29),
        ('JiuFall','九曲河 · 看三岔口',(994,694,163.),(1176,509,1.1),23.8),
        ('JiuAcross','九曲河 · 对岸看知园',(1221,528,7.23),(1129,623,9.03),32.),
        ('JiuEye','九曲河 · 东场外',(*LOOK,1.521),(1137,566,4.24),21.6),
        ('JiuBow','九曲河 · 北望南雍楼',(1120,519,11.782),(955,452,9.88),29.),
        ('JiuBranch','九曲河 · 科创支汊',(1398,709,81.7),(1258,649,4.61),25.),
        ('JiuNear','九曲河 · 水面看树岸',(1166.52,566.3,-.281),(1118,618,6.476),24.5),
        ('JiuMouth','九曲河 · 南支回望',(1236,632,7.971),(1118,508,0.),28.),
        ('JiuField','九曲河 · 东场与两岸',(1043,480,53.24),(1085,542,3.67),21.7),
        ('SouthGate','南门外',(424,1070,1.61),(424,842,29.8),22),
        ('WestGate','西门外',(151,577,1.71),(418,577,34.8),24),
        ('SouthEastGate','东南门外',(1319,1020,1.71),(1291,891,26.16),24),
        ('NorthGate','北门外',(416,151,1.67),(418,332,25.7),21),
        ('SportLake','文体与北渠',(334,244,35.1),(253,448,5),34)]
    for key,label,eye,target,lens in views:
        if key=='Reeds' and 'lize_lodge' in s.meta:
            from lize_pavilion import deck
            s.camera(key,label,deck(-.627,.031,1.714),point(*target),lens)
        else:s.camera(key,label,point(*eye),point(*target),lens)
    path=next(path for key,path,*params in net.placement if key=='cross_hill')
    def at(d,h):
        x,y=path.interpolate(d).coords[0]
        return x,y,t.ground(x,y)+h
    s.camera('Midway','越岭路',at(115,1.78),at(144,3.09),27)
    x,y,z=s.meta['lookout_xyz']
    s.camera('Pavilion','望湖亭眺望科创大厦',(x+.48,y+.61,z+1.57),point(1198,865,6.45),31)
    s.camera('Both','整校正射',point(775,571,1692),point(775,571,0),36,2290)
    s.camera('Gate','东门正向',(*wing(89,57),1.67),(*wing(-17,57),7.6),29)
    s.camera('Taihu','苏州校区 · 南山望太湖',(186.,-1281.,194.6),(-164.,62.,46.7),51.6)
    s.camera('Bay','庄里山上空 · 太湖两岛',(-21.7,-434.56,136.6),
             (-702.6,137.9,92.7),43.3)
    s.camera('RiverView','勇园 · 北岸远眺',(-97.3,204.8,61.1),
             (-236.5,729.2,14.6),48.6)


def build(s,park,plant=True):
    t=Terrain()
    t.terrain(s)
    t.lakes(s,park)
    t.hill_sites(s,park)
    net=Network(s,t,park)
    net.roads()
    if 'south_ring' in s.meta:
        from ring_road import junctions
        junctions(s,net)
    net.paint()
    if 'gym_lane' in s.meta:
        from gym_ground import parking
        parking(s)
    if any(p.key=='mountain_garden' for p in s.parts):
        from roadside import bank
        bank(s,park,net)
    shots(s,t,net)
    if plant:
        from greenery import add_vegetation
        add_vegetation(s,t,net,park)
    if 'north_colonnade' in s.meta:
        import river_ground
        river_ground.build(s,t,park,net,plant)
    if 'huqiu' in s.meta:
        from huqiu_marks import avenue
        from trail_frame import margins
        from knoll_frame import cameras as knoll_views
        from wetland_frame import cameras as marsh_views
        from scholar_frame import cameras as grove_views
        import glen
        knoll_views(net)
        marsh_views(s)
        grove_views(s)
        avenue(park)
        margins(s,t,net,park)
        from knoll_frame import margins as rim_margins
        rim_margins(net)
        import wetland
        spur=wetland.spur(s,net)
        glen.paving(s,t)
        if plant:
            from woodland import edge
            edge(s,t,net,park)
            glen.verge(s,t,park)
            wetland.plant(s,t,park,net,spur)
    if plant and 'gym_lane' in s.meta:
        from gym_ground import relocate
        relocate(s,park)
    if plant and 'bank_silhouettes' in s.meta:
        from north_bend import keep_clear
        keep_clear(s,t,park)
        from health import furniture
        furniture(s,park)
        from north_aux import verge
        verge(s,t,park)
    if plant and 'quad_three' in s.meta:
        from three_garden import trees
        trees(s,park)
    if plant and 'quad_four' in s.meta:
        from four_garden import plant_courts
        plant_courts(s,park)
    if plant and 'south_ring' in s.meta:
        from ring_garden import planting
        planting(s,park,net)
    if 'south_hill' in s.meta:
        import scholar
        scholar.build(s,t,net,park,plant)
    if plant and 'tram' in s.meta:
        from tram_road import verges
        verges(s,t,park)
    import violet
    violet.finish(s,t,park,plant)
    if 'side_entries' in s.meta:
        import west_verge
        west_verge.yards(s)
        if plant:
            west_verge.plant(s,park)
            west_verge.cars(s)
    if plant:
        if 'seventeen' in s.meta:
            from seventeen import clear
            clear(park,s)
        if 'ren_lane' in s.meta:
            from ren_lane import finish
            finish(s,t,net,park)
        from jiu import populate
        populate(s,t,park,net)
    return t,net
