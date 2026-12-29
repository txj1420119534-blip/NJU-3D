"""Retain edition 05 triangulation. Refit part of North Garden without shearing pads.

Union of historic footprints and their entry aprons is rigid in Z. A screened
finite-element displacement field expresses a small correction to 05, not a new
survey. Secondary observations are passed only to the final report.
"""
import json
import sys
from pathlib import Path
import shapely as sh
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus4')]
import survey4 as historic
from terrain import plan, yard, move


def foot(b,entry=False):
    key=b['asset']
    if not key:
        return sh.Polygon(b['ring'])
    p=plan(key)
    if entry:p=p.union(yard(key))
    return move(p,b['pose'])


class Ground:
    """Find the native triangle and barycentric coefficients, preserving breaklines."""
    def __init__(self,raw):
        self.surface=s=raw['surface']
        self.v=np.array(s['vertices'])
        self.f=np.asarray(s['faces'])
        tri=self.v[self.f,:2]
        a,b,c=tri.transpose(1,0,2)
        self.area=.5*((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]))
        if np.min(self.area)<=0:
            raise ValueError('Terrain triangles must face up')
        self.mesh=sh.polygons(tri)
        self.tree=sh.STRtree(self.mesh)
        self.a=a
        self.u,self.vv=b-a,c-a
        self.z=self.v[:,2]

    def sample(self,p,report=False):
        q=np.asarray(p,dtype='f8')
        ids=np.full(len(q),-1,dtype='i4')
        i,j=self.tree.query(sh.points(q),predicate='intersects')
        ids[i]=j
        if min(ids)<0:
            raise ValueError(('Off ground mesh',q[ids<0][:6]))
        u,v=self.u[ids],self.vv[ids]
        d=q-self.a[ids]
        det=2*self.area[ids]
        s=(d[:,0]*v[:,1]-d[:,1]*v[:,0])/det
        t=(u[:,0]*d[:,1]-u[:,1]*d[:,0])/det
        weights=np.stack((1-s-t,s,t),axis=1)
        interp=coo_matrix((weights.ravel(),(np.repeat(np.arange(len(q)),3),self.f[ids].ravel())),
                          shape=(len(q),len(self.v))).tocsr()
        if report:return interp,ids
        return interp@self.z

    def derivatives(self):
        a,b,c=self.v[self.f,:2].transpose(1,0,2)
        def component(k):
            v=np.stack((b[:,k]-c[:,k],c[:,k]-a[:,k],a[:,k]-b[:,k]),axis=1)
            return coo_matrix(((v/(2*self.area[:,None])).ravel(),
                               (np.repeat(np.arange(len(a)),3),self.f.ravel())),shape=(len(a),len(self.v))).tocsr()
        return component(1),-component(0)


def constraints(raw,base):
    x,y=base.v[:,:2].T
    cut=(x<-139)|(x>122)|(y<-233)|(y>9)
    # Preserve the north terrace geometry, walls and original stair calibration.
    u,v=x*np.cos(.15872)+y*np.sin(.15872),y*np.cos(.15872)-x*np.sin(.15872)
    cut|=(abs(u)<27)&(v>-32)
    # Internal rims at Xin, Wu and East are basement cuts. They must move
    # together with the lining and house. The exterior rim is outside this patch.
    parents=np.arange(len(x))
    def tie(group):
        roots=np.unique(parents[group])
        if len(roots)>1:
            parents[np.isin(parents,roots)]=roots[0]
    pins={}
    points=sh.points(base.v[:,:2])
    for b in raw['buildings']:
        p=foot(b,True)
        if not sh.intersects(p,sh.box(-146,-241,132,17)):continue
        mask=sh.dwithin(points,p,.396)
        if b['asset'] and b['asset']!='north':
            # Interior triangles for asymmetric plinths and the last door step.
            triangles=base.tree.query(p.buffer(-.062),predicate='intersects')
            near=np.unique(base.f[triangles].ravel())
            mask[near[sh.dwithin(points[near],p,2.43)]]=True
        if not mask.any():continue
        tie(mask)
        pins[b['id']]=np.flatnonzero(mask)
    cut|=np.isin(parents,np.unique(parents[cut]))
    free=np.flatnonzero(~cut)
    ids,j=np.unique(parents[free],return_inverse=True)
    P=coo_matrix((np.ones(len(free)),(free,j)),shape=(len(x),len(ids))).tocsr()
    return P,pins


def foyer_grid(raw,base):
    """Section 58a, local working grade. Inferred slopes beyond the last step.

    Read the road band as ~19 m, not as a centimetre-accurate spot height.
    Solve relative rises as residuals to the same unknown building pad.
    """
    house=next(b for b in raw['buildings'] if b['id']==88778622)
    x,y,a=house['frame'][:3]
    rotation=np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
    code=[];data=[]
    # Leave bedding below the last tread for the stone apron in the assembly.
    for name,v,rel,width,w in [('front_step',-13.654,-1.557,5.90,68.),
                               ('forecourt',-15.533,-1.625,5.73,12.),
                               ('road',-18.756,-6.459,7.48,6.),
                               ('north_step',37.335,.891,3.49,14.),
                               ('back_walk',39.652,.924,3.94,7.)]:
        for u in np.linspace(-width,width,7):
            code.append((name,u,v,rel,w))
            data.append([u,v])
    # VR21 shows a high centre parapet and separate stairs on its two ends.
    # The western stair is one tread shorter on the cross-slope.
    for side,v,rel in [(-1,36.977,1.016),(1,37.348,.869)]:
        for u in np.linspace(-1.555,1.555,6):
            n='west_exit' if side<0 else 'east_exit'
            dx=5.918*side+u
            code.append((n,dx,v,rel,58.))
            data.append([dx,v])
    xy=np.array(data)@rotation+[x,y]
    if not np.allclose(xy[:7].mean(axis=0),np.array([0,-13.654])@rotation+house['frame'][:2]):
        raise ValueError('Grid lost foyer alignment')
    W=base.sample(xy,True)[0]
    C=base.sample(np.repeat([[x,y]],len(xy),axis=0),True)[0]
    # Avoid a two-stage datum: the edition 05 ground lies 6 mm below the slab.
    rel=np.array([k!='road' for k,*_ in code])
    K=W-diags(rel.astype(float))@C
    H=np.array([entry[3] for entry in code])+rel*(house['grade']-base.sample([[x,y]])[0])
    weights=np.array([entry[4] for entry in code])
    def report(z):
        out={}
        for k in dict.fromkeys(t[0] for t in code):
            ids=np.array([t[0]==k for t in code])
            err=(K@z-H)[ids]
            out[k]=[round(float(q),4) for q in err]
        return out
    return K,H,weights,report


def solve(raw,base,targets,points):
    P,pins=constraints(raw,base)
    W,_=base.sample(points,True)
    obs=W@P
    error=targets-W@base.z
    dx,dy=base.derivatives()
    gx,gy=dx@P,dy@P
    mass=np.bincount(base.f.ravel(),np.repeat(base.area/3,3),minlength=len(base.z))
    area=base.area
    A=P.T@diags(mass/(31.**2))@P
    # Discourage varying the shift between neighbouring facets. Scale by their
    # area. An adaptive second pass protects narrow edges and sliver triangles.
    weight=np.ones(len(area))
    # Preserve a broad elevation band around each manual reading. A small,
    # normalized disk discourages point-shaped wells at convenient vertices.
    from scipy.spatial import cKDTree
    tree=cKDTree(base.v[:,:2])
    spread=np.zeros(len(base.z))
    offset=np.zeros(len(base.z))
    for point,delta in zip(points,error):
        nodes=tree.query_ball_point(point,13.5)
        radius=np.linalg.norm(base.v[nodes,:2]-point,axis=1)
        w=np.exp(-.5*(radius/5.3)**2)*mass[nodes]
        if w.sum()<1.e-10:continue
        w=12.*w/w.sum()
        spread[nodes]+=w
        offset[nodes]+=w*delta
    A+=P.T@diags(spread)@P
    fit=9.
    rhs=fit*(obs.T@error)+P.T@offset
    section,observed,importance,report=foyer_grid(raw,base)
    residual=observed-section@base.z
    anchor=section@P
    A+=anchor.T@diags(importance)@anchor
    rhs+=anchor.T@(residual*importance)
    old=np.hypot(dx@base.z,dy@base.z)
    weight+=4*np.clip((old-.108)/.10,0,1)
    for _ in range(7):
        L=diags(area*weight)
        mat=A+gx.T@L@gx+gy.T@L@gy+fit*(obs.T@obs)
        q=spsolve(mat.tocsc(),rhs)
        dz=P@q
        grad=np.hypot(gx@q,gy@q)
        total=np.hypot(dx@(base.z+dz),dy@(base.z+dz))
        weight=weight*(1+np.maximum(0.,np.minimum(6.,grad/.061-1))+
                       np.maximum(0.,np.minimum(5.,(total-np.maximum(.184,old))/.031)))
    shifts={}
    for b in raw['buildings']:
        v=dz[pins[b['id']]] if b['id'] in pins else np.zeros(1)
        if np.ptp(v)>1.e-7:raise ValueError('Pad sheared')
        if abs(v[0])>1.e-7:
            key=b['asset'] or str(b['id'])
            shifts[key]=float(v[0])
            b['grade']+=float(v[0])
    if 'north' in shifts:
        raise ValueError('North changed')
    def stats(z):
        return dict(p95=float(np.percentile(z,95)),p99=float(np.percentile(z,99)),
                    steep_area_m2=float(area[z>.2].sum()),maximum=float(z.max()))
    return dz,dict(gradient_before=stats(old),gradient_after=stats(total),gradient_shift=stats(grad),
                   approach=dict(before=report(base.z),after=report(base.z+dz)),
                   changed_pads=shifts,changed_vertices=int(np.count_nonzero(abs(dz)>1.e-6)),
                   free_variables=int(P.shape[1]))


def adjust(raw):
    if raw['report']['terrain'].get('adjustment_06'):
        raise ValueError('Already adjusted')
    base=Ground(raw)
    xy,_=historic.register(raw)
    rows=historic.POINTS+historic.CHECK_Z
    n=len(historic.POINTS)
    pts=np.array([xy(u,v) for name,u,v,z in rows])
    targets=np.array([z-historic.DATUM for name,u,v,z in rows])
    before=base.sample(pts)
    dz,note=solve(raw,base,targets[:n],pts[:n])
    base.z[:]+=dz
    after=base.sample(pts)
    base.surface['vertices']=base.v.tolist()
    other=historic.ground(raw,pts)
    if np.max(abs(other-after))>.0001:
        raise ValueError('Sampling discrepancy')
    def residual(which):
        result={}
        for status,z in [('before',before),('after',after)]:
            err=(z-targets)[which]
            result[status]=dict(mean_abs_m=float(np.mean(abs(err))),max_abs_m=float(np.max(abs(err))),
                                rms_m=float(np.mean(err**2)**.5))
        return result
    note['controls']={name:dict(xy=p.tolist(),relative_m=z,before_m=u,after_m=v,
                                used=(i<n)) for i,((name,*_),p,z,u,v) in
                      enumerate(zip(rows,pts,targets,before,after))}
    note['fit']=residual(slice(n))
    note['check']=residual(slice(n,None))
    note['basis']='NJU 2017 T17 p.8 terrain bands over 05 ground. Nominal datum 25.5 m.'
    raw['report']['terrain']['adjustment_06']=note
    return note


if __name__=='__main__':
    raw=json.loads(Path(sys.argv[1]).read_text())
    note=adjust(raw)
    if len(sys.argv)>2:
        with Path(sys.argv[2]).open('x') as f:json.dump(raw,f,ensure_ascii=False,allow_nan=False)
    for k,v in note.items():
        if k not in ('controls','changed_pads'):print(k,v)
    print('moves',[(k,round(v,3)) for k,v in note['changed_pads'].items() if abs(v)>.02])
    for k,o in note['controls'].items():
        if abs(o['after_m']-o['before_m'])>.018:print(k,np.round([o['relative_m'],o['before_m'],o['after_m']],3))
