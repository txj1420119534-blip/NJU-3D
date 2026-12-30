"""Estimated woodland stairs, supported cross slopes and junctions.

Reversible changes to the road strips. The terrain, north loop and west
entrance to the pavilion retain their independently tested mesh stations.
No stair counts or profiles have been surveyed on this side of the hill.
"""
from math import ceil
import numpy as np
from geometry import rotate,AXIS
from knoll_frame import roads

# Station indices at approximately 1.49 m. One rest per four stations on
# long staircases. Heights are computed for the cross section, not the axis.
STAIRS=((10,38),(141,161),(171,195),(246,266),(308,388),(412,504))
GUARDS=((7,43),(93,198),(238,266),(275,389),(397,557))


def section(t,A,N,w):
    h=np.array([[t.ground(*(v+r*u)) for v,u in zip(A,N)]
                for r in np.linspace(-w,w,7)])
    top=h.max(0)+.176
    smooth=np.convolve(np.pad(top,2,mode='edge'),[.086,.22,.388,.22,.086],'valid')
    return np.maximum(top,smooth),h.min(0)


def build(net,key,p,A,N,center,left,right,side,w,shoulder):
    s,t=net.s,net.t
    shore=key=='crest'
    data=roads(net)
    fork,stair=data['fork'],data['stair']
    report=s.meta['south_hill'].setdefault('rim',dict(north=data['north'],
                                        fork=fork,stair=stair))
    m=s.part('09_roads','rim_'+key,'魁星湖 | 南岸护坡' if shore else '庄里山 | 南环石阶和挡墙',
             tags=(53 if shore else 58,))
    g=s.part('09_roads','rim_rail_'+key,'庄里山 | 湖边坡道扶手' if shore else '庄里山 | 山路护栏',
             tags=(53 if shore else 58,))
    n=len(A)
    h,low=section(t,A,N,w+.047)
    along=np.arange(n)
    if not shore:
        assert (fork,stair,n)==(268,392,577),(fork,stair,n)
        h[fork]=4.821
        h[fork-1]=(h[fork]+h[fork-2])*.5
        h[fork+1:fork+6]=np.maximum(h[fork+1:fork+6],h[fork]-.254*np.arange(1,6))
        fade=np.clip(np.minimum(np.minimum(along,n-1-along)/5.,(abs(along-stair)-.45)/3.48),0.,1.)
        flights=STAIRS
        rails=GUARDS
    else:
        # Raised apron across the existing left/right cross slope.
        h=np.maximum(h,4.828-.268*np.maximum(along-1,0))
        fade=np.minimum(1.,(n-1-along)/6.)
        flights=[]
        rails=[(2,18)]
    for edge in (center,left,right,*side.values()):
        edge[:,2]=edge[:,2]*(1.-fade)+h*fade
    if not shore:
        top=t.ground(*A[stair])+.144
        for edge in (center,right,side[-1]):
            edge[stair-2:stair+1,2]=top+np.array([-.315,-.034,.011])
    # A joined strip with common edges, even over the sharpest plan turns.
    def xy(a,r):
        j=min(int(a),n-2)
        return (A[j]+N[j]*r)*(j+1.-a)+(A[j+1]+N[j+1]*r)*(a-j)
    def strip(part,mat,a,b,l,r,z,depth,H=None):
        if H is None:H=z
        pts=[xy(a,l),xy(b,l),xy(b,r),xy(a,r)]
        part.inclined(mat,pts,[z,H,H,z],depth)
    notes=[]
    replaced=set()
    lips={}
    for lo,hi in flights:
        assert (hi-lo)%4==0
        for i in range(lo,hi,4):
            a,b=(i,i+4) if h[i]<h[i+4] else (i+4,i)
            dh=float(h[b]-h[a])
            count=ceil(dh/.1675)
            rise=dh/count
            end=b-(b-a)*.173
            run=(end-a)/count
            assert .257<abs(run)*1.47 and rise<.168,(a,b,run,rise)
            notes.append(dict(bottom=a,top=b,start=float(h[a]),finish=float(h[b]),
                              rise=rise,run=run,count=count,landing=end))
            for j in range(i,i+5):
                if j in (a,b):continue
                center[j,2]=h[a]+min(dh,(.5+(j-a)/run)*rise)
            for j in range(count+1):
                u=round(a+run*j,10)
                v=round(u+run,10) if j<count else b
                z=h[a]+min(j+1,count)*rise
                # A single cap at each tread. The nosing has two draining cuts.
                strip(m,'lintel',u,v,-w,w,z-.058,2.61)
                strip(m,'stone' if j==count else 'sand',u,v,-w,w,z,.061)
                if j<count:
                    k=1 if run>0 else -1
                    strip(m,'step',u,u+k*.038,-w,w,z+.003,.049)
                    for d in (.053,.072):
                        strip(m,'joint',u+k*d,u+k*(d+.006),-w+.044,w-.044,z+.002,.004)
            lips[a]=(h[a]+.184)
            lips[end]=lips[b]=h[b]+.184
            for j in range(i+1,i+4):
                lips[j]=h[a]+min(dh,(j-a)/run*rise)+.184
            replaced.update(range(i,i+4))
    # Use the original road maker on the short, tapered ties. The full
    # width is level elsewhere and the retaining wall reaches the hillside.
    for j in range(n-1):
        if min(fade[j],fade[j+1])<.999999:continue
        if j not in replaced:
            strip(p,'gravel' if shore else 'earth',j,j+1,-w,w,h[j],.176,h[j+1])
            replaced.add(j)
        for i in (j,j+1):
            lips.setdefault(i,h[i]+.112)
        edges=[j]+[x for x in lips if j<x<j+1]+[j+1]
        for a,b in zip(edges,edges[1:]):
            for side0 in (-1,1):
                if shore and j<2 or not shore and side0<0 and fork-2<=j<fork+2:
                    continue
                u,v=side0*w,side0*(w+shoulder)
                z,Z=lips[a],lips[b]
                depth=max(.661,float(max(z,Z)-min(low[j],low[j+1]))+.934)
                strip(m,'base',a,b,u,v,z-.068,depth,Z-.068)
                strip(m,'limestone',a,b,u,v,z,.076,Z)
    for lo,hi in rails:
        marks=sorted([a for a in lips if lo<=a<=hi])
        for sign in (-1,1):
            r=sign*(w+.131)
            for i,pt in enumerate(marks):
                x,y=xy(pt,r)
                z=lips[pt]
                if pt==int(pt):
                    g.box('iron',x,y,z+.412,.052,.052,.984)
                    g.box('steel',x,y,z+.047,.126,.126,.114)
                    if int(pt)%8==1:
                        g.box('iron',x,y,z+.469,.116,.119,.234)
                        g.box('light',x,y,z+.432,.123,.12,.053)
                if i==0:continue
                q=marks[i-1]
                for mat,d,breadth in [('steel',.318,.033),('iron',.646,.033),
                                      ('iron',.854,.053),('teak',.926,.089)]:
                    g.beam(mat,(*xy(q,r),lips[q]+d),(x,y,z+d),breadth,breadth*.863)
    def world(i,r):
        return [*rotate(*xy(i,r),-AXIS),float(center[i,2])]
    report[key]=dict(centre=[world(i,0.) for i in range(n)],
          left=[world(i,.713) for i in range(n)],right=[world(i,-.713) for i in range(n)],
          flights=notes,width=2*w,guards=list(rails))
    return replaced
