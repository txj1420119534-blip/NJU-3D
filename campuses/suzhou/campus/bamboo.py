"""A16 right photograph. Recessed lower entry, eight bays and two side paths.

The return length and court choice are inferences, see survey/bamboofit.
Storeys and the full-width entrance below the glazing are the same as in
the west teaching bar. Local metres, +X towards the main ridge.
"""
from math import pi,cos,sin
from random import Random

from bamboo_frame import CENTRE as C,FRONT as X,HEIGHT as H,SPAN,SIDE,RETURN,WIDTH
from facade import glazed
from skywalk import cap
from ridge_ends import recesses
from plants import spray,bulb,sapling
from geometry import lerp,wing,rotate,AXIS

WEST=-49.25
D=SPAN*.5
B=WIDTH*4
SOFFIT=5.074
HEAD=H-.148
# Middle two horizontal rails of the tall opening lights at each floor.
LIGHTS=(8.06,12.10,16.15,20.15)


def sides(p,g,levels,sign):
    edge=C+sign*SIDE
    Y=C+sign*9.
    # Add to the floor grid only on the two edges of the planted court.
    for j,z in enumerate(levels):
        p.slab('roof' if j==5 else 'walk',WEST,edge,-31.25,Y,z-.31,z)
    for z,Z in zip(levels[:2],(4.964,9.283)):
        y=edge+sign*.164
        glazed(g,(WEST,y),(-31.25,y),z,Z,1.51,'clear','steel',mull=.04,cross=2)
        # Exposed concrete below the suspended slabs, dark edge trim.
        p.slab('inside',WEST+.28,y,-31.32,edge+sign*3.56,Z-.153,Z-.104)
        p.slab('iron',WEST+.11,y,-31.29,y+sign*.163,Z-.198,Z-.114)
    for i in range(13):
        x=WEST+1.5*i
        p.box('alum',x,edge+sign*.081,4.6415,.051,.173,9.283)
        if i in (1,6,11):
            p.box('base',x,edge+sign*.349,4.559,.422,.485,9.118)
    for z,Z in ((4.931,5.236),(9.283,9.52)):
        for x,V in ((WEST,RETURN),(RETURN,-31.25)):
            p.slab('coalbrick',x,edge,V,edge+sign*.452,z,Z)
            p.slab('alum',x,edge-sign*.015,V,edge+sign*.129,z,z+.044)
    # The lower glazing reveals dark blinds behind the mullions. Leave
    # some bays drawn back, and a gap along the sill.
    for j in (0,1,3,4,5,7,8,9,11):
        for h in (0,5.25):
            x=WEST+j*1.5
            for i in range(7):
                z=h+3.956-i*.387
                p.slab('charcoal',x+.036,edge+sign*.412,x+1.459,edge+sign*.436,z-.349,z)
    # Red reveals face both sides of the same court. The nominal wall
    # reference for recesses is 232 mm behind the visible face.
    y=edge+sign*.232
    a,b=(WEST,y),(RETURN,y)
    if sign<0:a,b=b,a
    for j,z in enumerate(levels[2:5]):
        recesses(p,a,b,z,j,5+sign,True,slim=True)
    cap(p,a,b,levels[-1])
    p.slab('bluebrick',WEST,edge,WEST+.368,Y,0,23.875)
    p.slab('alum',WEST,edge,WEST+.381,Y,23.875,23.94)
    p.slab('lightbrick',RETURN,edge,-31.25,edge+sign*.471,9.52,23.867)
    p.slab('alum',RETURN,edge,-31.25,edge+sign*.497,23.867,23.94)
    # Short transverse infill beside the recessed, ground-floor glass doors.
    p.slab('bluebrick',RETURN,edge,RETURN+.438,C+sign*D,5.25,23.844)
    p.slab('alum',RETURN,edge,RETURN+.471,C+sign*D,23.844,23.94)
    for i,z in enumerate(levels[1:],1):
        p.slab('roof' if i==5 else 'walk',RETURN,C+sign*D,-31.25,edge,z-.31,z)


def envelope(s,levels):
    p=s.east('bamboo_wing','南雍楼 | 竹院两翼、端柱与廊面')
    g=s.east('bamboo_screen','南雍楼 | 八格通高幕墙、上悬窗与侧片')
    k=s.east('bamboo_gallery','南雍楼 | 竹院内廊、栏杆与灯具')
    for sign in (-1,1):
        sides(p,g,levels,sign)
        y=C+sign*D
        # 906 mm wide piers, with a thin, brighter stone face at the front.
        p.slab('cloud',X,y,X+.431,C+sign*B,SOFFIT,H-.093)
        p.slab('alum',X,y,X+.467,C+sign*B,H-.093,H)
        for i in range(1,15):
            p.slab('base',X-.006,y,X+.023,C+sign*B,SOFFIT+i*1.234,SOFFIT+i*1.234+.014)
        glazed(g,(X+.422,y),(RETURN,y),SOFFIT,HEAD,1.21,'clear','alum',mull=.061,cross=8)
        p.slab('lightbrick',RETURN,y,-31.25,y-sign*.311,22.33,23.576)
        p.slab('alum',X+.452,y-.075,-31.25,y+.075,HEAD,HEAD+.086)
    for j,z in enumerate(levels[1:],1):
        # The floor edges are visible through the lower glass, with a
        # partly recessed overlook above the second gallery.
        a=X+(.0,.213,.617,.391,.04)[j-1]
        p.slab('roof' if j==5 else 'walk',a,C-D,-31.25,C+D,
               SOFFIT if j==1 else z-.294,z)
        p.slab('base',a-.013,C-B,a+.109,C+B,z-.169,z+.076)
        if j==5:
            p.slab('pearl',X+.103,C-B,X+.21,C+B,z-.362,z+.114)
            continue
        r=a+.232
        k.rail((r,C-B,z),(r,C+B,z),h=1.161,step=1.34,mat='alum')
        for sign in (-1,1):
            k.rail((r,C+sign*B,z),(r,C+sign*(D-.06),z),h=1.161,mat='alum')
            if j>1:
                p.slab('stone',X+.125,C+sign*B,a,C+sign*D,z-.294,z)
        t=levels[j+1]-.316
        k.box('bluebrick',-32.504,C,t,2.478,12.405,.034)
        for i in range(1,8):
            k.box('steel',-32.57,C+(i-4)*WIDTH,t-.016,.219,.183,.038)
            k.box('mist',-32.57,C+(i-4)*WIDTH,t-.038,.172,.142,.012)
    # Low reflection in front of the two galleries. Upper two levels catch
    # the open sky. Independent mullion strips stand proud of the glazing.
    split=13.046
    for mat,z,Z in [('clear',SOFFIT,split),('veilglass',split,HEAD)]:
        g.slab(mat,X+.093,C-B,X+.124,C+B,z,Z)
    for j in range(9):
        y=C+WIDTH*(4-j)
        g.slab('pearl',X,y-.034,X+.174,y+.034,SOFFIT,HEAD)
        g.slab('white',X-.011,y-.015,X,y+.015,SOFFIT,HEAD)
        if j not in (0,2,5,7):continue
        for z in LIGHTS:
            for h in (z-1.052,z):
                g.slab('steel',X+.058,y-WIDTH,X+.112,y,h-.018,h+.018)
            for u in (y-.062,y-WIDTH+.062):
                g.slab('alum',X+.031,u-.018,X+.154,u+.018,z-1.052,z)
    for z in (5.107,9.026,13.046,17.071,21.075,HEAD-.057):
        g.slab('alum',X+.073,C-B,X+.142,C+B,z-.023,z+.023)
    p.slab('steel',X,C-B,X+.42,C+B,HEAD-.061,HEAD)
    # A light shelter at the inner doors, set back from both lanes.
    g.slab('clear',-33.62,C-5.64,-31.27,C+5.64,3.304,3.356)
    for y in (C-5.58,C-1.871,C+1.871,C+5.58):
        p.box('steel',-32.423,y,3.297,2.408,.077,.126)
        p.tube('alum',(-33.413,y,3.37),(-31.287,y,4.713),.022,.019,6)
    p.box('alum',-33.605,C,3.325,.066,11.3,.101)


# Low bedding, contrasting gravel and two clear lateral walks.
NEAR,FAR=-43.068,-35.092
OFFSET=.311
EXTENT=4.735
BED=.076
TRUNK=(-38.232,-63.682)
SEAT=6.434


def side_bed(p,k,rng,s):
    y=C+s*7.082
    p.slab('step',-46.761,y-.466,-34.658,y+.466,-.056,.314)
    p.slab('earth',-46.637,y-.386,-34.799,y+.386,.302,.348)
    for x in (-44.962,-37.874):
        p.box('cloud',x,C+s*6.686,.174,3.19,.504,.378)
        for i in range(5):
            p.box('teak',x,C+s*(6.468+.089*i),.404,2.762,.078,.078)
    # Structure of the low bamboo screen, with crossing canes.
    a=C+s*6.769
    for j in range(9):
        x=-46.481+j*1.411
        p.tube('cedar',(x,a,.241),(x,a,1.586),.023,.019,5)
        if j%2:
            for i in (-1,1):
                p.tube('teak',(x,a,.338),(x+i*1.384,a,1.36),.015,.012,5)
    p.tube('cedar',(-46.581,a,1.393),(-34.797,a,1.393),.025,.023,6)
    for i in range(144):
        x=-46.52+i*.0801+rng.uniform(-.074,.074)
        yy=y+rng.uniform(-.264,.264)
        h=rng.uniform(2.38,4.31)
        bot=(x,yy,.331)
        tip=(x+rng.uniform(-.333,.333),yy+rng.uniform(-.179,.179),h)
        k.tube('gan',bot,tip,.017,.006,5)
        for j in range(5):
            a=rng.random()*pi*2
            q=lerp(bot,tip,.391+.138*j)
            z=(q[0]+.18*cos(a),q[1]+.19*sin(a),q[2]+.161)
            k.tube('green',q,z,.009,.003,4)
            for r in (a-.5,a+.5):
                spray(k,z,r,('box','grass_dark','flax' if s<0 else 'green'),rng,9,.251)


def blades(k,rng,x,y,scale,high):
    """Clumps of folding sword-shaped leaves; species not identified."""
    for i in range(37):
        t=i*2.399
        a,b=cos(t),sin(t)
        h=rng.uniform(.37,1.147)*scale
        r=rng.uniform(.056,.546)*scale
        w=rng.uniform(.015,.051)*scale
        z=BED+.034
        color=rng.choice(('winery','maple','pale','winery','grass_dark') if high else
                         ('grass_dark','fir','spring','pale'))
        A=(x+.016*a,y+.016*b,z)
        B=(x+.42*r*a+w*b,y+.42*r*b-w*a,z+h*.714)
        D=(x+.42*r*a-w*b,y+.42*r*b+w*a,z+h*.715)
        T=(x+r*a,y+r*b,z+h)
        k.poly(color,[A,B,T,D])


def garden(s,park):
    p=s.east('bamboo_bed','南雍楼 | 竹院树池、白砾石和双侧木凳')
    k=s.east('bamboo_leaves','南雍楼 | 竹篱、花境与撑杆',level=1)
    rng=Random(61626)
    # Allow wheeled travel around either side. Two heights at each end
    # close the former gaps between the planted court and both doorways.
    p.slab('walk',-49.25,C-SIDE,-31.25,C+SIDE,-.06,.004)
    p.slab('stone',-49.361,C-1.36,-46.674,C+1.36,-.03,.014)
    for sign in (-1,1):
        side_bed(p,k,rng,sign)
        for j in range(11):
            y=C+sign*5.533+OFFSET*.5
            p.box('base',-45.89+1.15*j,y,.005,1.127,.147,.005)
    c=C+OFFSET
    p.slab('slate',NEAR,c-EXTENT,FAR,c+EXTENT,-.03,BED)
    p.slab('white',NEAR+.092,c-EXTENT+.104,FAR-.097,c+EXTENT-.104,BED-.024,BED+.009)
    p.slab('earth',NEAR+.271,c-EXTENT+.314,FAR-.284,c+EXTENT-.345,BED-.011,BED+.029)
    for j in range(4):
        for i in range(78):
            x=NEAR+.125+i*.098
            y=c-4.501+i*.116
            u=rng.uniform(.031,.235)
            if j<2:y=c+(EXTENT-u-.06)*(1 if j else -1)
            else:x=FAR-.073-u if j==3 else NEAR+.073+u
            bulb(k,rng.choice(('cloud','mist','shell')),x,y,.092,.04,.037,.028,5,2,rng,.22)
    # Foreground sapling and timber braces, behind the white grit.
    x,y=TRUNK
    tree=park.proto('leaf_bamboo_lsapling','竹院 | 低分枝乔木',0,tree_mesh)
    tree.add(*wing(x,y),.094,AXIS)
    park.count['tree']=park.count.get('tree',0)+1
    supports=[]
    for i in range(3):
        t=i*2*pi/3-.192
        a,b=cos(t),sin(t)
        end=(x+.54*a,y+.54*b,1.843)
        supports.append(end)
        k.tube('teak',(x+1.12*a,y+1.086*b,.051),end,.047,.032,7)
    for a,b in zip(supports,supports[1:]+supports[:1]):
        k.tube('cedar',a,b,.033,.034,6)
    for j,(u,v,h) in enumerate([(-37.676,-70.944,.38),(-35.865,-69.48,.413),
                                 (-38.347,-65.479,.346)]):
        park.local(p,'tree',u,v,.091,j*.993,k=h,conf=2+j,mode='shore')
    for i in range(8):
        for j in range(10):
            x=NEAR+.592+.963*i+rng.uniform(-.14,.143)
            y=c-3.952+.878*j+rng.uniform(-.207,.11)
            f=rng.uniform(.21,.437) if j in (0,9) or i<2 else rng.uniform(.287,.667)
            if (i,j) in ((2,3),(3,4),(3,3),(5,8)):continue
            park.local(p,'shrub',x,y,.094,.431*i+.974*j,k=f,
                       conf=7 if i<=1 and rng.random()<.12 else rng.choice((4,1,0,3,4)),mode='spec')
    blades(k,rng,-39.183,-68.718,1.195,True)
    for i in range(62):
        blades(k,rng,rng.uniform(NEAR+.45,FAR-.469),c+rng.uniform(-4.09,4.09),
               rng.uniform(.149,.55),False)
    park.local(p,'human',-44.976,C-5.968,.004,.88)


def tree_mesh(k):
    """Keep the tree and its two asymmetric low forks on one editable pivot."""
    sapling(k,1)
    for i in range(0,len(k.xyz),3):
        x,y=rotate(k.xyz[i],k.xyz[i+1],.971)
        k.xyz[i]=x*1.277
        k.xyz[i+1]=y*1.277
        k.xyz[i+2]*=1.277
    outer_stems(k,Random(1661))


def outer_stems(k,rng):
    """Two thinner low forks reaching back towards the A16 camera."""
    for x,y,h in [(-42.99,-62.49,9.814),(-41.066,-65.351,7.47)]:
        tip=(x-TRUNK[0],y-TRUNK[1],h-.094)
        base=(0.,0.,.59)
        mid=lerp(base,tip,.471)
        mid=(mid[0]+.467,mid[1]+.143,mid[2])
        k.tube('bark',base,mid,.078,.052,7)
        k.tube('bark',mid,tip,.052,.014,6)
        for j in range(18):
            a=j*2.39
            root=lerp(mid,tip,(j+.5)/18.) if j>=3 else lerp(base,mid,.52+.16*j)
            q=(root[0]+.628*cos(a),root[1]+.692*sin(a),root[2]+.571)
            k.tube('bark',root,q,.024,.012,5)
            for i in range(8):
                r=a+(-1)**i*rng.uniform(.332,1.642)
                t=lerp(root,q,(i+1)/8)
                end=(t[0]+.42*cos(r),t[1]+.403*sin(r),t[2]+.216)
                k.tube('bark',t,end,.008,.004,4)
                for v in range(4):
                    spray(k,end,r+.639*(v-1),('box','grass_dark','green'),rng,8,.275)
