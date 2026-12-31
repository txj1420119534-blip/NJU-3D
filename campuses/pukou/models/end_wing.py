"""The free-standing block between 24 and Yun Lake, see notes/residences.md.

Four single end bays and six wide paired openings on the
south elevation, with ventilation slots and external plant. The high
and low roof lines end separately at the central slot. The north face
and the blind west end are inferred from more distant oblique views.
"""
from math import pi
import dining as g
import end_house as e
from masonry import SchoolWalls
from residence_wings import place,slope,panel

EAST,Y,L,W,H,TOP,GAP,DROP,BIAS,FALL=e.ROOF
X=EAST-L*.5
MID=Y+W*.5
STEP=(L-2*e.EDGE)/e.BAYS
PITCH=(H-e.FLOOR)/6
FRONT="facade_grey"


def part(c,key,name,n=0):
    return place(c,key,name,X,MID,0.,n)


def lights(p,w,kind,north):
    """Frosted lower lights, a deeper head and a thin intermediate rail."""
    count=3 if w<3.22 else 4
    lo=.694
    hi=PITCH-.062
    dx=w/count
    p.box(0.,.533,(hi+lo)/2,w+.012,.421,hi-lo+.033,"shadowline")
    p.box(0.,.325,.35,w+.022,.47,.706,"cool_tile" if north else "pale_band")
    p.box(0.,.095,.686,w+.032,.127,.073,"yun_edge")
    p.box(0.,.206,PITCH-.033,w+.021,.218,.09,"gunmetal")
    for j in range(count):
        x=(j+.5)*dx-w*.5
        m=("yun_cloud","yun_green","yun_blind","yun_blue","pane3","yun_green")
        a=("pane1","yun_blue","pane0","pane2","pane2","pane3")
        code=(j*j+kind+j*kind)%6
        p.wall(x,.21,1.111,dx,.844,m[code])
        p.wall(x,.227,1.846,dx,.691,a[code])
        p.wall(x,.217,2.729,dx,1.121,a[(code+3)%6])
        if code==3:
            p.wall(x,.201,2.867,dx,.836,"yun_blind")
        if j==1 or j==count-2:
            p.box(x,.158,2.748,dx,.061,.033,"yun_sash")
            p.box(x-.169,.113,2.084,.083,.073,.017,"iron")
    for j in range(count+1):
        x=j*dx-w*.5
        p.box(x,.154,(lo+hi)*.5,.058,.128,hi-lo+.042,"yun_sash")
    for h in (.723,1.511,2.18,hi):
        p.box(0.,.154,h,w+.032,.129,.052,"yun_sash")
    p.box(0.,.071,1.489,w+.052,.066,.039,"rail")


def vent(p,kind):
    """Slatted infill, partially open at some air conditioning units."""
    p.box(0.,.422,PITCH*.5,.889,.596,PITCH,"yun_well")
    for x in (-.449,.449):p.box(x,.108,PITCH*.5,.065,.223,PITCH,"yun_sash")
    for h in (.144,PITCH-.16):
        p.box(0.,.025,h,.917,.48,.115,"seam")
    if kind==0:
        for i in range(22):
            p.box(0.,-.018,.282+i*.132,.875,.197,.054,"gunmetal" if i%5 else "rail")
    elif kind==1:
        for j in range(2):
            z=j*1.441
            p.box(0.,-.112,.849+z,.924,.489,.806,"porcelain")
            p.tube((.084,-.417,.872+z),(.084,-.339,.872+z),.343,"gunmetal",18)
            for k in range(7):
                p.box(.084,-.428,.872+z+(k-3)*.085,.63,.02,.028,"chrome")
            for side in (-1,1):
                p.box(.317*side,-.062,.418+z,.041,.708,.064,"rail")
            p.tube((-.404,-.114,.997+z),(-.471,.128,1.222+z),.038,"pearl",6)
    else:
        p.box(0.,-.053,PITCH*.5,.061,.431,PITCH,"rail")
        p.box(0.,-.07,.9,.906,.44,.073,"gunmetal")
        for i in range(11):p.box(0.,-.262,1.567+i*.14,.882,.105,.054,"metal")


def tip(p):
    """Narrower terminal bay. One service grille beside the window."""
    w=STEP-.426
    p.box(0.,.413,PITCH*.5,w,.423,PITCH,"shadowline")
    p.box(0.,.181,.557,w,.168,1.127,"cool_tile")
    p.box(0.,.053,.624,w,.162,.156,"porcelain")
    p.box(0.,.093,1.17,w,.223,.146,FRONT)
    p.box(.516,.155,2.23,w-1.055,.044,2.081,"bay_glass")
    for x in (-w/2+1.046,.43,w/2):
        p.box(x,.127,2.236,.094,.164,2.118,FRONT)
    p.box(.502,.092,1.994,w-1.051,.096,.064,"dove")
    for j in range(13):
        p.box(-w/2+.521,.079,1.316+.148*j,.984,.121,.042,"gunmetal")
    p.box(.0,.083,PITCH-.05,w,.104,.103,FRONT)


def front(p,kit,north):
    """Outside is local negative y. Glazing and supports are instanced."""
    end=STEP*e.BAYS/2
    p.box(0.,.228,H-.286,L,.449,.572,FRONT)
    p.box(0.,.224,H-.017,L+.029,.467,.055,"cool_tile")
    for k in range(e.BAYS+1):
        x=end-k*STEP
        if k in (0,e.BAYS):
            # Return the wide corner pier flush with the end wall.
            w=.686
            x+=(e.EDGE-w/2)*(1 if not k else -1)
        elif k in (1,15):w=.283
        elif k%2:w=0.
        else:w=.612
        if w:
            p.box(x,.364,(H+e.FLOOR-.42)/2,w,.826,H-e.FLOOR-.38,FRONT)
            if k%2==0 and k not in (0,e.BAYS):
                p.box(x,-.092,(H+e.FLOOR-.524)/2,.121,.107,H-e.FLOOR-.441,"cool")
        elif not north:
            for i in range(6):
                j=(k*3+i*2+k//2)%11
                style=1 if j in (2,5) else 2 if j==0 else 0
                if k in (3,5,7) and i>3:
                    # Two exposed machines below the top set of slats
                    # and the open middle shaft in the near crop.
                    style=1 if k==3 and i==4 else 2 if k==7 else 0
                kit.repeat(p,"plant_"+str(style),(x,0.,e.FLOOR+i*PITCH,0.),vent,style,detail=0)
        else:
            p.box(x,.423,(H+e.FLOOR)/2,.943,.823,H-e.FLOOR,"cool_tile")
        if k==e.BAYS:continue
        for j in range(6):
            z=e.FLOOR+j*PITCH
            mid=end-(k+.5)*STEP
            if k in (0,15):
                if k==0:kit.repeat(p,"strip",(mid-.08,0.,z,.0),tip,detail=0)
                else:kit.repeat(p,"strip_reverse",(mid+.08,0.,z,.0),reverse,detail=0)
            else:
                # Widen the first bay beside each terminal grille.
                edge=k in (1,14)
                wide=STEP-(.435 if edge else .755)
                u=mid+(.083 if (k%2==1)==edge else -.083)
                style=(j+2*k+k//4)%4
                name=("north" if north else "south")+"_"+str(int(edge))+"_"+str(style)
                kit.repeat(p,name,(u,.0,z,.0),lights,wide,style,north,detail=0)
    for i in range(7):
        p.box(.0,.559,e.FLOOR+i*PITCH-.066,L-.244,.949,.137,"concrete")


def reverse(p):
    tip(p)
    p.vertices[:]=[(-x,y,z) for x,y,z in p.vertices]
    p.faces[:]=[tuple(reversed(f)) for f in p.faces]

def stack(p):
    """Projected stair glazing with a return and a separate head flashing."""
    p.box(.0,-.284,.353,2.586,.636,.197,"cool_tile")
    p.box(.0,-.296,2.507,2.598,.703,.148,"cool_tile")
    p.box(.0,-.588,.368,2.546,.097,.168,"gunmetal")
    for t in (-1,1):
        with p.at(t*1.219,-.283,0.,t*pi/2):
            panel(p,.0,1.421,.533,2.015,"pane2","gunmetal",.081)
            p.box(.0,-.03,1.191,.543,.054,.088,"metal")
    for j in (-1,0,1):
        x=j*.813
        with p.at(x,-.564,0.):
            panel(p,.0,1.419,.811,2.041,"bay_glass" if j else "yun_blue","gunmetal",.084)
        p.box(x,-.603,1.194,.815,.077,.062,"dove")
        p.box(x,-.559,1.233,.713,.018,1.542,"pane1" if j==0 else "pane2")


def sides(p,kit):
    half=GAP*.5
    for t in (-1,1):
        with p.at(t*L*.5,0.,0.,t*pi/2):
            # At the west end the camera does not resolve the stair and
            # access. Keep the transverse spine separate for adjustment.
            def fill(a,b,start,end):
                p.block(min(t*a,t*b),max(t*a,t*b),.0,.873,start,end,FRONT)
            lo,hi=BIAS-half,BIAS+half
            fill(-W/2+.095,lo,e.FLOOR,H+.004)
            fill(hi,W/2-.095,e.FLOOR,H-FALL+.008)
            p.box(t*BIAS,.89,(H+e.FLOOR)/2,GAP+.129,.409,H-e.FLOOR,"yun_well")
            p.box(t*BIAS,.512,H-.204,GAP+.046,.916,.444,"cool_tile")
            for k in (lo,hi):
                p.box(t*k,.026,(H+e.FLOOR)/2,.168,.273,H-e.FLOOR+.012,"cool_tile")
            for j in range(6):
                z=e.FLOOR+j*PITCH
                kit.repeat(p,"stair_light",(-1.868*t,.0,z,0.),stack,detail=0)
                with p.at(5.456*t,-.066,z):
                    panel(p,.0,1.532,.813,1.733,"pane1","dove")
                    p.box(.0,-.041,2.046,.765,.056,.051,"chrome")
                    p.box(.0,-.073,.643,.926,.19,.069,"cool_tile")
                if j or t==1:
                    with p.at(t*BIAS,.649,z):
                        panel(p,.0,1.536,1.282,1.802,"pane2","yun_louvre")
                        p.box(.0,-.042,1.529,.064,.064,1.823,"gunmetal")
                        p.box(.0,-.049,1.882,1.29,.094,.057,"yun_sash")
                        p.box(.0,-.052,.631,1.47,.226,.083,"yun_edge")
                for x,w in ((.5*(-W/2+lo),W/2+lo-.14),(.5*(hi+W/2),W/2-hi-.14)):
                    p.box(t*x,-.011,z+PITCH-.124,w,.053,.092,"cool_tile")


def roofs(p,q):
    # A rectangular return on each side of the central service well.
    # Short flat lips put the red slopes behind the two parapets.
    for t in (-1,1):
        high=TOP-(DROP if t==1 else 0.)
        ridge=BIAS+t*GAP*.5
        edge=t*(W*.5-(e.STEP if t==-1 else .846))
        z=H-(FALL if t==1 else 0.)
        lo=z-e.SET
        slope(p,q,-L/2+.032,L/2-.032,edge,ridge,lo,high,"yun_roof",False)
        p.box(.0,ridge,(high+H-.249)/2,L-.018,.16,high-H+.267,"cool_tile")
        p.box(.0,ridge,high+.023,L+.097,.17,.122,"slate")
        a,b=sorted([t*(W*.5-.099),edge-t*.093])
        p.block(-L/2+.023,L/2-.023,a,b,z-.238,z-.074,"membrane")
        p.box(.0,t*(W/2-.177),z-.094,L-.023,.211,.194,FRONT)
        for side in (-1,1):
            p.box(side*(L/2-.064),(a+b)*.5,z-.087,.16,b-a,.187,FRONT)
            # A light metal strip reads against the darker red tile edge.
            # Close the stepped profile at both transverse ends.
            face=[(side*(L/2+.006),y,h) for y,h in ((edge,lo-.213),
                  (ridge,high-.216),(ridge,high+.034),(edge,lo+.022))]
            if side*t>0:face.reverse()
            p.panel(face,"facade_grey")
            q.tube((side*L/2,edge,lo+.014),(side*L/2,ridge,high+.027),
                   .067,"cool_tile",7)
        for j in range(1,16):
            for k in (-1.,1.) if j%2 else (0.,):
                x=e.grid(j)-X+k*.881
                if j%3==0 and k<0:continue
                y=edge+t*.324
                q.cyl(x,y,z-.26,.063,.426,"clad",8)
                q.cyl(x,y,z+.15,.092,.056,"yun_edge",8)
                q.cyl(x,y,z+.198,.057,.023,"dark",8)
    p.block(-L/2+.082,L/2-.082,BIAS-GAP*.5,BIAS+GAP*.5,H-.214,H+.009,"membrane")


def endhouse(c,key,site=None):
    kit=SchoolWalls(c,key)
    with part(c,key,"plinth") as p:
        p.block(-L/2+.132,L/2-.132,-W/2+.189,W/2-.172,-.669,e.FLOOR+.017,"stone")
        p.block(-L/2+.778,L/2-.778,-W/2+.723,W/2-.723,e.FLOOR-.061,H-.103,FRONT)
    with part(c,key,"wall_25") as p,part(c,key,"gables_25") as q:
        for t in (-1,1):
            with p.at(.0,t*W*.5,.0,pi if t==1 else 0.):
                front(p,kit,t==1)
        sides(q,kit)
    with part(c,key,"roof_25") as p,part(c,key,"battens_25",1) as q:
        roofs(p,q)
    from end_lane import stoop
    stoop(c,key)
    c.obstacle(key,*g.world(X,MID),L+1.4,W+.57,g.Z-.29,TOP+.511,g.ANGLE)
    if site:site.free(*g.world(X,MID),L+3,W+3,g.ANGLE)
