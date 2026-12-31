"""Stone bays and curtain windows around the open Humanities court.

x runs along a facade, y increases inward. Keep three opaque office floors
over the accessible base. Repeated sash meshes have true rebates and top
lights. Individual outer wall panels stop at the edges of the openings.
"""
from contextlib import contextmanager
from math import pi
import humanities as h


@contextmanager
def local(c,name,detail=0):
    with c.part(h.KEY,name,detail).at(h.X,h.Y,0.,h.TURN) as p:
        yield p


def barrier(c,x0,x1,y0,y1,b,t):
    x,y,z=h.world((x0+x1)/2,(y0+y1)/2,b)
    c.obstacle(h.KEY,x,y,x1-x0,y1-y0,z,t-b,h.TURN)


def casement(p,w,high,tone,open_side):
    a=w/2
    lower=high*.626
    frame="quad_mullion"
    # An opaque rear layer closes the unavailable rooms. Vary blinds,
    # central field and narrow opening lights individually.
    p.block(-a,a,.321,.363,0,high,"quad_inner")
    w1=.491 if w<2.1 else .612
    for k,x in enumerate((-a+.039,-a+w1,a-w1,a-.039)):
        p.box(x,.185,high*.5,.082,.101,high,frame)
        if k in (1,2):p.box(x,.129,lower*.5,.037,.025,lower,"quad_hinge")
    for z in (.035,lower,high-.035):
        p.box(0.,.184,z,w,.101,.073,frame)
    p.box(0.,.117,.007,w+.022,.242,.039,"quad_tin")
    for j,(l,r) in enumerate(((-a,-a+w1),(-a+w1,a-w1),(a-w1,a))):
        x=(l+r)*.5
        top="quad_pane"+str((tone+j+2)%5)
        mat="quad_pane"+str((tone+j)%5)
        p.box(x,.219,(high+lower)/2,r-l-.049,.025,high-lower-.036,top)
        if tone==4 and j!=0:
            p.box(x,.234,lower*.5,r-l-.069,.031,lower-.066,"quad_blind")
            for n in range(9):
                p.box(l+(n+.5)*(r-l)/9,.204,lower*.5,.018,.022,lower-.104,"quad_pane5")
        elif j!=1 and 1-j==open_side:
            sign=1-j
            pivot=l+.041 if sign>0 else r-.041
            d=r-l-.086
            with p.at(pivot,.144,0,-sign*.71):
                p.box(sign*d*.5,.016,lower*.5,d-.048,.026,lower-.126,top)
                for side in (.03,d-.03):
                    p.box(sign*side,0,lower*.5,.055,.055,lower-.076,"quad_dark")
                for z in (.067,lower-.061):
                    p.box(sign*d*.5,.004,z,d,.059,.053,"quad_dark")
                p.box(sign*(d-.041),-.038,.603,.022,.033,.167,"quad_tin")
            p.box(pivot,.143,.46,.029,.131,.048,"quad_hinge")
        else:
            p.box(x,.221,lower*.5,r-l-.048,.024,lower-.047,mat)
            if j!=1:
                p.box(x,.133,.086,r-l-.058,.081,.041,"quad_dark")
            if tone==3 and j!=2:
                # A partly lowered blind behind the transom.
                p.box(x,.196,lower-.188,r-l-.112,.012,.319,"quad_blind")
                for i in range(5):
                    p.box(x,.186,lower-.067-.057*i,r-l-.116,.016,.013,"quad_tin")


def clad(p,x0,x1,z0,z1,seed=0,panel=True,depth=.396,*,face_width=None):
    if x1-x0<1.e-4 or z1-z0<1.e-4:return
    # Front tiles and backing are volumes. Mortar is revealed in each gap.
    if not panel:
        p.block(x0,x1,0.,depth,z0,z1,"quad_ash")
        return
    # The adjacent backing ends behind the 13 mm outer corner tile.
    # Stop it at its neighbour instead of exposing a dark end-grain band.
    i0=x0+.018 if x0<.0001 and face_width else x0
    i1=x1-.018 if face_width and x1>face_width-.0001 else x1
    p.block(i0,i1,.009,depth,z0,z1,"quad_grout")
    nx=max(1,round((x1-x0)/.687))
    nz=max(1,round((z1-z0)/.704))
    w=(x1-x0)/nx
    d=(z1-z0)/nz
    for i in range(nx):
        for j in range(nz):
            k=(seed+i*71+j*19+(i+23)*(j+13)*5)%31
            tone=3 if k<13 else k%6
            p.box(x0+(i+.5)*w,.006,z0+(j+.5)*d,w-.007,.012,d-.007,"quad_face"+str(tone))


def head(p,w,z,step):
    # Coping, lead flashing and the regular rear stiffeners. Return at
    # deck level on the inside face of the parapet.
    p.box(w*.5,.181,z-.025,w+.024,.443,.058,"quad_trim")
    p.box(w*.5,.404,z-.119,w-.01,.061,.139,"quad_tin")
    p.box(w*.5,.4,h.DECK+.192,w-.14,.096,.381,"quad_dry")
    n=round(w/step)
    for i in range(1,n):
        p.box(i*w/n,.471,(z+h.DECK)/2,.163,.281,z-h.DECK-.061,
              "quad_dark" if i%4==0 else "quad_grout")
    m=max(1,round(w/1.48))
    for i in range(1,m):
        p.box(i*w/m,.177,z+.004,.012,.444,.012,"quad_grout")


def layer(c,walls,name,xy,angle,length,bays,seed,inner=False):
    # Office windows are closed off as a deliberate first-pass limit.
    ztop=14.988 if inner else h.RIM
    z=h.SOFFIT
    with local(c,name) as body,body.at(*xy,0.,angle):
        for level,mid in enumerate(h.TOPS):
            bottom,top=mid-h.HEIGHT/2,mid+h.HEIGHT/2
            clad(body,0,length,z,bottom,seed+level,not inner,face_width=length)
            x=0.
            for i,(at,w) in enumerate(bays):
                a,b=at-w/2,at+w/2
                if a<x or b>length:raise ValueError((name,at,w,x))
                clad(body,x,a,bottom,top,seed+i+level,not inner,face_width=length)
                tone=(seed*79+i*41+level*863+i*i)%13
                shade=(1,0,3,1,2,1,0,3,4,1,2,2,1)[tone]
                tilt=((1 if i%2 else -1) if (i*7+level*29+seed)%10==2 and shade!=4 else 0)
                key=f"office{int(w*1000)}_{shade}_{('right','closed','left')[tilt+1]}"
                walls.repeat(body,key,(at,0.,bottom,0.),casement,w,h.HEIGHT,shade,tilt,detail=0)
                x=b
            clad(body,x,length,bottom,top,seed+level,not inner,face_width=length)
            z=top
        clad(body,0,length,z,ztop,1+seed,not inner,face_width=length)
        head(body,length,ztop,2.92 if inner else 3.565)


def ring():
    return [(0,h.LENGTH,0,h.SOUTH),(0,h.LENGTH,h.NORTH,h.SPAN),
            (0,h.WEST,h.SOUTH,h.NORTH),(h.EAST,h.LENGTH,h.SOUTH,h.NORTH)]


def envelope(c,walls):
    x,y=h.LENGTH,h.SPAN
    w,e,l,r=h.WEST,h.EAST,h.SOUTH,h.NORTH
    long=[(u,2.502) for u in h.longitudinal()]
    end=[(u,1.941 if i in (0,7) else 2.502) for i,u in enumerate(h.transverse())]
    layer(c,walls,"endE",(x,0.),pi/2,y,end,1)
    layer(c,walls,"endW",(0.,y),-pi/2,y,end,8)
    layer(c,walls,"wallS",(0.,0.),0.,x,long,4)
    layer(c,walls,"wallN",(x,y),pi,x,long,7)
    across=[((e-w)*.5+(j-5.)*h.PITCH,2.47) for j in range(11)]
    inside=[((r-l)*.5+(j-2.)*h.PITCH,2.449) for j in range(5)]
    layer(c,walls,"yardNorth",(w,r),0.,e-w,across,5,True)
    layer(c,walls,"yardSouth",(e,l),pi,e-w,across,9,True)
    layer(c,walls,"yardWest",(w,l),pi/2,r-l,inside,3,True)
    layer(c,walls,"yardEast",(e,r),-pi/2,r-l,inside,2,True)
    with local(c,"floorPlates") as p:
        for a,b,m,n in ring():
            p.block(a,b,m,n,h.SOFFIT,h.SOFFIT+.177,"quad_trim")
            for z in (4.136,8.037,12.668):
                # A plate behind each spandrel, clear of window recesses.
                p.block(a+.048,b-.046,m+.059,n-.058,z,z+.217,"quad_ash")
            barrier(c,a,b,m,n,h.SOFFIT,h.DECK)


def upper(c):
    from masonry import SchoolWalls
    from quad_title import vertical
    from quad_roof import build
    envelope(c,SchoolWalls(c,h.KEY))
    vertical(c)
    build(c)
