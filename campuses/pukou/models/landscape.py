"""Deterministic plant nurseries. Coordinates never sampled on lanes or in buildings."""
from collections import defaultdict
from math import cos,sin,tau,pi,hypot,floor
from random import Random
from shapely import STRtree, prepare
from shapely.geometry import Point,LineString,box
from shapely.affinity import rotate

from arbor import canopy,topiary


def distant(p,r,shade,tall):
    h=r.uniform(3.04,4.13)
    radial=r.uniform(2.21,2.84)
    if tall:radial*=.61;h+=.95
    p.frustum(0,0,-.32,.27,.212,1.56,"bark",8)
    p.frustum(0,0,1.24,.214,.141,h-1.14,"bark",8)
    p.tube((0,0,h-.09),(.12,.09,h+2.6),.157,"bark",7,end=.046)
    branches=7
    for i in range(branches):
        a=i*2.399+r.uniform(-.42,.42)
        u,v=cos(a),sin(a);t=i/(branches-1)
        x=radial*u*(1-t*.68)*r.uniform(.79,1.18)
        y=radial*v*(1-t*.68)*r.uniform(.86,1.12)
        z=h+1.23+t*(4 if tall else 3.09)+r.uniform(-.3,.41)
        attach=h-.83+2.18*t
        p.tube((0,0,attach),(.74*x,.74*y,z-.55),.119,"bark",6,end=.059)
        p.tube((.72*x,.72*y,z-.59),(1.02*x,y,z+.03),.062,"bark",5,end=.028)
        width=1.25+(.42 if not tall else 0)+r.uniform(-.25,.18)
        color=f"leaf{shade}_{r.randint(1,2) if t<.58 else r.randint(2,3)}"
        p.oval(x,y,z,width*1.08,width,1.87 if tall else 1.46,color,6,3,r,.61)


def broadleaf(p,r,shade,tall,close,street=False):
    if not close:return distant(p,r,shade,tall)
    # The same tree is seen from the gate, across the lawn, and from
    # immediately underneath. Build a leaning bole and forked scaffold.
    def shift(o,d,t):
        return tuple(x+u*t for x,u in zip(o,d))
    def mix(a,b,t):
        return tuple(u+t*(v-u) for u,v in zip(a,b))
    h=r.uniform(2.78,3.9)+(.95 if tall else 0)
    crown=r.uniform(2.35,3.18)*(.63 if tall else 1)
    k=r.uniform(.182,.254)
    if street:
        h+=1.049
        k*=.791
        crown*=.849
    origin=(0,0,-.34)
    fork=(r.uniform(-.33,.24),r.uniform(-.18,.27),h)
    top=(r.uniform(-.74,.74),r.uniform(-.74,.74),h+(4.4 if tall else 3.5))
    wash=mix(origin,fork,r.uniform(1.37,1.71)/(h+.34))
    if street:
        from arbor import bole
        bole(p,wash,k)
    else:p.tube(origin,wash,k*1.42,'whitewash',10,end=k)
    p.tube(wash,fork,k,'bark',10,end=k*.81)
    p.tube(fork,top,k*.82,'bark',8,end=.037)
    for j in range(0 if street else 6):
        a=j*tau/6
        p.tube(mix(origin,wash,.49),(.59*sin(a),.59*cos(a),-.13),.109,'whitewash',5,end=.032)
    # The understorey needs to transmit light between limbs. Narrow inner
    # tufts and stagger fork heights, keeping the main crown just above users.
    for i in range(9):
        t=i/8
        a=i*2.399+r.uniform(-.49,.36)
        reach=crown*r.uniform(.79,1.21)*(1-.57*t)
        start=mix(fork,top,-.147+t*.85)
        bend=(fork[0]+cos(a-.18)*reach*.51,fork[1]+sin(a-.18)*reach*.51,start[2]+r.uniform(.35,.89))
        head=(fork[0]+cos(a)*reach,fork[1]+sin(a)*reach,start[2]+r.uniform(1.37,1.99))
        p.tube(start,bend,k*(.544-.193*t),"bark",6,end=.072)
        p.tube(bend,head,.075,"bark",6,end=.039)
        shade0=r.randint(1,2) if i<4 else r.randint(2,3)
        p.oval(*head,1.04,1.13,1.53 if tall else 1.01,f"leaf{shade}_{shade0}",6,4,r,.81)
        for j in range(6):
            b=a+(j-2.5)*1.031+r.uniform(-.41,.41)
            w=r.uniform(.92,1.44)*(.68 if tall else 1.)
            offset=(cos(b)*w,sin(b)*w,r.uniform(-.8,1.32))
            tip=shift(head,offset,1.)
            side=int(min(4,max(0,r.uniform(.36,2.37)+1.35*t+offset[2])))
            if j%2==0:p.tube(mix(bend,head,.74),tip,.039,"bark",4,end=.014)
            p.oval(*tip,r.uniform(.52,.83),r.uniform(.47,.76),r.uniform(.44,.79),f"leaf{shade}_{side}",5,3,r,.89)
            # Leaf sprays radiate out past the hull and bend down under
            # their own weight. Each folded blade has its own orientation.
            for rj in range(11):
                az=b+2.399*rj
                base=shift(tip,(cos(az),sin(az),r.uniform(-1.24,1.42)),r.uniform(.34,.72))
                for k0 in range(4):
                    th=az+(k0-1.5)*1.05+r.uniform(-.33,.32)
                    axis=(cos(th),sin(th),r.uniform(-.92,.48))
                    normal=(-sin(th),cos(th),r.uniform(-.56,.51))
                    span=r.uniform(.17,.405)
                    mid=shift(shift(base,axis,span*.42),(0,0,1),span*.16)
                    leaf=f"leaf{shade}_{max(0,min(4,side+r.choice((-1,0,0,1))))}"
                    p.panel([base,shift(mid,normal,-span*.42),shift(base,axis,span),shift(mid,normal,span*.33)],leaf)


def willow(p,r):
    p.tube((0,0,-.31),(.29,.51,3.81),.28,"bark",9,end=.17)
    for j in range(9):
        a=tau*j/9;u,v=sin(a),cos(a);z=r.uniform(4.51,6.86)
        p.tube((.21,.39,2.83),(2.64*u,2.64*v,z),.145,"bark",6,end=.041)
        p.oval(1.85*u,1.85*v,z,1.92,1.68,1.19,"leaf1_3",7,4,r,.57)
        for k in range(5):
            b=a+(k-2)*.14;w=r.uniform(2.51,3.65)
            x=w*sin(b);y=w*cos(b)
            h=r.uniform(2.53,4.16)
            p.oval(x,y,z-h*.33,.31,.35,h*.71,r.choice(["leaf1_2","leaf1_3","leaf4_2"]),5,4,r,.63)
            p.tube((2.54*u,2.54*v,z),(x,y,z-h),.051,"leaf4_2",4,end=.023)


def hedge(p,r,shade):
    for i in range(8):
        a=i*2.4;w=r.uniform(.43,.79)
        col=shade if i%2==0 else ("leaf0_2" if shade=="hedge" else "leaf4_2")
        p.oval(w*cos(a),w*sin(a),r.uniform(.36,.66),.76,.76,.53,col,7,3,r,.32)
    p.oval(0,0,.85,.92,.93,.54,shade,8,4,r,.31)


def palm(p,r,extension=0.):
    """Ringed trunk, arched petioles, individually pleated fan segments."""
    p.frustum(0,0,-.15,.226,.133,2.57+extension,"bark",11)
    rings=23+round(extension/.105)
    for j in range(rings):
        radius=.221-j*.0039*23/rings
        p.frustum(0,0,.105*j,radius+.022,radius-.009,.067,
                  "wood" if j%3 else "timber",10,.3*j)
    for i in range(14):
        with p.at(z=extension,yaw=i*2.399):
            tip=(.26+r.random()*.11,.04,1.51+r.random()*.5)
            p.panel([(.05,-.092,2.28),tip,(.15,.104,2.29)],"leaf5_1" if i%3 else "bark")
    for i in range(35):
        t=i/34
        a=i*2.399+r.uniform(-.23,.23)
        angle=-.56+1.99*t+r.uniform(-.12,.16)
        length=r.uniform(.68,1.06)
        span=r.uniform(.75,1.04)
        with p.at(z=extension,yaw=a):
            root=(0,0,2.147+.36*t)
            x=length*cos(angle)
            z=root[2]+length*sin(angle)
            middle=(x*.53,0,(root[2]+z)*.5+.103)
            pivot=(x,0,z)
            color="leaf0_1" if t<.29 else "leaf1_2"
            p.tube(root,middle,.041,color,5,end=.026)
            p.tube(middle,pivot,.027,"leaf1_2",5,end=.017)
            # A scalloped, folded fan. The older outer segments hang down.
            def point(rad,theta,fold=0):
                u=span*rad*cos(theta)
                sag=(.11+.45*(1-t))*rad**2.25
                return (x+cos(angle)*u,span*rad*sin(theta),z+sin(angle)*u+fold-sag)
            n=20
            spread=r.uniform(.97,1.27)
            for j in range(n):
                theta=spread*((2*j+1)/n-1.)
                left=point(.69,theta-spread/n)
                right=point(.69,theta+spread/n)
                rib=point(.68,theta,.055)
                tip=point(r.uniform(.96,1.13),theta)
                tone=f"leaf{1 if i%4 else 0}_{min(4,int(1.3+t*1.94+r.random()))}"
                p.add([pivot,left,rib,right,tip],
                      [(0,1,2),(0,2,3),(1,4,2),(2,4,3)],tone)


def bamboo(p,r):
    # Culm spacing, contrasting nodes and open tips are visible in VR 2-11.
    # Keep the clumps reusable at both the hillside and the art garden.
    for j in range(7):
        x=r.uniform(-1.27,1.21);y=r.uniform(-1.31,1.26);h=r.uniform(6.83,10.59)
        b=(x+r.uniform(-1.01,1.08),y+r.uniform(-1.16,1.054),h)
        radius=r.uniform(.031,.055)
        tint=r.choice(("culm","culm","bamboo","culm_dark"))
        p.tube((x,y,-.52),b,radius,tint,6,end=.014)
        def axis(t):return (x*(1-t)+b[0]*t,y*(1-t)+b[1]*t,-.52+t*(h+.52))
        # Short ring segments soften the highlights up the lower stems.
        for i in range(1,14):
            t=(.444*i+.103)/(h+.52)
            p.tube(axis(t),axis(t+.00267),radius*(1-t)+.014*t+.006,"joint_culm",6)
        for i in range(10):
            t=.485+i*.049
            a=axis(t)
            az=i*2.399+j*.816
            u,v=cos(az),sin(az)
            reach=r.uniform(.89,1.447)
            l=(a[0]+reach*u,a[1]+reach*v,a[2]+.477)
            p.tube(a,l,.022,tint,4,end=.008)
            # Five alternating sprays, each divided into separate blades.
            for k in range(5):
                f=k*.156+.368
                dx,dy=(u*.19-v*.349*(-1)**k,v*.19+u*.349*(-1)**k)
                base=(a[0]+f*reach*u,a[1]+f*reach*v,a[2]+f*.477)
                tip=(base[0]+dx,base[1]+dy,base[2]+r.uniform(.113,.295))
                p.tube(base,tip,.009,tint,3,end=.003)
                shade=r.choice(("leaf1_2","leaf0_2","leaf4_3","leaf1_3","leaf4_2","leaf1_4"))
                for m in range(5):
                    th=az+(m-2)*.692-r.uniform(-.29,.254)
                    a0=cos(th)*.296;b0=sin(th)*.296
                    u0,v0,z=tip
                    p.panel([(u0,v0,z),(u0+a0*.458+b0*.093,v0+b0*.458-a0*.093,z+.057),
                             (u0+a0,v0+b0,z-r.uniform(-.032,.242)),
                             (u0+a0*.462-b0*.113,v0+b0*.462+a0*.113,z+.03)],shade)


def lotus(p,r):
    for j in range(12):
        x=r.uniform(-1.29,1.29);y=r.uniform(-1.29,1.29);z=r.uniform(.16,.62)
        p.cyl(x,y,-.21,.012,z+.2,"lily",4)
        p.oval(x,y,z,.187,.195,.052,r.choice(["lily","leaf1_3","leaf1_2"]),7,3,r,.36)
        if j%5==0:
            p.cyl(x,y,z,.011,.17,"bamboo",4)
            p.frustum(x,y,z+.13,.052,.097,.139,"rose" if j else "white",6)
            p.cyl(x,y,z+.267,.036,.033,"lemon",6)


class Nursery:
    def __init__(self,c,s):
        self.c=c;self.s=s
        self.r=Random(577304)
        self.cells=defaultdict(list)
        self.counts=defaultdict(int)
        self.grove=c.group("grove","校园乔木","veg","VR 1-07 / 1-08 / 3-11",(-270,-20),"estimated planting")
        self.garden=c.group("garden","绿篱与水生植物","veg","明湖全景 · 会堂实景",(-90,-68),"estimated planting")
        self.bamboo=c.group("bamboo","竹山林道","veg","VR 2-11 / 2-12",(-535,0),"estimated planting")
        self.back=c.group("copse","远景林带","context","visual background only",(-304,0),"context")
        self.tree_names=[]
        # Some walkable courtyards are deliberately tree free. Grounds of the
        # hall and library have walls in separate groups, so block their interior too.
        for a in [(8,39,61,102),(-186,20,106,75),(-84,-273,30,46),(-130,-272,8,42),
                  (-128,-272,61,6),(-69,-92,61,53),(34,-255,42,42),(63,-251,64,23),
                  (4,-281,57,63),(-181,-34,79,23),(-418,165,29,32),(-316,-167,38,27),
                  (-642,-146,32,54),(-655,-65,27,21),(-393,190,46,53),(-298,305,120,14),
                  (-275,-352,87,46),(-118,93,59,51),(-654,-398,56,32)]:
            s.free(*a)
        # Preserve the original random stream outside the clinic. Use the
        # old mask here only for sampling. siting.place applies the actual
        # clinic court and the fitted approach after all candidates exist.
        if "clinic" in c.groups:
            s.free(-632,87,23,32)
            for q in ((-598,93,42,14),(-611,75,14,23),(-597,65,38,11)):
                s.free(*q,margin=2.95)
        if "diningOld" in c.groups:
            s.free(-448,-124,39,24,margin=2.95)
            s.free(-444,-151,34,35,margin=2.95)
        if "humanities" in c.groups:
            for q in ((-110,-91,16.8,37.2),(-39.5,-91,16.8,37.2),(-75,-75,53.1,10.45),
                      (-75,-109,53.1,10.5),(-75,-116,16,5.65)):
                s.free(*q,margin=2.95)
        for k,x,y,w,d,z,h,a in c.barriers:
            if k in ("humanities","south","star","clinic","clinicGreen","bath","bathRow","bathShade",
                     "sevenRise","sevenTrees","diningOld","yunAvenue",
                     "yunPoles","yunSaloon","woodSteps","hallGrove"):continue
            s.free(x,y,w,d,a,margin=2.95)
        self.exclusion=STRtree(s.reserve)
        self.site=s.boundary.buffer(-1.6)
        prepare(self.site)

    def asset(self,group,part,fn,*args):
        # Lazily build only prototypes that are actually placed in this run.
        p=self.c.part(group,part)
        if not p.vertices:fn(p,Random("PK/"+part),*args)
        return p

    def use(self,p,x,y,z,scale=1,yaw=None):
        self.c.instance(p,round(x,3),round(y,3),round(float(z),4),
                        round(yaw if yaw is not None else self.r.random()*tau,5),round(scale,4))
        self.counts[p.group]+=1

    def permitted(self,x,y,radius):
        pt=Point(x,y)
        if not self.site.contains(pt):return False
        if len(self.exclusion.query(pt,predicate="intersects")):return False
        i=floor(x/6);j=floor(y/6)
        for a in (-2,-1,0,1,2):
            for b in (-2,-1,0,1,2):
                for u,v,r in self.cells.get((i+a,j+b),[]):
                    if hypot(u-x,v-y)<(radius+r)*.5:return False
        return True

    def tree(self,x,y,scale=1,palette=None,close=False,tall=False,anchor=False,radius=5.5,off=False,
             rounded=False):
        if not anchor and not self.permitted(x,y,radius):return
        r=self.r
        palette=palette if palette is not None else r.choices((0,1,2,3,4,5,6),(32,28,21,4,12,2,1))[0]
        token=f"{'platanus' if close else 'tree'}_{palette}_{int(tall)}_{r.randrange(2 if palette<3 else 1)}"
        if rounded:
            p=self.asset(self.grove,f"round_{palette}_0_0",canopy,palette)
        else:
            p=self.asset(self.back if off else self.grove,token,broadleaf,palette,tall,close)
        self.use(p,x,y,self.s.z(x,y)-.06,scale)
        if not off:self.cells[(floor(x/6),floor(y/6))].append((x,y,radius))
        return p

    def shrub(self,x,y,scale=.86,z=None,*,plant=True,rounded=False):
        shade=self.r.choice(["hedge","hedge","hedge2"])
        variant=shade+str(self.r.randrange(2))
        # Reserve the yaw when omitting or substituting a local planting.
        # This keeps the other districts in the same seeded layout.
        if not plant:
            self.r.random()
            return
        if rounded:
            colour=2 if shade=="hedge" else 0
            p=self.asset(self.garden,f"ball_{colour}",topiary,colour)
        else:
            p=self.asset(self.garden,variant,hedge,shade)
        self.use(p,x,y,self.s.z(x,y) if z is None else z,scale)

    def avenue(self):
        # Reference shows an uninterrupted sight line, with two rows of trees
        # behind the narrower star plinth and palms immediately by the hall.
        for i in (-1,1):
            row=((-4.67,-57.23),(-4.45,-45.10)) if i<0 else ((8.56,-58.98),(9.30,-45.8))
            for j,(x,y) in enumerate(row):
                self.tree(x,y,.966+.098*j,1-j,True,anchor=True,rounded=True)
            for y in (-61.8,-53,-50,-40.8):
                self.shrub(2.2+i*self.r.uniform(5.1,7.5),y,self.r.uniform(.74,1.089),rounded=True)
            for y in (-93.91,-91.68,-89.46,-87.22,-85.0):
                self.shrub(2.5+i*6.32,y,.736,rounded=True)
            for y in (-82.8,-75.8,-68.8,-61.8,-54.8,-47.8,-40.8):
                if abs(y+53)<4.21 and i<0:continue
                self.tree(-22.52 if i<0 else 24.65,y,self.r.uniform(.93,1.23),2 if i<0 else 0,True,i<0,True)
            for y in (-25,-16,-9):
                self.tree(i*(36 if i>0 else 25),y,self.r.uniform(.98,1.35),1,True,False,True)
            for j in range(21):
                x=i*(16.5+self.r.uniform(0,5.5));y=-19.5+self.r.uniform(0,8.1)
                if i==1 and y>-14.43:continue
                self.shrub(x,y,self.r.uniform(.68,1.24),plant=i<0)
            for j in range(5):
                self.shrub(i*13.21,-12.98+j*1.24,.56,-1.215)
            for j in range(5):
                self.shrub(i*13.1,-6.86+.52*j,.52,.212)
            for y in (-363,-355,-346,-337,-328,-318,-309):
                self.tree(i*28.45,y,self.r.uniform(1.12,1.47),2,True,False,True)
            for i0 in range(8):
                self.tree(i*19.17,-371.1+i0*9.42,self.r.uniform(.79,1.08),0,True,False,True)
            for i0 in range(38):self.shrub(i*17.36,-371+i0*2,.563)
        # The bank itself and its short trees are part of the hall asset.
        for j in range(8):
            self.shrub(0,0,plant=False)
        # Side trees and the raised east apron persist in the published
        # oblique photograph. Their absolute trunk positions are inferred.
        leaf=self.asset(self.grove,"platanus_1_0_0",broadleaf,1,False,True)
        self.use(leaf,30.53,-7.871,-.033,1.05,.924)
        p=self.asset(self.garden,"palm",palm)
        for x,y,k in [(11.53,-5.03,1.09),(13.08,-4.62,1.013),(-13.41,-4.88,.632)]:
            self.use(p,x,y,.218,k)
        self.use(p,14.064,-6.09,.218,.812,1.24)
        for i in (-1,1):
            for j in range(11):
                y=-221+j*6.7
                self.tree(i*(19.5 if i>0 else 14.62),y,self.r.uniform(.81,1.18),1,True)
        for y in (-97,-104,-111,-118,-126,-135,-144):
            for x in (29,-22):
                self.tree(x,y,self.r.uniform(.79,1.15),0,True)
        for x,y in [(-129,-214),(-109,-222),(82,-286),(89,-231),
                    (51,-281),(-86,-326),(-159,-331)]:
            self.tree(x,y,.81,1,True,anchor=True)
        for j in range(8):self.shrub(-398+j*1.93,-28,.7)
        # The island was moved to the court surveyed in 3_d. Preserve
        # random draws for the other campus districts.
        for j in range(26):self.shrub(0,0,plant=False)
        for j in range(12):
            self.shrub(-41-.7*j,-113.4,.81)
            self.shrub(22,-109+j*1.7,.79)
        for x in range(-202,-143,3):
            if x not in range(-197,-161):self.shrub(0,0,plant=False)

    def groves(self):
        # Along roads the centre line is buffered once; if a tree would block an
        # entrance the rejected location is left clear rather than moved indoors.
        r=self.r
        import bath,jinling_lane
        for lane in bath.seeds(jinling_lane.seeds(self.c.lanes)):
            if lane["name"]=="西环道" and hasattr(self.c,"wood_steps"):
                import ridge_steps
                lane=dict(lane,points=ridge_steps.old_axis())
            line=LineString(lane["points"])
            if lane["width"]<4 or lane["name"] in ("中央大道","会堂前横道","明湖小径","中央大道侧道"):continue
            for side in (-1,1):
                for j in range(1,round(line.length/10.25)):
                    pt=line.interpolate(j*10.25)
                    q=line.interpolate(j*10.25-.8)
                    dx=pt.x-q.x;dy=pt.y-q.y
                    u=side*(lane["width"]/2+r.uniform(2.26,3.76))/max(.1,hypot(dx,dy))
                    x,y=pt.x-dy*u,pt.y+dx*u
                    if -41<x<41 and -400<y<0:continue
                    close=(abs(x+654)<21 and -325<y<86) or (abs(x)<80 and -392<y<-134)
                    self.tree(x,y,r.uniform(.81,1.25),r.choice([0,0,1,2]),close=close)
        # Wooded spines, broadleaf ground cover and occasional early-autumn foliage.
        for spec in [(455,-307,-187,-317,-173),(386,-270,-179,-164,-60),(519,-561,-497,-307,211),
                     (585,46,152,-159,61),(433,-113,-43,-33,127),(400,-391,-231,57,305),
                     (344,-774,-509,99,201),(457,-764,177,-428,-393),(267,-173,122,-381,-327)]:
            count,x0,x1,y0,y1=spec
            for _ in range(count):
                x=r.uniform(x0,x1);y=r.uniform(y0,y1)
                if -549<x<-519 and -88<y<63:continue
                self.tree(x,y,r.uniform(.74,1.54),close=abs(x)<58 and y<0,
                          tall=r.random()<.23,radius=r.uniform(4.59,6.34))
        for _ in range(5503):
            if self.counts["grove"]>=2430:break
            x=r.uniform(-782,184);y=r.uniform(-428,382)
            if -33<x<29 and -418<y<70:continue
            if -546<x<-522 and -99<y<61:continue
            self.tree(x,y,r.uniform(.54,1.23),tall=r.random()<.18,radius=7.7)
        for j in range(181):
            x=r.uniform(-775,145);y=r.uniform(-417,226)
            if not self.permitted(x,y,1.4):continue
            self.shrub(x,y,r.uniform(.52,1.27))
        # Retain a foreground trail opening between bamboo clusters.
        import bamboo_lane
        for row in (bamboo_lane.OLD,bamboo_lane.SEED):
            line=LineString(row)
            for j in range(1,round(line.length/4)):
                a=line.interpolate(j*4);b=line.interpolate(j*4-.58)
                if a.y<-81 or a.y>63:continue
                for side in (-1,1):
                    x=a.x+(a.y-b.y)*side*6.27;y=a.y-(a.x-b.x)*side*6.27
                    if len(self.exclusion.query(Point(x,y),predicate="intersects")):continue
                    p=self.asset(self.bamboo,"clump"+str(r.randrange(3)),bamboo)
                    self.near_trail(p,x,y,r.uniform(.8,1.21))
        # Peripheral tree cover just inside the removable city background.
        for x,y,w,d in [(-849,-13,72,570),(-667,247,228,31),(-121,180,227,46),
                        (82,138,127,31),(233,-213,27,467),(31,-485,466,17)]:
            for j in range(round(max(w,d)*.165)):
                u=x+r.uniform(-w/2,w/2);v=y+r.uniform(-d/2,d/2)
                self.tree(u,v,r.uniform(.78,1.51),r.choice((0,1,2)),anchor=True,off=True)

    def courts(self):
        # Edge planting visible in the VR faces, with deterministic locations.
        for t in (-1,1):
            # The climbing paths and boxwood rows in the bronze court are
            # fixed to the building. P40 replaces both placeholder rows
            # with the continuous rounded hedge in atrium_court.
            for j in range(11):
                self.shrub(-140+j*3.68,-216.47+t*10.64,.6,plant=False)
            for j in range(8):
                self.shrub(-67.24+t*8.67,-229+j*3.21,.55)
            # The old inner rows obscured the six characters from 3-03_f.
            # Keep the tall trees beside the flank roads and off the bays.
            for j in range(4):
                x,y=(-416.91,171.13+j*8.73) if t<0 else (-357.41,247.31+j*9.37)
                self.tree(x,y,1.21,j%3,True,False,True)
            if t<0:
                for j in range(13):
                    self.tree(-665,-319+j*11.42,1.16,0,True,j%2,True)
            for x,y,k in [(-661.4,-61+t*12,1.12),(-669.21,-61+t*15.51,1.23),
                          (-757,-61+t*7.2,1.3),(-765,-61+t*5,1.41),(-769,-61+t*1.8,1.2),
                          (-668.53,29+t*14,1.22),(-629,-62+t*16,1.01)]:
                self.tree(x,y,k,0 if t<0 else 2,True,False,True)
        for t in range(14):
            self.shrub(-408.37+t*1.62,178.74,.49)
        from siyuan import world
        for u,v,k in [(-3.47,-3.57,.579),(-7.69,-4.51,.536),(-10.87,-4.29,.544),(-7.36,-9.12,.611)]:
            x,y=world(u,v)
            self.tree(x,y,k,1,True,True,True)
        for x,y,k in [(-627,-224,1.07),(-633,-221,1.25),(-629,-212,1.39),(-620,-207,1.09),
                      (-636,-213,1.14),(-626,-208,1.26),(-624,-264,.91),(-487.1,-211,1.07)]:
            self.tree(x,y,k,1,True,True,True)

    def school_edge(self):
        # Trunk positions beyond the paired halls remain provisional.
        for j in range(7):
            for y in (-72,-29):
                self.tree(-750-(j%2)*4.8,y+j*3.55,1.37+(j%3)*.088,2,True,False,True)
        for j in range(10):
            self.shrub(-150+j*5.85,-306.29,.82)
            self.shrub(-149+j*5.96,-177.89,.85)

    def near_trail(self,plant,x,y,k):
        yaw=self.r.random()*tau
        # Retain the planted clearing on the crest. Station 2-11 is now
        # tied to the steps opposite the eastern end of apartment 18.
        if -533.2<x< -520 and -62.11<y< -40.65:return
        if -541.25<x< -536 and -58.19<y< -51.711:return
        self.use(plant,x,y,self.s.z(x,y),k,yaw)

    def alley(self):
        # Vary stem heights without blocking the centre of the 2.66 m path.
        for j in range(23):
            y=-57.73+j*2.8
            x=-535.05+min(1.,(y+58)/24.)
            for side in (-1,1):
                u=x+side*self.r.uniform(3.7,5.33)
                p=self.asset(self.bamboo,"clump"+str(j%3),bamboo)
                self.near_trail(p,u,y,self.r.uniform(.884,1.258))
                if j%3==0:self.shrub(u+side*2.7,y,.61)

        from artcourt import maple
        original=self.r
        self.r=Random(51023)
        sapling=self.asset(self.grove,"courtmaple_4_0_0",maple)
        for x,y,k in ((-530.03,-54.56,.486),(-527.91,-53.74,.437),(-529.82,-50.84,.691),
                      (-532.011,-42.983,1.238),(-530.314,-47.043,.704)):
            self.use(sapling,x,y,self.s.z(x,y)-.024,k)
        for j in range(12):
            x=-525.08+self.r.uniform(-1.321,1.277)
            y=-58.632+1.672*j
            self.tree(x,y,self.r.uniform(.731,1.083),j%3,True,False,True)
        for j in range(11):
            x=-539.224+self.r.uniform(-1.186,.983)
            y=-49.646+1.421*j
            p=self.asset(self.bamboo,"clump"+str(j%3),bamboo)
            self.use(p,x,y,self.s.z(x,y),self.r.uniform(.843,1.166))
        self.r=original

    def background(self):
        # Street canopies, with inexpensive silhouettes in the distant context.
        for x,y,x2,y2,n in [(-792,-401,-795,373,78),(-844,-429,-839,399,75),
                  (-963,19,-962,373,37),(-774,431,-264,431,67),(-751,495,-258,495,54),
                  (-304,341,-126,219,34),(233,-422,209,66,57),(259,-428,266,341,50),
                  (-800,-476,-161,-474,60),(-163,124,-51,148,19)]:
            for i in range(n):
                a=(i+self.r.uniform(.11,.87))/n
                u=x+a*(x2-x)+self.r.uniform(-2,2)
                v=y+a*(y2-y)+self.r.uniform(-2,2)
                self.tree(u,v,self.r.uniform(.81,1.4),self.r.choice((0,1,2)),anchor=True,off=True)

    def banks(self):
        r=self.r
        for key,(g,z) in self.s.lakes.items():
            if key=="stage":continue
            edge=g.buffer(2.96)
            if not hasattr(edge,"exterior"):continue
            for j in range(round(edge.length/15)):
                q=edge.exterior.interpolate(j*15)
                if -113<q.x<-71 and -393<q.y<-362:continue
                if len(self.exclusion.query(q,predicate="intersects")):continue
                p=self.asset(self.garden,"willow"+str(j%3),willow)
                self.use(p,q.x,q.y,self.s.z(q.x,q.y),r.uniform(.73,1.17))
            x0,y0,x1,y1=g.bounds
            if key not in ("w89782241","w593198433"):continue
            for j in range(178):
                x=r.uniform(x0,x1);y=r.uniform(y0,y1)
                if not g.contains(Point(x,y)):continue
                p=self.asset(self.garden,"lotus"+str(j%4),lotus)
                self.use(p,x,y,z,r.uniform(.91,1.42))


def plants(c,s):
    n=Nursery(c,s)
    n.avenue();n.groves();n.banks();n.courts();n.alley();n.background();n.school_edge()
    from artcourt import plant
    plant(n)
    # 1-01 and 1-12 share a dense margin behind the porters’ lodges.
    # Plant last so the reference adjustment cannot re-seed the old groves.
    n.r=Random(17121)
    for side in (-1,1):
        for j,(x,y,h) in enumerate(((44.21,-406.36,1.04),(48.17,-410.68,1.13),
                                    (23.1,-381,1.09),(29,-379.16,1.153),
                                    (35.99,-378.11,1.26),(39.41,-395,1.41),
                                    (46.09,-399.5,1.18),(49.63,-386.64,1.27),
                                    (54.07,-397.35,1.26),(63.01,-400.25,1.37))):
            n.tree(side*x,y,h if side==1 or j else .79,(j+side)%3,True,False,True)
        for j in range(12):
            n.tree(side*(17.36+j%2*3.08),-383.41+6.93*j,
                   n.r.uniform(.87,1.32),(j+2)%3,False,True,True)
    from training import plants as sports_grove
    sports_grove(n)
    # The grove visible beyond the western tangent and the strip of
    # trees between the service road and the two-storey annex.
    from siyuan import world
    n.r=Random(2267)
    for i,(u,v) in enumerate([(-90.76,-.74),(-96.81,1.84),(-101.54,4.78),
                              (-103.27,11.5),(-109.82,14.73),(-112.02,22.39),
                              (-115.24,32.45),(-115.33,40.59),(-115.06,50.8)]):
        n.tree(*world(u,v),n.r.uniform(.976,1.32),i%3,True,True,True)
    for i in range(14):
        n.tree(*world(20.47,-30.24+6.354*i),n.r.uniform(.73,.89),i%3,True,False,True)
    from plaza import world as teaching_xy
    n.r=Random(23203)
    for i,(u,v,k) in enumerate([
        (38.49,-17.83,1.203),(42.71,-29.83,1.16),(48.02,-11.57,1.081),
        (46.31,-21.77,1.29),(50.77,-33.26,1.2),(55.44,-16.424,1.016),
        (56.822,-25.996,1.23),(62.271,-31.523,1.31),(61.733,-12.592,1.023)]):
        n.tree(*teaching_xy(u,v),k,i%3,True,False,True)
    # Skip the five former placeholders at the west lawn, retaining
    # the subsequent tree variants and rotations in all districts.
    for _ in range(5):
        n.r.randrange(2)
        n.r.random()
    for side in (-1,1):
        for i in range(9):
            x,y=teaching_xy(side*(12.479+i*6.831),-67.44+2.69*(i%2))
            n.tree(x,y,n.r.uniform(.81,1.173),i%3,True,False,True)
        for i in range(24):
            x,y=teaching_xy(side*(11.533+i*2.331),-62.274)
            n.shrub(x,y,n.r.uniform(.663,1.046),rounded=True)
    print("Plant groups:",dict(n.counts),flush=True)
