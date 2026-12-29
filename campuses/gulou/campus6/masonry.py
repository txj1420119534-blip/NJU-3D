"""Local wall systems. Positive out is towards the observer, wall plane at 0."""
from math import pi, cos, sin


def stairs(e,x,w,n,rise=.157,run=.335,out=0,landing=1.29,cheeks=False):
    z=n*rise
    def slab(pos,depth,h):
        e.box('granite',x,pos,(h-.678)*.5,w,depth,h+.542)
        e.box('lightstone',x,pos+.021,h-.036,w+.022,depth+.03,.072)
    slab(out+landing*.5,landing,z)
    for i in range(n-1):
        u=out+landing+(i+.5)*run
        slab(u,run,(n-i-1)*rise)
    if cheeks:
        for s in (-1,1):
            u=x+s*(w*.5+.204)
            e.box('granite',u,out+landing*.5,z*.5,.406,landing,z+.81)
            if n==1:continue
            e.rod('lightstone',(u,out+landing,z+.391),
                  (u,out+landing+(n-1)*run,rise+.391),.146,n=8)
            for i in range(n-1):
                e.box('granite',u,out+landing+run*(i+.5),.5*(z-i*rise)-.045,.385,run+.004,z-i*rise+.588)
    return z


def air(e,x,z,out=.17,w=1):
    # Mini split on brackets with grille, casing, fan and a pair of support arms.
    e.box('weather',x,out+.18,z,w,.438,.634)
    e.box('tin',x-.105*w,out+.407,z,w*.606,.021,.524)
    for i in range(6):
        e.box('plaster',x-.105*w,out+.426,z-.218+i*.088,w*.62,.04,.025)
    for s in (-1,1):
        e.box('rail',x+.341*w*s,out+.117,z-.343,.057,.651,.07)
    e.box('cobalt',x+.344*w,out+.408,z+.161,w*.181,.031,.088)


def openwork(e,x,z,w,h,d,rails=4):
    e.box('granite',x,d/2-.04,z-.093,w,d+.117,.187)
    for i in range(rails+1):
        e.box('steel',x+(i/rails-.5)*w,d-.068,z+.5*h,.048,.063,h)
    for q in (0,.212,1.):
        e.box('rail',x,d-.068,z+h*q,w+.111,.078,.061)
    for u in (-w/2,w/2):
        e.box('rail',x+u,d/2,z+h,.074,d,.071)


def fanlight(e,x,out,z,r,frame='porcelain',glass='pane',carve=False):
    # Rectangular masonry surrounds can reuse this semi-circular fanlight.
    arc=[e.pos(x+r*cos(pi*j/20),out+.076,z+r*sin(pi*j/20)) for j in range(21)]
    e.g.face(glass,arc)
    for rr,t in [(r,.174),(r*.765,.058)]:
        e.arch(frame,x,out+.094,z,rr,t,.212,18)
    for j in range(1,6):
        a=j*pi/6
        e.rod(frame,(x,out+.174,z),(x+cos(a)*r,out+.174,z+sin(a)*r),.022,n=5)
    e.box(frame,x,out+.168,z,2*r,.139,.08)
    if carve:
        for i in range(11):
            e.arch('limestone',x,out+.135,z,r+.174,.203,.196,3,start=i*pi/11+.007,angle=pi/11-.014)


def door(e,x,out,z,w,h,colour='shutter',double=True):
    e.box('pane',x,out+.057,z+h/2,w,.126,h)
    for i in range(5 if double else 3):
        u=x+(i/(4 if double else 2)-.5)*w
        e.box(colour,u,out+.184,z+h/2,.083,.153,h)
    e.box(colour,x,out+.183,z+h*.177,w,.166,.354*h)
    for q in (1,.824,.351):
        e.box(colour,x,out+.184,z+h*q,w,.156,.081)
    for side in (-1,1):
        u=x+side*.096
        e.rod('brass',(u,out+.294,z+.904),(u,out+.294,z+1.305),.024,n=7)
        for level in (.904,1.305):
            e.box('bronze',u,out+.233,z+level,.053,.136,.052)


def ridge(g,t,x,y,w,d,z,top,span,skin='slate',hip=.955,detail=True):
    """Tiled cap with either a hipped return or a straight gable."""
    long=w>d
    tw,td=(span,.081) if long else (.081,span)
    g.frustum(skin,x,y,z,w,d,top,tw,td)
    g.box('ridge',x,y,z-.074,w+.051,d+.048,.169)
    if long:
        t.rod('ridge',(x-span*.5-.189,y,top),(x+span*.5+.189,y,top),.139,n=9)
    else:
        t.rod('ridge',(x,y-span*.5-.189,top),(x,y+span*.5+.189,top),.139,n=9)
    for i in (-1,1):
        for j in (-1,1):
            t.rod('ridge',(x+i*w/2,y+j*d/2,z),(x+i*tw/2,y+j*td/2,top),.089,n=7)
    if detail:
        # Tile courses can be hidden independently in reduced-detail exports.
        n=max(6,round(min(w,d)*.5/.254))
        for j in range(1,n):
            u=j/n
            aw,ad=.5*(w+(tw-w)*u),.5*(d+(td-d)*u)
            h=z+(top-z)*u
            for s in (-1,1):
                t.rod('ridge',(x-aw,y+s*ad,h),(x+aw,y+s*ad,h),.026,n=4)
                if hip:
                    t.rod('ridge',(x+s*aw,y-ad,h),(x+s*aw,y+ad,h),.026,n=4)
