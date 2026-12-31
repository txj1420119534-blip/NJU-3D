"""Set-back glazing, metal casements and local returns of the service wings.

x follows the facade. The public side is -y. Split courses at the openings
so a window seen from a grazing angle still has a real reveal.
"""
from math import ceil
import refectory_east as g


def cladding(p,q,l,r,b,t,depth=.367,finish="load_cool",joints=True):
    if r-l<.0001 or t-b<.0001:return
    p.block(l,r,0.,depth,b,t,finish)
    if not joints:return
    n=ceil((r-l)/1.456)
    for i in range(1,n):
        q.box(l+(r-l)*i/n,.0,(b+t)*.5,.012,.011,t-b,"seam")
    k=round((t-b)/1.476)
    for j in range(1,k):
        q.box((l+r)*.5,-.001,b+(t-b)*j/k,r-l,.013,.012,"seam")


def sash(p,width,height,count,tone,metal="load_sash",bars=False):
    """One window in an opaque service area. Aim for the low, long
    lower lights and thin openable panes of the north return."""
    c=width/count
    f=width*.5
    h=height
    first=min(h*.505,1.208)
    last=h-.642 if h>2.04 else h*.737
    p.box(0.,.241,h*.5,width,.026,h,"load_shade")
    cap="chrome_edge" if height<1.6 else metal
    for j in range(count):
        x=-f+(j+.5)*c
        upper=("pane2","load_glass","load_glass","load_frost","pane3")[tone]
        lower=("pane1","pane2","pane1","load_glass","pane2")[(j+tone*2)%5]
        if tone==3 and j!=1:lower="load_frost"
        p.box(x,.192,h*.5,c-.021,.022,h-.041,upper)
        if height>1.75:
            p.box(x,.167,first*.5,c-.035,.023,first-.034,lower)
            if j>0 and j%2==1:
                p.box(x-c*.5,.095,h*.53,.076,.128,h*.936,metal)
            if j%4==tone%4 and tone!=3:
                # Partial blind recessed behind the upper glazing bar.
                p.box(x,.154,h-.296,c-.04,.026,.551,"load_strip" if tone else "dove")
                for i in range(1,4):p.box(x,.135,h-.121*i,c-.069,.013,.009,"seam")
    for j in range(count+1):
        x=-f+.021+(width-.042)*j/count
        if j in (0,count) or j%2==0 or height<1.7:
            p.box(x,.126,h*.5,.063,.107,h,metal)
        else:
            p.box(x,.122,first*.5,.045,.096,first+.042,metal)
    for z in ([.024,first,last,h-.027] if height>1.75 else [.029,h-.027]):
        p.box(0.,.113,z,width,.108,.062,cap)
    p.box(0.,.041,-.006,width+.024,.219,.057,"stone")
    if bars:
        for j in range(1,ceil(width/.133)):
            p.box(-f+width*j/ceil(width/.133),-.073,.611,.02,.025,1.158,"metal")
        for z in (.074,.603,1.194):
            p.box(0.,-.087,z,width+.036,.059,.042,"chrome")


def pane(walls,p,l,r,b,t,n,seed,guard=False):
    width,height=r-l,t-b
    kind=int(seed%5)
    key=f"bay{round(width*1000)}x{round(height*1000)}_{n}_{kind}_{int(guard)}"
    walls.repeat(p,key,((l+r)*.5,0.,b,0.),sash,width,height,n,kind,"load_sash",guard,detail=0)


def door(p,q,l,r,b,t,dark=False):
    w=r-l
    a=.5*(r+l)
    jamb=b+min(2.269,t-b-.218)
    # Closed pair with a high transom. The dark plate is an interior
    # shadow and is behind, never in front of, the glass leaves.
    p.block(l,r,.211,.312,b-.04,t,"ink")
    for i in (-1,1):
        p.box(a+i*w*.25,.159,(b+jamb)/2,w*.5-.026,.036,jamb-b-.032,
              "pane0" if dark else "load_glass")
        p.box(a+i*w*.5,.082,(b+t)/2,.072,.156,t-b,"load_sash")
        q.box(a+i*.022,.101,(b+jamb)/2,.034,.081,jamb-b,"load_sash")
        x=a+i*.126
        q.cyl(x,-.067,b+.692,.018,.875,"brushed",8)
        for h in (.774,1.493):
            q.tube((x,-.068,b+h),(x,.161,b+h),.016,"chrome",8)
        q.box(a+i*w*.25,.105,b+.137,w*.5-.06,.044,.212,"gunmetal")
    p.box(a,.173,(jamb+t)/2,w-.042,.037,t-jamb-.046,"pane1" if dark else "bay_glass")
    for z in (b+.024,jamb,t-.039):
        p.box(a,.092,z,w,.132,.071,"load_sash")
    if t-jamb>1.18:
        q.box(a,.107,jamb+.716,w,.124,.062,"load_sash")
    q.box(a,.037,b-.014,w+.017,.238,.039,"granite")


def windows(p,q,walls,l,r,spans,z,t,lo,hi,*,guard=False,seed=0,finish="load_cool"):
    snap=l
    cladding(p,q,l,r,lo,z,finish=finish)
    for j,(a,b,n) in enumerate(spans):
        if a<snap-.00001 or b>r+.00001 or b<=a:raise ValueError((l,snap,a,b,r))
        cladding(p,q,snap,a,z,t,finish=finish)
        pane(walls,p,a,b,z,t,n,j+seed,guard)
        snap=b
    cladding(p,q,snap,r,z,t,finish=finish)
    cladding(p,q,l,r,t,hi,finish=finish)


def panels(p,q,walls,l,r,bays,start,stop,low,top,seed=0,guard=False):
    levels=g.LEVELS[start:stop]
    for j,((z,t),a,b) in enumerate(zip(levels,[low]+[y for _,y in levels[:-1]],
                                            [y for _,y in levels[:-1]]+[top])):
        windows(p,q,walls,l,r,bays,z,t,a,b,seed=seed+j*2,guard=guard and not j)
