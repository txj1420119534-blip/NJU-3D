"""Science Hall (East Building), reconstructed state, NJU Archives 10671.

Dimensions are in metres on the *reconstruction* plans; the historical
two-storey photograph does not describe the building now standing. Origin
at the full wall bounding box centre projected onto the entrance pavement.
"""
from math import asin, cos, sin, pi
from pathlib import Path
from random import Random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from east_common import Plane, Parts, wall, sash, span, entrance, roof, build

HALF = 49.430/2
BAY = 14.990/2
FRONT = -24.355/2
REAR = -FRONT-6.700
LEVEL = .10
FLOORS = [LEVEL+h for h in (-3.170,0,3.500,7.000,10.500)]
VIEWS = {
    'east_hero': ((-.6,-75,6.89),(0,-5.5,11.7),38.9),
    'east_detail': ((.15,-22.91,1.827),(0,FRONT,2.467),35.1),
    'east_inside': ((7.743,-3.448,1.506),(14.852,.213,1.671),20.32),
    'east_theatre': ((-3.21,9.483,2.321),(.5,.03,1.344),19.2),
    'east_aerial': ((52,34,62),(0,.03,8.446),36.1),
}
LIGHTS = [
    ((x,-2.758,3.26),63,1.69,(.88,.936,1.)) for x in (-12,-6,0,6,12,17)
]+[
    ((x,y,3.173),power,2.39,(1,.90,.75)) for x,y,power in
    ((21,-2.79,249),(9,2.97,73),(0,-8.,106),(-3,2,82),(3,2,82),(0,7,96))
]


def high_pitch(y):
    # The west slope continues the uninterrupted wings until their ridge.
    # Cubic Hermite interpolation shares the exact height and first derivative.
    if y<=-3.35:
        u = (y-FRONT+1.525)/(-3.35-FRONT+1.525)
        return 10.332+(16.15-10.332)*(.52*u+.48*u*u)
    u = (y+3.35)/5.027
    m = (16.15-10.332)*1.48/(-3.35-FRONT+1.525)
    return 16.15+u*(m*5.027+(21.90-16.15-m*5.027)*u)


def shell(p):
    rng = Random(1958)
    def facade(f,half,centres,key,central=False,lecture=False):
        openings = [(-1.018,1.018,LEVEL,LEVEL+3.37)] if central else []
        top = 14.23 if lecture else 10.608
        for level in FLOORS[:-1 if not lecture else None]:
            for x,w in centres:
                if central and abs(x)<2.3 and level<1:
                    continue
                b = level+.813
                t = level+2.861
                if level<0:
                    b,t = level+.703,level+2.297
                openings.append((x-w/2,x+w/2,b,t))
                sash(f,x,w,b,t,2 if w<1.1 else 3)
        wall(f,rng,-half,half,-3.24,top,openings,.483)
        for h in (.764,.91,3.158,top-.236):
            segments = [(-half,-2.237),(2.237,half)] if central and h<4 else [(-half,half)]
            for a,b in segments:
                f.rect('carve',a,b,h-.051,h+.058,-.029,.068)
        for x in span(-half+.386,half-.386,max(1,round(half*2/3.15))):
            f.rect('stone',x-.158,x+.158,top-.663,top-.308,-.017,.212)
            f.rect('carve',x-.209,x+.209,top-.381,top-.176,-.019,.253)
        f.finish(key,p)

    spacing = [(s*u,w) for s in (-1,1) for u,w in [(1.398,.962),(4.695,1.8),
               (7.845,1.8),(10.995,1.8),(14.145,1.8),(17.295,1.8),(21.692,1.803)]]
    facade(Plane(0,FRONT,0,-1),HALF,spacing+[(0,.962)],'west',central=True)
    facade(Plane(0,-FRONT,0,1),BAY,[(x,1.202) for x in span(-5.442,5.442,4)],
           'east_central',lecture=True)
    for s in (-1,1):
        side = Plane(s*HALF,(FRONT+REAR)/2,s,0)
        facade(side,(REAR-FRONT)/2,[(x,1.388) for x in span(-6.236,6.236,4)],'end')
        rear = Plane(s*(BAY+HALF)/2,REAR,0,1)
        facade(rear,(HALF-BAY)/2,[(x,1.421) for x in span(-6.702,6.702,4)],'east')
        side = Plane(s*BAY,(REAR-FRONT)/2,s,0)
        facade(side,3.35,[(-1.543,1.171),(1.543,1.171)],'lecture_return',lecture=True)

        # The white clerestory behind the projecting red barge boards.
        g = Plane(s*BAY,0,s,0)
        for i in range(50):
            a = -4+i*.324
            b = a+.324
            k = min(1,abs((a+b)/2-1.677)/(15.38 if a<1.677 else 11.851))
            top = 21.89-(11.65 if a<1.677 else 7.934)*k*(1.48-.48*k)
            if a<1.677:
                top = high_pitch((a+b)*.5)-.105
            low = 10.566 if a<REAR else 14.121
            l,r = sorted((s*a,s*b))
            g.rect('lime',l,r,low,top,-.143,.021)
            g.rect('rust',l,r,top-.342,top+.167,.018,.122)
        g.rect('red',s*1.67-1.158,s*1.67+1.158,18.248,19.157,.029,.123)
        for y in span(-1.08,1.08,21):
            x = s*1.67+y
            g.rect('panel',x-.016,x+.016,18.289,19.116,.121,.147)
        g.finish('gallery_gable',p)
    entrance(p,FRONT,LEVEL)
    # Section and elevation disagree slightly on end ridge height. Use
    # elevation, deduct ridge-end finial height from both target heights.
    roof(26.24,21.993,FRONT-1.525,REAR+1.525,-3.35,10.332,16.15,
         'wings',cut=7.54)
    roof(7.54,7.54,FRONT-1.525,-FRONT+1.35,1.677,10.332,21.90,
         'raised',rear=13.966,join=high_pitch)


def floors(p):
    slab = Parts()
    for top in FLOORS:
        def patch(x1,x2,y1,y2):
            slab.box('pearl' if top!=LEVEL else 'ash',(x1+x2)/2,(y1+y2)/2,top-.098,
                     x2-x1,y2-y1,.196)
        patch(-24.36,24.36,FRONT+.395,-1.233)
        patch(-7.54,7.54,-1.233,REAR-.427)
        patch(-7.15,7.15,REAR-.427,-FRONT-.431)
        for s in (-1,1):
            a,b = sorted((s*10.08,s*24.36))
            patch(a,b,-1.233,REAR-.427)
            a,b = sorted((s*7.54,s*10.08))
            patch(a,b,4.84,REAR-.427)
            if top in (FLOORS[0],FLOORS[-1]):
                patch(a,b,-1.233,4.84)
    slab.box('lime',0,5.48,14.028,14.123,12.481,.151)
    slab.emit('floor_slabs',p)

    stair = Parts()
    for s in (-1,1):
        # Guard the open descending flight next to the up-run.
        x = s*9.41
        for top in FLOORS[1:-1]:
            stair.box('wheat',x,-1.295,top+.428,1.274,.161,.856)
            stair.box('walnut',x,-1.295,top+.904,1.307,.173,.104)
            stair.rod('red',(s*8.768,-1.302,top+.917),(s*8.768,.591,top+1.869),.053,n=10)

    for s in (-1,1):
        for low,top in zip(FLOORS,FLOORS[1:]):
            half = (top-low)*.5
            for run in range(2):
                x = s*(8.171+run*1.238)
                y = -1.238 if not run else 2.333
                z = low+run*half
                step = -.3571 if run else .3571
                for i in range(10):
                    b = z+(i+1)*half/10
                    v = y+(i+.5)*step
                    stair.box('granite',x,v,b-.155,1.192,.359,.31)
                    stair.box('black',x,v-step*.41,b-.009,1.194,.036,.023)
                    if i%2==0:
                        u = x+(.571 if run==0 else -.571)*s
                        stair.rod('steel',(u,v,b),(u,v,b+.826),.019)
                stair.rod('red',(u,y,z+.898),(u,y+step*10,z+half+.898),.049,n=9)
            stair.box('stone',s*8.792,3.594,low+half-.089,2.573,2.522,.178)
    stair.emit('paired_stairs',p)


def partition(f, left, right, low, top, doors, passages=()):
    """Cream two-tone plaster, solid wood doors and clear overlights."""
    gaps = [(x-w/2,x+w/2,True) for x,w in doors]+[(a,b,False) for a,b in passages]
    a = left
    for l,r,is_door in sorted(gaps)+[(right,right,False)]:
        for c,b,t in (('black',0,.089),('wheat',.089,1.137),('ivory',1.137,top-low),
                      ('pearl',top-low-.18,top-low)):
            f.rect(c,a,l,low+b,low+t,-.192,.03 if c in ('black','pearl') else 0)
        if l<r:
            f.rect('ivory',l,r,low+2.893,top,-.195,0)
        if is_door:
            for u in (l,r):
                f.rect('oak',u-.053,u+.053,low,low+2.912,-.224,.029)
            leaf = (l+r)/2 if r-l>1.4 and low==LEVEL else r
            f.rect('walnut',l,leaf,low+.009,low+2.127,-.101,-.025)
            f.rect('pane',l,r,low+2.145,low+2.83,-.094,-.067)
            for z in (2.121,2.833):
                f.rect('oak',l,r,low+z,low+z+.07,-.192,.031)
            for u in span(l+.103,r-.103,3):
                f.rect('walnut',u-.018,u+.018,low+2.14,low+2.838,-.114,-.035)
            for z,t in ((.184,.758),(.864,1.934)):
                f.rect('panel',l+.112,leaf-.114,low+z,low+t,-.027,-.011)
            f.rect('steel',leaf-.172,leaf-.131,low+.897,low+1.195,-.006,.057)
            f.rect('gold',leaf-.285,leaf-.151,low+1.047,low+1.079,.043,.081)
            f.rect('tile',(l+r)/2-.144,(l+r)/2+.144,low+2.998,low+3.109,0,.023)
        a = r


def corridor(p):
    trim = Parts()
    for b,t in zip(FLOORS,FLOORS[1:]):
        rear = Plane(0,-1.289,0,-1)
        partition(rear,-18.78,18.78,b,t-.171,[(q*x,1.092) for x in (5.371,12.279,17.) for q in (-1,1)],
                  ((-10.12,-7.54),(7.54,10.12)))
        rear.finish('rear_corridor',p)
        west = Plane(0,-4.108,0,1)
        partition(west,-18.78,18.78,b,t-.17,[(q*x,.988) for x in (3.821,11.198,16.6) for q in (-1,1)],
                  ((-2.132,2.132),) if b==LEVEL else ((-.687,.687),))
        west.finish('front_corridor',p)
        for s in (-1,1):
            end = Plane(s*18.736,-2.687,-s,0)
            partition(end,-8.123,8.123,b,t-.163,[(0,1.52)])
            end.finish('end_corridor',p)
            for x in (2.209,9.465):
                trim.box('ivory',s*x,-7.973,(b+t)/2-.049,.205,7.393,t-b-.202)
            for x in (7.356,10.212):
                trim.box('ivory',s*x,1.861,(b+t)/2-.053,.201,6.113,t-b-.155)
                trim.box('wheat',s*x,1.861,b+.559,.233,6.122,1.114)
            for y in (-1.444,-3.947):
                trim.box('black',s*9.35,y,b+.005,18.66,.102,.011)
        for x in span(-16,16,8):
            trim.box('steel',x,-2.724,t-.243,1.25,.357,.107)
            trim.box('light',x,-2.724,t-.304,1.184,.304,.022)
    # Fine joints in the terrazzo and an open final door leaf.
    for x in span(-18.0,18.0,42):
        trim.box('granite',x,-2.699,LEVEL+.004,.006,2.546,.008)
    for y in (-2.272,-3.119):
        trim.box('granite',0,y,LEVEL+.004,37.397,.006,.008)
    trim.box('walnut',18.334,-3.401,1.183,.762,.075,2.125)
    trim.box('steel',17.991,-3.332,1.089,.044,.035,.261)
    for x in span(10.535,16.561,5):
        trim.box('teal',x,-4.018,1.996,1.173,.156,1.243)
        trim.box('pearl',x,-3.934,1.986,.906,.021,.974)
        for j in range(8):
            trim.box('ash',x,-3.919,1.695+j*.071,.689,.003,.011)
        trim.box('pane',x,-3.884,1.996,1.174,.018,1.25)
        trim.box('steel',x+.58,-3.881,1.996,.023,.035,1.322)
    trim.box('ash',10.772,-1.372,2.476,.913,.185,1.031)
    for x in (10.555,10.994):
        trim.box('steel',x,-1.477,2.477,.427,.042,.951)
        trim.box('black',x,-1.502,2.581,.119,.032,.109)
    trim.rod('steel',(10.417,-1.549,.113),(10.417,-1.549,.814),.137,n=20)
    trim.rod('black',(10.417,-1.549,.815),(10.417,-1.549,.821),.103,n=20)
    trim.box('wine',18.299,-1.581,.448,.718,.465,.696)
    for x in (17.831,17.569):
        trim.rod('wine',(x,-1.6,.115),(x,-1.6,.557),.089,n=12)
        trim.rod('steel',(x,-1.6,.557),(x,-1.6,.642),.044)
    trim.emit('corridor_fittings',p)


def lecture(p):
    """Two curved lecture-room plans. Seat profiles and woodwork are hypotheses."""
    seats = Parts()
    for floor in (LEVEL,LEVEL+3.5):
        seats.box('walnut',0,-.89,floor+1.628,7.614,.185,2.04)
        seats.box('pine',0,-.781,floor+1.678,7.515,.056,1.829)
        seats.box('maple',0,-.708,floor+.714,7.595,.252,.064)
        seats.box('oak',0,.913,floor+.476,2.347,.682,.946)
        seats.box('maple',0,.913,floor+.974,2.498,.735,.051)
        for i in range(8):
            radius = 8.5+i*.965
            for j in range(-11,12):
                x = j*.508
                y = (radius**2-x*x)**.5-5.086
                a = -asin(x/radius)
                w = .505/cos(a)
                z = floor+.091*i
                if i:
                    seats.box('floor',x,y,z-i*.0455,w+.023,.989,i*.091,a)
                if j in (-5,5):
                    continue
                seats.box('red',x,y,z+.486,w-.032,.423,.077,a)
                seats.box('oak',x-.173*sin(a),y+.173*cos(a),z+.725,w-.019,.08,.494,a)
                seats.box('maple',x+.239*sin(a),y-.239*cos(a),z+.795,w-.012,.233,.041,a)
                for s in (-1,1):
                    u,v = x+s*.183*cos(a),y+s*.183*sin(a)
                    seats.rod('tile',(u,v,z),(u,v,z+.447),.023)
        for y in (1.716,4.744,7.772):
            seats.box('pearl',0,y,floor+3.143,14.025,.191,.252)
            for x in (-3.293,3.293):
                seats.box('light',x,y,floor+3.006,2.149,.159,.031)
    seats.emit('lecture_fittings',p)


def recipe(p):
    shell(p)
    floors(p)
    corridor(p)
    lecture(p)


if __name__=='__main__':
    build('east',-pi/2,[24.355,49.430,6.7,14.99],FRONT,
          'NJU Archives 10671, reconstructed 1F, 2F, 3F, west elevation and section',
          recipe,VIEWS,LIGHTS)
