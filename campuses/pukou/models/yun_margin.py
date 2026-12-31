"""Visible, editable limits of the northwestern court and Yun Lake."""
from math import ceil,hypot,atan2

import numpy as np
import shapely as sh

from north_entrance import plank
import yun_edge as e


def perimeter(c,s):
    """White northern return and a permeable west fence in 2-17 right."""
    ring=list(s.boundary.exterior.coords)
    pairs=[(a,b) for a,b in zip(ring,ring[1:]) if e.replaced(a,b)]
    if not pairs:return
    key=c.group("yunFence","侨康路白墙与永固路栏杆","prop",
                "2-17 R · 3-05 L · 3-13 F · guide · estimated",(-793.18,266.34),"estimate")
    p=c.part(key,"wall")
    q=c.part(key,"ironwork",1)
    for a,b in pairs:
        white=b in e.WHITE
        length=hypot(b[0]-a[0],b[1]-a[1])
        count=max(1,ceil(length/(4.327 if white else 3.71)))
        angle=atan2(b[1]-a[1],b[0]-a[0])
        def pos(i):
            k=i/count
            x,y=a[0]+k*(b[0]-a[0]),a[1]+k*(b[1]-a[1])
            return x,y,s.z(x,y)
        for i in range(count):
            u,v=pos(i),pos(i+1)
            x,y,z=pos(i+.5)
            if white:
                plank(p,u,v,-.593,.261,.311,"concrete")
                plank(p,u,v,.261,1.995,.211,"white_tile")
                plank(p,u,v,1.995,2.119,.278,"pale")
                q.box(*u[:2],u[2]+1.078,.142,.257,1.968,"clad",angle)
            else:
                plank(p,u,v,-.552,.366,.328,"rock")
                plank(p,u,v,.366,.432,.382,"stone")
                p.box(*u[:2],u[2]+1.053,.306,.362,2.15,"clad",angle)
                q.box(*u[:2],u[2]+2.077,.417,.416,.138,"pale",angle)
                for h in (.582,1.859):plank(p,u,v,h-.032,h+.032,.079,"rail")
                for j in range(1,16):
                    x0,y0,z0=pos(i+j/16)
                    q.box(x0,y0,z0+1.209,.028,.047,1.539,"iron",angle)
            c.obstacle(key,x,y,length/count+.019,.364,min(u[2],v[2])-.207,
                       2.47+abs(u[2]-v[2]),angle)
        s.reserve.append(sh.LineString([a,b]).buffer(.921))


def pond(c,s):
    """A horizontal water mesh with a continuous stone rim.

    Offsets run from water to soil. The folded section hides the edge
    of the water in the stone, also at the curved corners. The crest
    is provisional and the foot continues below the DEM at low water.
    """
    lake,z=s.lakes[e.LAKE]
    key=c.group("yunLake","云湖 · 水面与驳岸","terrain",
                "w89782243 · 2-17 R · 3-05 L · Sentinel-2 2024–26",
                lake.centroid.coords[0],"estimate")
    p=c.part(key,"water")
    p.prism(lake,z-.317,z,"lake_green")
    m=c.part(key,"bank")
    q=c.part(key,"coping",1)
    ring=np.array(lake.exterior.coords)[:-1]
    tangent=np.roll(ring,-1,axis=0)-np.roll(ring,1,axis=0)
    outward=tangent[:,::-1]*[1.,-1.]
    outward/=np.linalg.norm(outward,axis=1)[:,None]
    def ribbon(part,a,b,aa,bb,material):
        n=len(ring)
        points=[]
        for off,h in ((a,b),(aa,bb)):
            points.extend((x,y,z+h) for x,y in ring+off*outward)
        faces=[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
        part.add(points,faces,material)
    ribbon(m,-.163,-.594,-.163,.178,"granite_wet")
    ribbon(m,-.163,.178,-.091,.219,"rock")
    ribbon(m,-.091,.219,.417,.219,"granite")
    ribbon(m,.417,.219,.461,.168,"rock")
    ribbon(m,.461,.168,.473,-.654,"rock")
    ribbon(m,.473,-.654,-.163,-.594,"rock")
    for a,b,v,w in zip(ring,np.roll(ring,-1,axis=0),outward,np.roll(outward,-1,axis=0)):
        steps=max(1,round(np.linalg.norm(b-a)/.798))
        for i in range(steps):
            k=i/steps
            pt=a+(b-a)*k
            normal=v+(w-v)*k
            left=pt-normal*.116
            right=pt+normal*.413
            q.girder(left,right,z+.212,z+.221,.015,"granite_wet")
    for name,title,a,b,lens in [
        ("YunWater","岸石与公寓倒影",(-727.02,108.34,2.042),(-744.56,141.94,11.63),21),
        ("YunEdge","西岸回望",(-785.14,124.29,3.857),(-757.71,141.332,6.5),24),
        ("YunOver","云湖与两岸宿舍",(-630.5,49.,116.),(-723.4,132.35,7.),25)]:
        c.camera(name,title,a,b,lens)
