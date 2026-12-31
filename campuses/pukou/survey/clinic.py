"""Local metric estimates from clinic_fit. X east, Y north before grid rotation."""
import upper
import gables

# South three-storey wing. The east end steps towards the garden.
EAST,RETURN,SOUTH,BACK=-574.7364,-576.7627,67.4195,80.5697
WEST,FRONT_N,TOP=-622.8512,85.2244,15.8382
STEP=72.7750
# Lower north wing. The inside corner steps towards the court.
NE,NS,NN,NW=-573.1217,97.3727,107.6018,-623.4906
END,LOW,NOTCH,TIP=97.5812,11.2256,-609.1447,91.9223
# Compound stair tower and open footbridge.
TE,TS,TN,TW=-605.2376,75.5538,85.9129,-609.3137
ELBOW,KNEE,HIGH=-612.8197,80.9773,19.6084
BX,BY,BRIDGE=-607.5420,92.1047,7.3975
# Raised south frame.
FE,FS,FN,FW,FRAME=-586.4266,64.5459,74.3024,-619.1132,17.0569

EYE=(-651.7614268,-96.4645562,4.179034,91.4983988,-.6151688,.3474077)
OFFSETS=((.0519211,-.0304495,.2796679),(-.0289587,.080961,.1430901),
         (.1151896,.1053789,.1551936),(-.1545723,-.3166176,.13795),
         (-.118151,.1752785,-.0477374))


def cameras():
    for pose,offset in zip((upper.WEST,gables.COURTS,gables.GYM,upper.AIR,gables.BAMBOO),OFFSETS):
        yield (*pose[:3],*(a+b for a,b in zip(pose[3:],offset)))


def windows():
    a,b,c,d,e=cameras()
    return {
        "clinicCourt":("3-05","l",a,6252,2652,3789,1137,758),
        "clinicStair":("3-11","l",b,3917,461,2074,1152,461),
        "clinicEast":("3","l",c,4477,1086,2442,1085,543),
        "clinicRoof":("3-13","f",d,5222,0,3072,1229,614),
        "clinicSouth":("2-17","b",e,5222,0,3686,922,922),
        "clinicFront":("3-08","f",EYE,1536,307,307,1075,614),
        "clinicFull":("3-08","f",EYE,640,0,0,640,640),
        "clinicNorthLane":("3-08","l",EYE,640,0,0,640,640),
        "clinicSouthLane":("3-08","r",EYE,640,0,0,640,640),
    }
