"""Editable local dimensions for the two arts courts in metres."""
from math import radians,cos,sin

GRADE=-2.02
PAVING=-1.937
CENTER=-353.869
GALLERY=-258.05
STREET=-241.
EYE=(-240.988535,355.212347,PAVING+1.566662,126.615421,.056153,-.878335)
HORIZON=(.07503285,.99915276)
AIR=(-328.233007,264.719806,25.873925,-9.18626,.023585,-.394225)
RIG=(("north",0.,7.),("west",270.,9.),("south",180.,3.),("salon",124.,6.))


def views():
    # Rectilinear study views in the working frame. Preserve camera height.
    x,south,z=EYE[:3]
    for key,heading,pitch in RIG:
        a,b=radians(heading),radians(pitch)
        yield ("2-15_"+key,key,(x,-south,z),
               (x+20.*sin(a)*cos(b),-south+20.*cos(a)*cos(b),z+20.*sin(b)),24.)

# Estimated uniform stair geometry. The bottom edge precedes the first nose.
MOON=-339.54
FOOT=-343.084
STEP=.284
LIFT=.144
DECK=5*LIFT
START=-237.766
END=-228.61
RAMP=-340.637
RECESS=.228
HALF=.818
SILL=.011

GALLERY_TOE=4.589
TREAD=.333
GALLERY_DECK=.38
SALON_X=-218.619
SALON_Y=-370.209
SALON_TOE=SALON_X-2.257
SALON_RISE=.122
SALON_STEP=.26
SALON_DECK=GRADE+.061+3*SALON_RISE
META=dict(y=CENTER,x=GALLERY,x0=STREET,z=PAVING,toe=GALLERY_TOE,tread=TREAD,
          platform=GALLERY_DECK,foot=FOOT,step=STEP,moon=MOON,deck=DECK,
          start=START,end=END,ramp=RAMP,half=HALF,sill=SILL,
          salon=[SALON_TOE,SALON_Y,SALON_STEP,SALON_RISE,SALON_DECK])
PASSAGE=[(-241,-381.91),(-241,-376.1),(-241,-372.1),(-241,-366.52),(-241,-360.33)]
TURN=[(-241.37,CENTER-2.269),(-243.62,CENTER-.202),(-245.717,CENTER)]
SPAN=[(x,CENTER) for x in (-248.32,-251.63,-253.547,-255.46,-259.07,-261.58,
                          -263.61,-266.49,-273.36,-282.7)]
THRESHOLD=[(STREET,y) for y in (-340.162,-339.728,-339.005,-338.234,-336.79)]
WALKS=(
    ("ArtWalk","艺术楼门楼至原道为美廊",1.34,PASSAGE+TURN+SPAN),
    ("ArtEntry","艺术院 · 月洞门正阶入门厅",1.12,PASSAGE+[
        (STREET,y) for y in (-355.212,-350.814,-347.382,-345.548,-344.043,-343.119,
                              -342.13,-341.29)]+THRESHOLD),
    ("ArtRamp","艺术院 · 东侧坡道和月洞门",.962,
        [(x,RAMP) for x in (-226.386,-227.761,-229.017,-231.921,-234.189,-236.174,
                             -237.704,-238.678,-239.556,-240.257)]+
        [(-240.667,-340.458),(-240.896,-340.277)]+THRESHOLD),
    ("ArtReturn","艺术院 · 西庭穿廊回望门楼",1.243,(PASSAGE+TURN+SPAN)[::-1]),
    ("ArtSalon","艺术院 · 石桌经庭坪至沙龙",1.133,
        [(-241,-369.553),(-241,-365.04),(-240.143,-362.238),
         (-238.491,-360.936),(-236.514,-360.693),(-234.302,-360.592),
         (-232.483,-360.485),(-230.491,-360.677),(-228.597,-360.783),
         (-227.506,-361.34),(-226.807,-362.721),(-226.319,-364.302),
         (-225.797,-366.44),(-224.781,-368.778),(-223.217,-369.873),(-221.739,-370.18),
         (-221.018,SALON_Y),(-220.203,SALON_Y),(-219.798,SALON_Y)]),
    ("ArtNorth","艺术院 · 从南门楼穿过西庭到孔子路",1.245,
        PASSAGE+TURN+SPAN[:6]+[(-262.47,CENTER),(-263.491,-353.486),(-264.86,-351.32),
          (-267.398,-347.666),(-269.02,-345.31),(-272.191,-345.027),
          (-280.322,-344.957),(-285.26,-344.88),(-291.01,-348.42),(-292.53,-351.41),
          (-298.55,-351.36),(-302.45,-350.13),(-312.34,-345.86),
          (-318.03,-341.63),(-323.791,-336.27),(-325.61,-333.78),(-325.5,-327.844),
          (-325.45,-323.086),(-325.44,-318.124)]))


def height(x,y):
    """Match the blended viewer foot height. Z from PAVING, not terrain."""
    def scale(value,start,end):
        return min(1.,max(0.,(value-start)/(end-start)))
    if SALON_TOE-.45<x<SALON_X and abs(y-SALON_Y)<1.702:
        return SALON_DECK-3*SALON_RISE*scale(x,SALON_TOE+2.5*SALON_STEP,SALON_TOE-.5*SALON_STEP)
    d=abs(x-GALLERY)
    if abs(y-CENTER)<2.03 and d<GALLERY_TOE+.18:
        return PAVING+.021+(GALLERY_DECK-.021)*scale(GALLERY_TOE-d,-.5*TREAD,2.5*TREAD)
    if abs(y-CENTER)<1.787 and -297.51<x<-243.94:return PAVING+.021
    if abs(y-RAMP)<HALF+.045 and START<=x<=END+1.691:
        return PAVING+DECK+(SILL-DECK)*scale(x,START,END)
    if abs(x-STREET)<3.311 and FOOT-STEP*.5<y<MOON:
        return PAVING+DECK*scale(y,FOOT-.5*STEP,FOOT+4.5*STEP)
    if abs(x-STREET)<2.377 and MOON<=y< -334.68:return PAVING+DECK
    if abs(x-STREET)<2.82 and -375<y<FOOT:return PAVING+.003


def gaze(key,x,y,z,u,v,h,s,blend):
    if key in ("ArtWalk","ArtNorth"):
        h+=.336*blend(y,-382,-365)*blend(x,-254,-249)
        h+=.422*blend(y,-371,-363)*blend(y,-356,-359)
    if key=="ArtEntry":
        h+=.591*blend(y,-374,-359)*blend(y,-346,-352)
        h-=.402*blend(y,-340,-338.84)
        if y>-341.3:v=min(v,-334.87)
    if key=="ArtRamp":
        h-=.35*blend(x,-238.7,-240.65)
        v=min(v,-334.882)
    if key=="ArtReturn":h+=.361*blend(x,-282,-274)*blend(x,-262,-266)
    if key=="ArtSalon":
        f=blend(x,-235,-229)*blend(y,-365,-361)
        h-=.634*f
        h+=.71*blend(x,-228,-223)*blend(x,-220.3,-222.8)
        if x>-222.8:
            u=min(u,-219.088)
            v=SALON_Y
            h+=(-.188-h)*blend(x,-222.8,-220.29)
    if key=="ArtNorth":h+=.423*blend(x,-264,-275)*blend(y,-338,-346)
    return u,v,h
