"""Teaching district. Model axes follow the building, u north and v west.

Photo-calibrated core and forecourt, approximate outer blocks and unseen
service sides. No inferred construction changes are baked into the core.
"""
from math import pi,sin,cos,tau
from random import Random
import plaza as s
from plaza import (DECK,GROUND,LAWN,END,POST,PITCH,LOW,HIGH,BEAM,H,INSIDE,
                   OFFSET,LIP,CEILING,PIER,BRIDGE,CAP,RAIL,INNER,REAR,
                   SPAN,WINDOW,FAR,WALL,DOCK,NORTH_WALL)
from foresteps import local,boxwall,obstacle,clipped_shrub,slope,frontage
from masonry import SchoolWalls,coping,antenna,roof
from details import sign

NINETY=pi/2
BAY=PITCH*1.5
FRONT=8.426
APRON=GROUND-.373
# Outer elevation above Minghu, 1-10 front and left. The base storey
# behind the foliage and the continuation west of the willow are estimates.
LAKE_LIGHTS=[(1.901+3.994*k,3.9+3.994*k) for k in range(4)]
LAKE_RISE=(4.863,8.877,12.869)
LAKE_CUT=(4.047,8.078)


def post(c,p,u,v,w,d,b,h,m="white_tile"):
    p.box(u,v,(b+h)*.5,w,d,h-b,m)
    obstacle(c,u,v,w,d,b,h-b)


def lamp(p,x,y,z):
    p.cyl(x,y,z-.069,.157,.072,"cool",12)
    p.cyl(x,y,z-.078,.121,.012,"beam",12)


def passage(c,walls):
    """Open propylaeum. A lower inner bridge wraps around a trapezoid."""
    with local(c,"portal") as p,local(c,"lintels",1) as f:
        p.block(-INSIDE,INSIDE,.2,LIP-.265,APRON,DECK,"plaza")
        p.block(-7.264,7.264,0.,.2,APRON,DECK,"plaza")
        p.block(-INSIDE,INSIDE,LIP-.265,LIP+.045,APRON,DECK,"light_walk")
        # A continuous stone face, with two lateral changes in level.
        for z in (DECK-.424,DECK-1.024):
            f.box(0.,LIP+.049,z,2*s.INNER_EDGE,.012,.012,"weatherbar")
        for i in range(-9,10):
            f.box(i*1.331,LIP+.051,DECK-.741,.012,.012,.595,"weatherbar")
        boxwall(c,-s.INNER_EDGE,s.INNER_EDGE,LIP-.228,LIP+.058,APRON,DECK)
        for a in s.EXITS:
            slope(p,a.left,a.right,a.hi,s.RAMP,APRON,APRON,a.z2,LAWN+.009,"walk")
            for x in (a.left+.48,a.right-.48):
                f.tube((x,a.hi,a.z2+.003),(x,s.RAMP,LAWN+.012),.008,"seam",4)
        for i in range(-24,25):
            x=i*.718
            f.top(x,LIP/2,DECK+.002,.009,LIP,"weatherbar")
            if i%11==0:f.top(x+.04,LIP/2,DECK+.003,.075,LIP,"light_walk")
        for j in range(19):
            f.top(0.,j*.718,DECK+.0028,2*INSIDE,.009,"weatherbar")
        for side in (-1,1):
            a,b=sorted((side*(7.016+.248),side*INSIDE))
            p.block(a,b,.038,.367,APRON,DECK+.725,"white_tile")
            p.block(a,b,.009,.385,DECK+.725,DECK+.787,"stone")
            boxwall(c,a,b,0.,.376,APRON,DECK+.786)
            for k in (.5,1.5):
                u=side*PITCH*k
                post(c,p,u,POST*.5,POST,POST,DECK,BEAM)
            for k in (1,3):
                u=side*k*OFFSET
                post(c,p,u,BRIDGE-PIER*.5,PIER,PIER,DECK,BEAM)
                post(c,p,u,LIP-PIER*.5,PIER,PIER,DECK,CEILING)
                f.box(u,LIP-PIER*.5,DECK+.019,PIER+.01,PIER+.01,.041,"granite")
            # Front and diagonal guard walls are separate from their slab.
            a,b=sorted((side*BAY,side*INSIDE))
            p.block(a,b,0.,.316,LOW,HIGH,"white_tile")
            p.block(a,b,-.017,.334,HIGH,HIGH+.036,"porcelain")
            path=[(side*BAY,.144),(side*BAY,.98),
                  (side*(PITCH*.828),BRIDGE-PIER+.124),(side*OFFSET,BRIDGE-PIER+.124)]
            p.prism([(side*(BAY+.021),.171),(side*(BAY+.021),.993),path[2],
                     (side*(OFFSET+.038),path[3][1]),(side*(OFFSET+.038),BRIDGE-.167),
                     (side*(INSIDE-.122),BRIDGE-.167),(side*(INSIDE-.122),.171)],
                    LOW+.001,LOW+.372,"ivory")
            for r,t in zip(path,path[1:]):
                p.girder(r,t,LOW,HIGH,.26,"white_tile")
                p.girder(r,t,HIGH,HIGH+.036,.283,"porcelain")
            # One small plaque on a front post. No fabricated text.
            if side>0:
                f.box(side*.5*PITCH,-.027,4.553,.641,.057,.423,"gold")
                f.box(side*.5*PITCH,-.059,4.553,.567,.014,.345,"brass")
        # Keep the end of the slab inside the guard wall. Model the 34 mm
        # reveal at the posts on both faces to avoid coplanar surfaces.
        p.block(-OFFSET,OFFSET,BRIDGE-PIER+.034,BRIDGE-.034,RAIL,CAP,"cool_tile")
        p.block(-OFFSET,OFFSET,BRIDGE-PIER+.019,BRIDGE-.019,CAP,CAP+.054,"stone")
        for side in (-1,1):
            a,b=sorted((side*OFFSET,side*INSIDE))
            p.block(a,b,BRIDGE-.281,BRIDGE-.034,RAIL,CAP,"cool_tile")
        # Clearances at the two crossing walkways reflect the visible soffits.
        # The strip in the 1-02 reverse view is the inner face of a
        # parapet. Its slab extends east. The opening to its west is visible
        # from the lawn. Keep a full width, recessed transverse bridge.
        p.block(-INSIDE,INSIDE,BRIDGE-1.591,BRIDGE-.272,RAIL+.004,RAIL+.41,"pearl")
        for j in range(-4,5):lamp(f,j*3.85,BRIDGE-.85,RAIL+.004)
        for side in (-1,1):
            a,b=sorted([side*(INNER-.256),side*(INSIDE+.057)])
            p.block(a,b,BRIDGE,LIP-1.019,CEILING+.023,CEILING+.41,"pearl")
            p.block(*sorted((side*(INNER-.43),side*(INNER-.15))),BRIDGE-.067,LIP-1.045,
                    CEILING,CEILING+1.842,"white_tile")
        p.block(-INSIDE,INSIDE,LIP-1.053,LIP+.392,CEILING+.139,CEILING+1.161,"white_tile")
        p.block(-INSIDE,INSIDE,LIP-1.049,LIP+.078,CEILING,CEILING+.142,"pearl")
        f.box(0.,LIP+.39,CEILING+.981,INSIDE*2,.062,.043,"rail")
        # Shallow glazed roof over the inner corridor and its metal ribs.
        x,y=FRONT-.166,LIP+.372
        slope(p,-INSIDE-.033,INSIDE+.033,x,y,9.546,CEILING+1.062,9.655,CEILING+1.168,"clerestory")
        for j in range(43):
            u=(j-21)*INSIDE/21
            slope(f,u-.027,u+.027,x,y,9.608,CEILING+1.156,9.715,CEILING+1.212,"rail")
        for j in range(1,4):
            t=j/4.
            f.box(0.,x+(y-x)*t,9.655*(1-t)+(CEILING+1.168)*t,2*INSIDE,.056,.07,"rail")
        # The beam spans below the high solid blank fascia, with visible ribs.
        p.block(-INSIDE-.061,INSIDE+.061,.169,FRONT-.161,BEAM+.008,BEAM+.391,"pearl")
        p.block(-END,END,.0,.43,BEAM,H,"white_tile")
        for i in range(-5,6):
            f.box(i*PITCH*.5,FRONT/2,BEAM-.158,.257,FRONT-.015,.34,"porcelain")
        for y in (BRIDGE-.28,FRONT-.38):
            p.box(0.,y,BEAM-.343,2*INSIDE,.448,.735,"white_tile")
        for u in (-10.52,-3.66,3.66,10.52):
            lamp(f,u,2.887,BEAM-.011)
        roof(p,-INSIDE,INSIDE,.151,FRONT,H-.32)
        f.box(0.,.151,H,2*END+.046,.377,.074,"pearl")
        coping(f,0.,.109,H+.035,2*END)
        coping(f,0.,FRONT-.16,H+.034,2*INSIDE)
        walls.face(p,0.,FRONT,pi,-INSIDE,INSIDE,BEAM-.045,H,
                   [(10.36,12.275)],[(-SPAN,5.535,8),(0.,5.593,8),(SPAN,5.535,8)],
                   guard=False,sash="iron",seed=2)
        for u in (-11.443,11.443):
            f.box(u,FRONT/2,H-.216,.121,FRONT-.22,.196,"cool")
        for z in (7.007,8.049):
            f.box(0.,FRONT-.261,z,2*INSIDE,.119,.105,"stone")
        for j in range(44):
            u=(j-21.5)*INSIDE/22.
            f.box(u,FRONT-.279,7.53,INSIDE/22-.025,.028,1.01,"sky_glass")
            f.box(u-INSIDE/44,FRONT-.296,7.526,.058,.084,1.073,"rail")

def entries(c,walls,p,f,side):
    """Glazed doors and high side lights below the inner bridge."""
    x=side*INSIDE
    yaw=-side*NINETY
    with p.at(x,0.,0.,yaw),f.at(x,0.,0.,yaw):
        a,b=sorted((-side*LIP,0.))
        mid=(a+b)*.5
        p.block(a,b,0.,.395,GROUND,DECK,"cool_tile")
        p.block(a,b,0.,.395,DECK+2.487,17.879,"white_tile")
        p.block(a,b,0.,.396,DECK,DECK+.124,"copper")
        for u,v in ((a,mid-3.13),(mid+3.13,b)):
            p.block(u,v,.0,.392,DECK+.124,DECK+.777,"white_tile")
            p.block(u,u+.49,0.,.392,DECK+.777,DECK+2.487,"white_tile")
            p.block(v-.49,v,0.,.392,DECK+.777,DECK+2.487,"white_tile")
            walls.window(p,(u+v)/2,DECK+.777,v-u-.98,1.71,panels=3,guard=True)
        p.box(mid,.287,DECK+1.27,6.26,.043,2.53,"ink")
        for i in range(6):
            u=mid+(i-2.5)*1.04
            p.box(u,.161,DECK+1.299,1.012,.084,2.422,"mahogany")
            p.box(u,.095,DECK+1.359,.899,.044,2.012,"pane0")
            p.box(u,.069,DECK+1.14,.942,.026,.066,"oxblood")
            f.box(u+.34*(-1)**i,.029,DECK+1.061,.034,.083,.681,"gold")
        for i in range(7):
            f.box(mid+(i-3)*1.04,.097,DECK+1.271,.069,.177,2.406,"dark")
        u=mid-3.347
        f.box(u,-.026,DECK+1.63,.343,.059,.379,"silver")
        f.box(u,-.063,DECK+1.74,.309,.023,.049,"blue")
        f.box(mid,-.042,DECK+2.424,.719,.14,.211,"teal")
        for t in (2.14,6.239,10.34):
            v=t*(-side)
            f.box(v,-.021,7.139,3.437,.077,1.722,"pane0")
            for k in range(5):f.box(v+(k-2)*.856,-.092,7.139,.049,.1,1.722,"rail")
        for h in (10.597,14.421):
            for j in (1.38,5.337,9.694,12.147):
                u=-side*j
                f.box(u,-.021,h+.923,1.94,.029,1.852,"pane2")
                for y in (-.966,0.,.966):f.box(u+y,-.058,h+.923,.062,.08,1.862,"iron")
                f.box(u,-.096,h+1.378,1.937,.103,.062,"chrome_edge")
                f.box(u,-.081,h,2.115,.163,.072,"stone")
        if side==1:
            # Sloped directory, without inventing a floor plan.
            with f.at(mid-2.6,-.921,DECK):
                f.box(0.,0.,.043,1.26,.587,.086,"bright_gold")
                f.box(0.,0.,.413,.425,.253,.759,"brass")
                slope(f,-.688,.688,-.354,.359,.699,.939,.788,1.024,"gold")
                slope(f,-.642,.642,-.316,.324,.789,1.001,.802,1.019,"iron")
            obstacle(c,x-.921,LIP/2+2.6,.73,1.39,DECK,1.03)


def windows(a,b,count,ratio=.72,n=None):
    w=(b-a)/count
    return [(a+(i+.5)*w,round(ratio*w,3),n or max(2,round(w*ratio/.82)))
            for i in range(count)]


def wings(c,walls):
    h=17.879
    lv=[(s.SILL+3.824*j,s.HEAD+3.824*j) for j in range(4)]
    cap=s.REAR_H
    floor=LAWN+.017
    # Keep the 109 octagon and both vestibules clear at the NW corner.
    with local(c,"wings") as p,local(c,"drainage",1) as f:
        for side,alpha in [(-1,s.SOUTH),(1,s.NORTH)]:
            entries(c,walls,p,f,side)
            x=side*INSIDE
            edge=side*WALL if side<0 else 31.2
            l,r=sorted((x,edge))
            v=13.365
            walls.slab(p,l,r,v,FAR,GROUND,h)
            boxwall(c,l,r,.0,FAR,GROUND-.4,h)
            openings=[]
            for k in range(7):
                mid=alpha+k*SPAN
                if side>0:
                    openings.extend([(mid-1.86,2.12 if k==0 else 2.56,3),
                                     (mid+1.86,2.56,3)])
                elif k==0:openings.extend([(mid-1.819,2.182,3),(mid+1.402,2.821,4)])
                else:openings.append((mid,WINDOW,8))
            openings.extend([(alpha+7*SPAN,5.61,8),(FAR-2.33,3.14,4)])
            yaw=-side*NINETY
            wall_spans=sorted([(-side*a,w,n) for a,w,n in openings])
            a,b=sorted((-side*LIP,-side*FAR))
            walls.face(p,x,0.,yaw,a,b,GROUND,h,lv,wall_spans,
                       skirting=s.SILL,seed=9+side,sash="iron")
            coping(f,x+side*.135,(LIP+FAR)/2,h+.031,FAR-LIP,NINETY)
            # Outer lateral elevation. Weathered breaks at the drain stacks.
            by=13.365 if side<0 else 14.638
            a,b=sorted((side*by,side*FAR))
            ext=[(GROUND+1.44+3.834*i,GROUND+3.435+3.834*i) for i in range(5)]
            if side<0:
                # Pairs of four-light windows with alternating wide and
                # narrow piers. Preserve the courtyard face independently.
                pattern=windows(a,b,16,.731,4)
                pattern=[(x+(.081 if k%2==0 else -.081),w,n)
                         for k,(x,w,n) in enumerate(pattern)]
                walls.face(p,edge,0.,side*NINETY,a,b,APRON,h,LAKE_LIGHTS,
                           pattern,skirting=GROUND+.933,sash="iron",seed=33)
            else:
                walls.face(p,edge,0.,side*NINETY,a,b,APRON,h,ext,
                           windows(a,b,9,.748,8),skirting=GROUND+.877,sash="iron",seed=33)
            walls.face(p,0.,FAR,pi,-r,-l,APRON,h,ext,
                       windows(-r,-l,2,.714,6),skirting=GROUND+.877,sash="iron",seed=25)
            coping(f,edge-side*.149,(by+FAR)*.5,h+.034,FAR-by,NINETY)
            for j in range(3):
                for k in ((1,6) if j==1 else (3,5) if j==2 else (2,4,7)):
                    mid=by+(k+.076)*(FAR-by)/9
                    if side<0:
                        if j<2 and k>=3:
                            walls.ac(f,edge,mid,LAKE_LIGHTS[j][1]+.106,-NINETY)
                    else:walls.ac(f,edge,mid,ext[j][1]+.133,side*NINETY)
            for j in (0,3,6):
                y=alpha+(j-.5)*SPAN
                x1=x-side*.148
                f.cyl(x1,y,LAWN-.009,.064,h-LAWN+.073,"metal",9)
                for k in range(10):
                    f.cyl(x1,y,LAWN+k*1.665+.88,.08,.116,"rail",8)
                    f.box(x1+.046*side,y,LAWN+k*1.665+.94,.212,.088,.035,"iron")
            for y,k in ([(13.487,1),(20.691,0),(35.372,2),(42.778,2),(57.677,1)] if side>0
                        else [(20.7,2),(42.951,1),(50.277,2)]):
                z=lv[k][0]-.777
                walls.ac(f,x,y,z,yaw)
                f.tube((x-.051*side,y+.33,z+.29),(x-.2*side,y+1.46,z+.749),.035,"cool")
            if side<0:
                for j in range(4):
                    y1=13.497+7.331*j
                    for k in range(2):
                        prev=(x+.1,y1,5.824-.148*k)
                        for m in range(1,9):
                            a=m/8.
                            next_=(x+.1,y1+7.331*a,5.824-.148*k-.331*sin(pi*a))
                            f.tube(prev,next_,.016,"chrome_edge",5)
                            prev=next_
            # Rear tunnels remain open at walking height on either side.
            u,t=sorted((side*s.CENTER,side*INSIDE))
            for z in (4.644,8.423,12.241):
                p.block(u,t,REAR+.47,FAR,z,z+.351,"cool_tile")
                for y in (REAR+.47,FAR-.265):
                    p.block(u,t,y,y+.27,z+.342,z+1.857,"white_tile")
                    f.box((u+t)/2,y+.14,z+1.874,t-u,.297,.066,"stone")
                    if z>10:coping(f,(u+t)/2,y+.14,z+1.908,t-u)
                for x0 in (u+.113,t-.121):
                    p.box(x0,(REAR+FAR)*.5,z+1.772,.241,FAR-REAR-.84,3.53 if z<10 else 1.891,"white_tile")
            for y in (REAR+.95,FAR-1.02):
                for x0 in (u+.181,t-.181):
                    post(c,p,x0,y,.374,.478,floor,4.703)
            lamp(f,(u+t)*.5,(REAR+FAR)/2,4.644)
            f.box((u+t)/2,(REAR+FAR)/2,4.512,t-u,.369,.311,"stone")
        a,b=-s.CENTER,s.CENTER
        lv2=[(s.SILL+3.824*j,s.HEAD+3.824*j+(.119 if j==0 else 0)) for j in range(3)]
        walls.slab(p,a,b,REAR,FAR,GROUND,cap)
        for side in (-1,1):
            v,turn=(REAR,0.) if side<0 else (FAR,pi)
            walls.face(p,0.,v,turn,a,b,APRON,cap,lv2,[(-SPAN,WINDOW,8),(0.,WINDOW,8),(SPAN,WINDOW,8)],
                       skirting=s.SILL,sash="iron",seed=17)
            coping(f,0.,v-side*.132,cap+.032,b-a)
            x=side*s.CENTER
            p.block(*sorted((x,x-side*.355)),REAR,FAR,APRON,cap,"white_tile")
            f.cyl(x+side*.071,REAR+.072,floor,.059,cap-floor+.073,"metal",9)
        boxwall(c,a,b,REAR,FAR,GROUND,cap)
        for j in (0,1,2):
            for k in (-1,1):
                u=SPAN*j-SPAN+k*WINDOW*.474
                f.box(u,REAR-.025,lv2[2][0]-.677,.047,.038,1.342,"weatherbar")
                f.box(u+.074,REAR-.022,lv2[2][0]-.252,.055,.035,.56,"socle")

def figure(p,f):
    """Fixed, simplified silhouette of the bronze garden fixture at 1-02."""
    with p.at(0.,s.BASE,0.),f.at(0.,s.BASE,0.):
        p.block(-2.052,2.052,-1.71,1.698,LAWN,LAWN+.213,"iron")
        p.block(-1.918,1.918,-1.613,1.615,LAWN+.21,LAWN+.287,"slate")
        p.block(-.811,.811,-.843,.823,LAWN+.28,s.DAIS-.073,"shadowline")
        p.block(-.742,.742,-.752,.734,s.DAIS-.074,s.DAIS,"bronze")
        for u in (-.278,.278):
            p.box(u,-.844,LAWN+1.536,.009,.014,2.497,"black")
        p.box(0.,-.844,LAWN+1.592,1.632,.015,.013,"black")
        sign(f,"孔子行教像",0.,-.85,LAWN+1.72,.268,"gold",vertical=True,spacing=1.10,
             serif=True,thick=.017)
        with p.at(0.,0.,s.DAIS),f.at(0.,0.,s.DAIS):
            h=s.BRONZE-s.DAIS
            p.frustum(0.,0.,0.,(.75,.555),(.61,.482),.114,"bronze",18)
            # Flared robe with continuous irregular folds, wider on one side.
            n=38
            def robe(i,z,r,d,sway,amp):
                a=tau*i/n
                q=1+amp*(.039*cos(11*a+.36*z)+.055*sin(6*a+.58*z))
                return (r*q*cos(a)+sway,d*q*sin(a)+.04-.093*z,z)
            rings=[(.095,.641,.439,.041,1.1),(.153,.65,.446,.034,1.37),
                   (.693,.539,.397,.031,1.03),(1.15,.46,.312,.013,.96),
                   (1.566,.412,.32,.004,.6),(1.744,.455,.346,.0,.43),
                   (2.061,.497,.291,.011,.43),(2.215,.341,.215,-.01,.37),
                   (2.315,.159,.141,.006,.31)]
            vs=[robe(i,*sample) for sample in rings for i in range(n)]
            fs=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
                for j in range(len(rings)-1) for i in range(n)]
            p.add(vs,fs,"bronze")
            for side in (-1,1):
                p.oval(side*.416,-.095,1.987,.185,.228,.23,"bronze",14,7)
                p.tube((side*.439,-.095,2.08),(side*.447,-.339,1.15),
                       .165,"bronze",14,end=.205)
                p.tube((side*.422,-.334,1.19),(side*.212,-.562,1.887),
                       .206,"bronze",14,end=.181)
                p.tube((side*.408,-.352,1.512),(side*.21,-.534,1.981),.19,"bronze",12,end=.18)
                p.oval(side*.056,-.581,1.973,.141,.117,.096,"bronze",12,6)
                for i in range(3):
                    f.tube((side*.54,-.55+.053*i,1.253+.058*i),
                           (side*.261,-.737+.017*i,1.982-.048*i),.015,"copper",6)
                    f.tube((side*.41,-.217,.52+.035*i),
                           (side*.134,-.413,.978+.059*i),.019,"copper",6)
                f.tube((side*.174,-.241,2.229),(-side*.113,-.468,1.782),.043,"bronze",7)
            p.oval(0.,-.161,2.486,.226,.222,.312,"bronze",15,8)
            p.oval(0.,-.346,2.345,.159,.123,.194,"bronze",14,7)
            p.frustum(0.,-.343,2.083,.042,.148,.264,"bronze",11)
            p.oval(0.,-.178,2.727,.233,.22,.107,"bronze",16,7)
            p.cyl(0.,-.167,2.715,.191,h-2.715,"bronze",14)
            p.oval(0.,-.385,2.481,.044,.053,.086,"bronze",10,6)


def yard(c,walls):
    from life import car,bicycle
    rng=Random(230927)
    with local(c,"lawn") as p,local(c,"courtyard_detail",1) as f:
        p.block(-INSIDE,INSIDE,LIP+.046,REAR,APRON,LAWN,"turf1")
        # The joints and mottling are worn into the concrete, not raised curbs.
        for side in (-1,1):
            a,b=sorted([side*12.46,side*INSIDE])
            p.block(a,b,REAR,FAR+.286,APRON,LAWN+.015,"concrete")
            p.block(*sorted([side*s.CENTER,side*12.46]),REAR,FAR+.286,APRON,LAWN+.015,"concrete")
            p.block(a,b,s.RAMP,REAR,LAWN-.113,LAWN+.008,"walk")
            for j in range(22):
                v=s.RAMP+1.1+2.075*j
                f.top((a+b)/2,v,LAWN+.011,b-a,.019,"seam")
            for j in range(12):
                v=20.01+j*3.71
                x=side*(INSIDE-.904)
                r=(.827,.934,.76,.884)[j%4]
                walls.repeat(f,"bush"+str(j%4),(x,v,LAWN+.01,j*1.77),
                             clipped_shrub,0.,0.,0.,r,1.192+(j%3)*.145,58+j%4)
                obstacle(c,x,v,1.67*r,1.65*r,LAWN,1.42)
            for j in (1,2):
                x=side*(.899+j*4.652)
                walls.repeat(f,"west_bush"+str(j),(x,REAR-.897,LAWN,side*1.5),
                             clipped_shrub,0.,0.,0.,.894,1.093+.15*j,145+j)
                obstacle(c,x,REAR-.897,1.53,1.55,LAWN,1.39)
            x=side*4.02
            walls.repeat(f,"porch_bush",(x,LIP+1.077,LAWN,side*1.5),
                         clipped_shrub,0.,0.,0.,1.063,1.28,214)
            obstacle(c,x,LIP+1.077,1.77,1.72,LAWN,1.28)
        y=26.631
        for u in (-6.458,6.458):
            p.box(u,y,LAWN-.024,12.847,2.033,.086,"concrete")
            for j in range(6):
                f.top(u+(j-2.5)*2.074,y,LAWN+.021,.019,2.03,"seam")
        p.block(-.84,.84,y+1.011,s.BASE-1.535,LAWN-.051,LAWN+.021,"cinder")
        p.block(-3.647,3.647,s.BASE-2.116,s.BASE+2.162,LAWN-.021,LAWN+.023,"cinder")
        p.block(-.86,.86,s.BASE+2.139,REAR,LAWN-.02,LAWN+.024,"concrete")
        for side in (-1,1):
            p.block(*sorted([3.431*side,12.475*side]),s.BASE-.644,s.BASE+.636,LAWN-.02,
                    LAWN+.016,"concrete")
        for j in range(142):
            x=rng.uniform(-11.86,11.86)
            v=rng.uniform(LIP+.216,REAR-.314)
            mat=rng.choice(["turf0","turf1","turf2","turf3","turf0"])
            r=rng.uniform(.056,.315)
            f.top(x,v,LAWN+.003,r,rng.uniform(.043,.158),mat)
            if j%3==0:
                v=rng.uniform(y+1.13,s.BASE-2.015)
                f.oval((-.807,.886)[j%2],v,LAWN+.019,r*.744,r*1.35,.012,mat,6,3)
        figure(p,f)
        obstacle(c,0.,s.BASE,4.127,3.416,LAWN,s.BRONZE-LAWN+.023)
        # Parking is illustrative. Keep both short flights and corridors open.
        for x,v,paint,a in [(-14.313,42.38,"car_red",pi-.024),(-14.344,22.942,"car_gray",.014)]:
            walls.repeat(f,"park_"+paint,(x,v,LAWN-.021,a),car,paint)
            obstacle(c,x,v,1.945,4.577,LAWN,1.458,a)
        for i,v in enumerate((20.696,22.53,24.612,27.201,29.34)):
            x=15.491
            a=(.281,.216,.543,2.64,3.127)[i]
            walls.repeat(f,"bike_"+str(i%3),(x,v,LAWN+.015,a),bicycle,("red","yellow","chrome")[i%3])
            obstacle(c,x,v,.634,1.741,LAWN,1.109,a)

def lake_return(p,f,walls,x,t,h):
    """The south end has recessed utility landings behind three beams."""
    d,e=LAKE_CUT
    back=-WALL+2.714
    p.block(-WALL,-WALL+.39,.17,d,APRON,t,"cool_tile")
    p.block(-WALL,-WALL+.39,e,10.014,APRON,t,"cool_tile")
    # Short bay next to the service tower, set back from the tiled blade.
    walls.face(p,-WALL+.119,0.,-NINETY,-13.365,-10.014,APRON,h,LAKE_LIGHTS,
               [(-11.341,1.897,3)],skirting=GROUND+.933,sash="iron",seed=47)
    p.block(-WALL+.353,back,d-.273,d,GROUND,t,"cool_tile")
    p.block(-WALL+.353,back,e,e+.241,GROUND,t,"cool_tile")
    p.block(-WALL,back,d,e,APRON,LAKE_RISE[0],"cool_tile")
    p.block(-WALL,back,d,e,16.788,t,"cool_tile")
    p.block(-WALL+.115,-WALL+.389,10.014,13.365,h,t,"cool_tile")
    spans=[]
    for i,z in enumerate(LAKE_RISE):
        up=LAKE_RISE[i+1] if i+1<len(LAKE_RISE) else 16.788
        p.block(-WALL,back,d,e,z+3.047,up,"white_tile")
        p.block(-WALL+.29,back,d,e,z-.225,z+.016,"stone")
        spans.append((z+1.874,z+2.924))
    walls.face(p,back,0.,-NINETY,-e,-d,GROUND,t,spans,
               [(-6.137,1.19,2)],colour="cool_tile",sash="iron",guard=False)
    walls.ac(f,back,6.711,LAKE_RISE[1]+1.092,-NINETY)
    f.cyl(back-.135,e-.146,LAKE_RISE[0],.053,11.374,"smoke",8)
    # Service door and two top lights above the east parapet, 1-11_l.
    p.block(x-.362,x,.166,13.365,GROUND,h,"white_tile")
    p.block(x-.362,x,.166,1.399,h,t,"white_tile")
    p.block(x-.362,x,2.402,2.858,h,t,"white_tile")
    p.block(x-.362,x,1.399,2.402,h+2.136,t,"white_tile")
    p.block(x-.362,x,2.858,4.092,h,h+.663,"white_tile")
    p.block(x-.362,x,2.858,4.092,h+1.981,t,"white_tile")
    p.block(x-.362,x,4.092,13.365,h,t,"white_tile")
    f.block(x-.211,x-.155,1.399,2.402,h-.089,h+2.136,"iron")
    f.box(x-.147,1.9,h+.466,.042,.907,1.019,"oxblood")
    with f.at(x,0.,0.,NINETY):
        walls.window(f,1.903,h+1.029,.907,1.048,panels=2,sash="iron",seed=37)
        walls.window(f,3.475,h+.663,1.234,1.318,panels=2,sash="iron",seed=5)
    coping(f,-WALL+.115,5.035,t,9.723,NINETY)
    coping(f,x+.271,4.49,h+.032,8.326,NINETY)


def towers(c,walls):
    """Stepped silhouettes at the two ends of the street elevation."""
    with local(c,"end_towers") as p,local(c,"parapets",1) as f:
        # Southern return. A blind blade and a lit stairwell behind beams.
        h,t=17.879,20.396
        x,y=-25.073,-30.827
        p.block(x,-END,0.,.437,GROUND,h,"white_tile")
        p.block(-INSIDE,-END,.433,.897,GROUND,h,"white_tile")
        p.block(-INSIDE,-END,.887,LIP,BEAM,h,"white_tile")
        p.block(y,x,0.,.397,APRON,2.819,"white_tile")
        # The east roof room is closed above the highest beam (1-11_l).
        p.block(y,x,.018,.493,16.684,t,"white_tile")
        p.block(-WALL,y,0.,.415,APRON,t,"white_tile")
        lake_return(p,f,walls,x,t,h)
        p.block(-WALL,x,13.019,13.365,h,t,"white_tile")
        p.block(y-.367,y,.23,4.52,APRON,t,"cool_tile")
        for j in range(4):
            z=4.041+j*3.942
            p.block(y,x,.018,.493,z,z+.817,"white_tile")
            p.block(y,x,.476,4.671,z,z+.264,"pearl")
        p.block(y,x,4.655,4.994,GROUND,t,"cool_tile")
        for j in range(5):
            with f.at(x-1.712,4.33,2.611+j*3.51):
                walls.window(f,0.,0.,2.03,1.81,panels=3,sash="iron",seed=j)
        walls.slab(p,-WALL,x,0.,13.365,GROUND,t)
        walls.slab(p,x,-INSIDE,0.,13.365,GROUND,h)
        for a,b,z in [(-WALL,x,t),(x,-END,h)]:
            coping(f,(a+b)/2,.132,z,b-a)
            f.box((a+b)/2,.145,z,b-a,.497,.076,"pearl")
        f.box(-END-.08,6.6,h-.31,.491,13.2,.59,"white_tile")
        boxwall(c,-WALL,-INSIDE,0.,13.37,APRON,t)
        # North tower. A curved, dark blue core set back from the open
        # corner. Sources do not reveal lift/equipment layouts behind it.
        h=35.24
        lip=31.42
        body=27.04
        b=14.638
        p.block(END,body,0.,.515,APRON,h,"white_tile")
        p.block(END,INSIDE,.49,b,17.774,h,"white_tile")
        p.block(END,INSIDE,.482,.896,APRON,17.774,"white_tile")
        p.block(END,INSIDE,.887,LIP,BEAM,17.774,"white_tile")
        p.block(END,body,b-.462,b,17.676,h,"white_tile")
        p.block(body-.481,body,.48,b,GROUND,h,"white_tile")
        roof(p,END+.217,body-.191,0.,b-.073,h-.176)
        p.block(END+.112,END+.38,.174,b,h-.6,h,"cool_tile")
        for z in (10.779,14.727,18.614,22.46):
            p.block(body,WALL,0.,.617,z,z+.691,"white_tile")
            p.block(WALL-.614,WALL,.598,9.351,z,z+.6,"white_tile")
            p.block(body,WALL-.61,.615,9.351,z,z+.271,"porcelain")
        p.block(body,WALL,.0,.624,25.732,lip,"white_tile")
        p.block(WALL-.61,WALL,.612,9.351,25.732,lip,"white_tile")
        p.block(WALL-.869,WALL,.0,.718,GROUND,26.511,"white_tile")
        p.block(body,WALL-.598,8.856,9.354,GROUND,lip,"cool_tile")
        p.block(body,WALL,.238,9.351,lip-.572,lip-.223,"tar")
        cx,cy,r=29.204,3.622,2.53
        for level in range(7):
            z=.031+3.697*level
            p.cyl(cx,cy,z,r,3.715,"blue",28)
            for j in range(0,4):
                f.cyl(cx,cy,z+j*1.16,r+.041,.052,"chrome_edge",28)
        for k in range(28):
            a=k*tau/28
            f.box(cx+r*cos(a),cy+r*sin(a),13.017,.066,.074,26.086,"rail",a)
        for j in range(8):
            u,t=2.65,3.642
            z=2.481+j*3.816
            f.box(END-.046,4.076,z,u*.05,t,2.726,"cool_tile")
            f.box(END-.108,4.076,z,.05,t-.212,2.518,"pane0")
            for k in (-1,0,1):
                f.box(END-.139,4.076+.84*k,z,.143,.039,2.597,"chrome")
            f.box(END-.148,4.076,z+.536,.112,t,.045,"chrome")
            if j>1:
                f.box(body+.033,10.274,z,.099,3.23,2.23,"pane0")
                for i in range(3):f.box(body+.087,9.496+i*.778,z,.09,.041,2.239,"metal")
        f.box(20.028,-.056,12.47,1.163,.114,1.143,"porcelain")
        for u,v in [(17.742,2.17),(18.341,5.48),(20.81,1.01),(25.719,11.),(25.51,2.919)]:
            antenna(f,u,v,h-.18)
        for x0,y0,height in ((22.7,2.03,3.162),(26.23,9.557,2.601),(33.49,2.51,1.257)):
            f.cyl(x0,y0,(h if x0<body else lip)-.228,.036,height,"rail",7)
        for u in (18.035,22.25,25.956):
            p.box(u,2.463,h+.314,1.125,1.181,.98,"cool_tile")
        for a,b,y0,z0 in [(END,body,.133,h),(body,WALL,.193,lip)]:
            f.box((a+b)/2,y0,z0,b-a,.557,.093,"pearl")
        boxwall(c,INSIDE,WALL,.0,b,APRON,lip)
        for side in (-1.,1.):
            for x0 in (END,END+8.097):
                f.cyl(side*x0,-.038,GROUND,.058,16.438,"metal",8)
        # Blank perimeter doors left of A. A service light and drain.
        with f.at(22.003,0.,GROUND):
            f.box(0.,-.075,1.324,1.455,.063,2.729,"iron")
            f.box(.0,-.143,1.261,1.31,.048,2.522,"timber")
            f.box(.0,-.17,2.08,1.184,.063,.603,"pane0")
            f.box(.0,-.24,3.135,.319,.432,.166,"metal")
            f.box(0.,-.31,3.032,.229,.28,.057,"beam")

def a_block(c,walls):
    """Visible south wing. Place the entrance behind the overhang."""
    a=NORTH_WALL
    back,t,k=33.821,8.136,7.176
    east=56.82
    low=[(-.016,2.028),(3.832,5.782)]
    mid=-DOCK
    left,right=mid-3.297,mid+3.297
    with local(c,"a_wing") as p,local(c,"a_front",1) as f:
        with p.at(a,0.,0.,-NINETY),f.at(a,0.,0.,-NINETY):
            bays=[]
            for j in (11.451,18.125,24.705):
                bays.extend([(j-1.484,2.273,3),(j+1.376,1.91,2)])
            walls.face(p,0.,0.,0.,8.012,left,APRON,t,low,bays,
                       skirting=-.016,seed=3,sash="iron")
            p.block(left,right,0.,.476,2.39,k,"white_tile")
            p.block(left,right,.319,4.293,2.39,2.703,"cool_tile")
            # Shaded lobby with fixed glass and two closed double doors.
            for x0 in (left+.193,right-.193):
                p.box(x0,2.133,.607,.386,4.295,3.628,"white_tile")
                p.box(x0,2.237,-.822,.409,4.027,1.21,"foundation")
            p.box(mid,4.213,.954,6.034,.067,2.901,"unlit")
            for j in range(8):
                u=mid+(j-3.5)*.724
                p.box(u,4.035,.968,.691,.088,2.736,"pane1" if j not in (4,5) else "pane0")
                f.box(u,3.966,.683,.707,.043,.046,"red")
                f.box(u,3.951,.041,.693,.071,.08,"chrome_edge")
                if j in range(2,6):
                    f.box(u+.276*(-1)**j,3.901,.723,.036,.111,.557,"rail")
                    if j==3:f.box(u,3.921,1.113,.347,.011,.172,"paper")
            for j in range(9):f.box(mid+(j-4)*.724,3.974,.963,.052,.189,2.817,"iron")
            for z in (s.A_SILL+.017,1.776,2.328):
                f.box(mid,3.946,z,5.825,.137,.062,"iron")
            f.box(mid,3.823,2.149,1.397,.212,.197,"dark")
            sign(f,"A",mid,-.088,5.047,1.781,"iron",thick=.22)
            for x0 in (mid-.211,mid+.211):
                f.tube((x0,0.,5.21),(x0,-.24,5.21),.028,"rail",6)
            x1=48.918
            for l,r in ((right,42.193),(48.918,east)):
                b=(l+r)/2
                p.block(l,r,0.,.437,2.419,3.832,"white_tile")
                p.block(l,r,.396,back-a,2.419,2.687,"cool_tile")
                walls.face(p,0.,0.,0.,l,r,3.832,t,low[1:],[(b,4.052,7)],
                           guard=False,sash="iron")
                for u in (l+.42,r-.42):
                    p.box(u,.291,.27,.84,.597,4.302,"white_tile")
                    p.box(u,.291,-.743,.851,.609,1.405,"foundation")
            p.block(right,42.193,5.41,5.825,GROUND,2.462,"cool_tile")
            f.box(40.73,5.302,.962,1.22,.224,2.199,"pane0")
            for i in range(11):f.box(40.73+(i-5)*.116,5.111,.96,.029,.046,2.18,"rail")
            for u in (right+.98,42.031):p.box(u,2.916,-.816,.147,5.019,1.39,"foundation")
            p.box(38.621,3.817,-.757,5.98,.334,1.307,"foundation")
            walls.face(p,0.,0.,0.,42.193,x1,APRON,t,low,[(45.541,4.283,7)],
                       skirting=-.016,seed=1,sash="iron")
            for u in (8.262,28.041,48.753):
                f.cyl(u,-.142,s.LANE,.071,t-s.LANE-.904,"porcelain",8)
                for j in range(5):f.cyl(u,-.142,j*1.607,.093,.093,"rail",8)
            for u,z in ((48.49,.422),(9.069,3.037),(37.258,-.286)):
                walls.ac(f,u,0. if u!=37.258 else 3.49,z)
            for text,z in (("嚴謹求實",6.967),("勤奮創新",7.022)):
                controls=((11.361,14.526,21.281,24.703) if text.startswith("嚴")
                          else (38.74,42.023,48.991,52.294))
                for letter,u in zip(text,controls):
                    sign(f,letter,u,-.072,z,1.011,"bright_gold",serif=True,thick=.125)
            for l,r in ((8.012,left),(right,east)):
                coping(f,(l+r)/2,.077,t+.033,r-l)
            # Recessed solid end, undercroft at the east-most bay.
            p.block(8.012,8.388,0.,back-a,GROUND,t,"cool_tile")
            p.block(left,right,4.19,4.649,APRON,k,"cool_tile")
            p.block(8.012,48.919,0.,back-a,GROUND-.14,GROUND,"concrete")
            p.block(48.918,east,0.,back-a,s.LANE-.312,s.LANE,"concrete")
            for i in (0,1):
                x0=49.34+6.93*i
                for v0 in (7.313,back-a-.484):
                    p.box(x0,v0,.532,.829,.784,3.801,"cool_tile")
                    obstacle(c,a+v0,-x0,.784,.829,GROUND,4.55)
            roof(p,left,right,.147,back-a-.1,k-.118)
            for l,r in ((8.012,left),(right,east)):
                roof(p,l,r,.091,back-a-.092,t-.258)
                for u in (l+.16,r-.16):p.box(u,(back-a)*.5,t-.218,.304,back-a,.486,"cool_tile")
        for l,r in ((8.012,left+.389),(right-.395,48.918)):
            boxwall(c,a,back,-r,-l,GROUND,t)
        boxwall(c,a+3.99,back,-right,-left,GROUND,k)
        for v in (-49.341,-56.401):boxwall(c,a,a+.661,v-.42,v+.42,GROUND,2.618)
        walls.face(p,back,0.,NINETY,-48.922,-8.012,GROUND,t,low,
                   windows(-48.922,-8.012,6,.686),skirting=-.018,sash="iron")
        walls.face(p,0.,-east,0.,a,back,2.421,t,low[1:],[(a+3.956,4.29),(back-3.44,3.686)],
                   guard=False)
        p.block(a,back,-east,-48.922,2.418,2.693,"pearl")
        f.box(a+.31,-east+.233,.292,.636,.475,4.39,"cool_tile")
        coping(f,(a+back)/2,-east+.111,t+.014,back-a)
        for y in (-39.499,-17.471):
            f.box(a+4.526,y,t+.091,1.117,1.148,.953,"slate")
            f.box(a+4.526,y,t+.641,1.263,1.293,.177,"rail")

def ring(c,walls):
    """Outer return around the two northern courts. Approximate outlines.

    The roof photo shows contiguous stepped low roofs to the east, not a
    through-road. Keep the undercrofts below them and a separate high wing.
    """
    with local(c,"north_ring") as p,local(c,"roof_equipment",1) as f:
        def school(l,r,a,b,h,levels,along,across,seed):
            lv=[(GROUND+1.198+3.794*i,GROUND+3.221+3.794*i) for i in range(levels)]
            walls.slab(p,l,r,a,b,GROUND,h)
            boxwall(c,l,r,a,b,APRON,h)
            for i,(x,y,theta,start,end,n) in enumerate([
                (0.,a,0.,l,r,across),(r,0.,NINETY,a,b,along),
                (0.,b,pi,-r,-l,across),(l,0.,-NINETY,-b,-a,along)]):
                bays=windows(start,end,n,.677 if levels==2 else .739)
                walls.face(p,x,y,theta,start,end,APRON,h,lv,bays,
                           skirting=GROUND+.8,seed=seed+13*i,sash="iron")
                with f.at(x,y,0.,theta):
                    coping(f,(start+end)/2,.146,h+.024,end-start)
                    if n>3:
                        for j in range(1,n,3):
                            u=start+j*(end-start)/n
                            f.cyl(u,-.073,GROUND,.064,h-GROUND-.136,"clad",8)
                            for k in (1,levels-1) if levels>2 else (1,):
                                walls.ac(f,u+.692,0.,lv[k][0]-.941)
            for i in range(max(along,across)//3):
                x=l+2.177+(r-l-4.354)*(i%2)
                y=a+2.911+(b-a-5.822)*(i+.5)/max(1,max(along,across)//3)
                f.box(x,y,h-.168,1.193,1.201,.511,"tar")
                f.box(x,y,h+.135,1.246,1.301,.099,"metal")
        # NW leg follows the narrowed block behind the polygonal auditorium.
        school(67.41,83.73,7.423,47.712,17.92,5,6,2,79)
        school(71.179,83.73,47.712,82.61,14.65,4,5,2,111)
        school(34.31,79.51,-7.026,7.423,17.93,5,2,7,123)
        school(67.41,82.57,-56.11,-7.026,8.136,2,7,2,139)
        school(42.293,58.614,-56.82,-36.919,8.136,2,3,2,152)
        # Two sheltered connections. Their precise use is not confirmed.
        for j,(l,r) in enumerate([(33.821,42.293),(58.614,67.41)]):
            a=-56.82
            b=-38.23 if j else -37.971
            p.block(l,r,a,b,2.427,2.69,"pearl")
            roof(p,l-.139,r+.139,a-.04,b,7.916)
            for turn,v1,v2,v in [(0.,l,r,a),(pi,-r,-l,b)]:
                walls.face(p,0.,v,turn,v1,v2,2.427,8.136,[(3.832,5.782)],
                           windows(v1,v2,1,.632,6),guard=False,sash="iron")
                coping(f,(l+r)/2,v+.175*cos(turn),8.152,r-l)
            for u in (l+.427,r-.471):
                for v in (a+.56,(a+b)/2,b-.561):
                    post(c,p,u,v,.781,.853,GROUND,2.486)
                p.box(u,(a+b)*.5,7.802,.242,b-a,.624,"white_tile")
            # Cut corner faces visible behind the trees.
            d=1 if j==0 else -1
            u=l if d==1 else r
            pts=[(u,b),(u,b+4.754),(u+4.777*d,b)]
            p.prism(pts,2.449,2.669,"cool_tile")
            p.prism(pts,7.677,7.934,"membrane")
            p.girder(pts[1],pts[2],2.466,8.136,.317,"cool_tile")
            p.girder(pts[0],pts[1],2.466,8.136,.317,"white_tile")
            f.box((l+r)/2,a+4.2,8.239,1.148,.931,.64,"rail")
            f.box((l+r)/2,a+4.2,8.591,1.267,1.009,.094,"cool")
        # Service connectors beside the lecture-room octagon, below the
        # high roof. Leave both vestibules, stairs and the rear wall clear.
        for side,edge in ((-1,31.2),(1,71.179)):
            # Clip against both actual wall faces of the octagon. Include
            # 10 mm of bearing at the projecting corner next to each wing.
            u0,v0=s.local(-160.,-217.)
            bend=v0+side*15.934*s.C
            def end(v):
                theta=(pi/8 if v>bend else -pi/8)*side+NINETY-s.ANGLE
                return u0+(side*14.712-(v-v0)*sin(theta))/cos(theta)
            pts=[(edge,71.742),(end(71.742),71.742)]
            if 71.742<bend<75.591:pts.append((end(bend),bend))
            p.prism([*pts,(end(75.591),75.591),(edge,75.591)],2.656,2.961,"stone")
            for v in (71.851,75.475):
                l,r=sorted((edge,end(v)))
                p.box((l+r)/2,v,3.439,r-l,.18,1.117,"white_tile")
                for j in range(1,7):
                    f.box(l+(r-l)*j/7,v,4.38,.068,.084,.781,"rail")
                f.box((l+r)/2,v,4.778,r-l,.077,.074,"iron")
        # Lifted glass hall in the low L-shaped roof behind A.
        p.block(19.556,33.821,-8.012,0.,3.156,3.46,"stone")
        roof(p,19.556,33.821,-8.151,.138,7.93)
        for x in (19.622,33.744):
            p.box(x,-4.006,5.629,.219,8.016,4.98,"white_tile")
        p.block(19.556,33.821,-8.012,-7.808,3.27,8.131,"white_tile")
        # Green pocket between the two high blocks.
        for u,v,w,d in ((49.683,36.632,26.513,43.617),(49.748,-22.183,27.419,24.797)):
            p.box(u,v,GROUND-.138,w,d,.343,"turf2")
            for i in range(6):
                x0=u+(i%2-.5)*(w-2.213)
                y0=v+(i//2-1)*(d/2-1.665)
                walls.repeat(f,"inner_hedge"+str(i%2),(x0,y0,GROUND+.022,i*1.77),
                             clipped_shrub,0.,0.,0.,1.221,1.714,871+i%2,1)


def teaching(c):
    from lecture import room109
    key=c.group("teaching","教学楼 · 大平台与内院",
                ref="校方 VR 1-15 / 1-11 / 1 / 1-02 / 1-10，校图，w89782170",
                xy=s.world(0.,0.),confidence="measured images / estimated wings")
    walls=SchoolWalls(c,key)
    frontage(c)
    passage(c,walls)
    wings(c,walls)
    yard(c,walls)
    towers(c,walls)
    a_block(c,walls)
    ring(c,walls)
    room109(c,-3.40)

def cameras(c):
    for key,title,eye,target,lens in [
        ("Platform","教学楼 · 大平台",(0.,-32.13,1.66),(0.,0.,5.34),19.2),
        ("PlatformWalk","大平台 · 栏板下",(.32,-5.485,DECK+1.66),(-.19,22.27,3.97),19),
        ("PlatformReturn","门槛东望玉辉楼",(.25,12.006,DECK+1.61),(.32,-19.709,2.842),21),
        ("AvenueAir","中央大道 · 横向看平台",(-4.11,-88.282,18.98),(0.,.628,6.287),20),
        ("Quad","教学楼 · 阳光内庭",(0.,20.06,LAWN+1.66),(0.,s.BASE,4.61),19.43),
        ("QuadReturn","教学楼 · 石坎与高窗",(0.,20.06,LAWN+1.66),(0.,LIP,4.235),16.39),
        ("QuadGate","内院 · 北侧台阶",(9.461,21.892,LAWN+1.66),(15.51,11.51,3.348),22),
        ("QuadSouth","内院 · 南侧台阶",(-7.844,21.011,LAWN+1.66),(-14.78,11.3,3.446),21),
        ("QuadWest","西侧通道东望",(-14.431,73.466,LAWN+1.66),(-12.47,57.0,3.061),21.76),
        ("QuadPlinth","庭院 · 固定铜像",(4.219,31.009,LAWN+1.66),(0.,s.BASE,4.167),24),
        ("TerraceA","A 区 · 南立面",(-6.73,-31.84,1.66),(19.42,-31.84,3.149),19.63),
        ("TerraceStair","A 区 · 入口平台",(15.32,-31.76,-.1),(22.38,-32.273,.71),19.27),
        ("EastTower","北塔 · 蓝玻璃采光面",(14.307,-16.206,14.476),(27.68,2.391,20.4),19),
        ("TeachingAerial","教学楼 · 北侧院落",(130.3,-112.337,89.16),(26.6,10.71,3.75),30),
        ("TeachingLake","教学楼 · 湖岸面",(-79.51,24.24,22.33),(-31.3,31.163,6.37),21),
        ("SouthService","教学楼 · 南端设备凹廊",(-51.22,8.21,11.73),(-32.98,6.64,9.28),30),
        ("TowerBeams","教学楼 · 东南角横梁",(-5.13,-29.776,23.15),(-29.6,1.64,12.535),42),
        ("LakeWindows","教学楼 · 临湖窗列",(-61.117,10.21,14.011),(-34.7,28.63,8.911),29),
        ("TeachingRear","教学楼 · 西北回望",(94.54,149.8,49.371),(29.,38.73,6.357),24),
        ("FlagGarden","大平台 · 南边旗台",(-13.284,-52.03,s.MID+1.66),(-18.33,-26.,8.738),15.47),
    ]:c.camera(key,title,s.world(*eye),s.world(*target),lens)
    for k,desc,u,v in [("TeachingOrtho","东",24.,-219.),
                       ("TeachingBackOrtho","西",24.,196.),
                       ("TeachingNorthOrtho","北",224.,2.5),
                       ("TeachingSouthOrtho","南",-174.,2.5)]:
        c.camera(k,"教学楼 · "+desc+"立面",s.world(u,v,16.24),s.world(24.,2.5,16.24),ortho=177.)
