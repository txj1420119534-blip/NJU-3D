"""Standing views, separate from both the M1 index and the source photo.

The key gives a plan position and horizontal sight line. The signed advance
(metre), checked standing level and expected support are editable independently.
The level comes from the collision triangles including instance transforms.
"""
from math import hypot
from geometry import PLACES,mapxy

EYE=1.63
POINTS={
    1:('Office','塔楼南面',0.000,5.0030,'administration'),
    2:('HallPortal','东侧门厅',0.000,-0.1090,'ground'),
    3:('TeachingRings','环形座椅',0.000,0.0570,'teaching_lobby'),
    4:('LibraryEntry','南厅',0.000,0.0610,'library_levels'),
    5:('ServicePath','服务楼南侧',0.000,-0.0290,'oval_west_bank'),
    6:('ClinicDay','南面支路',0.000,-0.1090,'ground'),
    7:('YongDoor','勇园丙栋',0.,0.0130,'ren_paths'),
    8:('SouthSteps','大阶梯前',-0.710,0.0010,'field_rooms'),
    9:('TianshuPass','中央穿堂',0.000,0.0180,'east_arcade'),
    10:('Wenzheng','楼前长廊',0.000,0.0380,'wenzheng'),
    11:('ForumSeats','露天座阶',0.000,0.0550,'yuanhe'),
    12:('QuadWalk','首层穿廊',0.000,0.0180,'research_1'),
    13:('LabTwoYard','树庭',0.000,0.0230,'research_2'),
    14:('ThirdCourt','中庭',0.000,0.3250,'research_3_yard'),
    15:('FourCourt','南院',-2.460,0.0430,'research_4_yard'),
    16:('FourWeave','菱纹外墙',-4.280,-0.1090,'ground'),
    17:('StudyGlass','东南连桥',0.000,4.9370,'library_bridges'),
    18:('StudyOver','东侧连廊',0.000,4.9370,'platform_link_17'),
    19:('StudyTop','西南桥上',0.000,9.7910,'library_bridges'),
    20:('StudyTurn','西北走廊',0.000,9.7910,'public_20'),
    21:('TechSouth','双塔之间',0.000,0.0470,'tech_approach'),
    22:('ZhiRamp','乙栋缓坡',0.000,3.9041,'zhi_deck'),
    23:('RenCourt','连廊内院',0.000,0.0120,'ren_yard'),
    24:('RenYongPath','沿街步道',0.000,0.0160,'link_upper'),
    25:('Village','乙栋前庭',0.000,0.0460,'community_gate'),
    26:('PuYard','石景水院',0.000,0.0440,'retail_water'),
    27:('QinEastCourt','东翼侧院',-2.460,0.0440,'link_dorm_n'),
    28:('ZhenWater','滨水转角',0.000,0.0470,'link_dorm'),
    29:('PoolFront','泳池入口',0.000,0.0340,'pool'),
    30:('CourtEnd','主场端线',0.913,0.0360,'gym_parquet'),
    31:('ClubFront','南廊',0.510,-0.0310,'activities'),
    32:('WestPlay','小球门',-2.160,-0.0400,'west_field'),
    33:('EastField','足球场',0.000,-0.0250,'east_field'),
    34:('CheckIn','服务台',0.000,0.0410,'community'),
    35:('ConfDesk','接待大厅',0.000,0.0620,'forum_link'),
    36:('DineOrder','候餐区',0.000,5.2830,'yuanhe_wood'),
    37:('SeventeenDoor','南面过廊',2.380,0.0470,'ren_yard'),
    38:('DiningSteps','穿堂楼梯',0.000,0.0270,'canteen_18'),
    39:('RefectoryRoom','取餐大厅',0.000,0.0620,'canteen_19'),
    40:('TechLunch','东侧餐厅',0.000,0.0510,'innovation_cafe'),
    41:('QuayBridge','望朴园',0.000,0.0178,'retail_water'),
    42:('RenShops','商铺外廊',4.260,0.0010,'ren_yard'),
    43:('YongPost','勇园甲栋',-2.570,0.0160,'link_upper'),
    44:('GateWalk','入口题名',0.000,0.0420,'link_east_main'),
    45:('SEApproach','北望校内',0.000,0.0520,'link_se_gate_link'),
    46:('SouthEntry','南侧广场',0.720,0.0370,'gate_46'),
    47:('WestApproach','分流岛',0.000,0.0520,'gate_47_car'),
    48:('NorthPass','北入口',0.000,0.0320,'link_north_gate_link'),
    49:('StationCanopy','站台雨棚',0.000,0.3690,'tram_49'),
    50:('StationPath','回望东门',0.000,0.3690,'tram_50'),
    51:('GroveTee','林间岔路',0.000,9.8276,'scholar_paths'),
    52:('LodgeSeat','入亭栈桥',0.000,0.0725,'lakeside'),
    53:('KQuay','南岸栈桥',0.000,-0.0460,'wet_approach'),
    54:('GardenEBridge','曲桥',0.000,0.1715,'east_garden_bridge'),
    55:('GardenWBridge','水榭小桥',0.000,0.2124,'west_garden_bridge'),
    56:('VioletInside','西门洞',0.000,0.0360,'violet_path'),
    57:('PineLake','东向开口',0.000,45.2410,'lookout_platform'),
    58:('WoodRidge','林间步道',0.000,9.9497,'link_n_lake'),
    59:('Shore59','知园河岸',0.000,-0.1090,'ground'),
}


def build(s):
    assert POINTS.keys()==PLACES.keys()
    # The 59 marker is in the channel. Look upstream from the campus side.
    from jiu import START,UPSTREAM
    s.camera('Shore59','九曲河 · 知园向上游',(*mapxy(*START),1.521),
             (*mapxy(*UPSTREAM),2.73),24.1)
    index={}
    for i,(source,title,advance,z,base) in POINTS.items():
        v=s.cameras[source]
        assert not v['ortho'] and not v.get('roll') and not v.get('offset')
        x,y,_=v['eye']
        a,b,h=v['target']
        d=hypot(a-x,b-y)
        eye=(x+advance*(a-x)/d,y+advance*(b-y)/d,z+EYE)
        key=f'At{i:02d}'
        assert d-advance>1.
        # Crop the near canopy supports at the south foot of the ridge.
        lens=23.86 if i==8 else max(17.8,min(28.,v['lens']))
        s.camera(key,f"{i:02d} {PLACES[i]['name']} · {title}",eye,(a,b,h),lens)
        index[str(i)]=dict(key=key,title=title,level=z,base=base)
    s.meta['arrivals']=index
