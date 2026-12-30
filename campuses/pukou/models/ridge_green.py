"""Raised beds, evergreen masses and small trees behind the dorms."""
from math import ceil,cos,sin,tau
from random import Random

import numpy as np
import shapely as sh

from arbor import spray,topiary
from court_tree import crown,small
from monument_check import profile
from ribbons import ground,triangulate
from materials import MAT
import terraces as a


def soil(c,s,i,crest,back):
    k=c.part(a.GREEN,"ground"+str(i))
    q=c.part(a.GREEN,"backfill")
    xyz=np.asarray(crest,float)
    path=sh.LineString(xyz[:,:2])
    inside=path.offset_curve(.121,join_style="mitre")
    shape=sh.Polygon([*inside.coords,*back])
    if not shape.is_valid or shape.intersects(a.pavement(i)):raise ValueError(("Behind wall",i))
    s.reserve.append(shape.buffer(1.28))
    nodes,faces=triangulate(s,shape.segmentize(.573))
    foot=ground(s,nodes)
    t=sh.line_locate_point(path,sh.points(nodes))
    ps=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(xyz[:,:2],axis=0),axis=1))]
    target=np.interp(t,ps,xyz[:,2])-.119
    pos=np.c_[nodes,target]
    k.add(pos.tolist(),faces.tolist(),"turf_ash" if i==9 else "turf_straw")
    pairs=faces[:,[0,1,1,2,2,0]].reshape(-1,2)
    _,idx,count=np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True,return_index=True)
    feet=np.c_[nodes,np.minimum(foot,target)-.299]
    for b,d in pairs[idx[count==1]]:
        q.panel((pos[b],feet[b],feet[d],pos[d]),"soil")
    return pos.astype("f4").astype(float)[faces]


def prepare(c,s):
    c.group(a.GREEN,"山坡宿舍 · 挡墙后与道路树丛","veg","VR 3-01 · 3-13 · 3-05",
            (-444.884,65.123),confidence="Estimated extents, crown heights and trees.")
    ledges=(soil(c,s,9,a.BANK9,a.RETURN9),soil(c,s,10,a.BANK10[::-1],a.RETURN10[::-1]))
    fill=np.vstack(ledges)
    def root(x,y):
        z=s.z(x,y)
        if x<-442. or x>-430. or y<36.6 or y>81.2:return z
        return max(z,float(profile(fill,np.array([[x,y]]),False)[0]))
    s.ridge_soil=root


def winter(c,s):
    """Branching tree between the two hedges, no leaves in 3-01."""
    p=c.part(a.GREEN,"winter")
    x,y,z=a.TREE
    floor=s.ridge_soil(x,y)
    rise=z-floor
    r=Random(11341)
    def branch(u,yaw,reach,angle,rad,n):
        v=u
        shade="trunk_brown" if n<3 else "trunk_grey"
        da=yaw
        phi=angle
        for j in range(4):
            da+=r.uniform(-.372,.341)
            phi+=r.uniform(-.19,.177)
            unit=np.array([cos(da)*sin(phi),sin(da)*sin(phi),cos(phi)])
            w=v+unit*reach*.25
            p.tube(v,w,rad*(1.-.178*j),shade,7 if n>2 else 5,end=rad*(.846-.178*j))
            if n>0 and j>0:
                side=1. if j%2 else -1.
                branch(w,da+side*r.uniform(.736,1.411),reach*r.uniform(.39,.62),
                       min(1.219,phi*.417+r.uniform(.314,.894)),rad*(.623-.092*j),n-1)
            v=w
    stem=[np.array(t) for t in ((0.,0.,-.346),(.033,.011,1.248),(.141,.053,3.292),
          (.059,.065,5.282),(-.103,.015,6.461),(-.196,.134,7.517),(-.122,.211,8.259))]
    starts=(.122,.109,.086,.076,.054,.031,.021)
    for j,(b,d) in enumerate(zip(stem,stem[1:])):
        p.tube(b,d,starts[j],"trunk_ash" if j<3 else "trunk_grey",9,end=starts[j+1])
    for j in range(10):
        age=.704+j*.043
        k=2+j//3
        f=(.29*j)%1.
        o=(1.-f)*stem[k]+f*stem[k+1]
        branch(o,.725+j*2.39996,1.966/age,.882-.038*j,.051-.0026*j,2 if j>6 else 3)
    branch(stem[-1],.739,1.402,.167,.016,2)
    low=min(v[2] for v in p.vertices)
    top=max(v[2] for v in p.vertices)
    p.vertices=[(u*.841,v*.883,h*rise/top) for u,v,h in p.vertices]
    c.instance(p,x,y,floor,0.,1.)
    c.obstacle(a.GREEN,x,y,.302,.316,floor+low,6.874)
    s.free(x,y,2.801,2.821)


def plant(c,s):
    r=Random(731693)
    winter(c,s)
    tall=[]
    for j in range(4):
        p=c.part(a.GREEN,"tree"+str(j))
        if j==0:crown(p,2827,False,2)
        elif j==1:crown(p,6382,False,0)
        else:
            small(p,Random(7248+j),2 if j==2 else 0)
            p.vertices=[(x*.859,y*.928,.991*z) for x,y,z in p.vertices]
        tall.append(p)
    for i,row in enumerate((a.ROW9,a.ROW10)):
        for j,(x,y,size) in enumerate(row):
            z=s.ridge_soil(x,y)
            small_tree=(j<=1 or i==0 and j==2 or i==1 and j<6)
            type_=(2 if small_tree else 0)+j%2
            yaw=r.uniform(-.278,.227) if small_tree else r.uniform(0.,tau)
            c.instance(tall[type_],x,y,z,yaw,size)
            side=.289 if small_tree else .441
            c.obstacle(a.GREEN,x,y,side,side,z-.191,3.418*size)
            s.free(x,y,3.01,3.07)
    shrubs=[]
    for j in range(3):
        p=c.part(a.GREEN,"bush"+str(j))
        small(p,Random(28689+j),[2,0,2][j])
        # Fill the gap below the slender stems. Use a short, splayed
        # trunk and irregular interlocking foliage for the understorey.
        p.vertices=[(x*.758,y*.624,.199*z+.58*max(0.,z-1.42)) for x,y,z in p.vertices]
        p.materials=[MAT["bark"] if k==MAT["whitewash"] else k for k in p.materials]
        shrubs.append(p)
    for i,(x,y,q) in enumerate((*a.BUSH9,*a.BUSH10)):
        z=s.ridge_soil(x,y)
        c.instance(shrubs[i%3],x,y,z,r.uniform(0.,tau),q)
        c.obstacle(a.GREEN,x,y,.62*q,.607*q,z-.121,2.103*q)
        s.free(x,y,1.16,1.161)

    hedges(c,s)
    backdrop(c,s)
    trailers(c)


def hedges(c,s):
    r=Random(520279)
    kit={}
    # Each prototype has a low shaded core and separately lit sprays.
    # Increase the slenderness, keeping openings by the two stone posts.
    for i in range(3):
        for j in range(2):
            p=c.part(a.GREEN,"clip"+str(2*i+j))
            tone=((2,0),(2,0),(2,2))[i][j]
            topiary(p,Random(7761+i+7*j),tone)
            x,y,z=np.asarray(p.vertices).T
            height=z*(.723,1.25,2.087)[i]
            if i==2:
                height+=np.clip(height*.67,0.,.318)-.64*np.maximum(0.,height-2.93)
            p.vertices=np.c_[x*(.481,.674,.57)[i],y*(.441,.643,.665)[i],height].tolist()
            if i==2:
                # Fine shoots at native scale. The stretched core alone
                # would leave long triangular highlights by the stairs.
                f=Random(126643+j)
                for k in range(422):
                    t=k*2.399963
                    h=f.uniform(.143,3.4)
                    radius=.73*(1.-.37*((h-1.852)/1.727)**4)
                    base=(cos(t)*radius*.942,sin(t)*radius,h)
                    spray(p,f,base,t,f.choice((1,2,2,3)) if h>2 else f.choice((0,1,2)),
                          tone,f.uniform(.086,.156))
            if tone==0 or i==2:
                shade={MAT[f"leaf{tone}_{k}"]:MAT[f"leaf2_{max(0,k-1)}"] for k in range(5)}
                p.materials=[shade.get(mat,mat) for mat in p.materials]
            kit[i,j]=p
    for step,k,points in a.HEDGES:
        path=sh.LineString(points)
        n=ceil(path.length/step)
        if k==2 and path.bounds[1]<49.:k=1
        for xy in sh.get_coordinates(sh.line_interpolate_point(path,np.linspace(0.,path.length,n+1))):
            x,y=xy+r.uniform(-.073,.084)
            size=r.uniform(.879,1.093)
            z=s.ridge_soil(x,y)
            t=r.uniform(-tau,tau)
            c.instance(kit[k,r.randrange(2)],x,y,z,t,size)
            length=(.784,1.022,.991)[k]*size
            c.obstacle(a.GREEN,x,y,length,length,z-.18,(.96,1.679,2.307)[k]*size,t)
        s.reserve.append(path.buffer(1.191))


def backdrop(c,s):
    from landscape import broadleaf
    kit=[]
    for i,shade in enumerate((2,4,7)):
        p=c.part(a.GREEN,"west"+str(i))
        broadleaf(p,Random(3922+i),shade,True,True)
        x,y,z=np.asarray(p.vertices).T
        # Broader forest-grown form than the clipped trees on the road.
        p.vertices=np.c_[1.412*x,1.293*y,z].tolist()
        # The dark cores are visible between sprays; keep them cool.
        tint={MAT[f"leaf{shade}_{j}"]:MAT[f"leaf2_{max(0,j-1)}"] for j in range(5)}
        accent={MAT[f"leaf{shade}_{j}"]:MAT[f"leaf{shade}_{max(0,j-1)}"] for j in range(5)}
        # Preserve whole clusters, with only a few exposed tips in
        # warm colour. Avoid uniformly red and yellow crowns at distance.
        p.materials=[(accent if sin(j*.017+i*1.438)>.813 else tint).get(k,k)
                     for j,k in enumerate(p.materials)]
        kit.append((p,z.max()))
    for x,y,H,i in a.WEST_ROW:
        z=s.z(x,y)
        p,h=kit[i]
        q=(H-z)/h
        c.instance(p,x,y,z,y*2.39996%tau,q)
        c.obstacle(a.GREEN,x,y,.512*q,.512*q,z-.296,4.369*q)
        s.free(x,y,3.236,3.236)


def trailers(c):
    """Low leafy edge falling over the masonry, visible from Lixing."""
    p=c.part(a.GREEN,"climbers",1)
    r=Random(922451)
    path=np.asarray(a.BANK9)
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path[:,:2],axis=0),axis=1))]
    def at(d):return np.array([np.interp(d,length,row) for row in path.T])
    # Keep the upper edge at the stone, with a denser tail in the bend.
    for d in np.arange(8.014,length[-1]-.132,.082):
        o=at(d)
        b=at(d+.083)-at(d-.083)
        normal=np.array([b[1],-b[0],0.])
        normal/=np.linalg.norm(normal)
        yaw=np.arctan2(normal[1],normal[0])
        w=1.-abs(2.*(d-8.014)/(length[-1]-8.014)-1.)
        t=r.uniform(.497,1.16)*(.311+.813*w)+.208
        last=o-.276*normal+[0.,0.,-.137]
        count=ceil(t/.119)
        for j in range(count+2):
            v=(j-1)/count
            h=.13-.04*v+.123*w if j==0 else .089-v*t
            cur=o+normal*(r.uniform(.093,.145) if j else -.108)+[0.,0.,h]
            p.tube(last,cur,.008 if j<4 else .005,"trunk_olive",4)
            last=cur
            shade=2 if j%5 or v>.42 else 0
            start=cur+normal*.041
            k=r.choice((1,2,2,3)) if j<3 else r.choice((0,0,1,1,2))
            if r.random()<.74:
                p.oval(*cur,.109,.125,.144,f"leaf{shade}_{max(0,k-1)}",5,3,r,.914)
            for a1 in (-.887,.853):
                spray(p,r,start,yaw+a1,k,shade,r.uniform(.078,.151))
