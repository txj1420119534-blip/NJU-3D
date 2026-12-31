"""Sanity checks on synthesized bay solids, fit witnesses and local clearances.

Distances are in the Nanyong axial frame. Use the complete campus stream
including transformed neighbours. A convex component is checked as a solid.
Open neighbouring faces are checked as triangles, not as solid buildings.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from crown import P,GLASS,FITTED,BACK,FRONT,TOP,LEFT,SEAM,T,TOE,renew,KEYS
from stair_frame import require,MODEL,SCENE
from stair_replay import digest,write,identity
from crown_fit import audit,diagnosis,n8,points,solve,VIEWS
from cheek_check import neighbours
from geometry import read_model,NAMES
import stair_native as native

TOL=2.e-5


def geom(v,f):
    # Each solid is isolated in the file, including the chamfered tiles.
    # Check closed manifold edges, planarity, orientation and convexity.
    face=v[f]
    edges=face[:,[1,2,3,0]]-face
    n=np.cross(edges[:,0],edges[:,1])
    require(np.min(np.linalg.norm(n,axis=1))>1e-9,'degenerate face')
    n=n/np.linalg.norm(n,axis=1)[:,None]
    d=n@v.T-(face[:,0]*n).sum(1)[:,None]
    require(np.max(abs(d[np.arange(len(f))[:,None],f]))<TOL,'warped quad')
    require(d.max()<TOL and (d.mean(1)<-1e-6).all(),'inward or concave')
    directed=Counter((int(a),int(b)) for row in f for a,b in zip(row,np.roll(row,-1)))
    require(len(directed)==len(f)*4 and
            all(directed[b,a]==1 and a!=b for a,b in directed),'nonmanifold edge')
    return v,n,edges.reshape(-1,3)


def shapes(block,plate_count=0):
    v,f,mat,where=block
    require(where.shape==(1,5),'multiple placements')
    a=b=i=0
    while a<len(v):
        m,k=(12,10) if 1<=i<=plate_count else (8,6)
        shell=v[a:a+m].astype(float)
        faces=f[b:b+k].astype(int)-a
        require(len(faces)==k and len(shell)==m and set(faces.flat)==set(range(m)) and
                len(set(mat[b:b+k]))==1,'solid range')
        yield i,NAMES[mat[b]],geom(shell,faces)
        a+=m
        b+=k
        i+=1
    require(b==len(f)==len(mat),'face count')


def triangle(t):
    x=t.astype(float)
    e=np.roll(x,-1,axis=0)-x
    return x,np.cross(e[0],e[1])[None],e


def overlap(a,b):
    """Minimum translation on unit separating axes, negative means clear."""
    A,na,ea=a
    B,nb,eb=b
    axes=np.vstack([na,nb,np.cross(ea[:,None,:],eb[None,:,:]).reshape(-1,3)])
    lengths=np.linalg.norm(axes,axis=1)
    keep=lengths>1e-12
    axes=axes[keep]/lengths[keep,None]
    x,y=A@axes.T,B@axes.T
    return float(min((x.max(0)-y.min(0)).min(),(y.max(0)-x.min(0)).min()))


def catalogue(packed):
    # Keep the north wall and all inherited southern beams as references.
    # The datums retained from the previous mesh are not new geometry.
    new=[]
    for key in sorted(packed):
        if key=='ridge_pair':
            continue
        for i,name,shape in shapes(packed[key][1],675 if key=='south_cheek' else 0):
            if key=='ridge_high' and i<463:
                continue
            new.append(((key,i,name),shape))
    return new


def broad(new):
    return (np.stack([s[0].min(0) for _,s in new]),np.stack([s[0].max(0) for _,s in new]))


def inner(new):
    low,high=broad(new)
    rows=[]
    count=0
    for i,(label,s) in enumerate(new):
        ids=np.flatnonzero(((high>low[i]+TOL)&(low<high[i]-TOL)).all(1))
        for j in ids[ids<i]:
            count+=1
            other,o=new[j]
            depth=overlap(s,o)
            if depth>TOL:
                rows.append((label,other,round(depth,7)))
    return count,rows


def external(new,site,packed):
    low,high=broad(new)
    data,source=read_model(site)
    info=dict(parts=[packed[p['key']][0] if p['key'] in packed else p for p in data['parts']])
    def streams(p):
        return packed[p['key']][1] if p['key'] in packed else source(p)
    seen=Counter()
    count=0
    rows=[]
    for key,face in neighbours(info,streams,low,high,0.):
        other=key[0]
        if other=='ridge_high' and key[2]>=463*6:
            continue
        seen[other]+=1
        ids=np.flatnonzero(((low<face.max(0)-TOL)&(high>face.min(0)+TOL)).all(1))
        if not len(ids):
            continue
        tri=triangle(face)
        for i in ids:
            label,s=new[i]
            count+=1
            depth=overlap(s,tri)
            if depth>TOL:
                rows.append((label,key,round(depth,7)))
    return dict(seen=dict(seen),checks=count,deep=rows)


def retained(groups,pcs,design):
    """New slices of existing orthogonal slabs stay in their old envelope."""
    source=groups[native.COMMON]|groups[native.ADD]
    result={}
    for k,end in [('ridge_pair',386),('ridge_high',463)]:
        _,(v,_,ma,where)=source[k]
        _,(xyz,_,mi,poses)=pcs[k]
        require(np.array_equal(where,poses),'changed placement')
        edit=dict(design['parts'][k]['edits'])
        at=0
        exact=trim=0
        for i,old in enumerate(v.reshape(-1,8,3)):
            action=edit.get(i)
            if action in ('terminal','omit behind return'):
                continue
            copies=2 if action=='split' and i in (244,245,416,417,490,491,492,493) else 1
            for _ in range(copies):
                a=xyz[at*8:(at+1)*8]
                require(np.array_equal(mi[6*at:6*at+6],ma[6*i:6*i+6]),'changed material')
                if action:
                    require(all(len(set(row))==2 for row in old.T)
                            and np.all(a>=old.min(0)-TOL) and np.all(a<=old.max(0)+TOL),
                            ('expanded cut',k,i))
                    trim+=1
                else:
                    require(np.array_equal(a,old),('vertex drift',k,i))
                    exact+=1
                at+=1
        require(at==end and end==exact+trim,'mapping')
        result[k]=dict(unchanged=exact,within=trim)
    return result


def stability():
    from corner_fit import examine,solve as corner
    from corner_skin import FITTING,X,Y,UPPER,LOWER
    require(np.max(abs(solve()-P))<1.e-7,'different fold')
    require(np.max(abs(corner(True)-FITTING))<1.e-6,'different corner')
    require(0.<FITTED-GLASS<.15 and abs(FITTED-FRONT-P[-2])<1.e-8,'reveal')
    built=np.array(P)
    built[-2]=GLASS-FRONT
    witnesses=points(built)
    old=n8()
    original=audit(old)
    corrected=audit(witnesses)
    for j,w in [(original,old),(corrected,witnesses)]:
        back=w[4].copy()
        back[1]=BACK if j is corrected else w[4,1]+1.33
        j['diagnosis']=diagnosis(w,back)
        j['rails']=[j[k]['rails']['rms'] for k in VIEWS]
    for k in VIEWS:
        require(corrected[k]['fit']['rms']<original[k]['fit']['rms'],'photograph '+k)
    require(corrected['diagnosis']['without']['rms']<original['diagnosis']['without']['rms']
            and corrected['diagnosis']['reassessed']['rms']<original['diagnosis']['reassessed']['rms'],
            'video withheld')
    edge=examine([X,Y,UPPER,LOWER,FITTING[-1]])
    for name in ('direct','F69','F69_relative_to_fold'):
        require(edge['built'][name]['rms']<edge['prior'][name]['rms'],'corner check '+name)
    return dict(n8=original,built=corrected,glass_offset_m=FITTED-GLASS,corner=edge)


def falsify(new,pcs):
    # Exercise contact, a narrow positive overlap, and a clear gap on a
    # sloping face, not just two axis-aligned boxes.
    tile=[s for label,s in new if label[0]=='south_cheek' and label[1]==3][0]
    delta=np.ptp(tile[0][:,1])
    shift=np.array([0.,delta,0.])
    def distance(v):
        return overlap(tile,(tile[0]+v,*tile[1:]))
    require(abs(distance(shift))<=TOL and distance(shift-[0,.002,0])>.001
            and distance(shift+[0,.002,0])<-.001,'tile tests')
    t=[s for label,s in new if label[0]=='ridge_high' and label[1]==467][0]
    require(overlap(t,t)>.001 and overlap(t,triangle(t[0][[0,1,2]]))<=TOL,'sloping face')
    p=pcs['south_cheek'][1]
    base=p[0][:8].astype(float)
    faces=p[1][:6].copy().astype(int)
    tests=[]
    for i in ('winding','missing','repeated','warped','collapsed'):
        v=base.copy()
        f=faces.copy()
        if i=='winding':
            f[1]=f[1,::-1]
        elif i=='missing':
            f=f[:-1]
        elif i=='repeated':
            f[-1]=f[0]
        elif i=='warped':
            v[4,2]+=.1
        else:
            v[1]=v[0]
        try:
            geom(v,f)
        except ValueError:
            tests.append(i)
        else:
            raise ValueError('accepted '+i)
    return tests


def inspect(site,stage):
    from corner_skin import refit
    identity(site)
    _,_,groups=native.read(site,stage)
    source=groups[native.ADD]|groups[native.COMMON]
    pcs,design=refit(source)
    require(set(pcs)==KEYS,'changes')
    preserved=retained(groups,pcs,design)
    observations=stability()
    new=catalogue(pcs)
    cases=falsify(new,pcs)
    total,bad=inner(new)
    print('self',len(new),total,len(bad),bad[:1],flush=True)
    require(not bad,'inside')
    result=external(new,site,pcs)
    print('neighbours',result['checks'],len(result['deep']),result['deep'][:1],flush=True)
    require(not result['deep'] and 'nanyong_windows' in result['seen'],'outside')
    extras={}
    for k,(p,row) in pcs.items():
        h=sha256()
        for arr in row:
            h.update(arr.tobytes())
        extras[k]=dict(sha256=h.hexdigest(),faces=p['faces'],vertices=p['vertices'])
    identity(site)
    return dict(scene=SCENE,model=MODEL,stage=native.TRIAL,changes=extras,design=design,
                preserved=preserved,negative=cases,observations=observations,eps_m=TOL,
                tested=len(new),internal_candidates=total,external=result,
                sources={f.name:digest(f) for f in [HERE/k for k in
                        ('crown_check.py','crown_fit.py','crown.py','corner_skin.py','corner_fit.py',
                         'return_glass.py','cheek.py','cheek_check.py','stair_native.py')]})


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    for k in ('site','stage','report'):
        ap.add_argument(k,type=Path)
    a=ap.parse_args()
    result=inspect(a.site,a.stage)
    write(a.report,result)
    require(json.loads(a.report.read_text())==json.loads(json.dumps(result,allow_nan=False)),'report')
    print(digest(a.report))
