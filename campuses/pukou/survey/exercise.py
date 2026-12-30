"""Outdoor exercise area. P34, local coordinates relative to banks.PAD.

Source readings on the native K and J crops are in banks_fit. The first
rank is the regularized two-view estimate. Portable frames in the second
rank are deliberately offset, following the K view. Heights other than
the fixed parallel bars are typological estimates, not construction data.
"""
from math import pi,cos,sin
import banks as b
import hoop_steps as hs
import sentry_site
import west_runoff
import bays

KEY="sportAnnex"
HIGH=1.4655
FRAME=1.409
LADDER=2.366
RUNGS=2.272
FIXED=[(-13.4382+2.96516*i,6.9424-.03161*i) for i in range(10)]
PORTABLE=((-14.61,-.53),(-11.46,.57),(-7.69,.35),(-4.15,.55),(-1.38,.88),
          (1.82,.49),(4.35,.41),(8.48,1.21),(11.72,1.),(14.7,.71))
BAYS=[(-9.403+5.42*i,-4.767-.045*i) for i in range(5)]
MONKEY=((11.624,11.634,0.),(-14.62,-9.876,pi/2),(-10.53,-9.858,pi/2))
BARS=((-14.737,11.748,10),(-7.527,-8.318,5),(3.744,-8.381,5),(-6.17,-11.754,10))
PITCH=2.038


def guide(site):
    import inlet,press,stand_trees
    import poly_site,net_site
    return dict(xishan=sentry_site.guide(),nets=net_site.config(),red=poly_site.config(),press=press.guide(),sides=stand_trees.SIDES,pad=b.PAD,mat=b.TREAD+.004,yard=b.YARD,court=b.COURT,
                steps=hs.OPTIONS,promenade=inlet.datum(),turn=stand_trees.tie(site))


def level(x,y,base,student,turn=None):
    if student is not None and -377.<x< -324. and 68.<=y<101.:
        from student_entries import height
        h=height(student,x,y)
        if h is not None:return h
        # walks.elevation already adds 73 mm to the terrain. Join the
        # 94 mm thick Siyuan South asphalt only once at the start.
        if x< -368. and y>94.:return base+.021
    if student is not None and -387.<x< -290. and 45.<y<68.:
        from student_entries import height
        h=height(student,x,y)
        if h is not None:return h
        if y>56.:return base+.013
    if student is not None and -478.1<x< -434. and 106.<y<128.:
        from student_entries import height
        h=height(student,x,y)
        if h is not None:return h
        if y>119.:return base+.015
    if -509.<x< -470. and 119.<y<189.:
        h=sentry_site.surface(x,y,base)
        if h is not None:return h
    if -578.<x< -391. and 263.<y<398.:
        import net_site
        h=net_site.top(*net_site.local(x,y))
        if h is not None:return h
    if x< -337. and y>302.:
        import poly_site
        h=poly_site.top(*poly_site.local(x,y))
        if h is not None:return h
    if turn and -364.<x< -352. and 284.<y<287.:
        import stand_trees
        h=stand_trees.top(turn,x,y)
        if h is not None:return h
    if -359.<x< -342. and 129.<y<287.:
        import inlet as q
        import press
        if q.SOUTH<=y<=q.NORTH and q.start(y)<=x<=q.east(y):return q.top(y)
        z=press.surface(x,y)
        if z is not None:return z
        if x>=press.toe(y) and press.SOUTH<=y<=press.NORTH:return press.f.Z+.027
    if -364.<x< -352. and 202.<y<285.:
        import inlet,stand_trees
        for left,a,w,h in stand_trees.SIDES:
            if a<=y<=w and left<=x<=inlet.start(y):return h
    if -467.<x< -430. and 124.<y<136.:
        h=hs.height(x,y)
        if h is not None:return h
        if student is not None:
            from student_entries import height
            h=height(student,x,y)
            if h is not None:return h
    if b.within(x,y):return b.COURT
    u,v=b.local(x,y)
    if abs(u)<=b.PAD[2]/2 and abs(v)<=b.PAD[3]/2:return b.TREAD+.004
    if abs(u)<=b.PAD[2]/2+2.11 and abs(v)<=b.PAD[3]/2+2.11:return base+.024
    return base


def walks():
    import inlet
    import poly_site
    import lanshan
    import press
    import stand_trees
    yield from press.walks()
    yield from sentry_site.walks()
    yield from west_runoff.walks()
    yield from bays.walks()
    import eight_lane
    yield from eight_lane.walks()
    yield from stand_trees.walks()
    yield from lanshan.walks()
    yield from poly_site.walks()
    import net_site
    yield from net_site.walks()
    yield from inlet.walks()
    yield from hs.walks()
    yield "BankGap","球场 · 树池之间横穿至东侧",1.323,[
        (-462.823,191.679),(-462.456,195.871),(-462.683,198.94),(-462.472,200.41),
        (-462.058,201.11),(-461.312,201.49),(-459.685,201.617),(-455.471,201.648),
        (-450.944,201.706),(-445.755,201.771),(-441.104,201.672),(-437.643,201.577),
        (-435.384,201.583),(-434.629,201.673),(-433.962,202.037),(-433.698,203.12),
        (-433.485,205.38),(-432.625,210.31),(-433.939,215.012)]
    rows=[(-18.26,-2.873),(-16.04,-2.912),(-12.,-2.84),(-7.34,-2.68),(-3.16,-2.64),
          (-1.61,-2.552),(-.618,-2.34),(-.118,-1.848),(.027,-1.21),(.043,.27),(.038,1.57),
          (-.036,3.536),(-.092,5.388),(-.113,7.61),(-.077,8.269),(.055,8.733),
          (.468,9.202),(1.297,9.489),(2.431,9.558),(5.484,9.61),(10.56,9.577),
          (14.81,9.561),(17.74,9.507)]
    low=[(-.068,-16.399),(-.058,-14.54),(-.034,-13.55),(.057,-13.166),(.534,-12.836),
         (.926,-12.561),(1.019,-12.214),(1.018,-11.616),(1.118,-11.114),
         (1.487,-10.685),(2.241,-10.378),(2.798,-9.936),(3.045,-9.43),
         (3.097,-8.826),(3.103,-8.031),(2.977,-7.353),(2.647,-6.929),
         (1.823,-6.696),(.34,-6.575),(-2.33,-6.57),(-6.441,-6.436),
         (-10.693,-6.348),(-14.74,-6.32),(-18.138,-6.341)]
    for k,t,row in (("BankRows","训练场 · 肋木边穿过双杠",rows),
                    ("BankBars","训练场 · 从南侧步道绕过单杠",low)):
        yield k,t,1.173,[b.world(*p) for p in row]


def gaze(key,x,y,z,a,d,h,s,blend):
    if key.startswith("BankEleven"):return a,d,z-.131
    if key.startswith("BankEight"):
        # Follow the fall of the next flight. Look across the retaining
        # wall on the long side pass, then along the posts at the gate.
        angle=0.
        if key=="BankEightLane":
            angle=-.433*blend(s,3.,11.)*blend(s,29.,22.)
            angle-=.558*blend(s,31.,39.)*blend(s,55.,48.)
            angle+=.336*blend(s,72.,86.)
        if key=="BankEightBack":
            angle=1.398*blend(y,58.371,63.935)*blend(x,-338.73,-336.29)
        u,v=a-x,d-y
        ahead=h-z-.23
        pitch=(.691 if ahead<0 else .351)*ahead-.224
        return x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle),z+pitch
    if key=="BankRunoff":
        return west_runoff.gaze(x,y,z,a,d,s,blend)
    if key.startswith("BankXishan"):
        return sentry_site.gaze(key,x,y,z,a,d,s,blend)
    if key in ("BankNetLane","BankRally","BankVolleys"):
        import net_site
        return net_site.gaze(key,x,y,z,a,d,s,blend)
    if key in ("BankCentre","BankCentreOut"):
        from poly_site import local
        u,v=local(x,y)
        if key=="BankCentre":
            tilt=blend(v,-16.,-13.)*blend(v,-6.,-11.)
            return a,d,z-.291+.905*tilt
        return a,d,z-.193-.741*blend(v,-.5,-1.4)*blend(v,-4.,-2.1)
    if key=="BankService":
        from poly_site import local
        u,v=local(x,y)
        sweep=blend(u,-27.,-20.)*blend(u,22.,15.)*blend(v,25.,28.)
        turn=1.041*sweep-.556*blend(v,0.,5.)*blend(v,19.,13.)
        return x+(a-x)*cos(turn)-(d-y)*sin(turn),y+(a-x)*sin(turn)+(d-y)*cos(turn),z-.082
    if key in ("BankNorth","BankLane"):
        from lanshan import gaze
        return gaze(key,x,y,z,a,d,s,blend)
    if key in ("BankSouthSeats","BankNorthSeats","BankPodium","BankPodiumDown","BankStandLoop"):
        turn=0.
        if key=="BankPodium":
            turn=-1.19*blend(y,203.33,207.66)*blend(y,216.2,211.54)
        if key=="BankStandLoop":turn=-.624*blend(y,193.,198.)*blend(y,227.,211.)
        return x+(a-x)*cos(turn)-(d-y)*sin(turn),y+(a-x)*sin(turn)+(d-y)*cos(turn),z-.418
    if key=="BankAisles":
        turn=-.864*blend(s,1.34,4.7)*blend(s,10.18,7.3)-.613*blend(y,239.,246.)*blend(y,273.,263.)
        return x+(a-x)*cos(turn)-(d-y)*sin(turn),y+(a-x)*sin(turn)+(d-y)*cos(turn),z-.182
    if key=="BankSlope":return a,d,z-.216
    if key=="BankReconnect":return a,d,z-.371
    if key=="BankVerge":
        turn=-.668*blend(s,45.,49.)*blend(s,67.,60.)
        return x+(a-x)*cos(turn)-(d-y)*sin(turn),y+(a-x)*sin(turn)+(d-y)*cos(turn),z-.28
    if key in ("BankFlight","BankReturn"):
        head=blend(y,130.,132.4)*blend(y,138.8,134.45)
        return a,d,z-.119-head*(.941 if key=="BankFlight" else .751)
    if key=="BankGap":
        view=blend(s,27.,30.)*blend(s,39.,36.)
        return a,d,z-.219-.314*view
    # Glance across the handrails while preserving the walking tangent.
    if key=="BankRows":
        turn=.438*blend(s,0.,3.)*blend(s,12.,8.)-.79*blend(s,31.,35.)
    else:turn=.467*blend(s,11.1,15.)*blend(s,25.,21.)
    dx,dy=a-x,d-y
    return x+dx*cos(turn)-dy*sin(turn),y+dy*cos(turn)+dx*sin(turn),z-.339


def cameras(c):
    for name,title,eye,target,f in (
        ("BankLow","单杠南侧望向云梯",(-5.719,-9.942,1.66),(-14.503,-9.871,1.51),22),
        ("BankCross","两排双杠间南望",(-.071,10.13,1.66),(-.071,-2.51,1.13),24),
        ("BankWall","肋木与双杠",(-14.983,-3.037,1.66),(-5.173,-2.509,1.263),22),
        ("BankIron","固定双杠",(-.094,5.704,1.66),(1.328,7.884,1.388),24),
        ("BankAlong","中部器材回望",(6.622,3.572,1.66),(-2.847,3.513,1.006),23),
        ("BankPlan","器材区南看",(2.217,-20.117,27.98),(.08,-1.434,.14),19),
        ("BankRungs","北侧云梯",(7.62,9.248,1.66),(12.214,11.682,1.646),24)):
        c.camera(name,"训练场 · "+title,(*b.world(*eye[:2]),b.TREAD+eye[2]),
                 (*b.world(*target[:2]),b.TREAD+target[2]),f)
