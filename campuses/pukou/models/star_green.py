"""Planting at the ends of the star platform, estimated from opposing views.

A single 1-03 eye, the 1-07 and 1-08 obliques and the 421451 drone
constrain the layers. The unobserved understory is illustrative.
"""
from math import cos,sin,tau
from random import Random

from shapely import LineString

from arbor import canopy,direction,add,spray
from avenue_plants import bole,cedar
from ribbons import cover
import star_lane as a


def clipped_pine(p):
    """Asymmetric horizontal pads and an off-centre leader in the lawn."""
    rng=Random(73972)
    joints=[(.0,.0,-.173),(.0,.0,.352),(-.034,.018,.725),(-.113,.04,1.132),
            (-.066,.04,1.509),(-.184,.051,1.863),(-.233,.146,2.23),
            (-.369,.157,2.595),(-.457,.174,2.738)]
    for i,(v,w) in enumerate(zip(joints,joints[1:])):
        size=.0615-.0064*i
        p.tube(v,w,size,"whitewash" if i<3 else "bark",10,end=size-.0059)
    for i,(root,extent) in enumerate(zip(joints[2:],(1.087,.983,.707,.836,.653,.443,.259))):
        for j in range(max(2,5-i//2)):
            ang=i*1.276+j*2.38
            r=extent*rng.uniform(.674,1.065)
            end=add(root,direction(ang,rng.uniform(-.18,.09)),r)
            elbow=add(root,direction(ang+.348,.089),r*.53)
            p.tube(root,elbow,.027,"bark",6,end=.018)
            p.tube(elbow,end,.021,"bark",5,end=.007)
            for k in range(9):
                u=ang+k*2.398
                t=add(end,direction(u,rng.uniform(.133,.872)),rng.uniform(.064,.223))
                p.tube(end,t,.0081,"bark",4,end=.0022)
                shade=rng.choice((0,1,1,2))
                p.oval(*t,.176,.142,.103,f"leaf2_{shade}",6,3,rng,.817)
                for f in range(7):
                    shoot=add(t,direction(u+f*2.39,.251+f*.108),.099)
                    spray(p,rng,shoot,u+f,shade,2,.089)


def block(p,seed,palette):
    """Foliage along one metre of a low rectangular trimmed hedge."""
    rng=Random(seed)
    for j in range(9):
        x,y=(j%3-1)*.292,(j//3-1)*.33
        p.tube((x,y,-.127),(x+.072,y,.472),.023,"bark",5,end=.011)
        p.oval(x,y,.295,.308,.315,.252,f"leaf{palette}_0",7,4,rng,.334)
        for k in range(18):
            top=rng.uniform(.507,.668)
            q=(x+rng.uniform(-.213,.206),y+rng.uniform(-.22,.223),top)
            start=(x+.043,y,.354)
            p.tube(start,q,.0056,"bark",4,end=.0021)
            for index,t in enumerate((.43,.82,1.)):
                tip=add(start,tuple(b-a0 for a0,b in zip(start,q)),t)
                spray(p,rng,tip,2.399*k+t,rng.choice((1,1,2))+index//2,palette,.103)


def ball(p,rng,palette):
    """Pruned shell around woody stems. Leaves follow a common envelope."""
    p.tube((0.,0.,-.206),(.014,-.022,.56),.064,"bark",7,end=.022)
    p.oval(0.,0.,.706,1.126,1.106,.68,f"leaf{palette}_0",18,9,rng,.126)
    for j in range(138):
        theta=j*2.399963
        z=(j+.417)/69-1.
        x,y,_=direction(theta,z)
        r=rng.uniform(.982,1.039)
        bud=(1.088*x*r,1.119*y*r,.769+.615*z)
        start=(.044*x,.019*y,.197+.27*(1+z))
        p.tube(start,bud,.016,"bark",4,end=.0051)
        shade=max(0,min(3,int(1.262+z*1.473+rng.uniform(-.48,.617))))
        p.oval(*bud,.188,.187,.142,f"leaf{palette}_{shade}",7,4,rng,.239)
        for k in range(8):
            angle=theta+2.4*k
            v=add(bud,direction(angle,rng.uniform(-.51,.968)),rng.uniform(.107,.163))
            spray(p,rng,v,angle,shade,palette,rng.uniform(.081,.134))


def leafy(p,rng,palette):
    """Round high crown on spreading branches with small outer whorls."""
    low=bole(p,rng,2.647,.221)
    spine=add(low,(.153,-.285,4.631))
    p.tube(low,spine,.151,"trunk_brown",9,end=.067)
    for j in range(28):
        t=(j+.55)/28
        az=j*2.39996+rng.uniform(-.124,.157)
        x,y,z=direction(az,2*t-1)
        width=rng.uniform(2.235,2.697)
        tip=add(spine,(width*x,width*y,z*2.964))
        fork=add(low,(.14*t,-.188*t,t*3.556))
        bend=add(fork,direction(az-.469,.49),rng.uniform(.881,1.361))
        p.tube(fork,bend,.118-t*.053,"trunk_brown",7,end=.067)
        p.tube(bend,tip,.074,"bark",6,end=.029)
        level=max(0,min(3,int(3.62*t+rng.uniform(-.51,.448))))
        p.oval(*tip,1.045,1.157,1.209,f"leaf{palette}_{max(0,level-1)}",9,5,rng,.397)
        for k in range(12):
            theta=az+2.39996*k
            twig=add(tip,direction(theta,(k+.523)/6-1.),rng.uniform(.756,1.222))
            p.tube(tip,twig,.027,"bark",5,end=.008)
            tint=min(4,max(0,level+rng.choice((-1,0,0,1))))
            p.oval(*twig,.659,.676,.609,f"leaf{palette}_{max(0,tint-1)}",7,4,rng,.521)
            for i in range(7):
                a=theta+i*2.39996
                v=add(twig,direction(a,(i+.58)/3.5-1.),rng.uniform(.497,.743))
                p.oval(*v,.312,.296,.269,f"leaf{palette}_{tint}",5,3,rng,.719)
                for b in range(3):
                    phi=a+2.399*b
                    axis=direction(phi,rng.uniform(-.743,.836))
                    shoot=add(v,axis,rng.uniform(.202,.298))
                    spray(p,rng,shoot,phi,tint,palette,rng.uniform(.193,.281))


def bloom(p,seed):
    rng=Random(seed)
    ball(p,rng,0)
    # Flowering side of the grove, with a few visible petal clusters
    # above the leaf surface. Colours are seasonal observations.
    for j in range(38):
        az=j*2.4
        x,y,z=direction(az,rng.uniform(.0,1.))
        tip=(1.179*x,1.18*y,.729+.79*z)
        for k in range(5):
            t=az+k*tau/5
            p.oval(*add(tip,direction(t,.57),.035),.032,.032,.026,
                   "bud_warm" if k%2 else "bud_sun",5,3,rng,.239)
        p.oval(*add(tip,(0.,0.,.025)),.028,.025,.022,"bud_core",5,3)


def path(c,s):
    # In the 1-08 front the band at the foot of the two hedges
    # drops towards the right, even after rectification.
    line=LineString([(-5.655,-93.942),(11.537,-97.304)])
    width=1.384
    strip=line.buffer(width*.5,cap_style="flat")
    c.star_crossing.update(walk=list(strip.exterior.coords),axis=list(line.coords),toe=.094)
    p=c.part(a.KEY,"garden_walk")
    cover(s,p,strip,"verge_brick3",.094)
    u=line.offset_curve(-width*.46)
    cover(s,p,u.buffer(.043,cap_style="flat"),"verge_band",.097)
    # Represent the small pavers with continuous cross joints. The
    # headers terminate in stone edging along the two lawns.
    for j in range(1,78):
        w=line.interpolate(j/78.,normalized=True)
        v=LineString([(w.x-.151,w.y-.772),(w.x+.151,w.y+.772)])
        edge=v.buffer(.0053,cap_style="flat").intersection(strip)
        cover(s,p,edge,"verge_joint",.096,False)
    for j in range(1,8):
        q=line.offset_curve((j-4)*.166)
        cover(s,p,q.buffer(.004,cap_style="flat"),"verge_joint",.0955,False)


def short_lights(c,s):
    p=c.part(a.KEY,"short_light")
    p.box(0.,0.,.074,.161,.176,.338,"iron")
    p.box(0.,0.,.341,.145,.154,.199,"lemon")
    for j in (-1,1):
        for k in (-1,1):
            p.box(.069*j,.079*k,.338,.011,.013,.21,"silver")
    for j in range(1,7):
        p.box(0.,0.,.229+.032*j,.158,.166,.009,"iron")
    p.box(0.,0.,.46,.177,.178,.055,"charcoal")
    for x,y,h in ((-4.147,-95.11,.476),(-3.974,-98.69,.48),(-3.691,-106.24,.49),
                  (2.903,-96.542,.443),(10.77,-98.71,.466),(11.075,-105.714,.492),
                  (-3.537,-114.028,.512),(11.04,-113.567,.529)):
        z=s.z(x,y)
        c.instance(p,x,y,z,-.059,h/.4875)
        c.obstacle(a.KEY,x,y,.184,.184,z-.105,h+.112)


def build(c,s):
    key=c.group(a.GARDEN,"南京大学星 · 草坪与花带","veg",
                "NJU 421451, VR 1-03 / 1-07 / 1-08 / 1-18",(8.6,-56.8))
    path(c,s)
    short_lights(c,s)
    source={}
    def plant(style,x,y,h,w,turn=0.):
        if style not in source:
            p=c.part(key,style)
            if style=="pine":clipped_pine(p)
            elif style=="cedar":cedar(p,73120,.74)
            elif style=="plane":leafy(p,Random(73184),0)
            elif style=="round":canopy(p,Random(73190),0,True)
            elif style=="green":leafy(p,Random(73128),1)
            elif style=="bloom":bloom(p,73139)
            elif style=="red":ball(p,Random(73195),"plum")
            elif style=="bush":ball(p,Random(73119),2)
            else:raise ValueError(style)
            source[style]=(p,max(v[2] for v in p.vertices))
        p,extent=source[style]
        z=s.z(x,y)
        c.instance(p,x,y,z,turn,h/extent)
        c.obstacle(key,x,y,w,w,z-.164,h+.164,turn)

    plant("pine",-.298,-103.124,2.89,.672,.031)
    shrubs=[]
    for k in range(2):
        p=c.part(key,"border"+str(k))
        block(p,7306+k,1 if k else 0)
        shrubs.append(p)
    rng=Random(73239)
    for x,count in ((-3.948,10),(9.076,12)):
        for j in range(count):
            for side in (-1,1):
                # The varying length of the old western bed is visible
                # against the top of the diagonal band in 1-08_f.
                u,v=x+side*.536,-83.963-j*(.959 if x<0. else .979)
                c.instance(shrubs[rng.randrange(2)],u,v,s.z(u,v),
                           tau*.25*rng.randrange(4),rng.uniform(.977,1.081))
        c.obstacle(key,x,-83.3-count*.496,2.15,count*.992,s.z(x,-84.)-.21,.95)
    # Inner lawn beyond the three courses. The cedar in front of the
    # broad group has visible sky between its lower whorls.
    plant("cedar",-4.614,-57.429,5.81,.214,.526)
    plant("round",8.659,-58.689,8.92,.385,2.062)
    plant("plane",24.04,-50.825,10.93,.459,.144)
    plant("green",24.428,-42.975,11.72,.493,1.744)
    plant("round",9.204,-47.88,9.68,.361,4.102)
    plant("plane",8.676,-42.29,9.86,.425,2.893)
    plant("round",-5.813,-52.41,8.11,.314,-.622)
    plant("green",-5.311,-46.64,8.59,.394,.098)
    plant("round",-3.897,-41.56,7.19,.289,.735)
    for x,y,h in ((17.699,-58.591,1.816),(18.388,-50.874,1.602),(20.714,-45.62,1.49),
                  (-6.091,-62.158,1.467),(-2.568,-60.268,1.248)):
        plant("red",x,y,h,h*.979,rng.random()*tau)
    for x,y,h in ((-2.447,-56.606,1.22),(-3.228,-49.38,1.048),(-1.511,-47.73,1.154),
                  (1.286,-59.6,1.045),(5.812,-52.7,1.053),(4.188,-48.187,1.116),
                  (5.772,-46.577,1.481),(7.717,-45.63,1.401)):
        plant("bush",x,y,h,h*.926,rng.random()*tau)
    # Pink flowers look out over the curve on the outside bank. The
    # trees behind them are density and crown estimates only.
    for j,(x,y,h) in enumerate(((22.728,-98.28,1.583),(22.96,-95.85,1.899),
            (22.917,-93.4,1.62),(23.519,-90.876,1.742),(22.866,-88.66,1.39),
            (22.539,-85.867,2.763),(23.611,-82.614,2.07),(23.357,-79.94,1.356))):
        plant("bloom" if j%4 in (1,2) or j==5 else "bush",x,y,h,.853,tau*rng.random())
    for j,(x,y) in enumerate(((24.064,-81.226),(24.137,-76.79),(26.768,-72.133),
            (28.22,-67.08),(30.368,-62.747),(33.288,-57.436),(35.656,-51.728),
            (37.854,-46.728),(39.41,-42.75),(39.212,-56.295),(37.899,-63.751),
            (32.661,-68.702),(33.81,-75.82),(28.928,-80.766),(35.73,-81.74))):
        plant(("plane","round","green")[j%3],x,y,rng.uniform(8.11,11.67),.399,tau*rng.random())
    # A low second fringe fills the shadow between the road and the
    # upper crowns. A few gaps show the ground clearly uphill.
    stems=[(x,y) for p,poses in c.parts.values() if p.group==key
           for x,y,*_ in poses if x>21.]
    from star_verge import surfaces
    road=surfaces()[0]
    p,extent=source["bush"]
    skirt=max((u*u+v*v)**.5 for u,v,_ in p.vertices)
    for j in range(24):
        y=-76.37+j*1.442+rng.uniform(-.313,.217)
        x=max(24.361,a.joint(y)+5.851)+rng.uniform(-.362,.57)
        h=rng.uniform(1.17,2.811)
        # Use the actual outer contour of the pruned template, including
        # the tips of its small blades. Move the plant out, not the road.
        outside=.112+skirt*h/extent
        bound=road.buffer(outside).intersection(LineString([(10.,y),(58.,y)]))
        x=max(x,bound.bounds[2]+.009)
        if min((x-u)**2+(y-v)**2 for u,v in stems)>.815**2:
            plant("bush",x,y,h,h*.741,rng.random()*tau)
