"""Fit street furniture and standing figures on actual paving triangles."""
from collections import Counter
from math import cos,sin

import numpy as np
from scipy.spatial import cKDTree
from geometry import rotate


def verge(s):
    """Three generated placements at the edges of the realigned pavement.

    Locate them in the adjacent building's local grid, before measuring Z.
    The corrections are in metres and independent of mesh and instance order.
    """
    edits=[
        ('community_gate',-17.354,-5.797,1.373,-.132),  # side return
        ('ren_yard',-29.202,-7.706,0.,-.60),           # narrow raised curb
        ('research_2',75.831,-226.345,.29,0.),         # pavement ends
    ]
    anchors={p.key:p.transforms[0] for p in s.parts if p.transforms}
    for key,u,v,du,dv in edits:
        if key not in anchors:continue
        X,Y,Z,A,_=anchors[key]
        U,V=rotate(u,v,A)
        dx,dy=rotate(du,dv,A)
        for p in s.parts:
            if not p.key.startswith('person_'):continue
            for j,(x,y,z,a,k) in enumerate(p.transforms):
                if abs(z-.036)<.01 and (x-X-U)**2+(y-Y-V)**2<.12**2:
                    p.transforms[j]=(x+dx,y+dy,z,a,k)


def samples(s):
    for p in s.parts:
        if not p.key.startswith('person_'):continue
        v=np.frombuffer(p.xyz,'<f4').reshape(-1,3)
        soles=v[v[:,2]<.0001]
        centres=[soles[soles[:,1]*sign>0,:2].mean(0) for sign in (-1,1)]
        for i,(x,y,z,a,k) in enumerate(p.transforms):
            rot=np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])*k
            yield p,i,np.c_[np.array(centres)@rot+[x,y],(z,z)]


def surfaces(s,points,*,below=.18,above=.12,exclude=()):
    q=cKDTree(points[:,:2])
    best=np.full(len(points),-np.inf)
    keys=['']*len(points)
    for p in s.parts:
        if (p.group.startswith(('07_','12_')) or p.key in exclude or p.key.startswith('canteen_17_guest_')
                or p.key in ('ridge_grass','reed')):continue
        v=np.frombuffer(p.xyz,'<f4').reshape(-1,3)
        f=np.frombuffer(p.faces,'<u4').reshape(-1,4)
        t=np.array(p.transforms,dtype=float)
        if not len(t) or not len(f):continue
        lo,hi=v.min(0),v.max(0)
        u,w=(hi[:2]+lo[:2])*.5
        radius=np.linalg.norm(hi[:2]-lo[:2])*.5
        c=np.cos(t[:,3])*t[:,4]
        d=np.sin(t[:,3])*t[:,4]
        centres=t[:,:2]+np.column_stack((c*u-d*w,d*u+c*w))
        found=q.query_ball_point(centres,radius*t[:,4]+.001)
        tri=None
        for j,ids in enumerate(found):
            if not len(ids):continue
            x,y,z,a,k=t[j]
            ids=np.array(ids)
            sel=points[ids]-[x,y,z]
            local=sel@np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])/k
            near=((local>=lo-[.0001,.0001,above/k])&(local<=hi+[.0001,.0001,below/k])).all(1)
            if not near.any():continue
            if tri is None:
                tri=v[np.vstack((f[:,:3],f[f[:,2]!=f[:,3]][:,[0,2,3]]))].astype(float)
                bot=tri.min(axis=1)
                top=tri.max(axis=1)
            for i,(X,Y,h) in zip(ids[near],local[near]):
                ok=((X>=bot[:,0]-.00002)&(X<=top[:,0]+.00002)
                    &(Y>=bot[:,1]-.00002)&(Y<=top[:,1]+.00002)
                    &(bot[:,2]<=h+above/k)&(top[:,2]>=h-below/k))
                if not ok.any():continue
                a,b,e=tri[ok].transpose(1,0,2)
                b,e=b-a,e-a
                n=np.cross(b,e)
                legal=(abs(n[:,2])>1e-5)&(abs(n[:,2])>.665*np.linalg.norm(n,axis=1))
                if not legal.any():continue
                a,b,e=a[legal],b[legal],e[legal]
                dx,dy=X-a[:,0],Y-a[:,1]
                det=n[legal,2]
                r=(dx*e[:,1]-dy*e[:,0])/det
                t1=(dy*b[:,0]-dx*b[:,1])/det
                hit=(r>=-.00002)&(t1>=-.00002)&(r+t1<=1.00002)
                dz=((a[:,2]+r*b[:,2]+t1*e[:,2])-h)*k
                keep=dz[hit&(dz>=-below)&(dz<=above)]
                if keep.size and keep.max()>best[i]:
                    best[i]=keep.max()
                    keys[i]=p.key
    return best.reshape(-1,2),keys


def furniture(s):
    """Seat feet, tyre bottoms and the parking stand must all bear on grade.

    Try the design position first. Only move laterally when the contacts
    span a kerb. If no level support exists, report it instead of tilting
    benches or stretching a shared prototype.
    """
    patterns={'bike':[(-.566,0),(.566,0),(-.057,.174),(0,0)],
              'bench':[(u,v) for u in (-.83,.83) for v in (-.214,0,.214)]}
    targets=[(p,i) for p in s.parts if p.key in patterns for i in range(len(p.transforms))]
    ignored={'huqiu_parking'}
    offsets=[(0.,0.)]
    for step in (.145,.257,.37,.495,.625,.74):
        for u,v in ((1,0),(-1,0),(0,1),(0,-1),(.707,.707),(-.707,.707),(.707,-.707),(-.707,-.707)):
            offsets.append((u*step,v*step))
    report=[]
    for choices in (offsets[:1],offsets[1:]):
        if not targets:break
        pending=[];samples=[]
        for p,i in targets:
            x,y,z,a,k=p.transforms[i]
            for du,dv in choices:
                for u,v in patterns[p.key]:
                    U,V=rotate(u*k+du,v*k+dv,a)
                    samples.append((x+U,y+V,z))
        dz,keys=surfaces(s,np.array(samples),below=.228,above=.171,exclude=ignored)
        dh=dz.ravel();cursor=0
        for p,i in targets:
            x,y,z,a,k=p.transforms[i]
            width=len(patterns[p.key])
            count=width*len(choices)
            q=dh[cursor:cursor+count].reshape(-1,width)
            ok=np.isfinite(q).all(axis=1)
            # A 3 mm spread alone is insufficient when three contacts
            # lie on the same side of a kerb. Check each residual.
            finite=q[ok]
            ok[ok]=(np.ptp(finite,axis=1)<.003)&(
                np.max(abs(finite-finite.mean(1,keepdims=True)),axis=1)<.00194)
            if ok.any():
                j=int(np.flatnonzero(ok)[0])
                u,v=rotate(*choices[j],a)
                rise=float(q[j].mean())
                p.transforms[i]=(x+u,y+v,z+rise,a,k)
                report.append(dict(key=p.key,index=i,offset_m=[u,v,rise],
                                   on=sorted(set(keys[cursor+j*width:cursor+(j+1)*width]))))
            else:pending.append((p,i))
            cursor+=count
        targets=pending
    if targets:raise ValueError(('unseated prop',[(p.key,i) for p,i in targets]))
    s.meta['furniture_contact']=report


def lamps(s):
    # The original bases extend 130 mm below grade at unit scale. Road
    # furniture shares a few metres with stairs, planters and later paving.
    # Keep small embed variations. Repair a buried or barely anchored foot.
    p,=[p for p in s.parts if p.key=='light']
    # The nineteenth canteen's west flower bed was added after the
    # street lights. Place the lamp 450 mm outside its stone edging,
    # on the apron. Match the bed by its local grid, not the object index.
    garden=next(q for q in s.parts if q.key=='canteen_19_garden')
    X,Y,_,t,_=garden.transforms[0]
    for i,(x,y,z,a,k) in enumerate(p.transforms):
        u,v=rotate(x-X,y-Y,-t)
        if abs(u-64.918)<.805 and 157.341<v<185.579:
            dx,dy=rotate(64.918-.794-.45,v,t)
            p.transforms[i]=(X+dx,Y+dy,z,a,k)
    points=np.array(p.transforms)[:,:3]
    if len(points)%2:points=np.vstack((points,points[-1]))
    dz,keys=surfaces(s,points,below=.38,above=.615,exclude={'huqiu_parking'})
    corrections=[]
    for i,(x,y,z,a,k) in enumerate(p.transforms):
        h=float(dz.ravel()[i])
        if not np.isfinite(h) or h>.24:raise ValueError(('lamp obstruction',i,keys[i],h))
        if abs(h)>.065:
            p.transforms[i]=(x,y,z+h,a,k)
            corrections.append(dict(index=i,on=keys[i],rise_m=h))
    s.meta['lamp_contact']=corrections


def place(s):
    furniture(s)
    lamps(s)
    verge(s)
    rows=list(samples(s))
    if not rows:return
    dz,keys=surfaces(s,np.concatenate([r[-1] for r in rows]))
    if not np.isfinite(dz).all():
        raise ValueError(('no support',[(p.key,i) for (p,i,_),v in zip(rows,dz)
                                         if not np.isfinite(v).all()]))
    for (p,i,_),offset in zip(rows,dz.mean(1)):
        x,y,z,a,k=p.transforms[i]
        p.transforms[i]=(x,y,z+float(offset),a,k)
    s.meta['street_contact']=dict(count=len(rows),
        changed_over_20mm=int((abs(dz.mean(1))>.02).sum()),
        surface_samples=dict(Counter(keys)),max_spread_m=float(np.max(np.ptp(dz,axis=1))))
