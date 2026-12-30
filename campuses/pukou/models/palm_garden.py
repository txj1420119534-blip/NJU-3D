"""Planted bank, palm avenue and clipped beds south of Lixing.

3-01_b and 3-06_r resolve the low edges, and 2-17_b and 3-13_f the
plan. Tree species, hedge heights, the hidden ends of hedges, the
surfaces under the crowns and the autumn colour mix are estimates.
"""
from math import ceil,cos,hypot,sin,tau
from random import Random

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from arbor import spray,topiary
import court_tree
from landscape import palm
from materials import MAT
import palm as a
import student_entries as level


def street_crown(p,t):
    # Reorient the leading shoots towards the street. Keep a short
    # branch on the building side below roof level, then let the
    # leader spread freely over the parapet. Preserve the root flare.
    x,y,z=np.asarray(p.vertices).T
    u=x*cos(t)-y*sin(t)
    v=x*sin(t)+y*cos(t)
    def ease(t):
        a=np.clip(t,0.,1.)
        return a*a*(3.-2.*a)
    reach=.258+.94*ease((z-3.49)/1.38)
    trim=np.maximum(0.,u-.215)
    u-=ease((z-1.67)/.797)*(1.-ease((z-6.401)/1.49))*trim**2/(trim+reach)
    p.vertices=np.array([u,v,z]).T.tolist()


def trees(c,s):
    r=Random(227663)
    # Place the crown at its solved height. Take the foot from the
    # actual triangle at each scale, including the small transverse grade.
    for j,(x,y,_,top) in enumerate(a.PALMS):
        z=s.z(x,y)
        p=c.part(a.GARDEN,f"fan_{j+1}")
        h=top-z
        palm(p,r,h-2.635)
        # Old folded fans droop below the new crown. Vary the rib
        # spacing and split the lowest fronds into narrow dry fingers.
        for i in range(33):
            with p.at(z=h-.597+r.uniform(-.183,.228),yaw=i*2.4):
                reach=r.uniform(.357,.706)
                drop=r.uniform(.481,.944)
                tip=(reach,0.,-drop*.485)
                p.tube((.109,0.,0.),tip,.032,"bark",5,end=.021)
                for k in range(9):
                    off=(k-4)*.067
                    mid=reach+.122,off*.79,-drop*.932
                    colour="leaf5_"+str(r.randrange(0,3)) if i%4 else "leaf3_1"
                    p.panel([tip,(mid[0],mid[1]-.033,mid[2]),
                             (reach+.024,off,-drop*r.uniform(1.471,2.247)),
                             (mid[0]+.039,mid[1]+.033,mid[2])],colour)
        # Trunks read narrower on the 3-06 face than in the generic
        # grove. Keep the fronds and split tips at their full reach.
        def taper(u,v,w):
            k=.775+.225*min(1.,max(0.,(w-h+1.449)/.739)) if hypot(u,v)<.249 else 1.
            return k*u,k*v,w
        p.vertices=[taper(*v) for v in p.vertices]
        c.instance(p,x,y,z,r.uniform(0.,tau))
        c.obstacle(a.GARDEN,x,y,.379,.379,z-.225,h+.29)
    # Low trees on both sides of the lawn.
    small=[]
    for i,shade in enumerate((2,0)):
        p=c.part(a.GARDEN,f"clump_{i}")
        court_tree.small(p,Random(7312+i),shade)
        # Low branches with little bare bole in both ground views.
        p.vertices=[(x,y,min(z,.238*z)+.794*max(z-2.56,0.)) for x,y,z in p.vertices]
        p.materials=[MAT["bark"] if m==MAT["whitewash"] else m for m in p.materials]
        small.append(p)
    for i,(x,y,scale) in enumerate(a.BUSHES):
        z=s.z(x,y)
        c.instance(small[i%2],x,y,z,r.uniform(0.,tau),scale)
        c.obstacle(a.GARDEN,x,y,.299,.299,z-.174,scale*3.11)
    # One row rising above the station and screening the slope below 8.
    canopy=[]
    for i,shade in enumerate((2,0,2,0)):
        p=c.part(a.GARDEN,f"avenue_{i}")
        court_tree.crown(p,11727+i%2,False,shade)
        p.vertices=[(x*1.121,y*1.109,z) for x,y,z in p.vertices]
        if i>=2:street_crown(p,(1.732,4.196)[i-2])
        canopy.append(p)
    for i,(x,y) in enumerate(a.SCREEN):
        z=s.z(x,y)
        size=r.uniform(.923,1.152)
        t=r.uniform(0.,tau)
        if i>=6:
            c.instance(canopy[2+i%2],x,y,z,a.ANGLE+.049*sin(t*2.4),size)
        else:
            c.instance(canopy[i%2],x,y,z,t,size)
        c.obstacle(a.GARDEN,x,y,.392,.392,z-.148,size*5.61)

    # The winter oblique looks through deciduous branches to 9.
    # Keep the two west-facing lane entrances open at y=54 and y=88.
    high=c.part(a.GARDEN,"highwest")
    court_tree.crown(high,23719,True,0)
    for i,(x,y,q) in enumerate(a.STREET):
        z=getattr(s,"ridge_soil",s.z)(x,y)
        tree=high if i in (0,2,3,8,9) else canopy[0]
        yaw=r.uniform(0.,tau)
        if i in (3,4,5):
            # The oblique follows the lane. Facing the windows directly
            # shows that an uncut crown would run into the east gable.
            proto=c.part(a.GARDEN,"avenue_wall_"+str(i==3).lower())
            if not proto.vertices:
                u,v,w=np.asarray(tree.vertices).T
                # Keep wide branches over the road. Softly turn the
                # west-facing branches at the building line. Reserve
                # the masonry cap at the root flare on the opposite side.
                depth=np.maximum(-u-.216,0.)
                u+=depth-1.38*np.tanh(depth/1.38)
                u-=np.maximum(u-.122,0.)*np.clip((.671-w)*1.58,0.,.816)
                proto.vertices=np.c_[u,v,w].tolist()
                proto.faces=tree.faces.copy()
                proto.materials=tree.materials.copy()
            tree=proto
            yaw=0.
        if i==7:
            # Low foliage in the V view lets the fence and the blue
            # number plaque above it show through.
            tree=small[1]
            q=.613
        c.instance(tree,x,y,z,yaw,q)
        c.obstacle(a.GARDEN,x,y,.446,.446,z-.241,5.712*q)
        s.free(x,y,3.155,3.155)
    mixed=(*small,*canopy[:2],high)
    for x,y,q,i in a.COPSE:
        z=s.z(x,y)
        c.instance(mixed[i],x,y,z,r.uniform(0.,tau),q)
        w=.354 if i<2 else .493
        c.obstacle(a.GARDEN,x,y,w,w,z-.214,q*(2.83 if i<2 else 6.35))
        s.free(x,y,2.885,2.885)


def stone(c,s):
    # Faceted stone stubs and a small faded plaque beside the first
    # palm. Lettering on the ground view is too small to transcribe.
    p=c.part(a.GARDEN,"tablet")
    r=Random(8234)
    x,y=-398.784,-2.663
    z=s.z(x,y)
    with p.at(x,y,z,.157):
        for i,u in enumerate((-.537,.519)):
            top=1.023-.239*i
            ring=[]
            n=11
            for h,width in ((-.212,.354),(.143,.361),(top-.132,.317),(top,.285)):
                before=ring
                ring=[]
                for j in range(n):
                    t=tau*j/n
                    a0=t+r.uniform(-.125,.125)
                    d=width*r.uniform(.82,1.14)
                    ring.append((u+d*cos(a0),.914*d*sin(a0),h+r.uniform(-.042,.042)))
                if before:
                    for j in range(n):
                        mat=r.choice(("slate","granite","smoke","granite","cool"))
                        p.panel((before[j-1],before[j],ring[j],ring[j-1]),mat)
            for j in range(n):p.panel((ring[j-1],ring[j],(u,-.028,top+.033)),"granite")
        p.box(0.,-.22,.156,.624,.052,.256,"lacquer_shadow")
        for off in (-.24,.24):p.cyl(off,-.182,-.124,.017,.371,"wood",6)
        for h in (.064,.253):p.box(0.,-.248,h,.542,.005,.012,"honey")
    c.obstacle(a.GARDEN,x,y,1.732,.608,z-.286,1.332,.157)


def nursery(c):
    # Small, instanced clipped sprays break the outline of each ruled
    # mass. Retain a darker inner volume between individual leaves.
    kit={}
    # Only these four colours are placed. A filled part with no placements
    # would be exported at (0, 0), the science hall threshold.
    for j in (0,1,4,7):
        r=Random(73+j)
        p=c.part(a.GARDEN,"shoot_"+str(j),1)
        p.oval(0.,0.,.014,.29,.281,.152,f"leaf{j}_1",7,4,r,.627)
        for i in range(12):
            t=i*2.39996
            z=r.uniform(.067,.162)
            d=r.uniform(.083,.279)
            k=r.choice((1,2,2,3)) if j!=7 else r.randrange(3)
            spray(p,r,(cos(t)*d,sin(t)*d,z),t,k,j,r.uniform(.115,.185))
        kit[j]=p
    return kit


def hedges(c,s,kit):
    p=c.part(a.GARDEN,"trim")
    r=Random(331457)
    for j,line in enumerate(a.TRIMS):
        # Each cut surface is made up of crown, chamfer, sides and
        # recessed shadows. Follow the changing ground under the hedge.
        nodes=np.array(line[::-1])
        lo,hi=nodes[0,1],nodes[-1,1]
        f=PchipInterpolator(nodes[:,1],nodes[:,(0,2)])
        tone=(0,1,4,1,7)[j]
        H=(.508,.434,.438,.421,.449)[j]
        old=None
        for y in np.linspace(lo,hi,ceil((hi-lo)/.423)+1):
            x,w=f(y)
            w*=min(1.,.719+.427*min(y-lo,hi-y))
            h=H+.024*sin(y*1.71)+r.uniform(-.019,.019)
            edge=[(x+u*w,y,s.z(x+u*w,y)+v*h) for u,v in
                  ((-.396,.046),(-.498,.791),(-.443,.958),(.0,1.),
                   (.456,.95),(.497,.796),(.396,.047))]
            if old:
                for k in range(1,len(edge)):
                    t=r.randrange(2) if k in (1,6) else r.choice((1,1,2))
                    p.panel((old[k-1],old[k],edge[k],edge[k-1]),f"leaf{tone}_{t}")
            else:p.panel(edge[::-1],f"leaf{tone}_0")
            old=edge
            for u in np.linspace(-.465,.465,ceil(w/.474)+1):
                xx=x+u*w+r.uniform(-.064,.064)
                yy=y+r.uniform(-.153,.153)
                z=s.z(xx,yy)+h-.125-.061*(abs(u)>.416)
                c.instance(kit[tone],xx,yy,z,r.uniform(0.,tau),r.uniform(.747,1.087))
        p.panel(old,f"leaf{tone}_0")
        # The plan bends gradually. Use adjacent short collision
        # boxes rather than a single rectangle spanning all the lawn.
        count=ceil((hi-lo)/.815)
        for y in np.linspace(lo,hi,count,endpoint=False)+(hi-lo)*.5/count:
            x,w=f(y)
            c.obstacle(a.GARDEN,x,y,w*.956,(hi-lo)/count+.018,s.z(x,y)-.13,.809)
    p=c.part(a.GARDEN,"plum")
    topiary(p,r,7)
    for j in range(9):
        x=-408.033+.721*j
        y=25.647-.212*j+r.uniform(-.241,.241)
        q=r.uniform(.654,.897)
        c.instance(p,x,y,s.z(x,y)-.071,r.uniform(0.,tau),q)
    c.obstacle(a.GARDEN,-405.041,24.949,7.226,1.99,s.z(-405.,25.)-.194,1.961,-.277)

def bank(c,s,kit):
    """Slope from the raised carriageway down to the continuous kerb."""
    p=c.part(a.GARDEN,"slope")
    r=Random(32172)
    # The kerb follows the lower edge in 3-01_b. The last section
    # returns into the first stone step rather than across the landing.
    start,end=16.92,48.956
    low=[(start,-421.08),(21.33,-420.37),(32.269,-420.971),
         (42.173,-420.989),(46.347,-420.674),(end,-419.438)]
    road=a.road()
    def profile(y):
        u=road.intersection(sh.LineString(((-435.,y),(-419.,y)))).bounds[2]-.047
        v=np.interp(y,*zip(*low))
        high=level.height(s.student_walk,u,y)-.039
        z=s.z(v,y)+.327
        return u,v,high,z
    def value(t,row):
        u,v,h,z=row
        x=u+(v-u)*t
        return x,h+(z-h)*t+.081*sin(t*3.141593)
    previous=None
    for y in np.linspace(start,end,89):
        data=profile(y)
        u,v,h,z=data
        width=v-u
        edge=[]
        for t in np.linspace(0.,1.,8):
            x,w=value(t,data)
            edge.append((x,y,max(w,s.z(x,y)+.012)))
        lip=v+.174
        edge.extend(((v,y,z+.067),(lip,y,z+.067),(lip,y,z-.111),(lip,y,s.z(lip,y)-.242),
                     (u,y,s.z(u,y)-.243)))
        if previous:
            for k in range(1,len(edge)):
                mat="foundation" if k>=11 else "flag_grey" if k>=8 else "turf2"
                p.panel((previous[k-1],previous[k],edge[k],edge[k-1]),mat)
            p.panel((previous[-1],previous[0],edge[0],edge[-1]),"foundation")
        else:p.panel(edge[::-1],"foundation")
        previous=edge
        tone=7 if 29.33<y<41.67 else 0 if y<25.827 else 1
        for t in np.linspace(.258/width,1.-.237/width,ceil(width/.491)):
            x,top=value(t,data)
            tint=4 if tone==7 and hypot(x+423.17,y-34.42)<.926 else tone
            z=max(s.z(x,y)+.071,top)
            c.instance(kit[tint],x,y,z+r.uniform(.062,.186),
                       r.uniform(0.,tau),r.uniform(.975,1.456))
    p.panel(previous,"foundation")
    for y in np.linspace(start,end,39,endpoint=False)+(end-start)/78:
        u,v,_,_=profile(y)
        c.obstacle(a.GARDEN,(u+v+.276)*.5,y,v-u+.071,(end-start)/39+.012,1.641,3.413)
    # A second, taller band of shrubs in the middle of the incline.
    for k,tone in enumerate((2,7)):
        p=c.part(a.GARDEN,"mound_"+str(k))
        topiary(p,Random(66571+k),tone)
        ys=np.linspace(17.931,25.329,8) if k==0 else np.linspace(30.091,40.895,12)
        for y in ys:
            x,z=value(.353+.115*sin(y*.42),profile(y))
            c.instance(p,x,y,z-.188,r.uniform(0.,tau),r.uniform(.582,.738))


def build(c,s):
    c.group(a.GARDEN,"力行馆 · 棕榈与斜坡花坛","veg","VR 3-01 · 3-06 · 3-13 · 2-17",
            (-405.,22.),confidence="Estimated from seasonal views. Species are inferred.")
    s.reserve.append(sh.Polygon([(-405.38,-5.2),(-429.,18.519),(-429.,49.),
                                 (-392.,49.),(-392.,64.1),(-380.,64.1),(-380.,-5.2)]))
    trees(c,s)
    stone(c,s)
    kit=nursery(c)
    hedges(c,s,kit)
    bank(c,s,kit)
    for key,title,eye,to,f in (
        ("Wall","草地回看高位路",(-414.939,44.539,3.722),(-422.479,31.717,3.689),25.7),
        ("Run","路口与井盖",(-391.74,-24.717,4.224),(-389.931,-6.171,2.723),24.3),
        ("Fans","牌石与扇叶",(-394.619,-8.411,4.421),(-403.092,1.956,6.412),23.58),
        ("Walk","站房前行道树",(-387.441,17.372,4.161),(-385.339,50.589,5.744),23.86),
        ("Trim","台阶下看花坛",(-404.519,47.631,3.722),(-404.686,28.553,3.151),26.36),
        ("Along","斜路全景",(-422.067,15.27,4.965),(-402.171,-2.873,5.417),18.16),
        ("Over","花坛俯看",(-409.938,25.121,81.2),(-405.114,24.708,2.47),28.34)):
        c.camera("Palm"+key,"力行馆草坪 · "+title,eye,to,f)
