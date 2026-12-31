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


def sensor_cameras():
    for pose,offset in zip((upper.WEST,gables.COURTS,gables.GYM,upper.AIR,gables.BAMBOO),OFFSETS):
        yield (*pose[:3],*(a+b for a,b in zip(pose[3:],offset)))


def windows():
    a,b,c,d,e=sensor_cameras()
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

# Remaining stock dimensions use the frontage at 3-08 and a levelled
# apron. The three west steps and the short side ramp serve the same sill.
KEY="clinic"
GRADE=2.60
ROAD=GRADE+.077
APR=2.806
SILL=3.302
ENTRY=-620.104
CORE=TW
DOOR=88.324
GAP=.884
STOOP=-623.273
RUN=.341
RISERS=3
TOE=STOOP-RUN*RISERS
RISE=(SILL-APR)/RISERS
HEAD=5.729
RAMP_Y=91.885
RAMP_END=95.874
DECK=7.011
TURN=2.345
HIGHER=14.861
BASE=2.38
WALL="ivory"
NORTH_WALL="clinic_plaster"
# Rear threshold and its small landing. Proportions inferred from
# 3-13 and 2-17; neither view resolves individual nosings.
SIDE=-578.63
SIDE_Z=3.256
SIDE_RUN=.34
SIDE_LANDING=1.314
SIDE_TOE=NS-SIDE_LANDING-3*SIDE_RUN
SIDE_WIDTH=2.41
SIDE_RISE=(SIDE_Z-ROAD)/4


def rear_level(x,y):
    if SIDE_TOE<=y<=NS and abs(x-SIDE)<SIDE_WIDTH/2:
        return ROAD+sum(y>=SIDE_TOE+j*SIDE_RUN for j in range(4))*SIDE_RISE
    return ROAD


def apron(x):
    t=max(0.,min(1.,(x+649.75)/18.75))
    return ROAD+.010+(APR-ROAD-.010)*t


def curb_opening():
    from shapely import box
    return box(-650.54,78.42,-648.30,108.67)


def polygons():
    """Exterior shells, separated from the three-storey stair stack."""
    from shapely import box,union_all
    tower=union_all([box(ELBOW,TS,TE,KNEE),box(TW,KNEE,TE,TN)])
    south=union_all([box(WEST,SOUTH,RETURN,STEP),box(WEST,STEP,EAST,BACK),
                     box(WEST,BACK,TW,FRONT_N)]).difference(tower)
    north=union_all([box(NW,END,NOTCH,NN),box(NOTCH,NS,NE,NN),
                     box(ENTRY,TIP,NOTCH,END)])
    return south,north,tower


def cameras(c):
    for key,name,eye,aim,lens in (
        ("Road","金陵大道",(-651.76,96.46,4.34),(-619.76,89.51,6.37),19.),
        ("Entry","西立面与门廊",(-638.01,90.641,4.43),(-620.74,90.17,7.19),18.4),
        ("Ramp","西侧斜坡",(-625.993,96.035,4.441),(-621.45,89.63,3.997),21.8),
        ("Sill","台阶到门厅",(-626.286,88.351,4.466),(-618.35,88.315,4.748),20.3),
        ("Hall","门厅 · 入口以内推定",(-617.851,88.735,4.962),(-612.215,88.416,4.955),18.1),
        ("Exit","门厅内回望台阶",(-615.746,87.981,4.962),(-623.553,88.723,4.678),19.6),
        ("Court","东侧内院",(-573.8,88.385,4.334),(-609.71,87.693,8.186),24.),
        ("Bridge","连桥与外梯",(-596.742,89.272,4.361),(-609.71,90.651,7.54),21.),
        ("Lane","竹山径支路",(-570.534,59.336,4.35),(-572.214,86.851,5.747),24.),
        ("Sky","南翼屋架",(-554.73,49.531,39.75),(-598.372,85.022,7.074),28.)):
        c.camera("Clinic"+key,"校医院 · "+name,eye,aim,lens)
    # Include the lower three-step entrance in both long elevations.
    mid=-600.186
    for side,name,x,y,scale in (("W","西立面",-704.,86.,53.),("E","东侧院落",-487.,86.,53.),
                                ("N","北侧",mid,187.,61.84),("S","南侧",mid,-26.,61.84)):
        c.camera("Clinic"+side+"Ortho","校医院 · "+name+"正投影",(x,y,11.147),(mid,86.,11.147),
                 ortho=scale)


KEYS=("ClinicSteps","ClinicRampUp","ClinicGarden")


def guide():
    return dict(paving=[-649.75,-631.,ROAD+.01,APR,78.421,108.67],
                step=[TOE,RUN,RISERS,SILL,STOOP,FRONT_N,RAMP_Y],
                slope=[STOOP,STOOP+1.474,RAMP_Y,RAMP_END],
                hall=[ENTRY,CORE,DOOR,GAP,TIP],north=[NW,END,WEST],
                link=[-630.968,-627.717,111.869])


def level(x,y,base):
    if FRONT_N<=y<=RAMP_Y and TOE<=x<=CORE:
        return APR+RISE*min(RISERS,1+int((x-TOE)/RUN))
    if STOOP<=x<=STOOP+1.474 and RAMP_Y<=y<=RAMP_END:
        return SILL+(APR-SILL)*(y-RAMP_Y)/(RAMP_END-RAMP_Y)
    if -630.968<=x<=-627.717 and 108.67<=y<=111.869:
        return APR+(ROAD-APR)*(y-108.67)/(111.869-108.67)
    if -649.75<=x<=(WEST if y<FRONT_N else ENTRY if y<END else NW) and 78.421<=y<=108.67:
        return apron(x)
    return base


def walks():
    into=[(-654.752,95.954),(-651.79,94.829),(-646.3,92.72),(-639.867,90.146),
          (-634.317,88.871),(-629.376,88.445),(-625.963,88.36),
          (-624.56,DOOR),(STOOP,DOOR),(-621.272,DOOR),(ENTRY,DOOR),(-618.511,DOOR),
          (-616.253,88.396),(-614.046,88.46),(-612.062,88.521)]
    slope=[(-649.143,101.308),(-644.097,100.545),(-637.83,99.417),(-632.376,98.12),
           (-627.936,97.48),(-624.741,97.346),(-623.423,97.121),(-622.629,96.618),
           (-622.319,95.985),(-622.292,95.245),(-622.28,93.081),(-622.184,92.079),
           (-621.861,91.23),(-621.408,89.825),(-621.132,88.966),(-620.683,88.517),
           (-620.11,88.341),(-618.768,88.307),(-616.268,88.58),(-613.465,88.689)]
    garden=[(-637.831,90.413),(-633.126,95.452),(-630.57,99.568),(-629.754,102.573),
            (-629.457,106.42),(-629.394,108.663),(-629.107,110.48),(-628.004,111.469),
            (-625.96,111.913),(-619.71,112.037),(-604.665,111.968),
            (-583.769,111.916),(-575.05,111.943),(-572.454,111.741),
            (-570.749,110.846),(-569.967,109.133),(-569.837,105.834),
            (-569.962,98.124),(-570.216,93.27),(-570.396,91.392),
            (-571.264,89.728),(-572.815,88.863),(-575.066,88.592),
            (-584.047,88.538),(-593.94,88.512),(-603.881,88.648)]
    return [(KEYS[0],"校医院 · 金陵大道经三级台阶入门厅",1.217,into),
            (KEYS[1],"校医院 · 北侧斜坡入门厅",1.039,slope),
            (KEYS[2],"校医院 · 绕北翼到东院看连桥",1.481,garden)]


def gaze(key,x,y,z,u,v,h,distance,blend):
    if key==KEYS[0]:
        t=blend(x,-635.81,-628.26)
        a=blend(x,-627.183,-621.087)
        u+=(-620.271-u)*(1.-t)
        v+=(90.767-v)*(1.-t)
        h+=((7.671-t*3.329)-h)*(1.-a)
    elif key==KEYS[1]:
        t=blend(x,-633.47,-625.791)
        u+=(-620.29-u)*(1.-t)
        v+=(91.589-v)*(1.-t)
        h+=(7.514-h)*(1.-t)
        h-=.243*blend(x,-627.,-624.417)*blend(y,89.476,92.167)
    else:
        look=blend(distance,0.,7.412)*blend(distance,19.281,14.41)
        u+=look*(-620.55-u)
        v+=look*(94.312-v)
        h+=look*(7.919-h)
        side=blend(distance,25.74,32.21)*blend(x,-580.41,-588.07)
        v-=3.026*side
        h+=1.574*side
        yard=blend(x,-569.913,-579.31)*blend(y,94.,89.)*blend(distance,61.,84.)
        v+=yard*(90.434-v)
        u+=yard*(CORE-u)
        h+=yard*(8.671-h)
    return u,v,h
