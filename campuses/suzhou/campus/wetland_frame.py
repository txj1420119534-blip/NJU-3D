"""Kuixing south basin and eastern approach in M1 index coordinates."""
from geometry import mapxy


def cameras(s):
    def site(u,v,z):return (*mapxy(u,v),z)
    for key,title,a,b,lens in [
        ('KSwale','湖汊与东麓南望',(1086.,785.,64.14),(1041.,910.,0.),31.35),
        ('KMarsh','北汊林缘',(1077.,860.,2.45),(1045.,873.,2.87),22.89),
        ('KMeadow','南岸带状林',(1036.6,1004.2,2.08),(1073.5,1002.,1.92),22.7),
        ('KPond','向西回望山脊',(1081.73,976.,3.73),(1021.,946.,13.51),23.1),
        ('KQuay','栈桥纵深',(1090.71,922.,1.674),(1064.1,922.,1.763),23.54),
        ('KLanding','东岸树冠遮挡复核',(1076.,944.,5.713),(1067.81,922.,1.241),22.76),
        ('KReveal','由水面望木平台',(1058.77,944.56,3.717),(1068.,922.,1.671),29.31),
        ('KDeck','平台南望开阔水面',(1064.17,922.67,1.74),(1056.,959.21,1.36),24.92),
        ('KWind','芦丛与水面',(1054.21,951.34,1.42),(1041.,920.,1.882),27.4),
        ('KWillow','南岸向北望山',(1047.,986.27,1.795),(1032.,919.,9.76),23.24),
        ('KField','庄里山东麓',(1108.49,968.24,72.8),(1012.99,938.73,13.58),27.49),
        ('KSoft','山脚岔口以东',(1107.44,922.4,1.683),(1073.,919.5,1.346),22.58),
        ('KCross','东麓回转处',(1098.55,971.28,1.68),(1107.,987.,1.87),20.91),
        ('KLow','南入口望北岸',(1038.81,1086.71,64.14),(1048.,932.,2.35),25.178)]:
        s.camera(key,'魁星湖 · '+title,site(*a),site(*b),lens)
    s.camera('KSurvey','魁星湖 · 东麓水体范围',site(1050.,920.,339.),
             site(1050.,920.,.004),36.,457.)


# A centre label is not a shoreline control. M1 shows a tapered northern
# marsh, two shallow peninsulas and a southern inlet whose shape is less
# obscured. Allow for the wet cores to the southeast seen in Sentinel-2.
BASIN=[(1052.,823.),(1059.,835.),(1059.,846.),(1054.,856.),(1055.,869.),
       (1066.,867.),(1074.,880.),(1073.,886.),(1057.,899.),(1057.,913.),
       (1063.,917.),(1074.,916.),(1076.,921.),(1077.,928.),(1075.,932.),
       (1070.,937.),(1069.,948.),(1074.,958.),(1080.,965.),(1081.,977.),
       (1075.,986.),(1063.,991.),(1054.,992.),(1039.,990.),(1028.,978.),
       (1015.,979.),(1004.,984.),(996.,981.),(995.,967.),(1001.,951.),
       (1011.,938.),(1019.,928.),(1027.,920.),(1033.,910.),(1035.,890.),
       (1041.,871.),(1046.,849.)]


def outline():
    import shapely as sh
    from terrain import pts,chaikin
    return sh.Polygon(chaikin(pts(BASIN),3,True))


# The south exit of the wooded trail is obscured in the campus guide.
# At least the initial and middle curves have a visible edge on this map.
OUTLET=[(970.,961.),(971.,980.),(981.,994.),(997.,1003.),
        (1017.,1005.),(1044.,1002.),(1057.,1006.),(1075.,1011.),
        (1086.,1007.),(1109.,1005.),(1125.,1004.),(1140.,995.)]


# Open central water within the larger low ground. These sections can be
# replaced independently when water level and planting surveys are available.
CORE=[(1061.,902.),(1070.,915.),(1084.,920.),(1075.,941.),(1078.,961.),
      (1072.,986.),(1061.,996.),(1030.,992.),(1029.,979.),(1012.,976.),
      (1026.,966.),(1035.,958.),(1041.,949.),(1041.,939.),(1050.,934.),
      (1059.,925.)]


def openings(basin):
    import shapely as sh
    from terrain import pts,chaikin
    main=sh.Polygon(chaikin(pts(CORE),3,True))
    north=sh.LineString(chaikin(pts([(1054.,828.),(1050.,863.),(1053.,877.),
                       (1044.,892.),(1044.,906.),(1048.,918.),(1063.,921.)]),2)).buffer(2.216)
    # Three narrow cuts break up the reed beds.
    cuts=[sh.LineString(chaikin(pts(v),2)).buffer(w) for v,w in [
        ([(1053.,877.),(1057.,883.),(1067.,879.)],2.286),
        ([(1049.,924.),(1042.,927.),(1016.,948.)],1.97),
        ([(1037.,950.),(1021.,966.),(1001.,964.)],1.42)]]
    return sh.union_all([main,north,*cuts]).intersection(basin)
