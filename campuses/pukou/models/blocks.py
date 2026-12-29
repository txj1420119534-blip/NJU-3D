"""Repeated bays with facade-relative coordinates, ground floors and roof caps."""
from math import pi,cos,sin,ceil
from random import Random
from details import stairs,glass_wall,handrail

# Small accents are carried in a separate part for lower-cost viewing.
def facade(part,trim,w,h,count,n,sill,style,seed,raised):
    rng=Random(seed)
    bay=w/n
    aw=min(3.23,bay*.7)
    setback=.046
    for k in range(count):
        center=h*k+sill+h*.266
        if style!="simple":
            part.wall(0,-.012,k*h+h-.16,w,.035,"smoke")
            if style in ("dorm","dorm_round"):
                part.box(0,-.09,k*h+h-.12,w+.2,.22,.2,"brick")
            if style in ("yuhui","school","office"):
                part.box(0,-.05,k*h+sill-.07,w,.14,.12,"stone")
        for j in range(n):
            a=(j+.5)*bay-w/2
            color="pane"+str(rng.choices((0,1,2,3,4),weights=(12,20,17,7,3))[0])
            if k==0 and j==n//2 and n>2 and not raised:
                part.wall(a,-.078,1.33,min(aw*1.15,bay-.15),2.66,"ink")
                part.wall(a,-.093,1.27,aw*.89,2.48,"reflect")
                trim.wall(a,-.12,1.25,.069,2.5,"metal")
                trim.wall(a,-.13,2.02,aw*.89,.067,"metal")
                if style!="simple":
                    part.box(a,-.72,2.79,aw+.7,1.5,.13,"metal")
                    trim.box(a,-.48,.096,aw+.75,1.0,.184,"stone")
                continue
            wh=h*(.45 if style=="dorm_round" else .5)
            ww=aw
            if style=="office":
                ww=bay*.55
            if style=="dorm":ww=bay*.54
            if style=="science":ww=bay*.75
            part.wall(a,-setback,center,ww+.105,wh+.082,"iron")
            part.wall(a,-setback-.019,center,ww-.014,wh-.055,color)
            if style=="simple":continue
            trim.wall(a,-.083,center+h*.099,ww,.048,"rail")
            trim.wall(a,-.086,center,.054,wh,"rail")
            if style in ("yuhui","school","office","science"):
                trim.wall(a,-.08,center+wh*.37,ww-.11,wh*.18,"pane3")
                trim.wall(a-.255*ww,-.084,center,.035,wh,"metal")
                trim.wall(a+.255*ww,-.084,center,.035,wh,"metal")
                if k and j%2==0:
                    trim.box(a+ww*.27,-.28,center-wh*.5-.33,.79,.48,.48,"stone")
                    trim.wall(a+ww*.27,-.53,center-wh*.5-.33,.6,.36,"slate")
            if style=="dorm_band":
                # 3-04_l shows flush bays, thin red bands and condensers,
                # not continuous projecting balconies facing the lobby.
                part.box(a,-.066,k*h+h-.127,bay,.168,.221,"rust")
                part.box(a,-.087,center-wh*.5-.083,ww+.23,.221,.122,"stone")
                for side in (-1,1):
                    trim.wall(a+side*ww*.241,-.099,center,.051,wh,"metal")
                trim.box(a+bay*.44,-.151,center-.323,.67,.337,.523,"metal")
                trim.wall(a+bay*.44,-.336,center-.323,.51,.417,"slate")
                trim.tube((a+bay*.44,-.346,center-.323),(a+bay*.44,-.38,center-.323),.188,"rail",8)
                if j%2:
                    trim.cyl(a-bay*.438,-.163,k*h,.042,h,"metal",6)
            if style=="dorm" and k and j%3==0:
                trim.wall(a+ww*.7,-.085,center-.52,.58,.43,"smoke")
            if style=="dorm_round":
                part.box(a,-.54,h*k+.074,bay+.065,1.12,.14,"brick")
                part.box(a,-1.07,h*k+.47,bay,.112,.74,"wall")
                trim.box(a,-1.07,h*k+.94,bay,.099,.1,"rail")
                trim.box(a+bay/2-.074,-.59,h*k+h/2,.14,1.1,h,"pearl")
        if style=="yuhui":
            trim.box(0,-.084,(k+1)*h-.55,w,.15,.095,"stone")
    if style in ("yuhui","office"):
        for j in range(0,n+1,2):
            trim.box((j-n/2)*bay,-.112,h*count/2,.27,.24,h*count,"pearl")
    if style=="school":
        for j in range(1,n):
            trim.box((j-n/2)*bay,-.054,h*count/2,.039,.12,h*count,"stone")


def wing(c,key,x,y,z,w,d,n,style="neutral",h=3.65,mat="wall",angle=0,
         lift=0,roof="flat",bay=4.25,sides=(0,1,2,3),foundation=True,supports=True,facades=None):
    """A wing may sit on real columns, allow two passages, or have a tiled roof."""
    body=c.part(key,"body")
    trim=c.part(key,"fittings",1)
    rng=Random(str((key,x,y,z,n)))
    height=h*n
    bottom=z+lift
    with body.at(x,y,z,angle),trim.at(x,y,z,angle):
        if lift and supports:
            for s in (-1,1):
                for j in range(max(2,round(w/7))+1):
                    u=(w-1.4)*(j/max(2,round(w/7))-.5);v=s*(d/2-.68)
                    body.box(u,v,lift/2-.22,.68,.72,lift+.44,"stone")
                    a,b,l=body.pos(u,v,0)
                    c.obstacle(key,a,b,.68,.72,l,lift,angle)
            body.box(0,0,lift-.18,w+.18,d+.18,.36,"stone")
        elif not lift and foundation:
            body.box(0,0,-1.11,w+.2,d+.2,2.36,"socle")
        body.box(0,0,lift+height/2,w,d,height,mat)
        body.box(0,0,lift+height+.18,w+.29,d+.29,.4,"clad" if mat=="wall" else mat)
        for s in sides:
            L,R=(w,d) if s%2==0 else (d,w)
            a=s*pi/2
            u,v=sin(a)*R*.5,-cos(a)*R*.5
            with body.at(u,v,lift,a),trim.at(u,v,lift,a):
                face=(facades or {}).get(s,style)
                facade(body,trim,L,h,n,max(2,round(L/bay)),.73 if h<3.6 else .86,face,rng.randrange(0,2**30),bool(lift))
        z0=height+lift+.39
        if roof in ("tile","dark"):
            pitch_roof(body,trim,0,0,z0,w+.91,d+.91,min(w,d)*.145,"terra" if roof=="tile" else "slate")
        else:
            body.box(0,0,z0,w-.38,d-.38,.125,"slate")
            for v in (-1,1):
                body.box(0,v*(d-.11)/2,z0+.23,w+.24,.2,.47,"stone")
                body.box(v*(w-.11)/2,0,z0+.23,.2,d+.27,.47,"stone")
            if w>19 and d>8:
                body.box(-.26*w,.07*d,z0+.91,5.1,4.8,1.83,"cool")
                body.box(-.26*w,.07*d,z0+1.86,5.44,5.08,.17,"stone")
                for j in range(min(5,int(w//15))):
                    trim.box(2+j*2.15,0,z0+.5,1.51,2.2,.93,"metal")
                    trim.cyl(2+j*2.15,0,z0+.96,.58,.13,"slate",10)
        if lift<2.15:c.obstacle(key,x,y,w,d,bottom,height,angle)


def pitch_roof(p,trim,x,y,z,w,d,h,mat):
    if d>w:
        with p.at(x,y,z,pi/2),trim.at(x,y,z,pi/2):pitch_roof(p,trim,0,0,0,d,w,h,mat)
        return
    ridge=w/2-min(d*.34,w*.26)
    a=(x-ridge,y,z+h);b=(x+ridge,y,z+h)
    k=[(x-w/2,y-d/2,z),(x+w/2,y-d/2,z),(x+w/2,y+d/2,z),(x-w/2,y+d/2,z)]
    p.add(k+[a,b],[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4),(3,2,1,0)],mat)
    p.tube(a,b,.126,"tile" if mat=="terra" else "dark",6)
    for j in range(4):
        trim.tube(k[j],b if j in (1,2) else a,.087,"tile" if mat=="terra" else "dark",5)
    for j in range(1,max(2,int(d*.48))):
        t=j/max(2,int(d*.48))
        for s in (-1,1):
            p.box(x,y+s*d*.5*(1-t),z+h*t+.011,w*(1-t)+2*ridge*t,.055,.051,"tile" if mat=="terra" else "dark")
