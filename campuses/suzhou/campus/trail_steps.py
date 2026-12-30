"""Replace the steepest stretch of the south walk with a reversible stair.

The trace is map-based. No as-built stair count or profile is available.
All station numbers refer to the resampled centre of the n_lake route.
"""
from math import ceil
import numpy as np
from geometry import rotate,AXIS

# Station, authored finished height. Keep landings horizontal across the path.
LEVELS=((8,.461),(12,1.338),(16,2.731),(20,4.521),(24,6.622),
        (28,8.81),(32,10.914),(36,12.391))


def site_xy(A,N,a,k):
    """Interpolate the actual road edge, including shared endpoints."""
    i=int(a)
    return (A[i]+k*N[i])*(1.-(a-i))+(A[i+1]+k*N[i+1])*(a-i)


def build(s,A,N,center,left,right,side,width,shoulder):
    m=s.part('09_roads','wood_treads','庄里山南坡 | 林间石阶与平台 · 推定',tags=(58,))
    g=s.part('09_roads','wood_guard','庄里山南坡 | 扶手与灯带 · 推定',tags=(58,))
    lo,hi=LEVELS[0][0],LEVELS[-1][0]
    assert abs(width-1.06)<1e-5 and np.linalg.norm(A[hi]-A[lo])>34.
    spine=s.meta['south_hill']['spine']
    notes=[]
    for base,span,h in [(lo,-4,LEVELS[0][1]),(hi,6,LEVELS[-1][1])]:
        for j in range(abs(span)):
            i=base+j*(1 if span>0 else -1)
            for edge in [center,left,right,*side.values()]:
                edge[i,2]=h+(edge[i,2]-h)*j/abs(span)
            spine[i][2]=float(center[i,2])
    def xy(a,k):
        return site_xy(A,N,a,k)
    def point(a,k,h):
        return (*xy(a,k),h)
    def strip(mat,a,b,k,l,h,d,H=None):
        if H is None:H=h
        m.inclined(mat,[xy(a,k),xy(b,k),xy(b,l),xy(a,l)],[h,H,H,h],d)
    rail=[(lo-.44,LEVELS[0][1]+.112)]
    for (a,h),(b,H) in zip(LEVELS,LEVELS[1:]):
        n=ceil((H-h)/.17)
        r=(H-h)/n
        # Run ends about one metre before the next flight.
        v=np.linspace(a,b-.78,n+1)
        u=v[1]-v[0]
        notes.append(dict(start=a,end=b,z=h,top=H,count=n,going=float(u),rise=r))
        for j in range(a+1,b+1):
            center[j,2]=min(H,h+(j-a)*r/u+.5*r)
            spine[j][2]=float(center[j,2])
        for i in range(n+1):
            first,last=v[i],v[i+1] if i<n else b
            z=h+min(i+1,n)*r
            # Dark structural riser and separate cut stone surface.
            strip('lintel',first,last,-width,width,z-.038,1.28)
            strip('base',first,last,-width,width,z-.003,.039)
            color='sand' if i<n else 'stone'
            strip(color,first+.002,last-.002,-width,width,z,.004)
            if i<n:
                for off in (.028,.052):
                    strip('joint',first+off,first+off+.006,-width+.04,width-.04,z+.001,.004)
                strip('limestone',first,first+.016,-width,width,z+.0015,.045)
            H0=h+min(i,n)*r+.213
            H1=h+min(i+1,n)*r+.213
            rail.append((first,H0))
            for sign in (-1,1):
                k,l=sign*width,sign*(width+shoulder)
                strip('slate',first,last,k,l,H0-.061,1.36,H1-.061)
                strip('base',first,last,k,l,H0,.064,H1)
        rail.append((b,H+.213))
    # End extensions, distinct horizontal intermediate lengths, no breaks on bends.
    rail.append((hi+.435,LEVELS[-1][1]+.243))
    for sign in (-1,1):
        k=sign*(width+.129)
        last_post=-2.
        for index,((a,h),(b,H)) in enumerate(zip(rail,rail[1:])):
            if b-a<1.e-5:continue
            for z,w,d,material in [(.872,.082,.061,'teak'),(.81,.042,.067,'iron'),
                                    (.25,.023,.023,'steel'),(.56,.023,.023,'steel')]:
                g.beam(material,point(a,k,h+z),point(b,k,H+z),w,d)
            if index==0 or a-last_post>.889 or any(abs(a-i)<.001 or abs(a-i+.78)<.001 for i,z in LEVELS):
                last_post=a
                g.box('iron',*point(a,k,h+.176),.051,.051,1.271)
                g.box('steel',*point(a,k,h+.046),.096,.096,.109)
                if any(abs(a-i)<.001 for i,z in LEVELS):
                    g.box('iron',*point(a,k,h+.41),.106,.106,.204)
                    g.box('light',*point(a,k,h+.362),.109,.109,.065)
        for i,h in (rail[0],rail[-1]):
            g.tube('teak',point(i,k,h+.666),point(i,k,h+.879),.038,n=9)
        i,h=rail[-1]
        g.box('iron',*point(i,k,h+.164),.051,.051,1.326)
    marks={}
    for sign in (-1,1):
        marks[str(sign)]=[(*rotate(*xy(i,sign*.727),-AXIS),spine[i][2])
                          for i in range(lo-3,hi+6)]
    s.meta['south_hill'].update(steps=notes,sides=marks)
    return set(range(lo,hi))
