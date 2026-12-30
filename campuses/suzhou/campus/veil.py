"""East gallery of #30, V125 and the G09 panel field.

Material classes below are hand-authored. The darker returns and the
bowed sheet are built separately from the two wing volumes.
"""
from math import pi,cos,sin
from geometry import lerp
from facade import glazed
from stand_frame import (X,W,H,B,DX,FIELD,DECK,MEZZ,STRIP,BRIDGE,REAR,HALF,
                         surface)

COLS=102
ROWS=18
SIDE=-98.537
RECESS=-78.431
CLEFT=10.117
BROW=10.434


def shade(i,j,t):
    # Hand-estimated patches of colour, without an image texture.
    m=((17*i+31*j+11*i*j+19*(i*i+3*j*j))%47)/46.
    q=sin(i*.193+j*.269)+.63*cos(.347*i-.31*j)
    band=11.7+2.74*sin(i*.117+.57)+1.24*cos(i*.173+.73)
    blend=max(0,1.-abs(j-band)*.267)
    tongue=max(0.,1.-(abs(i-36.5)/3.94+abs(j-6.38)/9.82))
    if j==17 and abs(t)<.14:return 'east_pale' if i%3 else 'pearl'
    warm=.351*abs(t)+.13*q+.086*cos(.039*i+1.1)+.306*m
    if abs(t)<.212:
        return 'wine_seam' if m<.229 else ('east_red' if m<.673 else 'rouge')
    if t<0:
        mix=.132+blend*.577+.89*tongue+.013*(j-11)
    else:
        mix=.029+blend*.295+.027*(j-11)+.116*cos(i*.149)
    pale=warm+.451*(m-.5)+mix
    if pale>.793:return 'east_pale' if m<.848 else 'pearl'
    if pale>.673:return 'east_copper'
    if pale>.488:return 'east_coral'
    if pale<.048:return 'wine_seam'
    return 'east_red' if i%3 else 'rouge'


def edge(t):
    """Lower cut in rows from the nominal bottom of the 18-high field."""
    r=abs(t)
    # The lower edge falls into paired lobes, then clears the centre doors.
    if r<.415:return 4.64*(.5+.5*cos(pi*r/.415))
    if r<.547:return 0.
    return 4.*((r-.547)/.453)**1.237


def facade(s):
    p=s.site('06_sport','west_veil','文体中心 | 悬挂彩色片与内凹面',*FIELD,tags=(30,))
    count=0
    full=0
    for i in range(COLS):
        a=2*i/COLS-1
        b=2*(i+1)/COLS-1
        cut=max(edge(a),edge(b))
        p.beam('pearl',surface(a,edge(a)/ROWS),surface(b,edge(b)/ROWS),.148,.173)
        p.beam('iron',surface(a,1.),surface(b,1.),.109,.112)
        for j in range(ROWS):
            if j+.791<cut:continue
            f=j/ROWS
            g=(j+1)/ROWS
            r=surface(a,max(j,edge(a))/ROWS)
            t=surface(b,max(j,edge(b))/ROWS)
            u=surface(a,g)
            v=surface(b,g)
            centre=abs((a+b)/2)
            throat=j>=8 and centre<.061+.011*(j-8)
            metal='ivory' if throat else 'iron'
            p.beam(metal,r,u,.144 if throat else .057,.135 if throat else .085)
            p.beam(metal,r,t,.136 if throat else .06,.117 if throat else .05)
            if i==COLS-1:p.beam(metal,t,v,.092,.087)
            # Inset rectangular tiles fixed to short, individual pins.
            def corner(k,z,d):
                x,y,h=lerp(lerp(r,t,k),lerp(u,v,k),z)
                return x+d,y,h
            cell=shade(i,j,(a+b)/2)
            p.solid(cell,[corner(k,l,d) for d in (.066,.101) for k,l in
                          ((.092,.074),(.908,.074),(.908,.926),(.092,.926))])
            p.box('iron',*corner(.5,.5,.034),.117,.142,.139)
            count+=1
            if j>=cut:full+=1
    s.meta['west_screen']=dict(grid=[COLS,ROWS],panels=count,clipped=count-full,inferred=True)
    # Rear mullions, paired brackets and a bright background in the throat.
    q=s.site('06_sport','gym_support','文体中心 | 筛墙后架',*FIELD,tags=(30,))
    for i in range(1,17):
        t=2*i/17-1.
        for j in range(5):
            f=.262+.713*j/4
            x,y,z=surface(t,f)
            q.beam('steel',(min(x-1.37,RECESS-.061),y,z+.041),(x-.053,y,z),.095,.142)
        lo=surface(t,max(edge(t),.13)/18)
        hi=surface(t,.986)
        q.beam('steel',(lo[0]-.323,lo[1],lo[2]),(hi[0]-.323,hi[1],hi[2]),.128,.176)
    # Backing bears on the roof of the bridge lobby. The three short
    # members below the infill terminate behind the bowed array.
    for y in (-6.551,-3.217,0.,3.217,6.551):
        q.box('steel',-84.511,y,18.415,.197,.15,11.074)
        for f in (.441,.676,.953):
            x,u,z=surface(y/W,f)
            q.beam('alum',(-84.387,y,z),(x-.023,u,z),.157,.154)
    for x in (-84.332,-82.99,-81.667):
        q.box('pearl',x,0.,14.113,.088,13.266,.092)
    for y in (-6.551,0.,6.551):
        q.beam('pearl',(-84.511,y,14.113),(-81.65,y,14.113),.119,.142)
    q.box('cloud',-84.381,0.,19.323,.193,13.571,9.223)


def solid_wing(s):
    p=s.site('06_sport','gym_return','文体中心 | 东面分翼与架空夹廊',*FIELD,tags=(30,))
    for sign in (-1,1):
        y=sign*W
        a,b=sorted([sign*CLEFT,sign*(W-.11)])
        p.slab('lintel',SIDE,a,RECESS,b,BROW-.328,BROW+.033)
        p.slab('alloy',SIDE,a,RECESS,b,H-.643,H-.386)
        for x in (SIDE+.24,RECESS-.19):
            p.slab('pearl',x-.146,a,x+.146,b,H-.631,H+.021)
        for i in range(5):
            x=SIDE+.71+i*4.43
            p.slab('alum',x,a,x+.087,b,H-.397,H-.304)
        for v in (a,b):
            p.wall('pearl',(SIDE,v),(RECESS,v),H-.631,H+.026,.263)
            glazed(p,(SIDE,v),(RECESS,v),BROW,H-.467,1.763,'vision','iron',cross=4)
        for u,tone in ((SIDE,'graphite'),(RECESS,'bronze')):
            glazed(p,(u,a),(u,b),BROW,H-.467,1.37,tone,'charcoal',cross=5)
        # End screen is nearly rectangular, unlike the long eastern face.
        p.wall('winery',(SIDE,y),(X,y),BROW,H-.13,.138)
        for i in range(22):
            x=SIDE+(i+.5)*(X-SIDE)/22
            p.box('iron',x+.467,y+.134*sign,(H+BROW)/2,.057,.086,H-BROW)
            for j in range(14):
                z=BROW+(j+.5)*(H-BROW)/14
                g=sin(i*1.517+j*2.6+sign)
                d=abs(j-4.6-i*.293)
                tone='wine_seam' if g<.42 else 'rouge'
                if d<.76+g*1.74:tone='east_pale' if g>-.23 else 'east_copper'
                p.box(tone,x,y+.221*sign,z,.86,.085,.863)
        # Suspended corners rest on circular piers at ground level.
        for j in range(8):
            u=sign*(11.707+5.301*j)
            for x in (SIDE-.331,SIDE+5.361,RECESS-.989):
                p.cylinder('pearl',x,u,.018,BROW-.272,.224,14)
                p.cylinder('alum',x,u,.016,.231,.263,14)
        p.slab('step',-103.38,a,-77.11,b,-.136,.015)
        p.slab('shell',-103.312,a,-84.681,b,4.744,5.126)
        p.slab('base',-103.211,a,-84.736,b,5.111,5.18)
        p.wall('ivory',(-103.111,sign*W),(-84.669,sign*W),4.756,5.291,.291)
        for x in (-103.12,-84.72):
            p.wall('pearl',(x,a),(x,b),4.795,5.252,.128)
        for j in range(6):
            v=sign*(14.71+6.11*j)
            p.wall('opal',(-101.713,v),(-86.109,v),4.706,4.784,.129)
    p.slab('step',-103.41,-CLEFT,-77.32,CLEFT,-.13,.018)


def link(s):
    p=s.site('06_sport','gym_bridge','文体中心 | 上层门厅与看台接桥',*FIELD,tags=(30,))
    p.slab('shell',-103.25,-CLEFT,BRIDGE,CLEFT,MEZZ-.416,MEZZ)
    p.slab('terrazzo',-93.71,-9.611,-76.24,9.611,MEZZ-.011,MEZZ+.013)
    p.slab('roof',-103.245,-10.833,-82.224,10.833,12.623,12.981)
    for a,b in [(-CLEFT,-1.78),(1.78,CLEFT)]:
        glazed(p,(-83.145,a),(-83.145,b),MEZZ,12.652,1.269,'veilglass','pearl',cross=2)
        p.wall('alum',(-83.149,a),(-83.149,b),8.422,8.687,.172)
    glazed(p,(-83.145,-1.78),(-83.145,1.78),8.377,12.652,1.189,'veilglass','steel')
    p.box('iron',-83.147,0.,8.377,.488,4.131,.318)
    p.box('opal',-82.90,0.,8.372,.034,3.227,.076)
    for sign in (-1,1):
        y=sign*CLEFT
        p.rail((-82.914,y,MEZZ),(BRIDGE,y,MEZZ),1.199,1.23,'alum',True)
        p.rail((BRIDGE,y,MEZZ),(BRIDGE,sign*(STRIP+HALF),MEZZ),1.193,1.132,'alum',True)
        glazed(p,(-103.17,y),(-83.145,y),MEZZ,12.62,1.456,'veilglass','steel',cross=2)
        for x in (-98.87,-93.11,-86.114,-77.927,BRIDGE-.512):
            p.cylinder('pearl',x,sign*9.572,.023,MEZZ-.385,.191,14)
        for j in range(4):
            x=-99.774+j*4.939
            p.box('alum',x,sign*7.117,9.019,.267,.269,7.201)
            p.slab('opal',x-.062,sign*.43,x+.073,sign*7.636,12.538,12.652)
        # A shallow stair spans the small gap beyond the balcony. The two
        # open ends of the promenade railing align with the passageways.
        p.stair('cloud',REAR,sign*STRIP,DECK,REAR-BRIDGE,2*HALF,MEZZ-DECK,8,
                pi,'steel',thick=.36)
        for edge_y in (STRIP+HALF,STRIP-HALF):
            v=sign*edge_y
            p.rail((REAR,v,DECK+.157),(BRIDGE,v,MEZZ),1.13,1.08,'alum',True)
    p.box('limestone',BRIDGE-.192,0.,MEZZ+.523,.384,2*(STRIP-HALF),1.066)
    p.box('pearl',BRIDGE-.177,0.,MEZZ+1.092,.42,2*(STRIP-HALF),.057)
    # Frame above the pedestrian doors at ground level.
    for i in range(8):
        y=(i-3.5)*2.498
        p.box('opal',-72.782,y,MEZZ-.446,6.931,.121,.099)
    p.box('alum',BRIDGE-.17,0.,MEZZ-.313,.174,2*CLEFT,.371)
