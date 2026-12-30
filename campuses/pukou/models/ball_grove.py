"""Winter silhouette, streetlight and planting along the west courts.

Trunk break points and tree placement are separate from the topology.
The same rooted meshes are instanced in the editor, exchange and film.
"""
from math import pi,sqrt,cos,sin,tau
from random import Random

from arbor import add,direction
from court_tree import stem,crown,blend
from court_finish import PITS
import banks
import courtshade as q
import student_entries as e


def bare(p,seed,young):
    r=Random(seed)
    # Patchy bark, a continuous whitewash band and asymmetric root flare.
    foot=.212 if not young else .091
    fork=(r.uniform(-.227,.148),r.uniform(-.141,.239),3.368 if not young else 2.691)
    stem(p,r,True,foot,fork)

    def sprout(u,a,tilt,length,radius,rank):
        # Bend each lateral towards the light. Fade the diameter along
        # a bough, then split, alternating the long and short daughter.
        shade=r.choice(("trunk_grey","trunk_ash","trunk_brown"))
        count=4 if rank>1 else 3
        end=.46 if rank>0 else .29
        side=1 if r.random()<.5 else -1
        for j in range(count):
            a+=r.uniform(-.316,.311)
            tilt=min(.986,max(-.338,tilt+r.uniform(-.16,.203)))
            v=add(u,direction(a,tilt),length/count)
            lo=radius*(1.-(1.-end)*j/count)
            hi=radius*(1.-(1.-end)*(j+1)/count)
            p.tube(u,v,lo,shade,7 if rank>=2 else 4,end=hi)
            if rank>0 and j>=count-2:
                side=-side
                turn=r.uniform(.296,.703) if j==count-1 else r.uniform(.713,1.231)
                sprout(v,a+side*turn,tilt*.526+r.uniform(.041,.538),
                       length*r.uniform(.496,.726),lo*.721,rank-1)
            elif rank==0 and j==1:
                w=add(v,direction(a+side*.783,min(.961,tilt+.152)),length*.352)
                p.tube(v,w,hi*.816,"trunk_brown",4,end=.0047)
            u=v

    n=8 if not young else 6
    z=6.713 if not young else 3.28
    leader=[fork]
    radius=foot*.823
    for j in range(n):
        b=add(leader[-1],(r.uniform(-.251,.234),r.uniform(-.25,.192),z/n))
        leader.append(b)
    # Shared rings prevent dark cracks where consecutive cylinders
    # used to meet at a change of direction. Keep bark tint around bends.
    rings=13
    tones=[r.choice(("trunk_grey","trunk_chalk","trunk_ash")) for _ in range(rings)]
    for i,pos in enumerate(leader):
        cur=[]
        for j in range(rings):
            a=tau*j/rings+.032*i
            reach=radius*(1.-.89*i/n)*r.uniform(.959,1.075)
            cur.append(add(pos,(cos(a),sin(a),-.27 if i==0 else 0.),reach))
        if i:
            for j,col in enumerate(tones):
                p.panel([prev[j-1],prev[j],cur[j],cur[j-1]],col)
        prev=cur
    p.add(cur,[tuple(range(rings))],"trunk_grey")
    for i in range(2*n):
        t=i/(2*n)
        az=i*2.399963+r.uniform(-.289,.26)
        start=blend(leader[i//2],leader[i//2+1],r.uniform(.0,.31)+.49*(i%2))
        scale=1. if not young else .573
        reach=r.uniform(2.228,2.951)*sqrt(1.-.682*t*t)*scale
        sprout(start,az,.386+.487*t,reach,foot*(.55-.382*t),2 if young or i>11 else 3)
    sprout(leader[-1],.367,.954,1.352 if not young else .814,foot*.13,2)


def light(p):
    # A pair of separate rectangular lamps on a transverse bracket.
    h=q.HEIGHT
    p.box(0.,0.,.002,.53,.56,.254,"socle")
    p.box(0.,0.,.144,.325,.341,.042,"metal")
    p.cyl(0.,0.,.165,.126,.336,"iron",10)
    p.frustum(0.,0.,.387,.112,.067,h-.386,"pearl",14)
    for i in (-1,1):
        for j in (-1,1):
            p.cyl(i*.129,j*.131,.162,.019,.043,"iron",6)
        y=i*.618
        p.tube((0,0,h-.211),(0,y,h-.211),.041,"rail",8)
        p.box(.01,y,h-.067,.061,.054,.324,"iron")
        p.box(.084,y,h+.007,.117,.644,.361,"metal")
        p.box(.144,y,h+.012,.024,.559,.28,"duct")
        for j in range(3):
            p.box(.163,y,h+.081*j-.071,.018,.502,.058,"beam")
        for j in range(6):
            p.box(.005,y+.085*j-.211,h+.02,.061,.018,.29,"slate")
    p.box(-.128,.01,1.021,.137,.238,.316,"rail")


def level(s,x,y,label):
    if label=="pit":return banks.COURT+.061
    z=e.height(s.student_walk,x,y)
    return s.z(x,y) if z is None else z


def kit(c):
    plants={}
    for i in range(3):
        p=c.part(q.KEY,"plane"+str(i))
        bare(p,731803+i,False)
        plants["plane",i]=plants["pit",i]=p
    for i,k in enumerate((2,0,2)):
        p=c.part(q.KEY,"shade"+str(i))
        crown(p,38012+i,False,k)
        # Extend the clear stem beneath the evergreen boughs. Keep
        # the buttress and whitewash heights at their former levels.
        p.vertices=[(x,y,z+1.245*max(0.,min(1.,(z-1.163)/1.581))) for x,y,z in p.vertices]
        plants["shade",i]=p
    p=c.part(q.KEY,"sapling")
    bare(p,178335,True)
    for j in range(3):plants["sapling",j]=p
    p=c.part(q.KEY,"flood")
    light(p)
    for j in range(3):plants["lamp",j]=p
    return plants


def build(c,s):
    c.group(q.KEY,"西球场 · 树池、林带与双灯头","veg","VR 3-11 · 3 · 3-03",
            (-429.92,175.15),confidence="Estimated heights, species and hidden rows.")
    meadow(c,s)
    plants=kit(c)
    r=Random(112947)
    for i,(x,y,label,size) in enumerate(q.court(PITS)):
        z=level(s,x,y,label)
        angle=-.015 if label=="lamp" else r.uniform(-pi,pi)
        # The longest scaffold of the little tree by the southwest
        # wall must clear the cap and the runoff.
        if label=="sapling" and x<-465.:angle=.652
        if label=="lamp" and x< -480.:angle=.013
        p=plants[label,i%3]
        c.instance(p,x,y,z,angle,size)
        d={"sapling":.254,"lamp":.497}.get(label,.486)*size
        c.obstacle(q.KEY,x,y,d,d,z-.12,3.172*size)
        s.free(x,y,1.88,1.87)
    z=banks.COURT
    c.camera("BankRunoffView","北排篮架 · 灰色边带与树干",
             (-485.683,239.348,z+1.66),(-486.831,259.911,z+1.56),28.)
    c.camera("BankWestWood","坡边树列与双头灯",(-465.721,219.821,23.762),
             (-484.003,249.211,5.847),31.)
    c.camera("BankNine","西篮球场九片全貌",(-401.103,157.211,96.254),
             (-453.354,201.39,4.362),27.)
    c.camera("BankWestLow","看台旁的灯与树干",(-461.394,244.634,5.481),
             (-489.325,247.343,6.748),32.)


def meadow(c,s):
    """Seasonally pale patch between trees. Light grass, not extra kerbs."""
    import shapely as sh
    from ribbons import cover
    lawn=sh.Polygon([(-488.446,270.907),(-488.446,238.152),(-467.312,238.152),
         (-467.312,213.441),(-478.633,210.25),(-486.216,207.084),(-493.952,218.122),
         (-499.274,230.436),(-499.015,247.134),(-503.309,260.138),(-499.238,265.718),
         (-491.43,269.442)])
    cover(s,c.part("ball","westGrass"),lawn,"turf_straw",.009,skirt=False)
