"""3-09, the passage between former Dining Hall 8 and Yuying Road.

Avenue coordinates before grid rotation, heights relative to the
auditorium threshold. Values are optical estimates and can be revised.
"""
import upper
import gables

# Shared solution from bath_fit.solve()[0], with the four existing
# airborne stations fixed, including their original rotations.
W,E,N,S,H,J=-408.7804855,-396.3313107,-70.0165605,-94.5633831,16.8330341,2.9976224
TW,TE,TN,TS,TZ=-404.7076677,-400.4386757,-79.351217,-82.7247306,18.4501172
A,B,LINTEL,BANNER,SILL=-85.6086019,-79.9411489,9.3566458,11.3494142,6.2198991
BACK,LOW=-413.6995545,12.2686034
EYE=(-391.2467726,64.2816079,6.9723442,178.4937964,.5113561,.5758493)


def dimensions():
    return (W,E,N,S,H,J,TW,TE,TN,TS,TZ,A,B,LINTEL,BANNER,SILL,BACK,LOW,*EYE)


def windows():
    return {
        "bathRoof":("3-13","d",upper.AIR,4352,768,2048,1280,1536),
        "bathRear":("2-17","b",gables.BAMBOO,6200,4012,5470,1096,730),
        "bathTank":("3-12","l",gables.WINTER,5222,2119,3561,860,785),
        "bathEast":("2-08","l",gables.LANE,6000,4735,3998,1024,724),
        "bathSouth":("3-09","f",EYE,830,0,0,830,830),
        "bathShop":("3-09","f",EYE,1612,645,180,967,1030),
        "bathNorth":("3-09","b",EYE,746,0,0,746,746),
        "bathPalms":("3-09","b",EYE,3174,873,1136,1020,591),
        "bathDorm":("3-09","l",EYE,720,0,0,720,720),
        "bathWing":("3-09","r",EYE,740,0,0,740,740),
        "bathCrown":("3-09","u",EYE,816,0,0,816,816),
    }
