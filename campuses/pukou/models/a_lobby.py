"""Teaching district A, hollow two-storey corner surrounding room 109.

Upper walls follow the rectangular roof and two voids align with the splayed
windows below. Only the hall is in a separate asset. Unseen internal walls
and the drop behind the glazed entrance are hypotheses.
"""
from math import pi, atan2, hypot
import shapely as sh
from foresteps import obstacle,boxwall
from masonry import coping
from details import sign
import lecture_site as hall
import plaza as s


def entrance(c,p,f,mid,left,right):
    """Use façade coordinates, east across the front, north through A."""
    a=s.NORTH_WALL
    ramp=s.FOYER.hi-a
    opening=getattr(c,"lecture","vr")=="review"
    for x0 in (left+.193,right-.193):
        p.box(x0,ramp*.5,.595,.386,ramp,3.679,"white_tile")
        p.box(x0,ramp*.5,-.822,.409,ramp+.005,1.21,"foundation")
        boxwall(c,a,s.FOYER.hi,-x0-.205,-x0+.205,s.GROUND,2.414)
        f.box(x0,4.105,.724,.425,.267,3.285,"stone")
    p.block(left+.342,right-.342,3.904,4.119,2.317,2.443,"iron")
    # Eight panels. Two central leaves turn into the lobby. The horizontal
    # transom and high glazing continue across the open pair.
    for j in range(8):
        u=mid+(j-3.5)*.724
        p.box(u,4.035,2.052,.691,.088,.516,"pane1")
        pivot=mid+(-.724 if j==3 else .724) if opening and j in (3,4) else u
        angle=(-1 if j==4 else 1)*pi/2 if pivot!=u else 0.
        with p.at(pivot,4.035,0.,angle),f.at(pivot,4.035,0.,angle):
            q=u-pivot
            p.box(q,0.,.678,.691,.088,2.147,"pane1" if j not in (4,5) else "pane0")
            f.box(q,-.069,.683,.707,.043,.046,"red")
            f.box(q,-.084,.041,.693,.071,.08,"chrome_edge")
            if j in range(2,6):
                f.box(q+.276*(-1)**j,-.134,.723,.036,.111,.557,"rail")
                if j==3:f.box(q,-.114,1.113,.347,.011,.172,"paper")
            if angle:
                for k in (-1,1):f.box(q+k*.341,0.,.679,.032,.122,2.151,"iron")
                for z in (s.A_SILL+.052,1.725):f.box(q,0.,z,.706,.119,.058,"iron")
                obstacle(c,a+4.397,-pivot,.734,.143,s.A_SILL,2.164)
    for j in range(9):
        if j!=4 or not opening:f.box(mid+(j-4)*.724,3.974,.963,.052,.189,2.817,"iron")
    for z in (s.A_SILL+.017,1.776,2.328):
        f.box(mid,3.946,z,5.825,.137,.062,"iron")
    f.box(mid,3.823,2.149,1.397,.212,.197,"dark")
    for x in (mid-1.805,mid+1.805):
        obstacle(c,a+4.034,-x,.183,2.21,s.A_SILL,2.163)
    if not opening:obstacle(c,a+4.034,-mid,.122,1.448,s.A_SILL,2.163)
    # The wall behind the stair and the internal board are provisional.
    for j in range(2):
        for u in (mid-1.713,mid+1.713):
            f.box(u,2.08+4.109*j,2.367,1.237,.163,.056,"beam")
    # Split skirting and short handrails down to the side exit.
    for side in (-1,1):
        x=mid+2.749*side
        for flight in (s.DOOR,s.FOYER):
            start,end=flight.lo-a,flight.hi-a
            f.tube((x,start-.17,flight.z1+.853),(x,end+.17,flight.z2+.853),.033,"rail",8)
            for i in range(3):
                y=start+(end-start)*.5*i
                z=flight.z1+(flight.z2-flight.z1)*.5*i
                f.tube((x+.113*side,y,z+.587),(x,y,z+.85),.019,"rail",7)


def join(c,p,f,x1,y1,x2,y2,lo,z,w=.24):
    p.girder((x1,y1),(x2,y2),lo,z,w,"cool_tile")
    obstacle(c,.5*(x1+x2),.5*(y1+y2),hypot(x2-x1,y2-y1),w,
             lo,z-lo,atan2(y2-y1,x2-x1))


def hall_skin(c,p,f,walls):
    # Perimeter of the high corner. The two holes are cut from one slab so
    # that neither a straight wall nor an undercroft crosses the projection.
    a,b,t=s.NORTH_WALL,33.821,8.136
    left,right,east=28.731,35.325,56.82
    plan=sh.Polygon([(a,-left),(b,-left),(42.293,-37.71),(42.293,-east),(a,-east)])
    footprint=sh.Polygon([hall.uv(*xy) for xy in hall.OUTLINE])
    sill=plan.difference(footprint.buffer(.141,join_style="mitre"))
    stair=sh.box(a,s.DOOR.left,s.FOYER.hi+.372,s.DOOR.right)
    for g in sh.get_parts(sill.difference(stair)):
        p.prism(g,s.LANE-.347,s.LANE,"concrete")
    p.prism(plan.difference(footprint.buffer(.194,join_style="mitre")),2.421,2.682,"pearl")
    # A thin return across the stage end follows the angle seen on 1-11.
    join(c,p,f,b,-28.731,42.293,-37.71,s.GROUND,t)
    join(c,p,f,42.293,-37.71,42.293,-east,2.422,t)
    p.girder((b,-28.731),(42.293,-37.71),t,t+.077,.347,"stone")
    # A bay of classroom wall faces the vestibule on the west.
    p.block(a,b,-left,-left+.26,s.GROUND,t,"cool_tile")
    for i in range(2):
        y=-30.718-2.755*i
        f.box(33.617,y,.287,.117,1.976,1.173,"iron")
        f.box(33.515,y,.286,.095,1.875,1.096,"glass")
    # Screen off the store at the back of the lobby.
    p.block(33.409,b,-36.093,-left,s.GROUND,2.439,"wall")
    boxwall(c,33.409,b,-36.093,-left,s.GROUND,2.438)
    f.box(33.353,-31.124,-.116,.143,1.625,2.474,"stone")
    for j in (-1,1):
        f.box(33.254,-31.124+.38*j,-.176,.066,.743,2.31,"timber")
        f.box(33.21,-31.124+.38*j,.273,.042,.521,.67,"pane0")
        f.box(33.174,-31.124+.099*j,-.211,.039,.045,.313,"rail")
    p.block(s.FOYER.hi,33.412,-left-.04,-left+.24,s.GROUND,2.441,"cool_tile")
    f.box(29.776,-left-.11,.223,3.28,.17,1.255,"slate")
    for i in range(5):f.box(28.546+i*.612,-left-.205,.228,.548,.055,.928,"paper")
    for i in range(3):
        f.box(28.258+i*1.932,-32.,2.375,.16,1.365,.094,"beam")
    # Side door back to the indicated room. Only the small corridor is
    # fitted out. North and NE service space is not visitor-accessible.
    wall=(hall.SIDE+.241)
    for k in (-1,1):
        stop=hall.DOOR+k*hall.WIDTH/2
        start=-6.931 if k==-1 else hall.SHOULDER
        join(c,p,f,*hall.uv(wall,start),*hall.uv(wall,stop),s.LANE,2.423,.123)
    # Clad the three exterior returns. A wooden inner lining should not
    # be seen from the arcade. Keep the weather layer outside room 109.
    with p.at(hall.U,hall.V,s.LANE,3*pi/4):
        for z,cap,mat in ((-.017,1.313,"sandstone"),(1.313,3.802,"white_tile")):
            p.box(0.,hall.REAR+.269,.5*(z+cap),2*hall.RETURN+.234,.17,cap-z,mat)
        p.box(0.,hall.REAR+.353,1.31,2*hall.RETURN+.232,.043,.037,"pearl")
        p.box(-wall,-.155,1.885,.126,11.603,3.797,"cool_tile")
        for u in (-3.923,3.923):
            p.box(u,hall.REAR+.4,2.636,.323,.126,.191,"iron")
            p.box(u,hall.REAR+.428,2.62,.264,.094,.144,"beam")
    # The two interrupted windows stay in the perimeter, not the stair.
    with f.at(hall.U,hall.V,s.LANE,3*pi/4):
        with f.at(wall,0,0,pi/2):
            for j in (-1,1):
                f.box(hall.DOOR+j*.741,-.058,1.205,.068,.206,2.527,"wood")
            f.box(hall.DOOR,-.059,2.488,1.552,.206,.093,"wood")
            f.box(hall.DOOR,-.081,2.792,.917,.102,.327,"teal")
            sign(f,"109",hall.DOOR,-.143,2.791,.249,"paper",thick=.013)
            f.box(.817,-.103,2.13,1.427,.081,1.573,"pane0")
            for j in range(12):f.box(.817+(j-5.5)*.117,-.177,2.131,.027,.065,1.617,"rail")
            walls.ac(f,-2.163,-.063,1.978)
    # Separate edge of the open bay from the steps. The room wall below
    # the rear windows has no fictitious posts in front of the seats.
    for x in (right+.42,42.193-.42,49.338,56.401):
        boxwall(c,a,a+(.334 if x==49.338 else .609),-x-.426,-x+.426,s.GROUND,2.417)
    boxwall(c,a,a+.321,-48.918,-42.193,s.GROUND,2.419)
    for x in (26.079,34.246,41.813):
        depth=.327 if x!=41.813 else .828
        for v in ((-56.647,) if x!=41.813 else (-56.396,-49.624,-38.132)):
            p.box(x,v,.527,.799,depth,3.796,"cool_tile")
            obstacle(c,x,v,.799,depth,s.LANE,3.796)
    boxwall(c,26.502,33.821,-east,-east+.346,s.GROUND,2.419)
    lvl=[(-.016,2.028),(3.832,5.782)]
    walls.face(p,0.,-east,0.,26.502,33.821,s.GROUND,t,lvl,[(29.843,4.077,7)],
               skirting=-.016,seed=3,sash="iron")
    for l,r in ((a,26.502),(33.821,42.293)):
        walls.face(p,0.,-east,0.,l,r,2.422,t,lvl[1:],[((l+r)/2,4.271,7)],
                   guard=False,sash="iron")
    f.box(a+.31,-east+.233,.292,.636,.475,4.39,"cool_tile")
    coping(f,(a+42.293)/2,-east+.113,t+.014,42.293-a)
    # Felt membrane bends at the inner chamfer. The small lower roof on
    # the entrance is a separate element.
    high=plan.difference(sh.box(a,-right,b,-left))
    p.prism(high.buffer(-.112,join_style="mitre"),7.524,7.874,"membrane")
    for i in range(1,22):
        x=a+.282+i*1.011
        lines=high.buffer(-.249,join_style="mitre").intersection(
            sh.LineString([(x,-58.),(x,-26.)]))
        for line in sh.get_parts(lines):
            if line.length>.186:p.girder(*line.coords,7.871,7.893,.023,"slate")
    for y in (-39.499,-17.471):
        f.box(a+4.526,y,t+.091,1.117,1.148,.953,"slate")
        f.box(a+4.526,y,t+.641,1.263,1.293,.177,"rail")
