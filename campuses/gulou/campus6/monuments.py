"""Garden monuments. Sources JJC3 p17, T17 p8 and VR21,26,33,52.

Local x points to the visitor's right, +y goes behind the object.
The estimates in STUDIES are distinct from surveyed building-control points.
"""
from math import sin,cos,pi,tau,hypot
import random
from kit import Batch,Edge,COLOURS,letters,rectangle,edges

# Origin of the relief is near the centre of the mapped 2017 strip. Orient its
# Liangjiang side towards the museum. DING is seen across the path from the east.
# Named datums are the heights above Gulou zero of the bottom paving/treads.
STUDIES={
    'memorial':dict(label='革命烈士永垂不朽纪念碑',pose=[-74.11,-81.07,-2.533,.15625],
        source='T17 8a, JJC3 17b/15, VR21',limits=[-10.2,-9.8,10.2,4.6]),
    'lineage':dict(label='二源壁',pose=[26.52,-233.28,-7.565,.153],
        source='T17 8a, JJC3 17b/07, VR33 and VR52',limits=[-5.2,-7.86,5.2,1.79]),
    'ding':dict(label='百年鼎',pose=[-136.30,-190.20,-5.497,.15625+pi*.5],
        source='OSM node 1696256976, JJC3 17b/13, VR26',limits=[-6.71,-6.73,6.71,5.04])
}

COLOURS.update(
    ashlar='cabea7', limestone_old='b9ad97', bronze_shadow='373a35', dark_tile='33343a',
    patina='425250', cast_bronze='344040', tonggu='526665', patina_edge='657270',
    wet_granite='5c5e61', blue_stone='858581', aged_stone='867963',
    loam='4c4033', hedge_leaf='303f1e', hedge_leaf1='516729', hedge_leaf2='707b3d',hedge_leaf3='889448',
    privet_leaf='36401e', privet_leaf1='626b37', privet_leaf2='7d8947',privet_leaf3='959f59',ferns_leaf='405a29',
    ferns_leaf1='768541',ferns_leaf2='667833',eaves='554034',
    wall_course='75493b',wall_course1='8d5645',wall_course2='a26950',
    wall_course3='985d49',wall_course4='90594c',wall_course5='865345',
    eroded='65564a', carved='c6b99c',earth='7d744e')


def plants(g,x,y,z,span,depth,tall,n,seed,prefix='ferns_leaf'):
    """Belt of arching, ridged strap leaves."""
    r=random.Random(seed)
    for i in range(n):
        u=x+r.uniform(-.476,.476)*span
        v=y+r.uniform(-.433,.433)*depth
        w=tall*r.uniform(.63,1.19)
        for _ in range(r.randint(6,11)):
            a=r.uniform(0,tau);l=w*r.uniform(.42,1.07)
            d=l*r.uniform(.27,.82)
            dia=l*r.uniform(.071,.136)
            verts=[]
            for s in (0,.23,.5,.77,.999):
                length=s*s*.59+s*.41
                h=z+s*l*(2.37-s*1.606)
                for side in (-1,0,1):
                    t=side*dia*(.038+sin(pi*s)**.66)
                    verts.append((u+length*d*cos(a)-t*sin(a),v+length*d*sin(a)+t*cos(a),h-d*.14*abs(t)/l))
            g.add(prefix+r.choice(['','','1','2']),verts,
                  [(i+j,i+j+3,i+j+4,i+j+1) for i in range(0,12,3) for j in range(2)])


def privet(g,x,y,z,w,d,h,seed,n=55,k='hedge_leaf'):
    """Clipped hedge. Datum is the top of the crown."""
    r=random.Random(seed)
    g.frustum(k,x,y,z-h,w-.07,d-.07,z-.066,w-.082,d-.076)
    rate=min(235,max(136,5*n/(w*d)))
    for side,area in enumerate((w*d,w*h,d*h,w*h,d*h)):
        for j in range(round(area*rate*(1 if side!=3 else .49))):
            if side==0:
                u,v,a=r.uniform(-w*.495,w*.495),r.uniform(-d*.495,d*.495),-.037
                angle=r.uniform(0,tau)
            else:
                angle=pi*.5*(side-2)
                u=r.uniform(-w*.499,w*.499) if side%2 else (.5*w-.025)*cos(angle)
                v=r.uniform(-d*.499,d*.499) if not side%2 else (.5*d-.025)*sin(angle)
                a=r.uniform(-h,-.077)
            cluster=int(r.random()+.87+.58*sin(3.93*(x+u)+6.37*v+.82*y)+.41*cos(8.74*(y+v)+14.22*a))
            for i in (0,1,2):
                theta=angle+(i-1)*1.589+r.uniform(-.8,.8)
                l=r.uniform(.047,.106)
                du,dv=l*cos(theta),l*sin(theta)
                rise=r.uniform(.027,.111) if side else r.uniform(.027,.078)
                s=r.uniform(.237,.423)
                dx,dy=x+u,y+v
                dz=z+a+r.uniform(-.023,.024)
                tint=max(0,min(3,cluster+r.choice([-1,0,0,1,1])))
                g.face(k+str(tint or ''),[(dx,dy,dz),(dx+du*.46+dv*s,dy+dv*.46-du*s,dz+rise*.64),
                       (dx+du,dy+dv,dz+rise),(dx+du*.41-dv*s,dy+dv*.41+du*s,dz+rise*.49)])


def flat(g,k,x,y,z,w,d,t=.206):
    g.box(k,x,y,z-t*.5,w,d,t)


def memorial(shell,detail,leaves):
    g,t=shell,detail
    # VR21. Two flights, lawn terraces, low balusters and a tapered inscription.
    for offset,count,front in [(0,6,-9.524),(6,5,-4.296)]:
        for i in range(count):
            z=.151*(i+1+offset)
            v=front+.346*(i+.5)
            flat(g,'wet_granite',0,v,z,2.223,.347,1.024)
            flat(t,'blue_stone',0,v-.167,z+.004,2.217,.021,.016)
            for side in (-1,1):
                flat(g,'basalt',side*1.139,v,z+.028,.091,.349,1.198)
    flat(g,'wet_granite',0,-5.872,.906,2.224,3.151,1.255)
    for j in range(4):
        flat(t,'joint',0,-7.402+.772*j,.909,2.209,.016,.012)
    g.frustum('granite',0,.595,.052,8.504,6.505,1.473,8.335,6.312)
    flat(g,'blue_stone',0,.569,1.663,8.339,6.271,.216)
    for side in (-1,1):
        # Two levels of turf flank the staircase. The approach slot remains open.
        for i,(a,b,w,z) in enumerate([(-9.28,-4.32,8.169,1.022),(-4.34,4.218,8.81,1.638)]):
            y=(a+b)*.5
            x=(w*.5+1.152)*side
            flat(g,'graybrick',x,y,z-.124,w,b-a,2.119)
            flat(g,'loam',x,y,z,w-.07,b-a-.072,.133)
            strips=[(0,-(b-a)*.5+.528,w,1.059),(-side*(w-.963)*.5,.465,.963,b-a-.963),
                    (side*(w-1.245)*.5,.492,1.245,b-a-1.)]
            for j,(du,dv,u,v) in enumerate(strips):
                if i and j==1:
                    v=1.661;dv=-2.49
                privet(leaves,x+du,y+dv,z+.563,u,v,.647,374*side+i*39+j,round(29*u*v))
            if not i:
                # Sloping planting across the exposed toe. Leave the road free.
                for m in range(3):
                    privet(leaves,x,-9.501+.429*m,.372+.347*m,w,.519,.627,side+51*m,131)
                privet(leaves,x,y+.547,z+.355,w-2.24,b-a-1.2,.412,side+26,373,'privet_leaf')
            else:
                privet(leaves,x+side*1.195,y+.468,z+.506,w-4.152,b-a-1.302,.703,side+293,491,'privet_leaf')
        for x0,y0 in [(1.27,-2.218),(2.697,-2.218),(4.01,-2.218),(4.01,-.236),(4.01,1.616),(4.01,3.451)]:
            x=side*x0
            flat(t,'limestone_old',x,y0,1.819,.271,.271,.216)
            t.box('ashlar',x,y0,2.198,.192,.192,.826)
            t.frustum('limestone_old',x,y0,2.589,.212,.212,2.677,.103,.103)
            for j in range(3):
                for k in (-1,1):
                    t.rod('limestone',(x,y0-.104,1.834+j*.193),(x+.081*k,y0-.104,1.911+j*.193),.012)
        for z in (1.944,2.278):
            t.box('limestone_old',2.652*side,-2.218,z,2.791,.099,.122)
            t.box('limestone_old',4.01*side,.626,z,.099,5.582,.126)
    flat(g,'limestone_old',0,0,1.758,3.148,2.862,.121)
    g.frustum('ashlar',0,0,1.744,3.073,2.803,2.748,2.915,2.604)
    g.frustum('ashlar',0,0,2.748,2.914,2.604,2.918,1.883,1.759)
    flat(g,'limestone_old',0,0,3.038,1.962,1.897,.127)
    # Recessed three-panel stone face and jointed jambs. No copied artwork.
    g.frustum('limestone_old',0,.054,3.027,1.704,1.404,7.237,1.261,1.195)
    for s in (-1,1):
        for j in range(4):
            lo,hi=3.039+1.043*j,4.077+1.043*j
            a=(.753-.0543*j)*s
            t.frustum('ashlar',a,-.688,lo,.232,.278,hi,.224,.278,(-.0543*s,.001))
    for j in range(3):
        t.frustum('ashlar',0,-.674,3.387+1.19*j,1.266-.127*j,.174,
                  4.564+1.19*j,1.146-.127*j,.18)
    t.frustum('ashlar',0,-.691,3.025,1.316,.265,3.367,1.278,.262)
    t.frustum('ashlar',0,-.683,6.962,1.106,.277,7.218,.984,.277)
    flat(g,'ashlar',0,-.044,7.306,1.386,1.544,.105)
    g.frustum('limestone_old',0,-.044,7.306,1.376,1.522,7.378,1.222,1.339)
    letters(Edge(t,(-1,-.761),(1,-.761)),'革命烈士永垂不朽',1,5.187,.017,.343,.426,vertical=True,stretch=1.355)
    for i in (-1,0,1):
        t.rod('weather',(.771*i,-1.406,1.782),(.72*i,-1.31,2.736),.006)
    return {'stair_going':.346,'stair_rise':.151,'risers':[6,5],'inscription':'革命烈士永垂不朽',
            'above_platform':5.715,'extent_basis':'T17 footprint and visual proportions, VR21, JJC3 17/15'}

def tiled_ridge(g,t,width,z,d,seed=94):
    """Double fall of clay pan tiles with raised caps, drip ends and projecting rafters."""
    r=random.Random(seed)
    for side in (-1,1):
        def at(x,v,h=0):
            q=v/d
            return (x,side*v,z+h-.746*q+.188*q*q+.049*(x/(width*.5))**6)
        spans=round(width/.191)
        dx=width/spans
        for i in range(spans):
            x=-width*.5+i*dx
            if i%2==1:
                h0=at(x,0,-.248)[2];h1=at(x,d-.063,-.248)[2]
                g.add('eaves',[(x+u,v*side,h-.102+dz) for v,h in ((0,h0),(d-.063,h1))
                       for u,dz in ((-.054,0),(.054,0),(.054,.139),(-.054,.139))],
                      [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
            for j in range(7):
                a=j*d/7;b=(j+1)*d/7+.009
                k=r.choice(['slate','dark_tile','slate','ridge','slate'])
                verts=[at(x+l,v,h) for h in (-.128,.0) for v in (a,b)
                       for l in (0,dx+.001)]
                faces=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]
                g.add(k,verts,[f[::side] for f in faces])
                t.rod(r.choice(['slate','dark_tile','slate']),at(x,a,.019),at(x,b+.023,.019),.059,1.14,10)
                t.rod('ridge',at(x,a+.015,.019),at(x,a+.037,.019),.067,1.01,10)
            for j in range(5):
                l=x+dx*j/5
                t.box('dark_tile',l,side*(d+.026),at(l,d)[2]-.123,.049,.056,.097)
            t.rod('ridge',at(x,d-.01,.018),at(x,d+.066,.018),.068,n=14)
            t.ring('slate',at(x,d+.068,.018),.053,.008,14,(0,1,0))
            t.ball('slate',*at(x,d+.067,.015),.022,.013,.022,8,4)
        for i in range(4):
            v=.293+i*d*.225
            t.box('wood',0,side*v,at(0,v)[2]-.191,width-.026,.071,.114)
        t.box('eaves',0,side*(d-.065),at(0,d)[2]-.178,width+.055,.098,.138)
    g.box('ridge',0,0,z+.041,width+.081,.23,.161)
    g.rod('slate',(-width*.5-.056,0,z+.147),(width*.5+.056,0,z+.147),.083,n=14)
    for side in (-1,1):
        x=(width*.5+.051)*side
        t.box('slate',x,0,z+.097,.122,.268,.261)
        for v in (1,-1):
            t.rod('ridge',(x,v*.095,z+.051),(x+side*.031,v*.229,z+.231),.054,.81,8)


def lineage(g,t,leaves):
    # A double-sided fragment, gallery of perforations to the west.
    flat(g,'granite',0,0,.025,9.565,3.331,.509)
    for i in range(11):
        flat(g,'weather',-.081,-1.865-i*.551,.028,9.273,.531,.316)
        flat(t,'aged_stone',-.081,-2.13-i*.551,.029,9.271,.052,.331)
        for j in range(6):
            x=(j-2.5)*1.518+(.43 if i%2 else -.43)
            flat(t,'blue_stone',x,-1.858-i*.551,.033,.017,.515,.11)
    # Drop 15 cm to the historic road. Do not incline either the wall or the eaves.
    for m in (g,t):
        m.v[:]=[(x,y,z+min(0.,y+1.581)*.0252) for x,y,z in m.v]
    # Bricks are discrete originals with small variations to catch grazing light.
    r=random.Random(160)
    def course(x0,x1,y,z,n,rows,w):
        for j in range(rows):
            pitch=(x1-x0)/n
            for i in range(n):
                x=x0+(i+.5)*pitch
                key='wall_course'+r.choice(['','1','2','3','4','5','3','5'])
                t.box(key,x,y,z+(j+.5)*.139,pitch-.007,w+.003*r.random(),.133)
    flat(g,'wall_course',0,0,.257,7.143,1.897,.249)
    for y in (-.954,.954):
        course(-3.582,3.582,y,.019,34,2,.053)
    for s in (-1,1):
        flat(g,'wall_course3',s*2.432,0,.429,2.276,1.971,.169)
        for v in (-.982,.982):course(s*2.432-1.141,s*2.432+1.141,v,.297,11,1,.047)
        flat(t,'granite',s*2.432,0,.458,2.279,2.015,.035)
    flat(t,'granite',0,0,.309,2.587,1.988,.023)
    u0,u1=-1.475,2.949
    g.box('wall_course',.737,0,1.527,4.423,.751,2.424)
    for j in range(5):
        u=-2.928+j*.344
        g.box('wall_course',u,0,1.543,.174,.746,2.311)
        course(u-.087,u+.087,0,.446,1,16,.796)
    for s,text in [(-1,'堂學範師江兩'),(1,'金陵大學堂')]:
        # Edge is parameterised from the viewer's left, reverse the back.
        edge=Edge(t,(4*s,s*.403),(-4*s,s*.403))
        y=s*.382
        course(u0,u1,y,.322,22,7,.063)
        course(u0,u1,y,2.129,22,4,.063)
        course(u0,u0+.398,y,1.295,2,6,.064)
        course(u1-.378,u1,y,1.295,2,6,.064)
        centre=4-.748*s
        edge.box('bronze',centre,.023,1.708,3.703,.071,.851)
        edge.box('aged_stone',centre,.056,1.708,3.607,.061,.762)
        for x in (-1.803,1.802):
            edge.box('brass',centre+x,.092,1.708,.033,.037,.776)
        for z in (1.321,2.094):edge.box('brass',centre,.091,z,3.642,.041,.029)
        if s<0:
            # Hairline visible in the inscribed slab. Do not transcribe small text.
            for a,b in [(-1.049,-.791),(-.791,-.494)]:
                v=1.334+(1.049+a)*1.317
                edge.rod('eroded',(centre+a,.088,v),(centre+b,.088,v+(b-a)*1.319),.009)
            edge.box('porcelain',6.551,.043,.836,.618,.053,.404)
            for j in range(4):edge.box('weather',6.551,.079,.906-j*.053,.514,.019,.013)
        letters(edge,text,centre,1.716,.093,.483 if s<0 else .562,.556 if s<0 else .677,
                'eroded' if s<0 else 'carved')
    for i in range(6):
        x=-3.041+1.204*i
        t.box('eaves',x,0,2.671,.122,2.444,.146)
        t.box('varnish',x,0,2.537,.18,1.776,.163)
    tiled_ridge(g,t,7.887,3.406,1.393)
    for side in (-1,1):
        privet(leaves,side*4.993,-3.56,.729,.843,6.21,.8,127+side,180,'privet_leaf')
    return dict(inscription_south='兩江師範學堂',inscription_north='金陵大學堂',
                reading='south right to left, north left to right',ridge_above_plinth=3.34,
                basis='VR52 tiles, JJC3 old photo. Typography, brick count and width estimated.')

def turning(g,k,x,y,profile,n=56,join=False):
    # Profile up the outer wall, down into the hollow, top open.
    if k=='patina' and n>60:
        for _ in range(2):
            refined=[profile[0]]
            for p,q in zip(profile,profile[1:]):
                for f in (.275,.725):
                    refined.append(tuple((1-f)*a+f*b for a,b in zip(p,q)))
            profile=refined+[profile[-1]]
    vertices=[(x+r*cos(i*tau/n),y+r*sin(i*tau/n),z) for z,r in profile for i in range(n)]
    f=[]
    for j in range(len(profile)-1+int(join)):
        a=j*n;b=(j+1)%len(profile)*n
        for i in range(n):
            u=(i+1)%n
            f.append((a+i,a+u,b+u,b+i))
    if not join:
        f.append(tuple(reversed(range(n))))
        f.append(tuple(range(len(vertices)-n,len(vertices))))
    g.add(k,vertices,f)


def inscription(g):
    # Raised abstract bronze scrolls. The physical band has six bosses.
    def xyz(theta,x,z,r):
        a=theta+x/1.176
        return (r*cos(a),r*sin(a),z)
    def cord(theta,pts,radius,depth,k='tonggu'):
        anchors=[xyz(theta,x,z,depth-.046*(z-2.84)) for x,z in pts]
        for p,q in zip(anchors,anchors[1:]):g.rod(k,p,q,radius,n=6)
        for p in anchors[1:-1]:g.ball(k,*p,radius,radius,radius,6,3)
    for j in range(6):
        theta=j*tau/6-pi*.5
        x,y,z=xyz(theta,0,3.,1.177)
        g.box('patina',x,y,z,.141,.112,.476,theta)
        for h in (2.84,2.995,3.139):
            g.box('cast_bronze',x,y,h,.172,.123,.093,theta)
        for side in (-1,1):
            c=theta+side*.264
            def stroke(q,th=.016,depth=1.195):
                cord(c,[(side*x,z) for x,z in q],th,depth)
            # Two interlocking curls, round eyes and a stepped brow.
            stroke([(-.221,3.111),(-.139,3.142),(-.093,3.085),(.033,3.085),
                    (.069,3.151),(.276,3.151)],.023)
            stroke([(.263,3.056),(.148,3.056),(.148,2.994),(.224,2.994),(.224,3.024)])
            stroke([(-.152,3.009),(-.217,3.017),(-.217,2.924),(-.096,2.924),
                    (-.034,2.881),(.094,2.899),(.16,2.968),(.241,2.968)],.019)
            stroke([(.281,2.855),(.18,2.856),(.159,2.889),(.224,2.925),(.235,2.9)],.014)
            stroke([(-.244,2.816),(-.204,2.871),(-.14,2.831),(-.077,2.827)],.023)
            p=xyz(c,.003,3.001,1.202)
            g.ring('tonggu',p,.068,.018,14,(cos(c),sin(c),0),5)
            g.ball('patina_edge',*p,.041,.041,.044,8,4)


def handle(g,s):
    # Rounded rectangular U-shaped ear integral with the rim.
    x=s*1.031
    points=[(-.381,3.318),(-.381,3.857),(-.363,3.924),(-.317,3.968),(-.211,3.981),
            (.223,3.981),(.337,3.95),(.381,3.867),(.381,3.318),(.179,3.318),
            (.179,3.698),(.147,3.747),(-.13,3.747),(-.179,3.709),(-.179,3.318)]
    points.reverse()
    p=[(x+u+s*(z-3.31)*.219,v,z) for u in (-.092,.092) for v,z in points]
    n=len(points)
    g.add('cast_bronze',p,[tuple(reversed(range(n))),tuple(range(n,2*n))]+
          [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])


def three_feet(g,t):
    for j in range(3):
        angle=(j*120+90)*pi/180
        x,y=.744*cos(angle),.744*sin(angle)
        turning(g,'cast_bronze',x,y,[(.794,.207),(.843,.21),(1.132,.19),(1.264,.191),
              (1.327,.213),(1.413,.212),(1.941,.304),(2.213,.256)],36)
        for z,r in ((.842,.213),(1.212,.203),(1.275,.216),(1.932,.311)):
            t.ring('tonggu',(x,y,z),r,.017,36)
        for k in range(3):
            a=angle+tau*k/3
            ca,sa=cos(a),sin(a)
            for s in (-1,1):
                p=[(.016,1.627),(.085,1.619),(.121,1.66),(.106,1.714),(.049,1.733),
                   (.036,1.81),(.094,1.865),(.173,1.865),(.181,1.813)]
                p=[(x+cos(a+s*u*3.6)*(.213+(v-1.32)*.171),
                    y+sin(a+s*u*3.6)*(.213+(v-1.32)*.171),v) for u,v in p]
                for b,c in zip(p,p[1:]):t.rod('patina',b,c,.022)
            t.ball('tonggu',x+.243*ca,y+.243*sa,1.526,.037,.037,.038)


def ding(g,t,leaves):
    flat(g,'wet_granite',0,.171,.449,12.268,9.844,1.216)
    # A low approach course resolves the half-metre crossfall without
    # burying a bench or passing through the platform at the west end.
    flat(g,'blue_stone',0,-6.426,0,12.253,.493,.73)
    flat(t,'wet_granite',0,-6.653,.003,12.315,.027,.055)
    for i in range(3):
        y=-6.184+.502*(i+.5)
        flat(g,'blue_stone',0,y,(i+1)*.148,12.253,.507,.732)
        flat(t,'wet_granite',0,y-.237,(i+1)*.148+.003,12.34,.026,.059)
    flat(g,'blue_stone',0,.146,.457,12.246,9.789,.072)
    for i in range(13):
        flat(t,'joint',(i-6)*.947,.149,.461,.012,9.725,.022)
    for i in range(10):
        flat(t,'joint',0,.135+(i-4.5)*.948,.464,12.224,.012,.015)
    g.wall('wet_granite',[(-2.84,-2.162),(-2.1,-2.842),(2.1,-2.842),(2.84,-2.162),
                           (2.84,2.162),(2.1,2.842),(-2.1,2.842),(-2.84,2.162)],.458,.632)
    flat(g,'basalt',0,0,.794,3.076,3.076,.163)
    # Sloping interpretation panel on two feet. The inscription is not invented.
    p=[(-.621,-1.671),(.621,-1.671),(.621,-.979),(-.621,-.979)]
    g.add('cast_bronze',[(x,y,h+.833+(y+1.671)*.288) for h in (-.224,0) for x,y in p],
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    for i in range(11):
        y=-1.614+.051*i
        flat(t,'tonggu',0,y,.841+(y+1.671)*.288,1.114 if i<10 else .266,.011,.015)
    for s in (-1,1):
        t.rod('patina_edge',(s*.598,-1.66,.843),(s*.598,-.992,1.035),.012)
    three_feet(g,t)
    turning(g,'patina',0,0,[(1.878,.216),(1.903,.497),(1.926,.746),(1.972,.915),
      (2.07,1.087),(2.194,1.182),(2.385,1.229),(2.549,1.224),(2.751,1.185),
      (2.799,1.166),(3.217,1.134),(3.293,1.139),(3.32,1.045),(3.045,1.059),
      (2.78,1.076),(2.475,1.132),(2.29,1.079),(2.149,.956),(2.077,.734),(2.028,.393)],96)
    turning(t,'cast_bronze',0,0,[(3.236,1.09),(3.242,1.221),(3.268,1.248),(3.348,1.249),
                               (3.36,1.029),(3.279,1.029)],96,True)
    t.ring('tonggu',(0,0,2.776),1.174,.023,96)
    inscription(t)
    for side in (-1,1):
        handle(t,side)
        # Continuous stone seats break into individual planks at the ends.
        for j in range(7):
            y=-5.051+j*1.444
            x=side*(6.071-.011*(y+1.756)**2)
            flat(g,'wet_granite',x,y,.812,.331,.243,.834)
            if j<6:
                n=side*(6.071-.011*(y+3.2)**2)
                g.beam('blue_stone',(x,y-.045),(n,y+1.489),.841,.421,.098)
    for y,length,w,z in [(-5.702,4.496,.872,.682),(3.871,8.277,1.914,.731)]:
        flat(g,'wet_granite',0,y,z,length,w,1.108)
        flat(t,'loam',0,y,z+.006,length-.234,w-.211,.225)
        plants(leaves,0,y,z-.021,length-.21,w-.192,.149 if y<0 else .802,round((76 if y<0 else 18)*length),round(y*100))
    return dict(bowl_radius=1.229,above_plinth=3.187,handles=2,legs=3,
                evidence='VR26 and JJC3 17b/13. Reinterpreted bronze ornaments and scale.')
