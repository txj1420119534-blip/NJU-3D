"""West stand. Clipped longitudinal units and a two-level central platform."""
from math import radians,hypot

from north_entrance import plank
import fields as f
import inlet as q
import press as r


def base(a,b,d,e,g,z,h):
    return [r.xy(e,a,z),r.xy(d,a,z),r.xy(d,b,h),r.xy(g,b,h)]


def surfaces(p,d):
    # Height field written as discrete solid steps. The lower half of
    # each joint is buried. Sheet joints and noses never replace a rise.
    for a,b,D,e,g,z,h,k in r.strips():
        top=base(a,b,D,e,g,z,h)
        bottom=[(x,y,-1.564) for x,y,_ in top]
        toe=abs(D)<.001
        tone=dict(seat="tar",front="cinder",aisle="slate",porch="stair",
                  foot="runoff",outer="stair",room="sandstone",
                  podium="terrace_tan").get(k,"concrete")
        side="wall" if k in ("front","room","return","podium") else "aggregate"
        if k=="seat":side="deck_seam"
        if k in ("outer","porch","aisle"):side="concrete"
        p.panel(bottom[::-1],"foundation")
        p.panel(top,tone)
        for i in range(4):
            j=(i+1)%4
            p.panel([bottom[i],bottom[j],top[j],top[i]],side)
        if k in ("seat","aisle","porch"):
            delta=.041 if k!="seat" else .073
            m="aggregate" if k=="seat" else "paint"
            d.panel(base(a,b,D,D+delta,D+delta,z+.0036,h+.0036),m)
            if k=="seat":
                # Pale, worn-out margins around the slabs with deep joints.
                n=max(1,round((b-a)/3.67))
                for j in range(1,n):
                    t=j/n
                    y=a+(b-a)*t
                    x=D+.026
                    z0=z+(h-z)*t
                    w=e+(g-e)*t-x-.039
                    d.top(r.toe(y)-x-w/2,y,z0+.0058,w,.018,"iron")
        if k=="outer":
            y=(a+.023 if abs(a-r.Y)<abs(b-r.Y) else b-.023)
            d.top(r.toe(y)-(D+e)/2,y,z+.0035,e-D-.012,.039,"pale")
        if toe and k=="front":
            # Continuous white retaining wall, dark coping and lower damp band.
            m=r.xy(-.018,a,0.)
            n=r.xy(-.018,b,0.)
            plank(d,m,n,r.DECK-.148,r.DECK+.079,.123,"stone")
            plank(d,m,n,f.Z-.058,f.Z+.157,.064,"seam")
            for j in range(1,round((b-a)/1.857)):
                y=a+(b-a)*j/round((b-a)/1.857)
                d.box(r.toe(y)+.006,y,.314,.022,.018,1.486,"cool")


def reserve(c):
    angle=radians(f.AZ)
    def edge(a,b,D,w,z=f.Z,h=4.68):
        y=(a+b)*.5
        x=r.toe(y)-D
        c.obstacle(r.KEY,x,y,w,hypot(b-a,r.toe(a)-r.toe(b)),z,h,angle)
    for lo,hi,side,mids in r.limits():
        # Treat the seat fronts as high risers. Each transverse aisle
        # remains open all the way from the promenade to the front.
        low=lo+(r.OUTSIDE+r.RUNG*r.TREAD if side==1 else 0.)
        high=hi-(r.OUTSIDE+r.RUNG*r.TREAD if side==-1 else 0.)
        edge(low,high,.038,.065,h=2.42)
        ends=[lo,*[t+r.WID/2 for t in mids]]
        starts=[*[t-r.WID/2 for t in mids],hi]
        for a,b in zip(ends,starts):
            # The top row lies flush with the walk. Continue the block
            # only up to the face of its riser, also at the two returns.
            start_deck=low+(r.LANDING if side==1 else 0.)
            end_deck=high-(r.LANDING if side==-1 else 0.)
            cuts=[a,*[v for v in (start_deck,end_deck) if a<v<b],b]
            for start,end in zip(cuts,cuts[1:]):
                lip=r.VERGE if start_deck<.5*(start+end)<end_deck else r.END_LIP
                rear=r.DEPTH-(r.DEPTH-lip)/r.ROWS
                edge(start,end,(lip+rear)/2,rear-lip)
    edge(r.Y-r.LAND,r.Y+r.LAND,r.OUT+.024,.073,h=2.862)


def build(c,s):
    key=c.group(r.KEY,"西看台 · 田径场主席台","bld",
                "VR 3-05_d,f · 3-11_r · 3-12_f",(r.X,r.Y),
                "Three views. Rear openings, stairs and room use estimated levels.")
    surfaces(c.part(key,"levels"),c.part(key,"joints",1))
    reserve(c)
    import west_press
    west_press.build(c,s)
    import stand_trim
    stand_trim.build(c)
