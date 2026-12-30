"""Sprint grid, field numerals and paired long jump runways at Pukou."""
from math import pi,sin,cos
from random import Random

from shapely.geometry import box,LineString
from shapely.ops import unary_union

from fields import SPAN,INNER,LANE,OUTER,N,SPRINT,SY,JUMPS

# These are original centre strokes in a unit high stencil.
DIGITS=(
    [[(-.293,.238),(-.254,.359),(-.138,.44),(.138,.44),(.254,.359),(.293,.238),
      (.293,-.238),(.254,-.359),(.138,-.44),(-.138,-.44),(-.254,-.359),(-.293,-.238),(-.293,.238)]],
    [[(-.166,.277),(.042,.43),(.042,-.439)],[(-.184,-.439),(.235,-.439)]],
    [[(-.274,.225),(-.231,.347),(-.121,.436),(.126,.436),(.243,.363),(.277,.265),(.277,.163),
      (.209,.036),(-.206,-.259),(-.28,-.369),(-.28,-.439),(.309,-.439)]],
    [[(-.25,.4),(.237,.4),(-.039,.046),(.132,.046),(.248,-.026),(.293,-.123),(.293,-.254),
      (.245,-.355),(.118,-.437),(-.108,-.437),(-.229,-.362),(-.278,-.269)]],
    [[(.153,-.44),(.153,.435),(-.302,-.158),(.312,-.158)]],
    [[(.224,.428),(-.213,.428),(-.26,.026),(-.154,.084),(.102,.084),(.212,.031),(.273,-.065),
      (.273,-.272),(.221,-.362),(.092,-.437),(-.115,-.437),(-.236,-.369),(-.28,-.265)]],
    [[(.262,.29),(.213,.376),(.108,.438),(-.094,.438),(-.227,.351),(-.279,.192),
      (-.279,-.251),(-.213,-.367),(-.101,-.436),(.128,-.436),(.224,-.38),(.271,-.278),
      (.271,-.127),(.203,-.02),(.108,.035),(-.098,.035),(-.274,-.094)]],
    [[(-.268,.418),(.289,.418),(-.099,-.442)]],
    [[(.127,.012),(-.127,.012),(-.251,.101),(-.269,.258),(-.21,.373),(-.112,.439),(.122,.439),
      (.221,.373),(.27,.251),(.251,.101),(.127,.012),(.26,-.099),(.285,-.267),(.214,-.376),
      (.099,-.438),(-.12,-.438),(-.224,-.37),(-.28,-.258),(-.253,-.112),(-.127,.012)]])
DIGITS+=([[(-x,-y) for x,y in row] for row in DIGITS[6]],)


def number(p,x,y,n):
    for i,ch in enumerate(str(n)):
        a=x if n<10 else x+.329*(i-.5)
        width=.517 if n==10 else .779
        strokes=[LineString([(a+u*width,y+.787*v) for u,v in row]).buffer(.051,
                 cap_style="flat",join_style="round",quad_segs=4) for row in DIGITS[int(ch)]]
        p.prism(unary_union(strokes),.014,.031,"field_line")


def finish(p):
    # The two straight arms extend past the tangency. The western
    # starting line for 110 m is at v=+70, finish at v=-40.
    for side,lanes in ((-1,SPRINT),(1,N)):
        for i in range(lanes+1):
            x=side*(INNER+LANE*i)
            p.top(x,0,.0315,.053,2*SY,"field_line" if i in (0,lanes) else "field_fade")
        width=lanes*LANE
        x=side*(INNER+width*.5)
        for j in (-1,1):p.top(x,j*(SY-.029),.031,width,.058,"board_rim")
        for v in (-40.,-39.,60.,69.,70.):
            if side>0 and v not in (-40.,60.):continue
            p.top(x,v,.0325,width,.052,"field_line")
        for j in range(lanes):
            u=side*(INNER+(j+.5)*LANE)
            if side<0:
                for v in (-39.50,69.50):number(p,u,v,j+1)
            for y in (-35.49,-26.35,-17.21,-8.07,1.07,10.21,19.35,28.49,37.63,46.77):
                for k in (-1,1):p.top(u+k*.506,y,.033,.132,.048,"field_fade")
    # Indicative stagger marks. Offsets follow extra arc length.
    for j in range(1,N):
        r=INNER+(j+.5)*LANE
        for side in (-1,1):
            for mult in (1,2):
                t=(pi if side<0 else 0)+mult*pi*(LANE*j-.10)/r
                with p.at(0,side*SPAN,0,t):
                    p.top(r,0,.034,LANE-.086,.085,"field_fade" if mult==1 else "field_line")


def jumps():
    return unary_union([box(x-2.584,y-4.535,x+2.584,y+4.535)
                        for x,a,b in JUMPS for y in (a,b)])


def runways(p,d):
    rng=Random(353543)
    for x,a,b in JUMPS:
        y0,y1=a+4.535,b-4.535
        p.block(x-1.267,x+1.267,y0,y1,-.052,.015,"track")
        for i in (-1,0,1):
            d.top(x+i*1.226,(y0+y1)/2,.019,.05,y1-y0,"field_line" if not i else "field_fade")
        for y,sign in ((a,1.),(b,-1.)):
            # Shallow recessed sand trays with a continuous retaining lip.
            frame=box(x-2.584,y-4.535,x+2.584,y+4.535)
            sand=box(x-2.503,y-4.448,x+2.503,y+4.448)
            p.prism(frame.difference(sand),-.46,.012,"pit_apron")
            p.prism(sand,-.414,-.016,"pit_sand")
            for j in range(156):
                t=rng.uniform(0.,6.28)
                u=x+rng.uniform(-2.246,2.246)
                v=y+rng.uniform(-4.168,4.168)
                radius=rng.uniform(.037,.189)
                color=rng.choice(("pit_shade","pit_light","pit_sand"))
                # A low, tapered three-dimensional mound following the
                # direction of the run, separate from the take-off boards.
                with d.at(u,v,-.023,t*.165):
                    verts=[(radius*cos(i*pi/4)*.749,radius*sin(i*pi/4)*1.287,0.)
                           for i in range(8)]+[(0.,0.,rng.uniform(.011,.023))]
                    d.add(verts,[(j,(j+1)%8,8) for j in range(8)]+[tuple(reversed(range(8)))],color)
            for k in (-1,1):
                u=x+.61*k
                v=y+sign*(4.535+(3.087 if k*sign<0 else 8.716))
                d.box(u,v,.014,1.203,.274,.012,"iron")
                d.box(u,v,.018,1.16,.214,.011,"field_line")
                d.top(u,v-.082*sign,.025,1.16,.035,"clay")
