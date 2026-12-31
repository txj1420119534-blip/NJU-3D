"""Check front and return profiles in the final instanced meshes, in local metres."""
from math import sin,cos
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import loggia_mesh as mesh
from loggia_panels import limits,FOIL,HALF
from loggia_fit import side
from revision import require,checked
from check import tri,apply,shaft

def local(row,start,end,i):
    v,f,m,t=row
    x,y,w,d=mesh.extents(i)
    phi=mesh.ren.THETA
    c,s=cos(phi),sin(phi)
    R=np.array([[c,-s,0],[s,c,0],[0.,0.,1.]])
    O=np.array([*mesh.site(x,y-d),0.])
    pts=np.array([(apply(v,k)-O)@R for k in t[start:end]])
    require(len(pts)==end-start>0,'empty pose')
    return pts[:,tri(f)].reshape(-1,3,3)


def axis(t,dim):
    # Return the closest face along +y, +z or -x.
    a=t[:,:,[k for k in (0,1,2) if k!=dim]+[dim]]
    reach=shaft(a,(-99.,-99.,99.,99.))
    def first(x,z):
        s=reach(x,z)
        require(len(s)>0,('open ray',x,z))
        return float(s[0] if dim else s[-1])
    return first


def openings(t,i):
    x,y,w,d=mesh.extents(i)
    Y=axis(t,1)
    east=t[t[:,:,0].max(1)>w-1.]
    X=axis(east,0)
    count=0
    cases={}
    def probe(key,r,j,dx,dz,lo,hi):
        nonlocal count
        pos=mesh.centre(i,j)+dx
        z=mesh.sill(r)+dz
        h=Y(pos,z)
        require(lo<h<hi,('profile',i,key,r,j,dx,dz,h))
        cases.setdefault(key,[]).append(h)
        count+=1
    for j in range(13):
        for r in range(-1,mesh.COUNT[i]):
            hand=side(r)
            vent=r==-1
            wrap=r in (1,3) and j==0
            l,u,a,b=limits(hand,vent)
            high=2.421 if vent else 1.689
            # Recessed head, lower glass or grille, solid spandrel beside
            # the guard, and both lips of every non-wrapped aperture.
            def wall(x,z):
                probe('wall',r,j,x,z,FOIL-.0001,FOIL+.0001)
            def hole(x,z):
                if vent:probe('vent',r,j,x,z,.020,.21)
                else:probe('interior',r,j,x,z,.19,1.93)
            wall(l-.045,high)
            hole(l+.065,high)
            hole(u-.065,high)
            if not wrap:wall(u+.045,high)
            wall(a-.055,.56)
            wall(b+.055,.56)
            for dx in (a+.068,.117,b-.068):
                if vent:probe('vent',r,j,dx,.56,.020,.21)
                else:probe('guard',r,j,dx,.56,.0409,.0411)
            if not vent:
                probe('lip',r,j,.07,2.285,.19,1.99)
                probe('header',r,j,.07,2.32,-.175,-.02)
                if wrap:
                    hole(w-mesh.centre(i,j)-.4,high)
                    z=mesh.sill(r)
                    for dz,lo,hi in [(.398,-.001,.001),(1.708,.225,.228),(2.603,-.001,.001)]:
                        gap=w-X(.554,z+dz)
                        require(lo<gap<hi,('corner',i,r,dz,gap))
                        cases.setdefault('corner',[]).append(gap)
                        count+=1
    return dict(rays=count,intervals={k:[len(v),min(v),max(v)] for k,v in cases.items()})


def deck(t,get):
    # Two connected clear strips on the outdoor platform. Include the
    # commercial street, service frontage and covered entrance next door.
    i=2
    x,y,w,d=mesh.extents(i)
    pieces=[t]
    for key in ['ren_yard','ren_street','ren_goods_south']:
        row=get(key)
        pieces.append(local(row,0,len(row[-1]),i))
    tri_all=np.concatenate(pieces)
    clip=(tri_all[:,:,0].max(1)>-8.3-x)&(tri_all[:,:,1].min(1)<11.9)
    strip=tri_all[clip]
    lo=strip.min(1)
    hi=strip.max(1)
    cast=shaft(strip,(-9.-x,-6.,1.-x,12.))
    checks=[]
    for a,b,c,e in [(-7.98,.62,-1.105,2.3),(-3.577,.62,-1.105,11.369),
                    (-7.98,-5.63,-1.105,1.457)]:
        start=np.array([a-x,b,4.67])
        end=np.array([c-x,e,7.06])
        cut=(lo<end).all(1)&(hi>start).all(1)
        require(not cut.any(),('platform',start,strip[cut][:3].tolist()))
        h=[]
        for u in np.linspace(a+.02,c-.02,9):
            for v in np.linspace(b+.028,e-.028,12):
                rays=cast(u-x,v)
                z=rays[rays<4.67]
                require(len(z) and abs(z[-1]-mesh.GRADE)<.001,('deck height',u,v,z[-2:]))
                h.append(float(z[-1]))
        checks.append(dict(lower=start.tolist(),upper=end.tolist(),contacts=int(cut.sum()),
                      samples=len(h),height=[min(h),max(h)]))
    return checks


def inspect(data,get):
    sets=data['meta']['residence_sets']
    detail=data['meta']['loggias']
    require(detail['gauge']==mesh.fit.gauge(),'aperture gauge')
    results={}
    ends={mesh.FRONT+str(j):0 for j in range(4)}
    ends[mesh.FAN_KEY]=0
    for block in detail['blocks']:
        i=block['index']
        key=mesh.tower(i)
        ranges=sets[key]['ranges']
        parts=[]
        for name,(start,end) in ranges.items():
            if name in ends:
                require(ends[name]==start,'torn set')
                ends[name]=end
            parts.append(local(get(name),start,end,i))
        t=np.concatenate(parts)
        result=openings(t,i)
        if i==2:result['deck']=deck(t,get)
        result['triangles']=len(t)
        results[key]=result
    require(all(n==len(get(k)[3]) for k,n in ends.items()) and sum(ends.values())==215 and
            len(results)==3,'residence ranges')
    return checked(results)
