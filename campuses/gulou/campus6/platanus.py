"""Platanus avenue. Lifted forks, exfoliating trunk, palmate sun and shade leaves.

The forks and branches are continuous sweeps. No image planes, alpha cards or
backdrop greenery. All measurements are models for the VR20/25/35 cross section.
"""
from math import tau,sin,cos,sqrt,pi
from random import Random
from mathutils import Vector
import numpy as np
from kit import Batch,COLOURS

COLOURS.update(
    plane_bark_old='8c8067',plane_bark_olive='a39576',plane_bark_young='ccbea6',
    plane_bark_sun='b4a88d',plane_bark_lichen='8a855b',plane_bark_red='a4866c',
    plane_bark_white='d7d2c3',plane_bark_wash='bcb9ad',plane_bark_twig='65513c',
    plane_leaf0='283e20',plane_leaf1='425a26',plane_leaf2='536727',
    plane_leaf3='738435',plane_leaf4='83953e',plane_leaf5='9d9c3f',
    plane_leaf6='a99135',plane_leaf7='b37826',plane_leaf8='b56227',
    plane_leaf9='94421b',plane_leaf10='763119',plane_seed='795135')

Z=Vector((0,0,1))


def stem(a,r,h=0):
    return Vector((r*cos(a),r*sin(a),h))


def branch(g,spine,radii,rng,quality,wash=False):
    sides=(5,7,11,17)[quality]
    # Run the same frame around each bend so bark joints do not flip.
    guide=Vector((1,0,0))
    layers=[]
    n=len(spine)
    phase=rng.uniform(0,tau)
    for i,(p,r) in enumerate(zip(spine,radii)):
        tangent=(spine[min(n-1,i+1)]-spine[max(0,i-1)]).normalized()
        if abs(tangent.dot(guide))>.95:guide=Vector((0,1,0))
        axis=tangent.cross(guide).normalized()
        guide=axis.cross(tangent).normalized()
        ring=[]
        for j in range(sides):
            a=j*tau/sides
            factor=1+.061*cos(5*a+phase+.25*i)+.044*sin(3*a+phase+i*.52)
            if wash and i<3:factor+=.15*cos(7*a+.255)*(.85-.18*i)
            point=p+(guide*cos(a)+axis*sin(a))*(r*factor)
            if wash and i==4:point+=Z*rng.uniform(-.064,.04)
            ring.append(point)
        layers.append(ring)
    start=len(g.v)
    g.v.extend(tuple(v) for ring in layers for v in ring)
    for i,(u,v) in enumerate(zip(layers,layers[1:])):
        for j in range(sides):
            a,b=j,(j+1)%sides
            lo=start+i*sides
            if wash and i<4:
                k='plane_bark_wash' if rng.random()<.113 else 'plane_bark_white'
            elif quality==0:k='plane_bark_twig'
            elif quality==1:k=rng.choice(['plane_bark_olive','plane_bark_old','plane_bark_old'])
            else:
                k='plane_bark_sun'
            g.f.append((lo+a,lo+b,lo+b+sides,lo+a+sides))
            g.m.append(k)
            # Patches sit just off the local surface and wrap around the branch.
            if quality<2 or (wash and i<4):continue
            for _ in range(rng.choice([4,5,6]) if quality==3 else (1 if rng.random()<.68 else 0)):
                ox,oy=rng.uniform(.02,.98),rng.uniform(.12,.88)
                ext=rng.uniform(.08,.331)
                h=rng.uniform(.03,.22)
                normal=((u[b]-u[a]).cross(v[a]-u[a])).normalized()
                def pos(x,y):
                    return tuple(u[a].lerp(u[b],x).lerp(v[a].lerp(v[b],x),y)+normal*.005)
                points=[pos(ox,oy)]
                count=10 if quality==3 else 7
                for l in range(count):
                    angle=l*tau/count
                    r=rng.uniform(.45,1.22)
                    points.append(pos(ox+ext*cos(angle)*r,oy+h*sin(angle)*r))
                tint=rng.choice(['plane_bark_lichen','plane_bark_young','plane_bark_young','plane_bark_old','plane_bark_red'])
                g.add(tint,points,[(0,l+1,(l+1)%count+1) for l in range(count)])
    j0=start+(n-1)*sides
    g.f.append(tuple(range(j0,j0+sides)));g.m.append('plane_bark_olive')


def palmate(g,p,theta,reach,slope,bend,k):
    axis=stem(theta,reach,slope*reach)
    right=stem(theta-pi/2,reach*.885,bend*reach)
    # Cupped five-lobed silhouette. One end of the petiole is the folded base.
    q=p-axis*.32
    pts=[tuple(p+axis*.021),tuple(q+right*.746+Z*(reach*.27)),
         tuple(p+axis*.066+right*.496),tuple(p+axis*.72+right*.851+Z*(reach*.159)),
         tuple(p+axis*.449+right*.212),tuple(p+axis*1.17-Z*(reach*.077)),
         tuple(p+axis*.461-right*.211),tuple(p+axis*.719-right*.85+Z*(reach*.079)),
         tuple(p+axis*.044-right*.519),tuple(q-right*.732+Z*(reach*.186)),
         tuple(p-axis*.638)]
    # Face up for diffuse shading, backfaces still catch transmitted sunlight.
    g.add(k,pts,[(0,j,j+1) for j in range(1,10)]+[(0,10,1)])


def branchlet(g,p,a,hue,rng,cluster=1.):
    u=rng.uniform
    for j in range(3):
        theta=a+2.09*j+u(-.4,.4)
        end=p+stem(theta,u(.433,.884)*cluster,u(-.373,.512))
        elbow=p.lerp(end,.63)+stem(theta+1.2,u(-.11,.11),u(-.134,.057))
        branch(g,(p,elbow,end),(.019,.011,.0047),rng,0)
        local=hue+rng.choice([-1,0,0,1])
        size=u(.135,.194)
        for i in range(16):
            heading=theta+i*2.39996+u(-.45,.45)
            t=.17+i*.063
            root=p.lerp(end,min(1.,t))
            edge=root+stem(heading,u(.032,.316),u(-.106,.142))
            if not i%6:g.rod('plane_bark_twig',root,edge,.0051,.43,4)
            k=max(0,min(10,local+rng.choice([-2,-1,0,0,1,2])))
            palmate(g,edge,heading+u(-.72,.72),size*u(.74,1.086),
                    u(-.936,.548),u(-.68,.668),'plane_leaf'+str(k))
        if rng.random()<.173:
            b=end+stem(theta,.019,-.174)
            g.rod('plane_bark_twig',end,b,.0028,1,3)
            g.ball('plane_seed',*b,.021,.021,.019,6,3)


class WesternPlane(Batch):
    def mesh(self,name,palette):
        m=super().mesh(name,palette)
        smooth=np.array([k.startswith('plane_bark') and len(f)==4 for k,f in zip(self.m,self.f)],dtype=bool)
        m.polygons.foreach_set('use_smooth',smooth)
        m.update()
        return m


def specimen(seed):
    g=WesternPlane()
    r=Random(seed*427+12907)
    u=r.uniform
    phase=u(0,tau)
    # Raised bollings are placed at different heights, typical of repeated pruning.
    rise=u(3.25,4.212)
    tilt=stem(phase+.673,u(.135,.635))
    top=tilt+Z*rise
    levels=(-.148,.081,.321,.679,1.214,1.911,2.57,rise-.371,rise)
    axis=[Z*z+tilt*(z/rise)**2+stem(phase+z*1.33,.061*sin(z)) for z in levels]
    scale=u(.779,1.115)
    branch(g,axis,[v*scale for v in (.612,.518,.433,.39,.367,.344,.331,.357,.391)],r,3,True)
    for j in range(7):
        a=phase+j*tau/7
        root=[stem(a,.228,.289),stem(a,.429,.113),stem(a+.13,.681,.034),stem(a+.23,u(.934,1.39),-.082)]
        branch(g,root,[.141,.136,.074,.029],r,1)
    # Each scaffold carries a candelabrum with high lateral foliage.
    arms=4+r.randrange(2)
    basecolour=[3,4,3,5,2,4,6,4][seed%8]
    for j in range(arms):
        a=phase+j*tau/arms+u(-.245,.245)
        p=top-Z*u(.02,.36)
        tip=p+stem(a,u(1.728,2.989),u(1.628,3.534))
        bow=stem(a+u(-1.24,1.18),u(.191,.692))
        mid=p.lerp(tip,.437)+bow+Z*u(-.495,.255)
        elbow=p.lerp(tip,.711)+.76*bow+Z*u(-.444,.333)
        bulge=p.lerp(mid,.45)+stem(a+1.44,u(-.22,.227),u(-.12,.11))
        branch(g,(p,bulge,mid,elbow,tip),(.251,.247,.205,.158,.193),r,2)
        for i in range(4):
            direction=a+(i-1.5)*1.047+u(-.385,.385)
            start=mid if i==3 else tip
            reach=u(2.623,4.429)
            lift=u(.992,2.355) if i==3 else u(2.151,4.96)
            stop=start+stem(direction,reach,lift)
            q=start.lerp(stop,.518)+stem(direction+1.215,u(-.561,.599),u(-.149,.465))
            node=q.lerp(stop,.611)+stem(direction-1.33,u(-.422,.355),u(-.411,.354))
            branch(g,(start,q,node,stop),(.132,.092,.063,.033),r,2)
            tone=basecolour+r.choice([-1,0,0,0,1,1])
            for h in range(5):
                head=direction+2.4*h+u(-.595,.415)
                start2=q if h<2 else node if h==2 else stop
                point=start2+stem(head,u(.843,2.18),u(.318,2.26) if h<4 else u(1.242,3.056))
                middle=start2.lerp(point,.49)+stem(head+1.53,.218,u(-.29,.071))
                branch(g,(start2,middle,point),(.052,.034,.017),r,1)
                for m in range(3):
                    f=head+2.4*m+u(-.426,.586)
                    start3=point if m else middle
                    end=start3+stem(f,u(.455,1.25),u(-.234,1.546))
                    branch(g,(start3,end),(.024,.011),r,0)
                    branchlet(g,end,f,tone+(m==2),r,u(.81,1.27))
    return g
