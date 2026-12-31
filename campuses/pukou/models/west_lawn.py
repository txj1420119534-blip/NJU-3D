"""Public exterior and planting between Xiping and Jinling Avenue.

Closed elevations, with only the visible recesses and service aprons
modelled. No equipment layouts or interior use inferred from the map.
"""
from contextlib import contextmanager
from math import atan2,cos,hypot,pi,sin
from random import Random

import shapely as sh
import dining as d
import service_green as g
import jinling_lane
from masonry import SchoolWalls
from residence_wings import place
from west_court import barrier,slope,plant

KEY="services"
Q=pi/2


@contextmanager
def framed(c,name,x,y,detail=0):
    with place(c,KEY,name,*g.point(x,y),g.ROT,detail) as p:
        yield p


def stop(c,x,y,w,b,height):
    barrier(c,KEY,*g.point(x,y),w,b,-.32,height+.36,g.ROT)


def sash(p,w,h,divs=2,spokes=9):
    """Local south facing. Thin mullions over a dark inset rebate."""
    p.box(0.,.112,0.,w-.022,.053,h-.018,"dark")
    for j in range(divs):
        a=w*((j+.5)/divs-.5)
        p.box(a,.069,-.137,w/divs-.041,.037,h-.368,"pane2")
        p.box(a,.071,h*.5-.176,w/divs-.036,.028,.302,"frost")
    for j in range(divs+1):
        p.box(w*(j/divs-.5),.037,0.,.054,.102,h+.042,"metal")
    for a in (-.5*h,.5*h-.327,.5*h):
        p.box(0.,.03,a,w+.043,.117,.05,"metal")
    p.box(0.,.029,-.5*h-.04,w+.187,.327,.064,"concrete")
    for j in range(spokes+1):
        p.box(w*(j/spokes-.5),-.064,0.,.017,.027,h-.01,"metal")
    for a in (-.125,.5*h-.345,-.5*h+.025):
        p.box(0.,-.083,a,w+.037,.024,.023,"rail")


def awning(p,width,material="lawn_canvas"):
    # Folded fabric with scalloped returns and two diagonal arms.
    slope(p,-width/2,width/2,-.653,.042,-.156,0.,.039,material)
    n=14
    for j in range(n):
        x=width*((j+.5)/n-.5)
        p.box(x,-.647,-.224,width/n+.001,.017,.133,material)
        p.tube((x,-.654,-.279),(x,-.636,-.279),width/n*.483,material,10)
    for s in (-1.,1.):
        x=s*(width/2-.101)
        p.tube((x,-.611,-.176),(x,.027,-.549),.016,"chrome_edge",6)


def flat(c,kit):
    """Flat roof, off-white elevations with a rose plinth. Blank east end."""
    x,y,w,b,h=g.FLAT
    with framed(c,"parapet",x,y) as p,framed(c,"flashing",x,y,1) as q:
        p.block(.119,w-.119,.116,b-.116,h-.827,h-.586,"lawn_flat")
        for j in range(1,10):
            q.box(.5*w,.106+j*(b-.212)/10,h-.585,w-.364,.028,.008,"lawn_lip")
        for a in (.088,b-.088):
            p.box(w/2,a,h-.339,w-.068,.175,.638,"lawn_plaster")
            p.box(w/2,a,h-.014,w,.213,.028,"concrete")
            p.box(w/2,a+(.099 if a<1 else -.099),h-.336,w-.261,.04,.491,"lawn_flat")
        for a in (.082,w-.082):
            p.box(a,b/2,h-.339,.169,b-.366,.632,"lawn_plaster")
            p.box(a,b/2,h-.014,.21,b-.39,.028,"concrete")
            p.box(a+(.09 if a<1 else -.09),b/2,h-.321,.043,b-.338,.518,"lawn_flat")
        q.cyl(13.51,b-.693,h-.605,.273,.037,"lawn_lip",12)
        q.cyl(13.51,b-.693,h-.592,.118,.067,"shadowline",12)
        for u in (.053,w-.053):
            q.box(u,b/2,h-.243,.156,b-.049,.086,"stone")

    with framed(c,"flat_plant",x,y) as p,framed(c,"flat_trim",x,y,1) as q:
        # Roof and base stay continuous. Cut out the window strip instead
        # of covering the opening with a second opaque wall.
        p.block(.036,w-.036,.032,b-.032,-.26,1.037,"lawn_skirting")
        p.block(.048,w-.048,.044,b-.044,1.037,1.209,"lawn_plaster")
        p.block(.045,w-.045,.048,b-.048,2.939,h-.636,"lawn_plaster")
        for u in (.17,w-.17):
            p.box(u,b/2,2.074,.252,b-.099,1.73,"lawn_plaster")
            for a in (1.109,2.136,3.164,4.192):
                q.box(u,b/2,a,.278,b-.136,.022,"seam")
        p.block(.422,w-.422,.431,b-.431,1.187,2.964,"dark")
        for side in (-1,1):
            origin=(.046,.047,0.,0.) if side<0 else (w-.046,b-.047,0.,pi)
            with p.at(*origin),q.at(*origin):
                s=.225
                bays=(2.223,5.192,10.448,13.319,16.257) if side<0 else (1.483,4.26,6.88,11.926,14.576,16.327)
                for i,u in enumerate(bays):
                    width=1.194 if side>0 or i not in (1,3) else 1.09
                    a=u-width*.5
                    p.block(s,a,.006,.332,1.209,2.939,"lawn_plaster")
                    kit.repeat(p,"barred"+str(round(width*1000)),(u,0.,2.074,0.),
                               sash,width,1.73,2,8,detail=0)
                    s=u+width*.5
                p.block(s,w-.319,.006,.332,1.209,2.939,"lawn_plaster")
                for z in (1.091,3.154,4.19):
                    q.box(w/2-.046,-.002,z,w-.173,.023,.019,"seam")
                if side>0:
                    for u in (3.137,11.422):
                        kit.ac(p,u,0.,.434)
                        q.box(u,-.01,3.825,.079,.12,.144,"ink")
                else:
                    # Two projecting end lintels and a downpipe.
                    for u in (1.06,15.773):
                        with p.at(u,-.268):
                            slope(p,-.781,.781,-.317,.352,3.125,3.254,.164,"stone")
                    q.cyl(16.996,-.105,.106,.056,h-.335,"concrete",8)
                    for k in range(8):
                        q.box(16.996,-.065,.46+.547*k,.14,.219,.033,"rail")
        # Western access leaf and recess only; unseen details are provisional.
        with p.at(.041,b*.38,0.,-Q):
            p.box(0.,-.012,1.433,1.718,.063,2.724,"lawn_gate")
            for u in (-.858,0.,.858):
                p.box(u,-.049,1.443,.041,.047,2.756,"rail")
            p.box(0.,-.304,.019,2.002,.739,.163,"concrete")
    stop(c,x+w/2,y+b/2,w,b,h)


def wedge(p,l,r,a,b,low,z1,z2,mat):
    q=[(l,a,z1),(r,a,z1),(r,b,z2),(l,b,z2)]
    p.add([(u,v,low) for u,v,_ in q]+q,[(3,2,1,0),(4,5,6,7),(0,1,5,4),
          (1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def shed(c):
    x,y,w,b,h,e,d0,rim,_,north,a,top=g.ROOF
    with framed(c,"shed_roof",x,y) as p,framed(c,"tiles",x,y,1) as q:
        slope(p,0.,w,-b,0.,e,h,.167,"lawn_tile")
        slope(p,.1,w+1.,-b-d0,-b+.28,rim,e-.034,.06,"lawn_sky")
        # Wide, single pitch in 2-06_d, with an exposed edge above
        # the corrugated metal. Reinforce the roof where it meets the wing.
        n=round(w/.159)
        for j in range(n):
            u=(j+.5)*w/n
            q.tube((u,-b,e+.003),(u,0.,h+.003),.038,
                   ("lawn_high","lawn_high","lawn_tile","lawn_high","lawn_lap")[j%5],7)
        for j in range(1,19):
            v=-b*j/19.
            q.box(w*.5,v,h+(e-h)*j/19.,w,.031,.052,"lawn_lap")
        for side in (.081,w-.081):
            slope(p,side-.082,side+.082,-b-.129,.021,e+.098,h+.098,.189,"lawn_sand")
        p.box(.5*w,-.078,h+.027,w+.028,.229,.127,"lawn_coping")
        # In the winter view a small white stack interrupts the high seam.
        p.box(w-.846,-.381,h+.207,.731,.537,.891,"lawn_plaster")
        p.box(w-.846,-.381,h+.617,.803,.61,.129,"stone")
        p.box(w-.846,-.381,h+.731,.588,.429,.124,"slate")
        for k in range(76):
            u=.143+k*(w+.825)/75
            q.tube((u,-b-d0,rim+.012),(u,-b+.28,e-.018),.023,
                   "lawn_strip" if k%3 else "lawn_slat",5)
        p.box(.5*w+.55,-b-d0+.027,rim-.053,w+.936,.079,.144,"lawn_slat")
        p.box(.5*w+.457,-b-1.522,rim-.038,w+.726,.102,.079,"rail")
        # Black stays above the awning and visible lintels underneath.
        for k in range(6):
            u=.355+k*(w-.608)/5
            q.tube((u,-b-d0+.133,rim+.045),(u,-b+.792,e+.337),.019,"ink",6)
            p.box(u,-b-.065,1.196,.078,.078,2.507,"lawn_aluminium")
        q.cyl(w-.404,-b-.107,.046,.048,e-.021,"slate",8)
        for u in (.247,w-.438):
            q.tube((u,-.073,h+.131),(u,-.073,h+.61),.019,"metal",6)
        # Shorter tiled return north of the long slope.
        slope(p,w-a,w+.051,-.179,north,top+.184,top,.173,"lawn_tile")
        for k in range(1,33):
            u=w-a+a*k/33
            q.tube((u,-.173,top+.19),(u,north,top+.004),.026,"lawn_lap",6)
        for u in (w-a+.064,w-.027):
            slope(p,u-.078,u+.078,-.065,north+.065,top+.221,top+.039,.19,"lawn_sand")
        p.box(w-.49*a,north-.063,top-.112,a+.012,.221,.248,"lawn_plaster")
        p.box(w+.018,north/2,top-.221,.282,north+.015,.416,"lawn_sand")


def pump(c,kit):
    x,y,w,b,h,e,d0,rim,_,north,a,top=g.ROOF
    y0,y1=-3.701,-1.302
    with framed(c,"pump",x,y) as p,framed(c,"eave",x,y,1) as q:
        # The outer walls turn in at a deep, shadowed east door.
        lo=-b+.231
        hi=north-.202
        def z(v):return h-.116+(h-e)*v/b
        def wall(l,r,v1,v2):
            p.block(l,r,v1,v2,-.221,1.546,"lawn_tan")
            wedge(p,l,r,v1,v2,1.546,z(v1),z(v2),"lawn_sand")
        wall(.129,w-1.21,lo,-.052)
        wall(w-1.21,w-.179,lo,y0)
        wall(w-1.21,w-.179,y1,-.052)
        # The small corner return has one long window, stepped screens
        # and a teal fabric canopy. Weak evidence for the far elevation.
        left=w-a+.151
        p.block(left,w-.18,-.074,hi,-.226,1.553,"lawn_tan")
        p.block(left,w-.623,-.074,hi,1.553,top-.044,"lawn_sand")
        p.block(w-.623,w-.18,-.074,.749,1.553,top-.092,"lawn_sand")
        p.block(w-.623,w-.18,3.35,hi,1.553,top-.092,"lawn_sand")
        p.block(w-.623,w-.18,.749,3.35,2.898,top-.093,"lawn_sand")
        with p.at(w-.18,0.,0.,Q),q.at(w-.18,0.,0.,Q):
            # 2-03_b. Do not model a passage through the service rooms.
            mid=(y0+y1)*.5
            door_top=3.224
            p.block(y0,y1,.961,1.137,.103,door_top,"lawn_gate")
            p.block(y0-.03,y1+.017,-.124,1.23,door_top,door_top+.173,"lawn_sand")
            p.block(y0-.248,y1+.251,-.708,1.153,-.155,.114,"concrete")
            p.block(y0-.062,y1+.029,-.212,1.061,.114,.161,"stone")
            for u in (y0+.057,y1-.056,mid):
                p.box(u,.923,1.69,.059,.137,3.124,"rail")
            for side in (-1.,1.):
                u=mid+side*.563
                p.box(u,.956,1.648,1.037,.087,2.841,"lawn_gate")
                for k in range(10):
                    q.box(u,.898,.422+k*.036,.915,.028,.021,"slate")
                q.box(mid+side*.102,.859,1.265,.041,.107,.273,"metal")
            with p.at(2.049):
                sash_at=(0.,0.,(1.553+2.898)/2,0.)
                kit.repeat(p,"wing_window",sash_at,sash,2.601,1.345,4,14,detail=0)
                with q.at(0.,0.,3.252):awning(q,2.803)
            # Continuous painted horizontal score marks and corner cover.
            for l,r in ((lo,y0),(y1,hi)):
                for z0 in (.651,1.067,1.522,3.135):
                    q.box((l+r)*.5,-.004,z0,r-l,.017,.018,"socle")
            p.box(hi-.061,-.008,1.582,.102,.09,3.285,"lawn_tan")
        with p.at(w-.18,hi,0.,pi),q.at(w-.18,hi,0.,pi):
            for dx,h0 in ((1.52,2.076),(3.96,.72)):
                kit.ac(p,dx,0.,h0)
                q.cyl(dx+.343,-.082,.086,.028,h0+.184,"rail",8)
            for z0 in (.651,1.067,1.522,3.126):
                q.box(a*.47,-.009,z0,a-.288,.023,.02,"socle")
            p.box(2.676,-.451,.074,a+.451,.991,.124,"walk")
            p.box(.931,-.083,1.418,.299,.182,.487,"lawn_lip")
            p.box(.931,-.179,1.532,.242,.018,.094,"slate")

        # At the foot of the slope: a shorter pale bay, a covered run
        # with dark shutters and two contrasting leaves.
        p.block(.19,4.584,-b-.756,lo,-.173,2.314,"lawn_plaster")
        p.block(.204,4.563,-b-.783,-b-.701,-.064,.398,"concrete")
        with p.at(2.246,-b-.887,1.315):
            sash(p,1.04,1.068,2,6)
        for j in range(5):
            u=4.679+(j+.5)*(w-4.935)/5
            span=(w-4.935)/5
            p.box(u,lo-.049,1.246,span-.131,.142,2.371,"lawn_gate")
            for k in range(22):
                q.box(u,lo-.119,.373+k*.089,span-.22,.035,.036,"rail")
            if j in (0,2):
                p.box(u-.298,lo-.224,1.114,1.183,.104,2.065,"honey")
                p.box(u-.298,lo-.267,1.126,1.068,.063,1.788,"lawn_sand")
                q.box(u+.231,lo-.297,1.126,.056,.073,.181,"metal")
        p.block(.18,w+.311,-b-d0-.051,lo,-.182,.102,"concrete")
        p.box(w-.172,lo-.247,1.306,.139,.716,2.496,"lawn_plaster")
    stop(c,x+w/2,y-b/2,w-.208,b-.007,h)
    stop(c,x+w-.5*a,y+north/2,a-.171,north-.184,top)
    stop(c,x+w/2,y-b-d0/2,w+.288,d0+.27,rim+.461)


def aprons(c):
    """The lane passes south of the fenced bed, not through the red path."""
    l,r,b,t=g.FENCE
    a,bend=g.TURN,g.LANE
    # Keep a rounded inside corner and follow the concrete band in 2-06_l.
    fillet=4.66
    way=[(a+fillet-fillet*sin(j*pi/32),bend+fillet-fillet*cos(j*pi/32)) for j in range(17)]
    curve=sh.LineString([*way,(a,-17.193)])
    with place(c,KEY,"aprons",0.,0.) as p:
        p.block(a+fillet-.316,jinling_lane.WEST+.049,bend-1.852,bend+1.852,-.26,.01,"walk")
        p.prism(curve.buffer(1.374,cap_style="flat"),-.249,.018,"concrete")
        p.block(-82.892,-76.627,-20.473,-9.793,-.242,.027,"walk")
        p.block(-96.703,-80.408,-19.392,-16.742,-.241,.029,"concrete")
        p.block(-98.356,-79.149,-10.432,-8.936,-.204,.034,"walk")
        p.block(-98.041,-96.763,-18.117,-10.197,-.29,.013,"walk")
        # East threshold and return under the wing. Continue both paths
        # out of the tree row, with the narrow one at the north.
        p.block(-51.023,-48.428,-19.166,-12.774,-.21,.025,"concrete")
        p.block(-50.915,-48.304,-12.792,-6.51,-.262,.011,"walk")
        p.block(-56.41,-49.168,-8.097,-6.251,-.218,.042,"walk")
        p.block(-60.628,-48.437,6.364,8.346,-.246,.016,"light_walk")
        p.block(-48.982,-47.461,-37.827,-19.02,-.221,.037,"walk")
        p.block(-54.68,-49.227,-43.64,-40.972,-.223,.035,"walk")
    with place(c,KEY,"apron_joints",0.,0.,detail=1) as p:
        for j in range(11):
            p.box(-73.22+3.045*j,bend,.011,.018,3.676,.007,"weatherbar")
        for j in range(5):
            p.box(a,bend+5.68+3.198*j,.02,2.725,.016,.007,"seam")
        for v in (-23.432,-29.163,-34.715):
            p.box(-48.193,v,.039,1.481,.025,.01,"seam")
        for k in range(4):
            p.box(-49.12,-14.817+.481*k,.029,1.21,.014,.012,"seam")
    # The ore-coloured walk flares twice. Each shoulder is horizontal
    # in the high view. It does not establish a flight of steps.
    path=sh.union_all([sh.box(-61.579,b+.053,-58.257,-23.851),
                       sh.box(-63.916,-24.247,-56.164,-21.914),
                       sh.box(-65.896,-22.479,-53.774,t+.686)])
    with place(c,KEY,"headwalk",0.,0.) as p:
        p.block(l+.024,r-.03,b+.024,t-.034,-.243,.074,"turf1")
        p.prism(path,-.179,.123,"lawn_path")
        curb=path.buffer(.175,join_style="mitre").difference(path)
        curb=curb.difference(sh.box(-62.,b-.4,-58.04,b+.069))
        curb=curb.difference(sh.box(-68.,t-.032,-52.,t+1.1))
        for poly in sh.get_parts(curb):
            p.prism(poly,-.062,.229,"lawn_coping")
        p.box(-59.919,-22.872,.124,7.275,.039,.011,"stone")
        p.box(-59.919,b+.412,.128,3.32,.142,.018,"lawn_lip")
    barrier(c,KEY,(l+r)*.5,(b+t)*.5,r-l+.16,t-b+.153,-.113,2.143)


def fence(c):
    l,r,b,t=g.FENCE
    with place(c,KEY,"enclosure",0.,0.) as p,place(c,KEY,"pickets",0.,0.,detail=1) as q:
        def run(x,y,turn,width,gate=False):
            count=2 if gate else max(1,round(width/2.824))
            step=width/count
            n=round(step/.139)
            tint="rail" if gate else "lawn_aluminium"
            with p.at(x,y,0.,turn),q.at(x,y,0.,turn):
                p.box(width/2,0.,.036,width,.166,.229,"concrete")
                for k in range(count+1):
                    p.box(k*step,0.,.821,.062,.083,1.684,tint)
                    q.box(k*step,0.,1.649,.092,.111,.038,"metal")
                for k in range(count):
                    x=k*step
                    for z in (.268,1.471):
                        p.box(x+.5*step,0.,z,step-.034,.041,.057,tint)
                    for j in range(n):
                        q.box(x+(j+.5)*step/n,0.,.868,.019,.026,1.216,tint)
                    if gate:
                        s=k%2
                        p.tube((x+s*step,-.028,.24),(x+(1-s)*step,-.028,1.488),.019,tint,6)
                        p.box(x+(1-s)*step,0.,.831,.096,.089,1.672,"rail")
        for x in (l,r):run(x,b,Q,t-b)
        a0,a1=g.GAP
        run(l,b,0.,a0-l)
        run(a0,b,0.,a1-a0,True)
        run(a1,b,0.,r-a1)
        run(l,t,0.,4.272)
        run(r-1.133,t,0.,1.133)
        for i,u in enumerate((-71.887,-64.414,-56.705,-50.958)):
            for j,v in enumerate((-34.768,-26.585,-22.653)):
                if j==2 and i in (1,2):continue
                p.cyl(u,v,.019,.216,.15,"concrete",10)
                p.cyl(u,v,.123,.084,.836,"lawn_aluminium",9)
                q.cyl(u,v,.918,.112,.049,"metal",10)
                q.cyl(u,v,.962,.088,.023,"pearl",10)
        for u in (-63.138,-56.567):
            p.cyl(u,b+.638,.074,.686,.052,"lawn_flat",20)
            p.cyl(u,b+.638,.123,.576,.023,"slate",20)
            q.box(u,b+.575,.161,.494,.039,.059,"lawn_aluminium")


def runabout(p,paint):
    """An illustrative parked step-through. Wheels touch the local datum."""
    for rear in (True,False):
        y=-.597 if rear else .563
        for k in range(20):
            t=k*pi*.1
            a=(0.,y+.218*sin(t),.264-.218*cos(t))
            b=(0.,y+.218*sin(t+pi*.1),.264-.218*cos(t+pi*.1))
            p.tube(a,b,.046,"tread",8)
            def hub(pt,scale):
                return (0.,y+(pt[1]-y)*scale,.264+(pt[2]-.264)*scale)
            p.tube(hub(a,.773),hub(b,.773),.011,"chrome_edge",6)
            if k%4==0:p.tube(hub(a,0.),hub(a,.776),.014,"chrome_edge",6)
            if 5<=k<(15 if rear else 13):p.tube(hub(a,1.32),hub(b,1.32),.051,paint,6)
        p.tube((-.117,y,.264),(.117,y,.264),.096 if rear else .067,"metal",12)
    for side in (-1.,1.):
        p.tube((side*.09,.563,.264),(side*.081,.419,.824),.027,"rail",8)
        p.tube((side*.104,-.597,.264),(side*.132,-.178,.319),.036,"ink",8)
        p.tube((side*.138,-.153,.262),(side*.186,-.158,.002),.014,"iron",7)
    p.tube((0.,.219,.273),(0.,.434,.809),.071,paint,9)
    p.tube((0.,.417,.709),(0.,.364,1.043),.028,"metal",7)
    p.box(0.,.037,.215,.327,.529,.076,"tread")
    p.box(0.,.038,.262,.33,.514,.044,paint)
    p.oval(0.,-.361,.563,.194,.39,.186,paint,14,7)
    p.box(0.,-.283,.45,.283,.311,.313,paint)
    p.oval(0.,-.403,.758,.19,.345,.078,"ink",14,6)
    p.tube((-.309,.364,1.024),(.309,.364,1.024),.029,"ink",7)
    p.oval(0.,.382,.94,.188,.093,.113,paint,10,6)
    p.tube((0.,.444,.937),(0.,.477,.937),.072,"pearl",12)
    p.box(0.,-.766,.632,.218,.086,.064,"red")
    p.box(0.,-.803,.687,.341,.256,.039,"rail")
    for side in (-1.,1.):
        p.tube((side*.171,.359,1.028),(side*.238,.394,1.211),.011,"rail",7)
        p.oval(side*.235,.397,1.218,.063,.024,.04,"lawn_gate",8,5)
    p.box(0.,.61,.699,.306,.243,.02,"rail")
    for s in (-1,1):
        for k in range(4):
            z=.704+k*.047
            p.box(s*.154,.61,z,.013,.243,.014,"metal")
            p.box(0.,.61+s*.121,z,.307,.014,.013,"metal")
            p.box(.05*s,.61+s*.12,.773,.014,.012,.146,"metal")
        p.box(s*.155,.61,.773,.014,.014,.142,"metal")


def shelter(c,kit):
    # 2-06_b and 2-20_f show the little pale shelter in slightly different
    # places. Keep it on the south verge, out of the walking lane.
    x,y=-52.31,-42.274
    with place(c,KEY,"cycle_roof",x,y) as p:
        slope(p,-2.283,2.283,-1.198,1.187,2.312,2.476,.053,"pearl")
        for a in (-1.913,1.913):
            for b in (-.878,.867):
                p.cyl(a,b,-.124,.043,2.492,"lawn_aluminium",9)
                p.cyl(a,b,-.11,.132,.272,"concrete",10)
                p.tube((a,b,1.87),(.747*a,b,2.332+b*.063),.024,"metal",7)
            slope(p,a-.039,a+.039,-1.154,1.119,2.277,2.437,.092,"lawn_aluminium")
        for v in (-1.176,.027,1.149):
            p.box(0.,v,2.321+.066*v,4.58,.064,.095,"metal")
        for k,(u,angle) in enumerate(((-1.392,.21),(-.528,-.13),(.572,.048),(1.366,-.27))):
            kit.repeat(p,"runabout"+str(k%3),(u,0.,.0339,angle),
                       runabout,("lawn_gate","lawn_plaster","teal")[k%3],detail=0)
    barrier(c,KEY,x,y,4.4,2.052,-.132,2.424)


TREES=(
    # The two clumps flank the path in 2-06_l. Keep the eastern wall
    # of the flat building visible above ground when seen from the path.
    (-75.388,-13.434,.769),(-74.998,-18.407,.805),(-75.589,-9.46,.76),
    (-72.694,-11.616,.772),(-71.729,-16.083,.732),
    (-63.484,-5.829,.841),(-59.723,-5.135,.809),(-56.513,-4.077,.785),
    (-63.557,2.772,.736),(-52.899,1.959,.759),(-50.398,-3.481,.673),
    (-91.797,-24.327,.338),(-85.126,-2.16,.465),(-63.924,12.617,.54),
    (-62.907,20.381,.555),(-87.752,19.286,.493),(-77.402,31.571,.691),
    (-120.332,31.059,.71),(-72.794,38.947,.544),(-62.189,36.933,.61),
    (-71.414,24.163,.521),(-78.621,12.332,.415))
SHADE=((-74.788,-21.474,.761),(-54.084,1.587,.796),(-64.359,-1.222,.678),
       (-83.672,1.125,.551),(-93.678,18.746,.449),(-76.112,23.031,.375),
       (-86.001,27.591,.353),(-65.653,27.121,.416),(-53.534,16.542,.479),
       (-57.713,39.883,.481),(-56.101,23.821,.419),(-58.542,11.622,.32))
CLIPPED=((-70.658,-4.982),(-71.428,-2.317),(-52.732,-5.061),(-85.438,-22.963),
         (-88.847,-21.468),(-56.429,3.92),(-62.871,6.941),(-65.527,6.329),
         (-60.007,31.977),(-77.872,28.136),(-80.34,23.201),(-81.927,20.119),
         (-102.229,4.169),(-99.256,3.398),(-104.551,8.358),(-106.234,11.107),
         (-103.161,23.61),(-100.858,22.443),(-117.073,32.479),(-111.259,29.17),
         (-49.913,-18.377))


def lawn(c,s,kit):
    from foresteps import clipped_shrub
    rng=Random(60626)
    def z(u,v):return float(s.z(*d.world(u,v)))-d.Z
    for j,(u,v,h) in enumerate(TREES):
        plant(c,KEY,u,v,z(u,v),"fir",j,h)
    for j,(u,v,h) in enumerate(SHADE):
        plant(c,KEY,u,v,z(u,v),"shade",j,h)
    with place(c,KEY,"hedge_line",0.,0.) as p:
        def hedge(u,v,j):
            n=j%5
            size=(.693,.79,.655,.593,.648)[n]
            height=(1.18,1.991,1.342,1.766,1.591)[n]
            kit.repeat(p,"rounded"+str(n),(u,v,z(u,v),2.399*j),
                       clipped_shrub,0.,0.,0.,size,height,7421+n,
                       (2,0,1,2,0)[n],detail=0)
            barrier(c,KEY,u,v,size*1.6,size*1.57,z(u,v)-.1,height)
        for j,v in enumerate((-31.215,-28.997,-25.312,-22.005,-17.737,-15.89,
                               -10.838,-7.4,-3.721,.109,8.098,12.137)):
            hedge(-120.327+1.232*sin(j*2.487),v,j)
        for k,(u,v) in enumerate(CLIPPED):
            hedge(u,v,k+12)
        # Short verge bollards by the foot of the west path.
        for k in range(9):
            u=-123.336
            v=-32.323+7.824*k
            p.cyl(u,v,z(u,v)-.154,.066,1.024,"chalk",7)
            p.cyl(u,v,z(u,v)+.755,.077,.107,"stone",7)
            barrier(c,KEY,u,v,.149,.149,z(u,v)-.035,.919)
    # Discontinuous ground colour in the open lawn. Do not overlay a
    # single large plane over the westward fall in the terrain.
    with place(c,KEY,"lawn_patches",0.,0.,detail=1) as p:
        for j,(u,v) in enumerate([(-108.,-32.2),(-104.2,-29.98),(-99.837,-26.9),
                                   (-112.,-20.22),(-91.68,-7.46),(-94.77,-28.684),
                                   (-101.,-16.591),(-108.08,-9.237),(-88.,1.619),
                                   (-80.45,3.516),(-112.46,-.374),(-115.123,2.458)]):
            rr=rng.uniform(1.113,2.903)
            size0=.742+.185*sin(j*2.19)
            pts=[]
            for k in range(23):
                a=k*pi*2/23
                r=rr*rng.uniform(.847,1.131)
                pts.append((u+r*cos(a),v+size0*r*sin(a)))
            p.prism(pts,-.137,-.079,"turf_dust" if j%3 else "turf2")
        for k in range(257):
            u=rng.uniform(-96.423,-83.312)
            v=rng.uniform(-23.146,-19.624)
            r=rng.uniform(.019,.062)
            p.oval(u,v,-.089,r,.784*r,.648*r,"pebble_path" if k%3 else "stone",5,3)


def roadside(c,kit):
    """Visible contours only. Paired pale boxes and a single bracket
    below the tree crowns, seen looking south in 2-03_r."""
    from foresteps import clipped_shrub
    with place(c,KEY,"roadside",0.,0.) as p,place(c,KEY,"fittings",0.,0.,detail=1) as q:
        for j,(x,y,w,b,base,h) in enumerate(g.CASES):
            z0=.05
            with p.at(x,y),q.at(x,y):
                p.box(0.,0.,(base-.14)*.5,w+.172,b+.223,base+.14,"weatherbar")
                p.box(0.,0.,base-.038,w+.202,b+.26,.082,"stone")
                p.box(0.,0.,.5*(base+h),w,b,h-base,"lawn_aluminium")
                p.box(0.,0.,h,w+.049,b+.063,.037,"pearl")
                # Narrow side joints, folded bottom edge and handles.
                for sign in (-1,1):
                    u=.5*w*sign
                    p.box(u,0.,.5*(base+h),.027,b-.052,h-base-.129,"cool_tile")
                    q.box(u+.021*sign,.287*b,.36*base+.64*h,.032,.048,.181,"metal")
                    q.box(.391*w*sign,-.5*b,.5*(base+h),.021,.02,h-base-.033,"stone")
                    for k in range(5):
                        q.box(u+.018*sign,0.,base+.171+.029*k,.015,.693*b,.012,"rail")
                p.box(0.,-b/2,.5*(base+h),w*.765,.036,h-base-.113,"pearl" if not j else "stone")
                q.box(.31*w,-b/2-.021,h-.374,.046,.035,.113,"chrome_edge")
                # A second band is apparent at the foot of the taller case.
                if j:
                    p.box(0.,0.,base+.222,w+.023,b+.048,.042,"stone")
                    p.box(0.,0.,base+.13,w+.019,b+.031,.19,"cool")
                for side in (-1,1):
                    q.box(.45*w,side*.332*b,base-.005,.061,.076,.059,"metal")
            barrier(c,KEY,x,y,w+.202,b+.26,z0-.079,h)
        # White pole, tapered shaft and small capped end.
        x,y,top,arm=g.MAST
        with p.at(x,y),q.at(x,y):
            p.cyl(0.,0.,-.101,.174,.237,"concrete",12)
            p.frustum(0.,0.,.121,.096,.073,top-.069,"chalk",12)
            p.cyl(0.,0.,.122,.133,.267,"pearl",12)
            p.box(arm*.5,0.,top-.167,arm+.053,.097,.094,"chalk")
            p.tube((0.,0.,top-.908),(arm*.773,0.,top-.174),.036,"chalk",8)
            p.cyl(arm,0.,top-.304,.037,.145,"pearl",9)
            p.frustum(arm,0.,top-.546,.203,.079,.257,"chalk",12)
            p.frustum(arm,0.,top-.731,.102,.185,.194,"gunmetal",12)
            p.frustum(arm,0.,top-.79,.041,.102,.064,"ink",12)
            for z in (top-.827,top-1.361,top-2.949):
                q.cyl(0.,0.,z,.094,.048,"metal",10)
            for side in (-1,1):
                q.cyl(.09,side*.086,.131,.015,.046,"slate",7)
        barrier(c,KEY,x,y,.242,.242,.013,top)
        u,v=-46.737,-19.979
        kit.repeat(p,"rounded_corner",(u,v,.05,1.713),clipped_shrub,
                   0.,0.,0.,.588,1.677,945,0,detail=0)
        barrier(c,KEY,u,v,1.044,1.01,.023,1.721)


def build(c,s):
    c.group(KEY,"西平北侧 · 变电所与泵房",
            ref="NJU 2024 · 2-03_b · 2-06_l,d,b · 2-17_r · 2-20_f",
            xy=d.world(-70.57,-15.164),confidence="estimate")
    kit=SchoolWalls(c,KEY)
    flat(c,kit)
    shed(c)
    pump(c,kit)
    aprons(c)
    fence(c)
    shelter(c,kit)
    lawn(c,s,kit)
    roadside(c,kit)
