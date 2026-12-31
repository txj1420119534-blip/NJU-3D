"""Common camera windows for star and avenue comparisons."""

# Radius and height above adjacent pavers for a low lip and three
# uninterrupted stone courses. The risers exceed ordinary stair height.
DRUMS=((7.54,.053),(6.077,.367),(3.811,.681),(2.356,.995))


# Half-travel over which eye motion follows a high stone ledge. The
# rendered risers themselves remain vertical and fully measurable.
EYE_HALF=.257


def look(path,s):
    """Keep the metal crown in view, glance down, then look under the arch.

    Distances are path metres from the first hedge. The round trip around
    the pillar keeps the same yaw in the viewer and the continuous film.
    """
    import numpy as np
    def blend(a,b):
        x=np.clip((s-a)/(b-a),0.,1.)
        return x*x*(3.-2.*x)
    eye=path[:,:3]
    a,b,_=(path[:,3:6]-eye).T
    yaw=np.arctan2(a,b)
    pitch=(13.24+1.66*blend(1.1,7.19)-15.9*blend(8.89,12.38)
           +22.3*blend(12.38,18.12)-15.26*blend(18.923,23.325)
           -4.4*blend(25.1,27.88)*blend(32.2,29.31))
    # End facing down the avenue between the southern ribs, after
    # the left-hand side of the pillar can no longer block the view.
    turn=blend(29.91,35.924)
    back=np.arctan2(2.16-eye[:,0],-97.631-eye[:,1])
    yaw+=turn*np.arctan2(np.sin(back-yaw),np.cos(back-yaw))
    pitch-=9.57*turn
    path[:,3:6]=eye+5.3*np.c_[np.sin(yaw),np.cos(yaw),np.tan(np.radians(pitch))]
    path[:,6]=15.816+3.529*blend(14.4,19.7)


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
