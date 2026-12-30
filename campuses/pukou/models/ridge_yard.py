"""Huts, shelters, retained edges and small fittings on the dorm hill.

The blue lean-to roofs and the red cabinet are visible in 3-05. The
panel, grille, roof membrane and chain of supports are reconstructions.
No identifying data, signage or internal layout is inferred.
"""
from math import atan2,ceil,hypot,pi,sin,cos
from random import Random

import numpy as np
import shapely as sh

import terraces as a
import student_entries as e
from bike_street import bicycle


def cabin(c,s,i):
    x,u,y,v,z,H=a.HUTS[i]
    w=u-x
    p=c.part(a.COURT,"walls"+str(i))
    q=c.part(a.COURT,"fixtures"+str(i),1)
    p.block(x,u,y,v,z-2.166,z-.091,"foundation")
    p.block(x-.031,u+.031,y-.024,v+.024,z-.191,z+.202,"smoke")
    p.block(x,u,y,v,z+.202,H-.416,"wall")
    p.block(x-.04,u+.04,y-.043,v+.043,H-.416,H-.334,"clad")
    p.block(x,u,y,v,H-.334,H-.213,"tar")
    p.block(x,u,v-.138,v,H-.215,H-.022,"pearl")
    p.block(x,u,y,y+.138,H-.215,H-.022,"pearl")
    for b in (x,u-.138):p.block(b,b+.138,y+.138,v-.138,H-.215,H-.022,"sand")
    for b in (x+.065,u-.065):p.box(b,(y+v)/2,H-.018,.193,v-y+.033,.036,"cap_cold")
    for b in (y+.065,v-.065):
        p.box((x+u)/2,b,H-.018,w-.323,.189,.036,"cap_cold")
        for h in np.arange(x+.617,u-.231,1.119):
            q.box(h,b,H+.0007,.014,.182,.003,"seam")
    # The end walls and the door are opaque. Offset the window grilles
    # from individual, inset dark panes and the plaster surround.
    door=x+.863
    q.box(door,v+.026,z+1.103,1.044,.074,2.197,"rail")
    for sign in (-1.,1.):
        q.box(door+.231*sign,v+.064,z+1.092,.439,.025,2.104,"teal")
        q.box(door+.231*sign,v+.081,z+1.573,.314,.023,.778,"pane1")
        q.box(door+.231*sign,v+.092,z+1.661,.32,.025,.021,"metal")
        q.box(door+.063*sign,v+.13,z+1.034,.023,.047,.22,"metal")
    for b in (door-.54,door+.54):p.box(b,v+.07,z+1.101,.075,.151,2.212,"stone")
    p.box(door,v+.157,z+2.221,1.416,.327,.064,"stone")
    # Short exterior stoop, kept off the through pavement.
    p.block(door-.563,door+.563,v,v+.422,z-.921,z+.041,"foundation")
    p.block(door-.592,door+.592,v,v+.462,z+.04,z+.089,"stone")
    n=max(2,round(w/2.41))
    for k in range(n):
        center=x+1.572+(k+.5)*(w-1.605)/n
        p.box(center,v+.047,z+1.434,1.132,.105,1.413,"stone")
        for sign in (-1.,1.):
            q.box(center+sign*.244,v+.096,z+1.423,.455,.043,1.264,"pane"+str(1+k%3))
        for dz in (.893,1.791):
            q.box(center,v+.154,z+dz,1.002,.032,.027,"gunmetal")
        for dx in np.linspace(-.46,.46,8):
            q.box(center+dx,v+.175,z+1.436,.018,.023,1.331,"iron")
        p.box(center,v+.113,z+.711,1.223,.245,.068,"cap_cold")
    for dx in (x+.224,u-.212):
        q.cyl(dx,v+.142,z-.199,.041,H-z+.06,"dove",10)
        for h in (z+.374,z+1.989,H-.199):q.cyl(dx,v+.142,h,.052,.052,"slate",12)
        q.tube((dx,v-.177,H-.143),(dx,v+.149,H-.143),.043,"dove",10)
    if i==10:
        q.box(x+5.118,y+1.174,H-.039,1.537,1.127,.352,"membrane")
        q.box(x+5.118,y+1.174,H+.161,1.612,1.195,.058,"pearl")
    s.free((u+x)/2,(y+v)/2,w+1.1,v-y+.77)
    c.obstacle(a.COURT,(u+x)/2,(y+v)/2,w,v-y+.351,z-2.16,H-z+2.23)
    c.obstacle(a.COURT,door,v+.34,1.221,.344,z-.893,1.)


def cabinet(c,s,station):
    x,y,z,h=station
    p=c.part(a.COURT,"red")
    # The slim red casing and the folded top are just visible from
    # the terrace. Leave the contents, controls and text unspecific.
    for sign in (-1.,1.):
        p.box(x+.478*sign,y,z-.231,.084,.706,.632,"iron")
    p.box(x,y,z+.096,1.206,.843,.173,"lacquer_shadow")
    p.block(x-.554,x+.554,y-.398,y+.398,z+.164,h-.051,"red")
    p.box(x,y,h-.035,1.178,.901,.094,"poppy")
    p.box(x,y,h+.019,1.123,.86,.022,"yellow")
    p.box(x,y+.406,h-.572,.861,.048,.946,"pane1")
    for dz in (.291,.56,.848):
        p.box(x,y+.444,h-dz,.85,.064,.032,"metal")
        p.box(x,y+.468,h-dz,.843,.039,.016,"ivory")
    for side in (-1.,1.):
        p.box(x+side*.456,y+.429,h-.561,.038,.059,.978,"lacquer_shadow")
        p.box(x+side*.566,y,h-.14,.031,.832,.121,"poppy")
    p.box(x-.071,y+.418,z+.373,.62,.035,.177,"car_red")
    p.box(x-.071,y+.436,z+.384,.556,.017,.084,"dark")
    p.box(x+.417,y+.435,z+.591,.128,.066,.197,"rail")
    p.box(x+.415,y+.473,z+.607,.073,.011,.106,"reflect")
    c.obstacle(a.COURT,x,y,1.185,.93,z-.423,h-z+.502)
    s.free(x,y,1.568,1.344)


def shelter(c,s,index,row):
    x,u,y,v,z,outer,inner,count,metal=row
    p=c.part(a.COURT,"shed"+str(index))
    q=c.part(a.COURT,"ribs",1)
    p.block(x+.002,u-.002,y+.013,v-.013,z-1.229,z-.041,"foundation")
    p.block(x+.002,u-.002,y+.013,v-.013,z-.041,z,"concrete")
    mid=(x+u)/2
    foot=lambda b:outer+(inner-outer)*((v-b)/(v-y))
    def sheet(xl,xr,dy,h,t,col):
        pts=[(a,b,foot(b)+h+dz) for dz in (-t,0.)
             for a,b in ((xl,y+dy),(xr,y+dy),(xr,v-dy),(xl,v-dy))]
        p.add(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],col)
    sheet(x,u,0.,.0,.052,metal)
    for b in np.linspace(x+.047,u-.047,1+ceil((u-x)/.189)):
        sheet(b-.011,b+.011,.006,.02,.024,"canopy_rib")
    for b in np.linspace(x+.165,u-.165,count+1):
        for pos in (y+.218,v-.232):
            p.box(b,pos,z+.15,.238,.236,.374,"socle")
            p.block(b-.093,b+.093,pos-.092,pos+.092,z+.331,foot(pos)-.094,"pale")
            p.box(b,pos,foot(pos)-.201,.206,.2,.203,"stone")
            c.obstacle(a.COURT,b,pos,.276,.267,z-.39,foot(pos)-z+.341)
        sheet(b-.042,b+.042,.038,-.048,.091,"teal")
    for b in (y+.22,v-.242):
        q.box(mid,b,foot(b)-.097,u-x-.033,.067,.097,"steel_sheet")
    q.box(mid,v-.036,outer-.082,u-x,.082,.12,"canopy_slip")
    from palm_walk import record
    deck=np.array([[b,d,z] for b,d in ((x+.002,y+.013),(u-.002,y+.013),
                                      (u-.002,v-.013),(x+.002,v-.013))])
    record(s,deck,np.array([[0,1,2],[0,2,3]]))
    c.obstacle(a.COURT,mid,y+.32,u-x-.226,.061,z-.017,.874)
    for h in (.229,.691):p.box(mid,y+.322,z+h,u-x-.237,.042,.038,"gunmetal")
    for b in np.arange(x+.174,u-.143,.138):q.box(b,y+.32,z+.462,.018,.018,.807,"teal")
    s.free(mid,(v+y)/2,u-x+.421,v-y+.482)


def bicycles(c):
    fleet=[]
    for i,tone in enumerate(("jade_roof","red","car_blue")):
        p=c.part(a.COURT,"bike"+str(i))
        bicycle(p,tone)
        # The shared geometry was pitched for a different street.
        # Unwind that pitch before setting both wheels on this slab.
        angle=.00855
        pts=[(x,y*cos(angle)-z*sin(angle),z*cos(angle)+y*sin(angle)) for x,y,z in p.vertices]
        low=min(z for x,y,z in pts if abs(y)>.34 and abs(x)<.072)
        # Trim the bottom ring of the side stand back to the tyre plane.
        stop=min(z for _,_,z in pts)
        p.vertices=[(x,y,z-stop if x<-.152 and z<.047 and abs(y+.277)<.043 else z-low)
                    for x,y,z in pts]
        fleet.append(p)
    # A few free bays at each end. Keep the handlebar envelope within
    # the concrete shelf. Frame size is approximate.
    for i,row in enumerate(a.SHEDS):
        x,u,y,v,z=row[:5]
        for k,q in enumerate(((.153,.34,.741,.867),(.223,.765),(.361,))[i]):
            b=x+q*(u-x)
            depth=(v+y)/2+.078
            c.instance(fleet[(k+i)%3],b,depth,z-.00027,pi+.102*sin(2.622*k+i),.934)
            c.obstacle(a.COURT,b,depth,.49,1.713,z-.047,1.287)


def bump(c,s):
    p=c.part(a.KEY,"hump")
    x=a.BUMP_X
    y=a.center(9,x)
    n=11
    get=lambda u,v:e.height(s.student_walk,u,v)
    # Match the segmented speed table on the adjoining slope.
    for k in range(n):
        pts=[]
        quads=[]
        b=y-1.231+(2.462/n)*k
        d=b+(2.462/n)-.0021
        for j,(du,h) in enumerate(((-.177,-.003),(-.149,.015),(-.066,.036),
                                  (.066,.036),(.149,.015),(.177,-.003))):
            for v in (b,d):pts.append((x+du,v,get(x+du,v)+h))
            if j:
                i=2*j
                quads.append((i-2,i,i+1,i-1))
        quads.extend(((0,2,4,6,8,10),(11,9,7,5,3,1)))
        p.add(pts,quads,"yellow" if k%2 else "black")
        for v in (b+.046,d-.046):
            p.cyl(x,v,get(x,v)+.032,.009,.007,"rail",8)


def build(c,s):
    c.group(a.COURT,"山坡宿舍 · 小屋与车棚","prop","VR 3-05 · 3-01 · 3-13",(-448.01,65.122),
            confidence="Photographic estimates. Closed doors. Unidentified movable fittings.")
    for i in a.HUTS:cabin(c,s,i)
    for index,row in enumerate(a.SHEDS):shelter(c,s,index,row)
    bicycles(c)
    for params in a.links():apron(c,s,*params)
    cabinet(c,s,a.RED)
    bump(c,s)
    retaining(c,s,a.BANK9)
    retaining(c,s,((-440.551,50.014,6.234),(-442.963,50.227,6.269)))
    retaining(c,s,a.BANK10[::-1],"side10")
    grille(c,a.BANK10[::-1])
    cameras(c,s)


def retaining(c,s,path,prefix="ledge"):
    """Continuous wall with mitred corners, sill and changeable profile."""
    p=c.part(a.COURT,prefix)
    q=c.part(a.COURT,"seams",1)
    pts=np.asarray(path,float)
    tangents=np.diff(pts[:,:2],axis=0)
    lengths=np.linalg.norm(tangents,axis=1)
    outside=tangents[:,[1,0]]*[1.,-1.]/lengths[:,None]
    left,right=np.vstack((outside[0],outside)),np.vstack((outside,outside[-1]))
    normals=(left+right)/(1.+np.sum(left*right,axis=1))[:,None]
    below=np.array([s.z(x,y) for x,y,_ in path])-.471
    def ring(v,cap):
        xy=pts[:,:2]+normals*v
        return np.c_[xy,below if cap is None else pts[:,2]+cap]
    def course(w,d,low,high,stone):
        front=ring(w,low)
        back=ring(d,low)
        crest=ring(w,high)
        rear=ring(d,high)
        p.panel((front[0],crest[0],rear[0],back[0]),stone)
        p.panel((front[-1],back[-1],rear[-1],crest[-1]),stone)
        for j in range(len(path)-1):
            p.panel((front[j],front[j+1],crest[j+1],crest[j]),stone)
            p.panel((crest[j],crest[j+1],rear[j+1],rear[j]),stone)
            p.panel((back[j+1],back[j],rear[j],rear[j+1]),stone)
            p.panel((front[j+1],front[j],back[j],back[j+1]),stone)
    course(0.,-.218,None,-.079,"foundation")
    course(.026,-.233,-.079,.0,"smoke")
    r=Random(453229)
    for j,w in enumerate(lengths):
        v0,v1=pts[j:j+2]
        b=outside[j]
        at=lambda t,z,d:v0+t*(v1-v0)+(b[0]*d,b[1]*d,z)
        def strip(t,span,start,end,col,d):
            q.panel((at(t,start,d),at(t+span,start,d),at(t+span,end,d),at(t,end,d)),col)
        # Vertical joints, tie holes and a few runnels in the old concrete.
        count=ceil(w/1.322)
        for k in range(count):
            t=(k+.19)/count
            strip(t,.012/w,-2.501,-.091,"socle",.0023)
            for z in (-.274,-.775,-1.297):
                strip(t+.062/w,.025/w,z,z+.019,"tar",.0034)
            strip(t,.008/w,-.078,-.003,"seam",.029)
            for v in range(3):
                t=(k+r.uniform(.231,.796))/count
                scale=r.uniform(.029,.084)/w
                strip(t,scale,-r.uniform(.19,.793),-.084,"socle",.0012)
        h=min(below[j:j+2])
        angle=atan2(v1[1]-v0[1],v1[0]-v0[0])
        x,y,z=at(.5,0.,-.092)
        c.obstacle(a.COURT,x,y,w,.277,h,z-h+.081,angle)
    s.reserve.append(sh.LineString(pts[:,:2]).buffer(.462))


def cameras(c,s):
    for key,label,x,y,h,aim,lens in (
        ("Hill","挡墙边上望",-428.058,51.561,1.66,(-449.479,51.978,7.062),24.25),
        ("Mouth","沿墙北望",-428.287,39.385,1.67,(-430.383,51.562,5.939),20.415),
        ("Marker","减速带与小屋",-437.251,51.639,1.66,(-446.189,49.72,6.272),22.462),
        ("Bay","棚下的自行车",-450.829,51.828,1.61,(-452.657,47.718,7.111),18.674),
        ("Cabin","素墙两窗",-446.673,51.681,1.671,(-446.684,48.007,7.066),17.635),
        ("Below","十舍回望",-437.616,86.555,1.661,(-451.99,84.741,7.112),22.673),
        ("Pass","穿过平台",-453.663,45.404,1.632,(-443.03,45.165,7.503),21.622),
        ("Open","东门台阶",-439.179,48.847,1.408,(-438.978,43.687,7.872),17.379),
        ("Gate","十舍东北",-442.283,86.418,1.636,(-446.356,83.166,7.24),19.571)):
        z=e.height(s.student_walk,x,y)
        if z is None:raise ValueError(("Off route",key))
        c.camera("Ridge"+key,"山坡宿舍 · "+label,(x,y,z+h),aim,lens)
    c.camera("RidgeAir","山坡宿舍 · 西向俯瞰",(-411.604,24.822,58.214),
             (-452.975,63.857,2.114),27.241)


def grille(c,path):
    p=c.part(a.COURT,"grille")
    for m,((x,y,h),(u,v,z)) in enumerate(zip(path,path[1:])):
        w=hypot(u-x,v-y)
        pitch=atan2(v-y,u-x)
        with p.at(x,y,h,pitch):
            n=ceil(w/2.31)
            dz=z-h
            for j in range(n+(m+2==len(path))):
                t=j/n
                p.box(w*t,.092,t*dz+.728,.077,.071,1.514,"iron")
                p.box(w*t,.092,t*dz+1.497,.096,.091,.072,"gunmetal")
            for b in (.141,1.176,1.298):
                p.tube((0.,.079,b),(w,.079,b+dz),.019,"teal",6)
            ticks=ceil(w/.116)
            for t in (np.arange(ticks)+.5)/ticks:
                if abs(n*t-round(n*t))*w/n<.038:continue
                p.box(w*t,.091,t*dz+.727,.018,.02,1.355,"iron")
                p.frustum(w*t,.091,t*dz+1.399,.031,.004,.074,"teal",4)
        c.obstacle(a.COURT,(x+u)*.5,(y+v)*.5,w,.243,min(h,z)-.078,1.618+abs(z-h),pitch)


def apron(c,s,label,i,lo,hi,front,H):
    from ribbons import triangulate,ground
    from entry_walk import grade
    from palm_walk import record
    port=sh.box(lo,front,hi,a.center(i,(lo+hi)/2))
    patch=port.difference(a.pavement(i))
    # Keep each existing change of slope on the common boundary.
    # Independent segment lengths on the two sides can miss a narrow
    # terrain triangle and cause a visible gap in the fascia.
    surface=c.part(a.KEY,"lane"+str(i))
    points=np.asarray(surface.vertices)[:,:2]
    near=sh.distance(sh.points(points),patch.boundary)<.00005
    side=sh.snap(patch.segmentize(.512),sh.MultiPoint(points[near]),.00005)
    xy,faces=triangulate(s,side)
    ground_z=ground(s,xy)
    edge=sh.distance(sh.points(xy),a.pavement(i))
    x,y=xy.T
    target=np.full(len(x),H)
    step=edge<.0001
    point=y-front<.0001
    for k in np.flatnonzero(~point):
        u,v=x[k],y[k]
        # Use the forward intersection. A second, orthogonal footpath
        # can be closer than the far end of a parking bay.
        ray=sh.LineString([(u,front),(u,a.center(i,u))])
        link=ray.intersection(a.pavement(i)).coords[0]
        z=e.height(s.student_walk,link[0],link[1]+.00019)
        if z is None:raise ValueError(("No gate tie",label,link))
        w=1. if step[k] else (v-front)/(link[1]-front)
        target[k]+=w*(z-H)
    top=grade(xy,faces,ground_z,np.maximum(ground_z+.053,target),point|step)
    if np.any(abs(target[point|step]-top[point|step])>.00015):
        raise ValueError(("Cut under shed",label,max(ground_z[point]-H)))
    pos=np.c_[xy,top]
    p=c.part(a.KEY,label)
    p.add(pos.tolist(),faces.tolist(),"flag_grey")
    record(s,pos,faces)
    pairs=faces[:,[0,1,1,2,2,0]].reshape(-1,2)
    _,idx,count=np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True,return_index=True)
    feet=np.c_[xy,ground_z-.131]
    q=c.part(a.KEY,"banks")
    for b,d in pairs[idx[count==1]]:
        if step[b] and step[d]:continue
        q.panel((pos[b],feet[b],feet[d],pos[d]),"cap_cold")
    s.reserve.append(patch.buffer(.349))
