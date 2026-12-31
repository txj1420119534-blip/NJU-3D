"""North-facing screen opposite the south gate. See notes/frontage.md.

One OSM outline retains its coordinates. The nearer roof line is a
separate, removable estimate from the two gate panoramas.
"""
from math import cos,sin,tau
from random import Random
from arbor import spray
from avenue_plants import cedar

KEY="southScreen"
MAPPED=188233985
FENCE=-469.876
WEST=-100.08
EAST=46.32


def replace(x,y):
    # Inferred peripheral copses previously overlapped the new facade.
    return WEST-3.<x<EAST+3. and -500.5<y<-469.


def rail(c,s):
    # The palisade can be seen through the foliage. Keep all pickets
    # independent of the roof and trees, aligned to the actual road grade.
    p=c.part(KEY,"pickets")
    p.box(-1.2,0,1.182,.097,.101,2.51,"iron")
    p.box(-1.2,0,2.452,.142,.143,.064,"rail")
    for z in (.386,2.063):
        p.box(0,0,z,2.41,.069,.067,"iron")
    for i in range(1,16):
        p.box(-1.2+i*.15,.012,1.287,.029,.034,2.108,"iron")
    q=c.part(KEY,"foundation")
    for i in range(61):
        x=WEST+(i+.5)*2.4
        z=s.z(x,FENCE)
        c.instance(p,x,FENCE,z,0.,1.)
        q.box(x,FENCE,z-.013,2.402,.37,.57,"concrete")
    q.box(EAST,FENCE,s.z(EAST,FENCE)+1.182,.097,.101,2.51,"iron")
    c.obstacle(KEY,(WEST+EAST)/2,FENCE,EAST-WEST+.1,.36,-4.67,2.79)


def mass(p,r):
    """Small upright tree with a dense, clipped canopy."""
    tip=(r.uniform(-.21,.27),r.uniform(-.26,.13),3.726)
    p.tube((0.,0.,-.32),tip,.118,"bark",8,end=.079)
    # Closed dark core with jointed leaf sprays and an open lower story.
    p.oval(*tip[:2],4.338,2.12,1.516,1.341,"leaf2_0",12,7,r,.158)
    for i in range(8):
        angle=i*tau/8.+r.uniform(-.393,.251)
        dx,dy=cos(angle),sin(angle)
        tip2=(tip[0]+dx*r.uniform(.883,1.384),tip[1]+dy*r.uniform(.681,1.303),
              r.uniform(3.862,4.772))
        p.tube((0.,0.,r.uniform(1.497,2.59)),tip2,.052,"bark",6,end=.023)
        p.oval(*tip2,1.142,.886,1.248,"leaf2_"+str(r.randrange(2)),8,5,r,.219)
        for j in range(23):
            a=angle+r.uniform(-1.068,1.165)
            tilt=r.uniform(-1.12,1.576)
            u,v,w=tip2
            q=(u+1.147*cos(tilt)*cos(a),v+.89*cos(tilt)*sin(a),w+1.247*sin(tilt))
            spray(p,r,q,a,2 if tilt>.29 else 1,2,.291)


def lower(p,r,shade):
    """Understorey behind the pale trunks, not a solid opaque screen."""
    p.oval(.01,0.,1.237,2.774,1.247,1.74,"leaf2_0",11,5,r,.172)
    for i in range(-2,3):
        x=i*.837
        y=r.uniform(.152,.43)
        h=r.uniform(1.428,2.319)
        p.tube((.173*x,0.,-.24),(x,y,h),.076,"bark",6,end=.032)
        p.oval(x,y,h,1.14,.988,1.544,f"leaf{shade}_0",8,5,r,.194)
        for j in range(21):
            a=.071+(j*2.3996)%2.89
            b=r.uniform(-1.114,1.362)
            tip=(x+1.13*cos(a)*cos(b),y+sin(a)*cos(b),h+1.42*sin(b))
            spray(p,r,tip,a,1 if b>.39 else 0,shade,.233)


def inside(c,s):
    r=Random(604262)
    forms=[]
    for i in range(3):
        p=c.part(KEY,"brush"+str(i))
        lower(p,r,(0,2,0)[i])
        forms.append(p)
    for i in range(34):
        x=WEST+2.048+4.292*i+r.uniform(-.316,.312)
        y=-474.653+r.uniform(-.533,.373)
        c.instance(forms[i%3],x,y,s.z(x,y),r.uniform(-.253,.364),r.uniform(.938,1.179))
    for i in range(26):
        x=WEST+2.11+i*5.643
        y=-471.676+r.uniform(-.237,.272)
        c.instance(forms[(i+1)%3],x,y,s.z(x,y),r.uniform(-.186,.176),r.uniform(.362,.615))


def belt(c,s):
    r=Random(462276)
    forms=[]
    for i in range(3):
        p=c.part(KEY,"clipped"+str(i))
        mass(p,r)
        forms.append(p)
    for i in range(45):
        x=WEST+1.71+i*3.239
        y=-472.651+r.uniform(-.28,.29)
        k=r.uniform(.963,1.157) if x<24. else r.uniform(.836,.97)
        c.instance(forms[i%3],x,y,s.z(x,y),r.uniform(-.38,.35)+(i%2)*tau/2,k)
    p=c.part(KEY,"cedar")
    cedar(p,81)
    for x,y,w,k in ((-1.32,-475.24,1.21,1.017),(-38.911,-475.57,3.42,1.113)):
        c.instance(p,x,y,s.z(x,y),w,k)


def windows(p,x0,x1,y,z0,z1,n):
    pitch=(x1-x0)/n
    for i in range(n):
        x=x0+(i+.5)*pitch
        p.box(x,y+.023,(z0+z1)/2,pitch-.033,.061,z1-z0,"pane1" if i%7==3 else "pane0")
        p.box(x-pitch*.5,y+.036,(z0+z1)/2,.064,.085,z1-z0+.065,"chrome")
    for z in (z0,z1):
        p.box((x0+x1)*.5,y+.044,z,x1-x0+.066,.116,.076,"metal")


def sheet(p,x0,x1,y0,y1,b0,b1,h0,h1,mat):
    a=[(x0,y0,b0),(x1,y0,b1),(x1,y1,b1),(x0,y1,b0)]
    b=[(x0,y0,h0),(x1,y0,h1),(x1,y1,h1),(x0,y1,h0)]
    p.add(a+b,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
               (2,3,7,6),(3,0,4,7)],mat)


def roof(c,s):
    # Retain the OSM footprint on its own object. The observed lower
    # roof closes the gap to that outline. Depth and rear are schematic.
    from district import context
    shape=next(g for w,_,g in context() if w==MAPPED)
    outline=c.part(KEY,"mapped")
    lo=min(s.z(x,y) for x,y in shape.exterior.coords)-1.37
    outline.prism(shape,lo,5.67,"grid")
    outline.prism(shape,5.67,5.96,"clad")
    # The low eastern fascia slopes down to the corner in both views.
    e=c.part(KEY,"east")
    sheet(e,-1.531,21.613,-498.38,-484.391,-5.51,-5.51,6.991,5.594,"pale")
    sheet(e,-1.533,24.931,-498.351,-483.821,4.953,4.193,7.033,5.698,"wall")
    sheet(e,-1.547,25.037,-498.519,-483.684,7.01,5.67,7.162,5.814,"metal")
    windows(e,-1.456,18.984,-484.391,3.312,4.367,21)
    for i in range(100):
        x=-1.34+i*.262
        z=4.953-(x+1.533)*.0287
        h=7.033-(x+1.533)*.05045
        e.box(x,-483.811,(z+h)*.5,.033,.046,h-z,"metal")
    # A second, taller strip of glazing is visible through the branches.
    f=c.part(KEY,"clerestory")
    f.block(-100.08,-1.509,-499.117,-484.063,-5.49,9.439,"pale")
    f.block(-100.406,-1.266,-499.185,-483.525,9.242,10.022,"wall")
    f.block(-100.548,-1.104,-499.321,-483.425,9.997,10.137,"metal")
    windows(f,-98.878,-2.019,-484.063,7.471,8.788,96)
    for j in range(1,12):
        x=-1.948-j*8.036
        f.box(x,-483.961,3.17,.259,.398,12.41,"clad")
    f.box(-63.408,-483.616,5.308,49.85,1.245,.288,"metal")
    f.box(-63.406,-483.879,2.73,48.273,.539,4.92,"clad")
    f.cyl(-34.09,-482.382,-4.68,1.457,13.927,"clad",28)
    f.cyl(-34.09,-482.382,9.122,1.54,.202,"metal",28)


def build(c,s):
    c.group(KEY,"学府路南侧 · 视线背景","context","OSM w188233985 · VR 1-01, 1-12",
            (-16.,-479.),"Front estimate. Rear and unseen depth schematic")
    rail(c,s)
    inside(c,s)
    belt(c,s)
    roof(c,s)
