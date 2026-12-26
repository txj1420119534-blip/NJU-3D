"""Inferred office partitions and end stairs, constrained by both published plans."""
import north_lobby as room
from north_lobby import F1, F2, TOP, RISE
from dimensions import SPAN, DEPTH

END = SPAN/2-.5
BACK = DEPTH/2-.5
# Transverse wing walls stop at paired stair lobbies.
TURN = 24.575


def communicating_door(g,x,z,roof):
    """The paired small south bays communicate internally on both levels."""
    centre = -6.025
    for a,b in ((-BACK,centre-.504),(centre+.504,-2.37)):
        g.box('lime',x,(a+b)/2,(z+roof)/2,.18,b-a,roof-z)
    g.box('lime',x,centre,(z+2.78+roof)/2,.18,1.008,roof-z-2.78)
    g.box('oak_post',x,centre,z+1.114,.086,.932,2.189)
    for s in (-1,1):
        g.box('oak_post',x,centre+s*.489,z+1.397,.212,.078,2.794)
        g.box('bronze',x+s*.062,centre+.337,z+1.01,.028,.116,.271)
        g.rod('bronze',(x+s*.058,centre+.337,z+1.018),(x+s*.135,centre+.337,z+1.018),.032)
    g.box('veneer',x,centre,z+1.477,.106,.725,1.156)
    g.box('veneer',x,centre,z+.481,.106,.725,.551)
    g.box('glass',x,centre,z+2.475,.023,.919,.55)
    for base in (2.208,2.777):
        g.box('oak',x,centre,z+base,.222,1.124,.079)


def offices(g,side,z,roof):
    h = roof-z
    # Door bays are cut into the partition, not applied on top of a wall.
    for sign,y,centres in ((1,1.53,(6.785,16.00)),(-1,-2.37,(6.905,13.455,16.39))):
        # The second-floor central room has a separate offset entrance.
        if sign==1 and side==1 and z==F2:
            centres = (4.249,*centres)
        a = 1.047 if sign>0 and z==F1 else (2.22 if sign<0 else 0.)
        for door in (*centres,None):
            b = door-1.047 if door else TURN
            length = b-a
            x = (a+b)*side*.5
            g.box('lime',x,y,z+h/2,length,.209,h)
            g.box('dado',x,y-sign*.114,z+.566,length,.034,1.132)
            for t,d,m,w in [(1.145,.145,'oak',.054),(1.08,.139,'stone',.043),
                            (.099,.144,'jade',.188),(.199,.133,'stone',.023)]:
                g.box(m,x,y-sign*d,z+t,length,.041,w)
            if door:
                g.box('lime',side*door,y,z+(h+2.96)/2,2.094,.209,h-2.96)
                room.opening(g,side*door,y,z,False)
                a = door+1.047
        for x in ((5.625,14.82,TURN) if sign>0 else (9.82,14.875,19.34,TURN)):
            if x==19.34:
                communicating_door(g,side*x,z,roof)
                continue
            g.box('lime',side*x,(y+sign*BACK)/2,z+h/2,.18,BACK-abs(y),h)

    for v in (-1,1):
        door = 25.72
        room.opening(g,side*door,3.11*v,z,False)
        g.box('lime',side*door,3.11*v,z+(h+2.96)/2,2.094,.209,h-2.96)
        g.box('lime',side*(END+26.767)/2,3.11*v,z+h/2,END-26.767,.209,h)
        for pos,w,mat in [(1.126,.063,'oak'),(.566,1.052,'dado'),(.09,.18,'jade')]:
            g.box(mat,side*(END+26.767)/2,2.985*v,z+pos,END-26.767,.049,w)


def flights(g,s):
    """Upper stair return is shorter to leave 2.36 m over the side entrance."""
    low, turn, back = 26.55,30.47,28.79
    mid = F1+14*RISE
    g.box('oak',s*(turn+END)/2,0,mid-.045,END-turn,5.96,.09)
    for start,sign,y,n,z in ((low,1,2.126,14,F1),(turn,-1,-2.126,6,mid)):
        for k in range(n):
            u = start+sign*.28*(k+.5)
            t = z+(k+1)*RISE
            g.box('oak_post',s*u,y,t-RISE*.5-.02,.28,1.64,RISE+.043)
            g.box('oak',s*(u-.011*sign),y,t-.022,.302,1.65,.044)
            g.box('bronze',s*(u-.122*sign),y,t,.014,1.592,.0025)
        for edge in (-1,1):
            a = (s*start,y+edge*.775,z+RISE)
            b = (s*(start+sign*.28*n),y+edge*.775,z+n*RISE)
            room.rail(g,a,b,2*n)
            for p in (a,b):
                room.newel(g,*p)
    room.rail(g,(s*turn,1.351,mid),(s*turn,-1.351,mid),21)
    # Gallery overlooks the lower flight through a guarded opening.
    for p,q in [((low,1.198),(back,1.198)),((low,1.198),(low,2.94)),((back,1.198),(back,-1.35))]:
        a,b = (s*p[0],p[1],F2),(s*q[0],q[1],F2)
        room.rail(g,a,b,16)
        room.newel(g,*a)
        room.newel(g,*b)
    g.box('stone',s*(back+low)/2,-.912,F2-.106,back-low,4.22,.212)
    room.lamp('Stair daylight',(s*(END-.16),0,6.87),720,2.16,'AREA',(-s,0,-.69))


def corridor(g):
    for z,roof in ((F1,F2-.212),(F2,TOP)):
        h = roof-z
        if z==F1:
            g.box('lime',0,1.53,z+(h+2.96)/2,2.094,.209,h-2.96)
            seminar(g)
        g.box('lime',0,-2.37,z+(h+2.764)/2,4.44,.204,h-2.764)
        g.box('oak',0,-2.37,z+2.764,4.782,.336,.135)
        for s in (-1,1):
            g.box('oak_post',s*2.22,-2.37,z+1.382,.181,.293,2.764)
            offices(g,s,z,roof)
            for x in (2.531,6.4,9.7,13.51,17.07,20.63,24.19):
                room.pendant(g,s*x,-.42,roof,.428 if z==F1 else 1.148)
            for x in (4.33,7.86,11.42,14.98,18.54,22.10):
                g.box('lime',s*x,-.42,roof-.102,.233,3.74,.208)
                for sign in (-1,1):
                    g.box('stone',s*x,-.42+1.715*sign,roof-.233,.27,.34,.121)
            # Floor at the landing, excluding both stair wells.
            for a,b,y0,y1 in [(4.68,26.55,-BACK,-2.4),(26.55,END,-BACK,-3.10),(26.55,END,3.1,BACK)]:
                g.box('stone',s*(a+b)/2,(y0+y1)/2,z-.106,b-a,y1-y0,.212)
            if z==F1:
                flights(g,s)
                g.box('joint',s*(END+14)/2,-.42,z-.081,END-14,3.96,.15)
                for i in range(40):
                    for j in range(-4,5):
                        g.box('jade' if abs(j)==3 else 'ivory' if (i+j)%2 else 'cream',
                              s*(14+(i+.5)*.4375),-.42+j*.44,z-.009,.434,.437,.018)
                g.box('stone',s*(END+31.5)/2,-.42,z-.02,END-31.5,3.96,.04)
                g.box("stone",s*(END+26.55)/2,-2.75,z-.106,END-26.55,.70,.212)
        g.box('lime',0,-.42,roof-.102,.233,3.74,.208)
        y0,xmax = (1.56,END) if z==F1 else (-2.4,26.55)
        g.box('stone',0,(BACK+y0)/2,z-.106,2*xmax,BACK-y0,.212)
    g.box('ceiling',0,0,TOP+.092,2*END,2*BACK,.184)
    g.box('ceiling',0,-.42,F2-.206,53.10,4.14,.018)
    for s in (-1,1):
        room.pendant(g,s*28,.055,TOP,1.102)


def seminar(g):
    """One furnishing hypothesis in the central north bay. No survey of furniture."""
    for s in (-1,1):
        x = s*.994
        g.box('oak_post',x,1.53,F1+1.503,.129,.211,3.006)
        g.box('oak_post',x,2.04,F1+1.145,.085,.931,2.263)
        for off,h in ((.523,.612),(1.52,1.104)):
            g.box('veneer',x,2.04,F1+off,.102,.737,h)
            for k in (-1,1):
                g.box('oak_post',x,2.04+k*.356,F1+off,.122,.047,h)
                g.box('oak',x,2.04,F1+off+k*h*.5,.122,.745,.043)
        g.box('bronze',x,2.402,F1+1.05,.114,.102,.357)
        g.rod('bronze',(x-s*.104,2.402,F1+.934),(x-s*.104,2.402,F1+1.167),.017)
        for z in (.934,1.167):
            g.rod('bronze',(x,2.402,F1+z),(x-s*.104,2.402,F1+z),.016)
        g.box('lime',s*5.519,5.31,F1+1.65,.052,7.374,3.3)
        g.box('dado',s*5.482,5.31,F1+.56,.058,7.374,1.12)
        g.box('oak',s*5.469,5.31,F1+1.128,.095,7.374,.051)
        room.pendant(g,s*2.58,5.17,F2-.212,.532)
        for i in range(4):
            x,y = s*2.548,3.23+i*1.439
            for off,z,w,d,h,m in [(0,.775,3.048,.645,.063,'oak'),(0,.615,2.88,.545,.157,'veneer'),
                                  (.48,.453,2.93,.334,.053,'oak'),(.688,.805,2.912,.044,.135,'veneer')]:
                g.box(m,x,y+off,F1+z,w,d,h)
            for side in (-1,1):
                xx = x+side*1.304
                for dy,h in [(-.24,.746),(.24,.746),(.435,.43),(.662,.884)]:
                    g.box('oak_post',xx,y+dy,F1+h/2,.083,.083,h)
                g.box('oak',xx,y+.199,F1+.159,.07,.966,.074)
                if (i+s*side)%3:
                    g.box('jade' if i%2 else 'rust',x+side*.695,y,F1+.827,.228,.298,.042,i*.098)
                    g.box('ivory',x+side*.695,y,F1+.827,.23,.297,.032,i*.098)
    g.box('glass',0,1.53,F1+2.635,2.046,.024,.650)
    for j in range(-3,4):
        g.box('oak_post',j*.331,1.53,F1+2.635,.043,.077,.65)
    for z in (2.303,2.976):
        g.box('oak',0,1.53,F1+z,2.206,.231,.121)
    for i in range(-2,3):
        x = 2.36*i
        g.box('stone',x,9.084,1.781,1.507,.458,.074)
        for k in (-1,1):
            g.box('oak_post',x+k*.651,8.972,3.067,.073,.061,2.585)
    room.lamp('Seminar daylight',(0,8.86,3.18),638,5.36,'AREA',(0,-1,-.36))
