"""Steps and return walls at the east ends of the Jinling Avenue houses.

The front view is from the rising bank. Across a door +X is north,
-Y is outside. In the parent frame +X is east along the sleeping wing.
Heights are relative to the same forecourt as all the other entrances.
"""
from math import pi
from random import Random

import dining as d
import rear as g

Q=pi/2
JAMB=g.DOOR/2
PEEP=-2.141
SLOT=.452


def wall(p,a,b,lo,hi,voids,depth=.293,finish="rear_cream"):
    """Cut by jambs. Each pier consists of closed blocks between lintels."""
    cuts=sorted({a,b,*[x for x0,x1,_,_ in voids for x in (x0,x1)]})
    if cuts[0]!=a or cuts[-1]!=b:raise ValueError("Wall edge")
    ordered=sorted(voids,key=lambda v:v[2])
    for left,right in zip(cuts,cuts[1:]):
        z=lo
        for u,v,base,top in ordered:
            if u<=left and v>=right:
                if z>base or top>hi:raise ValueError((a,b,z,base,top))
                if base>z:p.block(left,right,0.,depth,z,base,finish)
                z=top
        if hi>z:p.block(left,right,0.,depth,z,hi,finish)


def wedge(p,x0,x1,y0,y1,foot0,foot1,top0,top1,colour):
    """A closed prism with independent lower and upper slopes along Y."""
    if min(x1-x0,y1-y0,top0-foot0,top1-foot1)<=0:raise ValueError(colour)
    pts=[(x,y,z) for pair in ((foot0,foot1),(top0,top1))
         for x,y,z in ((x0,y0,pair[0]),(x1,y0,pair[0]),(x1,y1,pair[1]),(x0,y1,pair[1]))]
    p.add(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],colour)


def treads(p,q,i):
    n,rise,landing=g.flight(i)
    half=g.CLEAR*.5
    # The first nose at the ground is 3.348 m in front of the door.
    # Lower each successive step from the top, retaining the upper slab.
    pavement=g.GRADE[i]
    # The northern flights are partly held up by the higher garden.
    # Continue them to the same datum as the long wing when the
    # building is isolated from its terrain. Concealed fill is assumed.
    p.block(-half-g.CAP+.021,half+g.CAP-.021,-g.DEPTH+.027,.063,
            -.218,pavement-.117,"rear_concrete")
    for j in range(n):
        top=g.FL-j*rise
        a=-landing-j*g.GO
        b=.101 if j==0 else a+g.GO+.008
        p.block(-half-.012,half+.012,a+.014,b,pavement-.135,top-.052,"rear_shadow")
        p.block(-half-.008,half+.008,a,b-.003,top-.054,top,
                "rear_tread" if j%3 else "rear_concrete")
        q.box(0.,a+.024,top-.044,g.CLEAR+.006,.054,.009,"rear_stone")
        for k in (-1,1):
            q.box(k*.612,a+.012,top-.026,.006,.028,.047,"rear_rain")
    # Low stone sill on the inner edge of the landing. Keep the channel
    # between the cheeks free of guardrails and balusters.
    p.block(-JAMB-.018,JAMB+.018,-.164,.22,g.FL-.011,g.FL+g.THRESH,"rear_stone")
    for edge in (-half-g.CAP,half):
        y=-g.DEPTH
        top=pavement+g.LOW
        z=g.FL+g.HIGH
        cuts=[(y,-landing,top,z),(-landing,.045,z,z)]
        for j,(a,b,u,v) in enumerate(cuts):
            wedge(p,edge,edge+g.CAP,a,b,pavement-.174,pavement-.174,u-.072,v-.072,
                  "rear_skirting")
            wedge(p,edge-.005,edge+g.CAP+.005,a,b,u-.074,v-.074,u,v,"rear_cap")
            if j==0:
                q.box(edge+.5*g.CAP,y-.003,pavement+.087,g.CAP+.004,.012,.174,"rear_mortar")


def leaf(p):
    """A shut pair of steel leaves, inset vision panels and wired transom."""
    # Flat opaque liner isolates the unobserved space behind the door.
    p.block(-JAMB-.013,JAMB+.013,.198,.247,.03,g.HEAD+.006,"rear_hollow")
    a=JAMB-.076
    bottom=g.THRESH+.005
    pivot=2.121
    for t in (-1,1):
        p.box(t*(JAMB-.034),.052,g.HEAD*.5,.083,.157,g.HEAD,"rear_jamb")
    for z in (pivot,g.HEAD-.035):
        p.box(0.,.056,z,g.DOOR-.12,.149,.081,"rear_jamb")
    p.box(0.,.092,(pivot+g.HEAD)/2,2*a,.043,g.HEAD-pivot-.058,"rear_pane")
    # True diagonal wires in two distinct planes, clipped to the transom.
    h=(g.HEAD-pivot-.082)*.5
    z=(pivot+g.HEAD)*.5
    for j in (-1,1):
        for m in range(-10,11):
            centre=m*.085
            low=max(-h,(-a-centre)/.63)
            high=min(h,(a-centre)/.63)
            if high-low>.018:
                p.tube((centre+low*.63,.037+j*.005,z+j*low),
                       (centre+high*.63,.037+j*.005,z+j*high),.005,"rear_wire",4)
    for sign in (-1,1):
        x=sign*(a*.5+.007)
        with p.at(x):
            left,right=-a*.5+.003,a*.5-.003
            lo,hi=1.117,1.861
            width=.436
            for base,top in ((bottom,lo),(hi,pivot-.034)):
                p.block(left,right,.016,.114,base,top,"rear_teal")
            for u,v in ((left,-width/2),(width/2,right)):
                p.block(u,v,.016,.114,lo,hi,"rear_teal")
            p.box(0.,.077,(lo+hi)/2,width+.015,.047,hi-lo+.008,"rear_pane")
            for u in (-width/2,width/2):
                p.box(u,.016,(lo+hi)/2,.033,.052,hi-lo+.019,"rear_jamb")
            for z0 in (lo,hi):
                p.box(0.,.017,z0,width+.047,.052,.037,"rear_jamb")
            p.box(0.,.003,bottom+.029,a-.008,.029,.058,"rear_paint")
            for z0 in (.412,1.081,1.802):
                p.cyl(sign*(a*.5-.002),-.031,z0-.086,.021,.172,"rear_handle",8)
            u=-sign*(a/2-.061)
            p.box(u,-.005,1.097,.063,.028,.371,"rear_handle")
            for z0 in (1.003,1.194):
                p.tube((u,-.081,z0),(u,.01,z0),.017,"rear_wire",8)
            p.tube((u,-.084,.972),(u,-.084,1.236),.019,"rear_handle",8)
            p.tube((u,-.103,1.151),(u+sign*.12,-.106,1.151),.018,"rear_sash",8)


def opening(p,width,height,guard=False,small=False):
    """Deep offset hopper and two-light sliding sash above the landing."""
    a=width/2
    p.box(0.,.308,height/2,width+.034,.051,height+.012,"rear_hollow")
    p.box(0.,.071,.001,width+.049,.192,.045,"rear_sill")
    for t in (-1,1):
        p.box((a-.019)*t,.114,height/2,.046,.105,height,"rear_sash")
    for z in (.018,height-.018):
        p.box(0.,.112,z,width,.098,.042,"rear_sash")
    if small:
        p.box(0.,.136,height/2,width-.033,.029,height-.035,"rear_vent")
        p.box(0.,.065,height-.083,width-.04,.022,.054,"rear_bead")
        return
    transom=.693*height
    p.box(0.,.11,transom,width,.122,.064,"rear_sash")
    p.box(0.,.166,(transom+height)/2,width-.036,.026,height-transom-.012,"rear_haze")
    p.box(0.,.113,transom/2,.058,.098,transom,"rear_sash")
    for j in (-1,1):
        p.box(j*width*.25,.161+j*.008,transom*.5,a-.044,.034,
              transom-.072,"rear_haze" if j<0 else "rear_vent")
        p.box(j*width*.25,.117,transom-.035,a-.037,.038,.014,"rear_bead")
    if guard:
        n=round(width/.124)
        for k in range(n+1):
            p.cyl((width-.038)*(k/n-.5),-.03,.013,.011,height-.021,"chrome_edge",6)
        for z in (.041,height*.315,transom,height-.044):
            p.box(0.,-.046,z,width+.016,.032,.023,"rear_sash")
        for u in (-a+.022,a-.022):
            for z in (.041,height-.044):p.box(u,.008,z,.043,.122,.059,"rear_sash")


def finger(q,x,y,z,w,h,colour):
    """A tapered mineral streak with a narrow toe and an uneven end."""
    pts=[(x+a*w,y+b,z+c*h) for b in (-.009,.003)
         for a,c in ((-.28,-1.),(.19,-.93),(.53,0.),(-.51,0.))]
    # The first profile winds anticlockwise when viewed from -Y.
    q.add(pts,[(0,1,2,3),(4,7,6,5),(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)],colour)


def runoff(p,rng,width,depth,z,thick,scale):
    """Vary the colour of a continuous face, keeping the solid lip flat.

    A denser sampling at the upper edge lets streaks fade towards the
    soffit. Both the mesh and its face assignments survive GLB export.
    """
    from materials import MAT
    m,n=max(18,round(width/.032)),9
    front=[]
    for j in range(n+1):
        for i in range(m+1):
            x=(i+(rng.uniform(-.261,.261) if 0<i<m else 0.))/m
            t=(j+(rng.uniform(-.246,.246) if 0<j<n else 0.))/n
            front.append((width*(x-.5),-depth,z+thick*(1-(1-t)**1.39)))
    faces=[]
    paints=[]
    tones=[MAT["rear_tint"+str(i)] for i in range(9)]
    step=m+1
    wash=0.
    for i in range(m):
        wash=.53*wash+rng.uniform(-.13,.17)
        strength=(rng.random()**1.86+.5*abs(i*2/m-1)**1.4)*scale
        for j in range(n):
            a=i+j*step
            faces.append((a,a+1,a+step+1,a+step))
            t=(j+.5)/n
            v=(.087+wash*.47+strength*(t**1.53)*.74+rng.uniform(-.091,.081))
            for _ in range(2):
                paints.append(tones[min(8,max(0,round(8*(v+rng.uniform(-.052,.052)))))])
    rim=[*range(m),*(j*step+m for j in range(n)),
         *(n*step+i for i in range(m,0,-1)),*(j*step for j in range(n,0,-1))]
    back=[(front[a][0],-depth+.114,front[a][2]) for a in rim]
    off=len(front)
    mid=off+len(back)
    for j,a in enumerate(rim):
        k=(j+1)%len(rim)
        faces.extend(((rim[k],a,off+j,off+k),(mid,off+k,off+j)))
    first=len(p.materials)
    p.add(front+back+[(0.,-depth+.114,z+thick*.5)],faces,"rear_brow")
    p.materials[first:first+len(paints)]=paints


def hood(p,q,rng,j,z):
    width=g.SPAN if not j else 2.514
    thick=g.THICK if not j else .714
    depth=g.BROW if not j else .692
    if j:z-=.042+min(3,j)*.048
    top=z+thick
    runoff(p,rng,width,depth,z,thick,1. if j==0 else .683)
    p.block(-width*.5,width*.5,-depth+.112,.091,z,z+.149,"rear_brow")
    for t in (-1,1):
        p.box(t*(width*.5-.057),-.5*(depth-.153),.5*(z+.149+top),
              .114,depth-.077,top-z-.149,"rear_brow")
    p.box(0.,-.5*(depth-.189),z+.153,width-.195,depth-.167,.019,"rear_rain")
    p.box(0.,-depth*.5,z+.004,width-.11,depth-.13,.022,"rear_damp")
    for s in (-1,1):p.box(s*.93,-.237,z-.014,.083,.504,.086,"rear_rain")
    # Warm strip behind the drip edge, above the blue transom.
    p.box(0.,-.008,z-.097,width-.191,.059,.174,"rear_trail")


def front(p,q,kit,i,w,h,pitch):
    def level(j):return g.FL+j*pitch
    holes=[(-JAMB,JAMB,g.FL,g.FL+g.HEAD)]
    top=h+2.176
    rng=Random(7900+i)
    for j in range(6):
        z=level(j)
        if j:holes.append((-.718,.718,z+.964,z+2.527))
        holes.append((PEEP-SLOT*.5,PEEP+SLOT*.5,z+2.086,z+2.542))
    wall(p,-w,w,-.258,top,holes)
    # The lower ribbon wraps around the stone cheeks. There is a break
    # across the steel leaves, unlike the continuous upper courses.
    for side in (-1,1):
        u,v=sorted((w*side,(JAMB+.012)*side))
        p.block(u,v,-.029,.021,-.247,g.FL+g.BAND+.192,"rear_skirting")
        p.block(u,v,-.042,-.018,g.FL+g.BAND-.204,g.FL+g.BAND-.187,"rear_mortar")
    kit.repeat(p,"blue_pair",(0.,0.,g.FL,0.),leaf,detail=0)
    for j in range(6):
        z=level(j)
        if j:
            p.box(0.,-.019,z+g.BAND,2*w+.009,.061,.387,"rear_ribbon")
            kit.repeat(p,"landing_sash_"+str(int(j==1)),(0.,0.,z+.964,0.),
                       opening,1.436,1.563,j==1,detail=0)
        kit.repeat(p,"stair_vent",(PEEP,0.,z+2.086,0.),opening,SLOT,.456,False,True,detail=0)
        # The wall face stays flush. The hood and jambs cast the shadow.
        hood(p,q,rng,j,z+g.HOOD)
    # Upper termination above the last hood. The height of the spandrel
    # is partly constrained by the parapet in the high views.
    p.box(0.,-.012,h+g.BAND,2*w+.02,.047,.387,"rear_ribbon")
    for t in (-1,1):
        q.cyl(t*(w-.061),-.081,-.185,.057,h+2.479,"rear_sash",8)
        for j in range(7):
            q.cyl(t*(w-.061),-.081,level(j)+.196,.067,.062,"rear_wire",8)
    p.box(w-.836,-.054,.869,.279,.035,.143,"rear_ochre")
    p.box(w-.836,-.081,.873,.224,.019,.033,"rear_mesh")


def flank(p,q,kit,i,side,length,h,pitch):
    """The returns have a narrow barred sash on the first floor and an
    individual exterior unit at each level. The reveal is deeper than
    the thickness of the ribbon under the condenser brackets.
    """
    proj,w=g.size(i)
    v=g.SHIFT.get(i,0.)+side*w
    # The wall axis increases east on the south side, west on the north.
    turn=pi if side>0 else 0.
    x=length+proj
    a,b=sorted((0.,side*proj))
    back=proj-1.214
    centre=side*back
    lo,hi=centre-.714,centre+.714
    with p.at(x,v,0.,turn),q.at(x,v,0.,turn):
        levels=[g.FL+j*pitch for j in range(6)]
        holes=[(lo,hi,z+.924,z+2.417) for z in levels]
        low=-.266
        edge=a
        if i==19 and side<0:
            import rear_lane
            edge=a+rear_lane.WELL_W+.06
            holes.append((a,edge,low,g.FL+g.BAND-.204))
        wall(p,a,b,low,h+2.176,holes,.217)
        p.block(edge,b,-.031,.013,-.216,g.FL+g.BAND-.188,"rear_skirting")
        for j,z in enumerate(levels):
            p.box((a+b)*.5,-.018,z+g.BAND,proj,.058,.387,"rear_ribbon")
            p.box(centre,-.054,z+2.472,1.438,.196,.089,"rear_brow")
            kit.repeat(p,"stair_side_"+str(int(j==0)),(centre,0.,z+.924,0.),
                       opening,1.428,1.493,j==0,detail=0)
            u=side*(proj-.752)
            kit.ac(p,u,.038,z+.491)
            # Stains behind bracket feet, small insulated return into wall.
            for dx in (-.326,.326):
                finger(q,u+dx,.004,z+.489,.034,.225,"rear_rust")
            a1=u-side*.209
            q.tube((a1,-.151,z+.964),(a1-side*.066,-.069,z+2.385),.023,"rear_sash",6)
            q.tube((a1-side*.066,-.069,z+2.385),(a1-side*.322,.025,z+2.623),.023,"rear_sash",6)
        p.box((a+b)*.5,-.012,h+g.BAND,proj,.042,.381,"rear_ribbon")
        # Seen from the road, the drainpipe hides the join to the main wall.
        foot=1.152 if i==19 and side<0 else -.184
        q.cyl(side*(proj-.082),-.107,foot,.069,h+2.229-foot,"rear_sash",8)
        if foot>0.:
            q.tube((side*(proj-.082),-.107,foot+.035),(side*(proj-.082),.109,foot+.035),
                   .071,"rear_sash",8)
        for z in levels:q.cyl(side*(proj-.082),-.107,z+.216,.0695,.055,"rear_rain",8)


def shoulders(p,i,length,h,pitch):
    """Flat portions visible beside the narrower staircase."""
    proj,w=g.size(i)
    shift=g.SHIFT.get(i,0.)
    with p.at(length,0.,0.,Q):
        p.block(-8.395,8.395,.026,.349,-.254,h,"rear_cream")
        for t in (-1,1):
            u,v=sorted((shift+t*(w-.052),t*8.398))
            # The north end of 21 shows a dark inset below the band.
            raised=i==21 and t>0
            low=1.133 if raised else -.234
            p.block(u,v,-.014,.082,low,h,"rear_cream")
            p.block(u,v,-.039,.029,low-.007,g.FL+g.BAND-.174,"rear_skirting")
            if raised:p.block(u,v,.007,.038,-.231,low,"rear_hollow")
            for j in range(6):
                p.box((u+v)/2,-.022,g.FL+j*pitch+g.BAND,v-u,.067,.394,"rear_ribbon")
        # Narrow white verge visible at the ends of the two pitches.
        for t in (-1,1):
            a,b=t*1.649,t*9.256
            profile=[(a,h-.043),(b,h-.043),(a,h+2.509)]
            if t<0:profile.reverse()
            p.add([(u,v,z) for v in (-.009,.184) for u,z in profile],
                  [(0,1,2),(3,5,4),(1,0,3,4),(2,1,4,5),(0,2,5,3)],"rear_cream")


def roof(p,i,length,h,crown):
    """Two recessed grey decks meet the higher centre corridor."""
    proj,w=g.size(i)
    shift=g.SHIFT.get(i,0.)
    end=length+proj
    top=h+2.47
    u=length-.064
    p.block(u,end-.052,-1.698,1.698,h-.122,crown-.225,"rear_cream")
    p.block(length-.119,end-.027,-1.655,1.655,crown-.245,crown-.176,"bitumen")
    p.block(end-.157,end,-1.738,1.738,crown-.327,crown+.01,"white_tile")
    p.block(length-.016,end,shift-w,shift+w,h+2.059,top-.287,"rear_concrete")
    for side in (-1,1):
        a,b=sorted((1.662*side,shift+side*w))
        p.block(length-.031,end-.049,a,b,top-.291,top-.262,"membrane")
        p.block(end-.138,end,a,b,top-.301,top,"rear_brow")
        p.box(length+.004,.5*(a+b),top-.141,.114,b-a,.326,"rear_brow")
        p.box(end-proj*.5,shift+side*(w-.065),top-.152,proj-.082,.129,.304,"rear_brow")
        p.box(end-proj*.5,side*1.692,crown-.132,proj+.073,.163,.287,"white_tile")
        for j in range(1,4):
            p.box(length+proj*j/4,.5*(a+b),top-.261,.015,b-a-.13,.012,"rear_rain")


def build(c,key,part,kit,i,length,h,crown):
    x,y,_=g.face(i)
    proj,w=g.size(i)
    pitch=(h-g.FL)/6.
    with part("rear_enclosure") as p,part("rear_leaders",1) as q:
        shoulders(p,i,length,h,pitch)
        for side in (-1,1):flank(p,q,kit,i,side,length,h,pitch)
        with p.at(length+proj,g.SHIFT.get(i,0.),0.,Q),q.at(length+proj,g.SHIFT.get(i,0.),0.,Q):
            front(p,q,kit,i,w,h,pitch)
    with part("rear_roof") as p:roof(p,i,length,h,crown)
    if i==19:lower(c,key,part,length)
    with part("rear_steps") as p,part("rear_noses",1) as q:
        with p.at(length+proj,g.SHIFT.get(i,0.),0.,Q),q.at(length+proj,g.SHIFT.get(i,0.),0.,Q):
            treads(p,q,i)
    c.obstacle(key,*d.world(x-.5*proj,y),proj+.089,2*w+.132,d.Z-.277,h+2.762,d.ANGLE)
    for k in (-1,1):
        v=y+k*(g.CLEAR+g.CAP)/2
        c.obstacle(key,*d.world(x+g.DEPTH/2,v),g.DEPTH+.03,g.CAP,
                   d.Z+g.GRADE[i]-.042,g.FL+g.HIGH-g.GRADE[i]+.046,d.ANGLE)


def lower(c,key,part,length):
    """19 only. This is the sunken side of the wall, not an indoor route."""
    import rear_lane as a
    u=length
    v=g.SHIFT[19]-g.size(19)[1]
    ground=g.GRADE[19]
    base=ground-a.WELL_D
    start=v-a.WELL_L
    stop=v+1.037
    w=a.WELL_W
    rise=a.WELL_D/a.WELL_COUNT
    step=a.WELL_L/a.WELL_COUNT
    soffit=g.FL+g.BAND-.201
    with part("lower_stair") as p:
        # Two cheek walls retain the planting bed outside the opening.
        p.block(u-.127,u+.052,start-.01,stop,base-.214,ground+.671,"rear_skirting")
        p.block(u+w,u+w+.278,start-.027,stop,base-.183,ground+.608,"rear_skirting")
        p.block(u+w-.01,u+w+.286,start-.031,v+.16,ground+.606,ground+.654,"rear_cap")
        p.block(u-.131,u+.059,start-.019,v+.05,ground+.66,ground+.702,"rear_cap")
        for j in range(a.WELL_COUNT):
            y=start+j*step
            h=ground-j*rise
            p.block(u+.014,u+w+.078,y-.008,y+step-.008,base-.169,h,"rear_shadow")
            p.block(u+.023,u+w+.016,y-.008,y+step+.003,h-.026,h+.011,"rear_tread")
        p.block(u+.006,u+w+.118,start-.162,start+.094,ground-.155,ground+.048,"rear_stone")
        p.block(u+.005,u+w+.047,v-.049,stop,base-.176,base,"rear_concrete")
        # Close the unseen space with a dark return below the lowest course.
        p.block(u-.051,u+w+.074,stop-.121,stop,base-.214,soffit+.041,"rear_hollow")
        p.block(u-.057,u+w+.082,v-.01,stop,soffit,soffit+.174,"rear_damp")
    c.obstacle(key,*d.world(a.WELL_X+w*.5,(a.WELL_START+a.WELL_END)*.5),
               w+.513,a.WELL_L+1.117,d.Z+base-.071,2.819,d.ANGLE)


def foundation(p,i,length,bay,edge,band,floor):
    """Inset the two visible undercrofts, retaining a closed inner wall."""
    base=1.103 if i==19 else 1.048
    p.block(.217,length-.202,.51,2.453,base-.113,floor+.026,"rear_rain")
    p.block(.209,length-.211,2.182,2.391,-.242,base-.074,"rear_hollow")
    for j in range(8):
        u=edge+bay*j
        p.box(u,.701,.526,.313,.397,1.493,"rear_stone")
        p.box(u,.718,base-.125,.423,.511,.172,"rear_rain")
        p.box(u,.732,.14,.485,.577,.629,"rear_concrete")
        if j<7:
            for z in (.622,.817):
                p.tube((u,.479,z),(u+bay,.479,z),.061,"rear_shadow",8)
    p.box(.5*length,-.086,base+.047,length-.02,.103,.132,band)
