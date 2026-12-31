"""Common camera windows for star and avenue comparisons."""


def windows():
    """Production views plus deliberately separate local rear diagnostic."""
    from aster import LAWN,AVENUE,EAST,DRONE
    from forecourt import VANTAGE
    from crown import GARDEN,LIBRARY,WINTER,HOLD
    rear=(*VANTAGE[:4],2.207,VANTAGE[5])
    return {
        "StarPhoto":("421451","photo1280",DRONE,4032,1536,749,1220,1450),
        "StarEdges":("421451","photo1280",DRONE,8064,3557,3682,1570,689),
        "StarSetting":("421451","photo1280",DRONE,1920,0,0,1920,1080),
        "StarFace":("1-03","f",LAWN,800,0,0,800,800),
        "StarArch":("1-03","f",LAWN,5120,1990,1670,1230,1312),
        "StarAbove":("1-08","f",AVENUE,4224,1789,1787,1172,943),
        "StarDeck":("1-08","f",AVENUE,8448,4134,5124,1277,451),
        "StarPavers":("1-18","f",VANTAGE,800,0,0,800,800),
        "StarBack":("1-18","b",VANTAGE,800,0,0,800,800),
        "StarLocal":("1-18","b",rear,800,0,0,800,800),
        "StarRibs":("1-18","b",rear,5120,2131,1504,1048,1312),
        "StarEast":("1-07","f",EAST,5238,1710,3593,918,1067),
        "StarGarden":("1-07","l",GARDEN,5238,1710,3593,918,1067),
        "StarLibrary":("1-09","r",LIBRARY,5238,3259,2654,837,732),
        "StarRoof":("3-12","r",WINTER,7398,4807,4362,772,671),
        "StarTip":("3-13","r",HOLD,7486,4440,4068,783,637),
        "StarSteps":("model","f",(2.5,86.2,-1.88,0.,4.1,0.),1152,0,259,1152,648),
        "StarShaft":("model","f",(2.5,77.26,-1.218,0.,16.4,0.),1152,0,259,1152,648),
        "StarExit":("model","f",(2.5,69.22,-1.52,0.,6.3,0.),1152,0,259,1152,648),
        "StarEastEye":("model","f",(12.15,84.,.313,-43.,-.6,0.),1152,0,259,1152,648),
    }
