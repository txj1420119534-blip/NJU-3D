"""A replaceable circulation layout for the high lobby (F13–19).

The curved edge, vents, warm-lit soffit, balustrade and counter are visible.
Stair position, rail spacing and upper floor height are inferred.
"""
from math import sin,cos,pi
from conference import piece,FLOOR
from conference_floor import AX,LOBBY,CAP,DOOR,TAIL,UP

X=76.227
SPAN=2.307
START=-164.364
N=17
RUN=N*.322
RISE=(UP-FLOOR)*.5
TOP=START+RUN
LAND=TOP+2.487
EDGE=X+SPAN+1.144
BACK=-144.067
FIRST=-181.214


def shape(y):
    t=max(0.,min(1.,(y+175.47)/30.167))
    return AX-4.836+(.982+.863*sin(2.42*pi*t))*(.5-.5*cos(2*pi*t))


def stairs(m):
    # The same slab opening is used for the underside, top step and rails.
    m.stair('step',X,START,FLOOR,RUN,2.28,RISE,N,pi/2,'lintel',.249)
    m.stair('step',X+SPAN,TOP,FLOOR+RISE,RUN,2.28,RISE,N,-pi/2,'lintel',.249)
    m.slab('terrazzo',X-1.14,TOP,EDGE,LAND,FLOOR+RISE-.348,FLOOR+RISE)
    for i in (-1,1):
        x,y=X+i*1.068,X+SPAN+i*1.068
        m.rail((x,START,FLOOR+.122),(x,TOP,FLOOR+RISE),1.081,1.288,'steel',True)
        m.rail((y,TOP,FLOOR+RISE+.122),(y,START,UP),1.082,1.288,'steel',True)
    for x in (X-1.071,X+SPAN+1.076):
        m.rail((x,TOP,FLOOR+RISE),(x,LAND-.13,FLOOR+RISE),1.084,1.358,'steel',True)
        m.box('steel',x,LAND-.21,(FLOOR+RISE)*.5,.136,.312,FLOOR+RISE)
    m.rail((X-1.071,LAND-.132,FLOOR+RISE),(EDGE-.067,LAND-.132,FLOOR+RISE),
           1.087,1.328,'steel',True)
    for p,q in (((LOBBY+.732,START),(X+1.116,START)),
                ((LOBBY+.732,LAND),(EDGE+.039,LAND)),
                ((EDGE+.044,LAND),(EDGE+.044,START)),
                ((LOBBY+.732,START),(LOBBY+.732,LAND))):
        m.rail((*p,UP),(*q,UP),1.179,1.427,'steel',True)


def mezzanine(m):
    ys=sorted(set([DOOR+(TAIL-DOOR)*i/47 for i in range(48)]+[START,LAND,FIRST-2.38,
              FIRST+2.38,BACK-2.38,BACK+2.38]))
    for j,(y,v) in enumerate(zip(ys,ys[1:])):
        x,t=shape(y),shape(v)
        ymid=(v+y)*.5
        margin=EDGE if START<ymid<LAND else LOBBY
        m.prism('paper',[(margin,y),(x,y),(t,v),(margin,v)],UP-.539,UP)
        m.prism('terrazzo',[(margin,y),(x,y),(t,v),(margin,v)],UP-.036,UP+.012)
        if margin==EDGE:m.slab('paper',LOBBY,y,LOBBY+.771,v,UP-.539,UP)
        if abs(ymid-BACK)>2.38 and abs(ymid-FIRST)>2.38:
            P,Q=(x,y),(t,v)
            m.wall('paper',P,Q,UP-.823,UP+.137,.179)
            m.wall('light',P,Q,UP+.089,UP+.162,.187)
            m.rail((x-.071,y,UP+.051),(t-.071,v,UP+.051),1.075,1.22,'steel',True)
            if j%3==0:
                for k in range(3):
                    m.wall('iron',P,Q,UP-.453+.074*k,UP-.413+.074*k,.185)
        else:
            m.prism('paper',[(x,y),(CAP,y),(CAP,v),(t,v)],UP-.746,UP)
            m.prism('terrazzo',[(x,y),(CAP,y),(CAP,v),(t,v)],UP-.036,UP+.012)
        if margin==LOBBY and v-y>1.063:
            m.box('opal',LOBBY+4.473,ymid,UP-.579,3.412,.129,.082)
        if not j%4 and not START-1.<ymid<LAND+1.:
            pier=-107.369 if abs(ymid+110.671)<2.832 else ymid
            m.box('alabaster',LOBBY+.893,pier,UP*.5,.907,1.224,UP)
    for mid in (FIRST,BACK):
        for i in (-1,1):
            y=mid+2.38*i
            x=shape(y)
            p,q=(x-.078,y),(CAP-.252,y)
            m.rail((*p,UP+.064),(*q,UP+.064),1.055,1.528,'steel',True)
            m.wall('paper',p,q,UP-.793,UP+.143,.159)
            m.wall('light',p,q,UP+.087,UP+.153,.165)
            for j in range(4):
                for k in range(3):
                    m.box('carbon',x+1.921+j*3.61,y,UP-.491+.076*k,1.581,.177,.039)
        for k in range(5):
            m.box('light',84.176+2.211*k,mid,UP-.752,.369,.403,.061)
    stairs(m)


def service(m,park):
    # A recess to the left of the camera path, continuous timber worktop.
    m.slab('oak',75.122,-176.823,76.188,-166.519,.023,UP-.519)
    for j in range(21):
        m.box('teak',76.219,-176.512+j*.474,2.624,.157,.082,5.072)
    m.slab('oak',78.052,-176.418,79.017,-167.164,.042,1.139)
    m.slab('ivory',77.98,-176.473,79.146,-167.079,1.131,1.216)
    m.slab('light',79.014,-176.397,79.063,-167.191,1.041,1.093)
    for j in range(3):
        y=-174.873+3.136*j
        m.box('steel',78.547,y,1.427,.131,.142,.519)
        m.box('iron',78.587,y,1.643,.103,.61,.418)
        m.box('display',78.531,y,1.65,.034,.526,.343)
        park.local(m,'human',77.224,y,FLOOR,1.51,k=.923,conf=(j+1)%4)
    for y in (-165.791,-130.615,-119.514,-105.232):
        if y>-150.:
            for j in range(2):
                x=76.731+j*2.691
                m.box('charcoal',x,y,.289,1.06,2.464,.415)
                m.box('teak',x,y,.514,1.133,2.614,.161)
                m.box('oak',x+.482 if j else x-.482,y,.761,.148,2.391,.619)
        m.cylinder('stone',92.184,y,.062,.523,.633,12)
        park.local(m,'shrub',92.184,y,.471,-.618,k=.837,conf=3,mode='spec')
    for i,y in enumerate((-180.763,-171.352,-161.822,-143.425,-115.854)):
        park.local(m,'human',91.682,y,.062,.034+pi*(i%2),k=.99,conf=i)


def build(s,park):
    m=piece(s,'mezzanine','大厅曲边夹层与折返楼梯')
    mezzanine(m)
    k=piece(s,'desk','木饰面接待台及候场座椅')
    service(k,park)
    s.meta['forum_stair']=dict(lower=FLOOR,upper=UP,run=RUN,rise=RISE,
                               counts=[N,N],start=(X,START),exit=(X+SPAN,START))
