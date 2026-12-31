"""East end of Hall 15. The three open galleries face the bamboo grove."""
from math import pi
import dining as d
from dining import HALF,DEPTH,WALL,THIRD,SECOND
import refectory_east as g
from refectory_east import EAST,ARCH,SPAN,LEVEL,CLEAR,SOFFIT,LINTEL,CROWN
from refectory_windows import cladding,panels,windows,pane,sash,door
from dining_apron import part,barrier,Q
from refectory_stairs import rail


def wings(p,q,walls):
    """Keep the upper floors aligned across both end blocks. The SE
    stair replaces one low window. Basement vents sit under two bays."""
    with p.at(DEPTH,0.,0.,Q),q.at(DEPTH,0.,0.,Q):
        for sign,(l,r) in enumerate(((-HALF,-SPAN),(SPAN,HALF))):
            bays=g.BAYS[sign*5:sign*5+5]
            panels(p,q,walls,l,r,bays,1,3,5.458,WALL,3+sign)
            if not sign:
                centre=g.SOUTH[1]
                dock=centre+1.284
                cladding(p,q,l,centre-1.133,-.241,5.458)
                cladding(p,q,centre-1.133,dock,-.241,g.SOUTH[-1],finish="load_strip")
                door(p,q,centre-1.133,dock,g.SOUTH[-1],5.458)
                p.block(l+.053,dock+.186,-1.353,.089,5.517,5.927,"load_cool")
                q.box(l+.063,-.648,5.696,.124,1.387,.418,"load_strip")
                windows(p,q,walls,dock,r,bays[1:],*g.LEVELS[0],-.264,5.458,seed=7)
            else:
                windows(p,q,walls,l,r,bays,*g.LEVELS[0],1.32,5.458,seed=1)
                windows(p,q,walls,l,r,[(22.059,26.373,6)],.547,1.257,-.314,1.32,
                        seed=0,finish="load_strip")
            for y in [l+.141 if not sign else r-.238]:
                q.cyl(y,-.132,.316,.077,WALL-.263,"metal",10)
                for k in range(10):
                    q.cyl(y,-.132,.433+1.61*k,.091,.06,"chrome_edge",9)
            q.box(.5*(l+r),.186,WALL+.016,r-l+.008,.432,.075,"stone")
        # The recessed wall of the gallery has its own set of bays.
        # The closed lower doors remain backed by the service enclosure.
        cladding(p,q,-SPAN,SPAN,-.296,LEVEL,finish="load_strip")
        for k,z,t in ((0,LEVEL,SOFFIT),(1,SECOND,THIRD-.398),(2,THIRD,LINTEL)):
            starts=[(-SPAN,-7.349),(-1.508,1.522),(7.329,SPAN)]
            for a,b in starts:
                door(p,q,a,b,z,t,dark=True)
            for i,(a,b) in enumerate(((-7.349,-1.508),(1.522,7.329))):
                cladding(p,q,a,b,z,z+.806)
                cladding(p,q,a,a+.436,z+.806,t)
                cladding(p,q,b-.442,b,z+.806,t)
                pane(walls,p,a+.436,b-.442,z+.806,t,6,k*3+i)
                if not k:
                    x=a+1.184
                    q.box(x,-.087,3.321,.448,.174,.452,"gunmetal")
                    for u in (.069,.12,.171):q.box(x,-.182,3.208+u,.291,.032,.014,"chrome")
        for z,t in ((SOFFIT,SECOND),(THIRD-.398,THIRD),(LINTEL,d.WALL)):
            cladding(p,q,-SPAN,SPAN,z,t,finish="clad")


def header(p,q):
    # This thin strip is cut into the high red box. The west edge of
    # the box is in dining_roof, separately registered in the aerial.
    w=g.GLASS*.5
    x=EAST-.414
    for a,b in ((LINTEL,g.LOW),(g.HIGH,CROWN)):
        p.block(x,EAST,-SPAN,SPAN,a,b,"load_coral")
    for a,b in ((-SPAN,-w),(w,SPAN)):
        p.block(x,EAST,a,b,g.LOW,g.HIGH,"load_coral")
    with p.at(EAST,0.,g.LOW,Q):
        sash(p,2*w,g.HIGH-g.LOW,12,1)
    for z in (LINTEL+.623,g.LOW-.329,g.HIGH+.323,CROWN-.579):
        q.box(EAST+.003,0.,z,.018,2*SPAN,.016,"load_red")
    # Keep the pale columns proud of the balustrades. The end piers
    # are wide in elevation but stop short of the through passage.
    for t in (-1,1):
        a,b=sorted((t*ARCH,t*SPAN))
        p.block(CLEAR,EAST,a,b,-.212,LINTEL,"load_coral")
        p.block(DEPTH,CLEAR,a,b,SOFFIT,LINTEL,"load_red")
        p.block(DEPTH,EAST-.414,a,b,LINTEL,d.WALL,"load_red")
        for z in (2.814,4.363,5.552,7.341,8.926,10.201,12.417,14.417,16.265,17.876):
            start=DEPTH if z>=SOFFIT else CLEAR
            q.box((EAST+start)/2,t*(SPAN+.002),z,EAST-start,.014,.018,"lacquer_shadow")
        y=t*g.POST
        p.box(EAST-.263,y,(LINTEL-.19)/2,.583,.746,LINTEL+.19,"load_cool")
        q.box(EAST-.29,y,.418,.647,.828,.358,"rear_concrete")
        for z in (SECOND-.173,THIRD-.139):
            q.box(EAST-.196,y,z,.479,.765,.082,"load_strip")
    # Deep top beam with a visible soffit over the upper gallery.
    p.block(DEPTH,EAST-.414,-ARCH,ARCH,LINTEL,d.WALL,"load_cool")


def galleries(c,p,q):
    x=EAST-.263
    for i,z in enumerate((SECOND,THIRD)):
        depth=SOFFIT if not i else THIRD-.398
        p.block(DEPTH,x,-ARCH,ARCH,depth,z,"load_cool")
        p.box(x+.061,0.,depth+.062,.143,2.*ARCH-.037,.121,"stone")
    for i,z in enumerate((LEVEL,SECOND,THIRD)):
        h=.391 if not i else .632
        for a,b in ((-ARCH,-g.POST-.365),(-g.POST+.365,g.POST-.365),(g.POST+.365,ARCH)):
            p.block(x-.216,x,a,b,z,z+h,"load_strip")
            q.block(x-.256,x+.057,a,b,z+h,z+h+.07,"stone")
            rail(q,x-.099,a+.092,z+h+.07,x-.099,b-.092,z+h+.07,height=.958-h,
                 panels=max(2,round((b-a)/1.24)),middle=not i)
        for j in range(-5,6):
            q.box((x+DEPTH)/2,1.526*j,z-.0026,x-DEPTH-.324,.012,.008,"seam")
    for j in range(-3,4):
        u,v=DEPTH+1.277,j*2.323
        q.cyl(u,v,SOFFIT-.049,.156,.062,"load_shade",12)
        q.cyl(u,v,SOFFIT-.057,.125,.015,"tube_light",12)
    for sign in (-1,1):
        a,b=sorted((sign*ARCH,sign*SPAN))
        barrier(c,CLEAR,EAST,a,b,-.183,LINTEL)
    barrier(c,x-.238,EAST,-ARCH,ARCH,-.164,LEVEL+1.12)
    barrier(c,DEPTH-.369,DEPTH,-HALF,HALF,-.33,WALL)
    barrier(c,DEPTH,x,-SPAN,SPAN,SOFFIT,CROWN)


def build(c,walls):
    with part(c,"east_wings") as p,part(c,"wing_sashes",1) as q:
        wings(p,q,walls)
    with part(c,"gallery_header") as p,part(c,"header_trim",1) as q:
        header(p,q)
    with part(c,"galleries") as p,part(c,"gallery_rails",1) as q:
        galleries(c,p,q)
