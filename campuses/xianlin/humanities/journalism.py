"""The red-brick alternation wraps around four radiused outer corners.

Only the finish line is faired. Slab and inner courtyard vertices stay on OSM.
"""
from bisect import bisect_right
from mathutils import Vector
from mathutils.geometry import interpolate_bezier


class Edge:
    def __init__(self,row):
        p = [Vector(row['vertices'][i]) for i in row['loops'][0]]
        # Short chamfers at the four ends of the two bars.
        ring=[]
        for i in (0,3,7,10):
            first,last=p[i],p[i+2]
            u=(first-p[i-1]).normalized()
            v=(p[(i+3)%len(p)]-last).normalized()
            reach=(last-first).length*.42
            ring.extend(interpolate_bezier(first,first+u*reach,last-v*reach,last,12))
            if i in (3,10):
                ring.append(p[i+3])
        self.v=ring
        self.s=[0.]
        self.n=[]
        for i,a in enumerate(ring):
            b=ring[(i+1)%len(ring)]
            direction=(b-a).normalized()+(a-ring[i-1]).normalized()
            self.s.append(self.s[-1]+(b-a).length)
            self.n.append(Vector((-direction.y,direction.x)).normalized())

    def at(self,s,offset):
        s %= self.s[-1]
        i=bisect_right(self.s,s)-1
        j=(i+1)%len(self.v)
        t=(s-self.s[i])/(self.s[i+1]-self.s[i])
        return self.v[i].lerp(self.v[j],t)+self.n[i].lerp(self.n[j],t)*offset

    def span(self,g,mat,start,end,front,back,z,h):
        body=[]
        faces=[]
        distance=self.s[-1]
        knots=[start,*sorted(t+shift for shift in (0,distance) for t in self.s[:-1]
                             if start+.001<t+shift<end-.001),end]
        for s in knots:
            p,q=self.at(s,front),self.at(s,back)
            k=len(body)
            body.extend(((*p,z),(*p,z+h),(*q,z+h),(*q,z)))
            if k:
                for j in range(4):
                    a,b=k+j,k+(j+1)%4
                    faces.append((a-4,a,b,b-4))
            else:
                faces.append((0,1,2,3))
        faces.append((k+3,k+2,k+1,k))
        g.add(mat,body,faces)


def press(g,row,base,h):
    arc=Edge(row)
    length=arc.s[-1]
    n=round(length/4.44)
    rhythm=length/n
    span=arc.span
    for level in range(1,4):
        z=base+level*h
        for i in range(n):
            start=(i+(.47 if level%2 else 0))*rhythm
            mid=start+rhythm*.36
            end=start+rhythm
            scene=('glass_silver','glass_blue','glass_sage','glass_shadow')[(i+level*3)%4]
            span(g,'purple_red',start,mid,-.159,.31,z,h)
            span(g,'shadow',mid,end,.154,.51,z,h)
            span(g,'purple_red',mid+.29,end-.28,-.141,.21,z,1.17)
            span(g,'darkmetal',mid,end,-.085,.21,z+1.17,.095)
            span(g,'purple_red',mid,end,-.142,.21,z+h-.73,.68)
            span(g,'darkmetal',mid,end,-.108,.032,z+h-.81,.105)
            span(g,scene,mid,end,.045,.089,z+1.25,h-2.03)
            span(g,'warmroom' if (i+level)%7==0 else 'cloth',mid,end,.112,.151,z+1.27,h-2.06)
            cross = mid+.735 if i%2==0 else end-.735
            for x in (mid,cross,end-.064):
                span(g,'darkmetal',x,x+.062,-.043,.104,z+1.25,h-2.02)
            span(g,'steel',mid,end,-.056,.106,z+1.85,.058)
            span(g,'darkmetal',min(mid,cross),max(mid,cross),-.056,.106,z+h-1.32,.065)
            span(g,'steel',start,end,-.136,.35,z+h-.05,.055)
    z=base+4*h
    for j in range(n*3):
        a,b = length*j/(n*3),length*(j+1)/(n*3)
        span(g,'nickel',a,b,-.193,.32,z,.136)
        span(g,'glass_silver',a,b,-.028,.015,z+.14,.77)
        span(g,'darkmetal',a,a+.052,-.084,.053,z+.119,.87)
        span(g,'steel',a,b,-.094,.051,z+.928,.073)
