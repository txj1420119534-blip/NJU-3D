"""Measured and interpolated tree rows, independent of the stock nursery."""
from math import pi
from random import Random
import court_planting as a
from court_tree import crown,small
from arbor import topiary


def build(c,s):
    key=c.group(a.KEY,"一至七舍 · 北坡树列与西侧林带","veg",
                "VR 3-12, 2-08, 2, 3-05",(-316.,-53.),"estimated crowns and stems, undetermined species")
    gen=Random("Pukou/3-12/understory")
    for points,first,end in ((a.TALL,0,3),(a.BROAD,3,7),(a.NARROW,7,9)):
        for i,(x,y,scale) in enumerate(points):
            num=first+(i+i//7)%(end-first)
            p=c.part(key,"tree"+str(num))
            if not p.vertices:
                crown(p,13204+num,num<3,(4,0,1,2,1,0,2,1,2)[num])
                if num>=7:
                    # Tighter where the flanks of the gables are close to
                    # the path. Keep root and trunk sections full width.
                    def taper(x,y,z):
                        w=min(max(0.,(z-1.41)/1.216),1.)
                        return (x*(1.-.598*w),y*(1.-.381*w),z*1.128)
                    p.vertices[:]=[taper(*v) for v in p.vertices]
            yaw=gen.uniform(-pi,pi) if num<7 else gen.uniform(-.22,.18)
            z=s.z(x,y)-.053
            c.instance(p,x,y,z,yaw,scale)
            side=(.675 if num<3 else .522)*scale
            c.obstacle(key,x,y,side,side,z-.132,3.742*scale)
    for label,points in (("band",a.BAND),("clipped",a.CLIPPED)):
        for i,(x,y,scale) in enumerate(points):
            p=c.part(key,label+str(i%2))
            if not p.vertices:
                r=Random(9871+i)
                if label=="band":small(p,r,2 if i%2 else 0)
                else:topiary(p,r,0 if i%2 else 2)
            z=s.z(x,y)-.076
            yaw=gen.uniform(-.12,.149) if label=="band" else gen.uniform(-pi,pi)
            c.instance(p,x,y,z,yaw,scale)
            size=(.261 if label=="band" else 1.861)*scale
            c.obstacle(key,x,y,size,size,z-.132,3.28 if label=="band" else 1.476*scale)
