"""Re-open wing and street meshes, test the trees, holes and kerbs."""
import argparse
import json
from math import pi
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from assemble import digest,index
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from check import wing_mesh,tri,shaft,apply
from geometry import read_model,COLOR,AXIS
import garden


class Audit:
    def __init__(self,site):
        self.meta,self.raw=read_model(site)
        self.parts=index(self.meta)

    def data(self,k):
        return self.raw(self.parts[k])

    def triangles(self,k,mat=None):
        v,f,m=wing_mesh(self.data(k))
        if mat is not None:
            f=f[m==COLOR[mat]]
        return v[tri(f)].astype(float)

    def placements(self):
        for k in self.parts:
            if self.parts[k]['group']=='07_landscape_assets':
                *_,t=self.data(k)
                for i,(x,y) in enumerate(garden.local(t)):
                    if -91.<x<-60. and -8.<y<148. and t[i,2]<.7:
                        yield k,i,x,y


def slice3(a,dim,level):
    """Intersections of triangle edges with a plane."""
    b=np.roll(a,1,1)
    cross=(a[:,:,dim]<level)!=(b[:,:,dim]<level)
    r,s=a[cross],b[cross]
    return r+(s-r)*((level-r[:,dim])/(s[:,dim]-r[:,dim]))[:,None]


def clip_band(tris,lo,hi):
    # For every clipped triangle, the greatest distance is attained at
    # a retained vertex or one of the two sets of section endpoints.
    inside=tris[(tris[:,:,2]>=lo)&(tris[:,:,2]<=hi)]
    return np.vstack((inside,slice3(tris,2,lo),slice3(tris,2,hi)))


def foliage(tris,centre,lo,hi):
    pts=clip_band(tris,lo,hi)
    if not len(pts):raise ValueError('missing tree section')
    return np.max(np.linalg.norm(pts[:,:2]-centre,axis=1))


def holes(site):
    conf=site.meta['meta']['porch']['garden']
    shell=site.triangles('gate_garden')
    check=shaft(shell,(-54.,44.,-46.,70.))
    glass=np.vstack([site.triangles('gate_garden',m) for m in ('sky','clear')])
    main=glass[(np.ptp(glass[:,:,1],axis=1)>3.)&(np.ptp(glass[:,:,0],axis=1)<.06)
               &(np.max(glass[:,:,2],axis=1)>10.44)]
    glass_limit=main[:,:,0].min()
    deck=site.triangles('tianshu','step')
    deck=deck[(np.abs(deck[:,:,1].mean(1)-57.)<13.)&
              (deck[:,:,2].min(1)>10.)]
    dx=deck[:,:,0].min()
    dz=deck[:,:,2].min()
    out=[]
    for X,Y,h in conf['trees']:
        key='west_tree_s' if Y<57. else 'west_tree_n'
        if key not in site.parts:key='leaf_1_lspec'
        v,f,m,t=site.data(key)
        xy=garden.local(t)
        tree=np.flatnonzero(np.linalg.norm(xy-[X,Y],axis=1)<.0001)
        if len(tree)!=1 or abs(t[tree[0],2]-h)>1.e-5:
            raise ValueError('tree not centred')
        a=apply(apply(v,t[tree[0]]),(0.,0.,0.,-AXIS,1.))
        pts=a[tri(f)]
        radii=[foliage(pts,[X,Y],lo,hi) for lo,hi in [(4.398,5.379),(5.379,6.44)]]
        delta=(np.array([conf['clear_radius_m']*np.cos(pi/64.),
                         (conf['hole_radius_m']+.03)*np.cos(pi/32.)])-radii)
        # Compare the eastern extent of the crown to actual faces in the
        # glazed bay. Allow another 150 mm for the transom and subframe.
        near=clip_band(pts,5.261,dz)
        if np.max(abs(near[:,1]-57.))>=13.34:
            raise ValueError('crown reaches curtain return')
        glass_gap=glass_limit-.15-near[:,0].max()
        upper=clip_band(pts,dz,12.2)
        deck_gap=dx-upper[:,0].max() if len(upper) else None
        obstruction=0
        margins=[]
        # Rays across 128 radii, through 7 fractions within the void,
        # then into the annular trim and out to the roof beyond.
        for j in range(128):
            angle=(j+.5)*pi/64
            def at(r):
                z=check(X+r*np.cos(angle),Y+r*np.sin(angle))
                return z[(z>4.25)&(z<5.46)]
            for k in range(7):
                obstruction+=int(bool(len(at((conf['clear_radius_m']-.013)*k/6))))
            if not len(at(conf['hole_radius_m']-.023)):
                raise ValueError('gap in ring')
            z=at(conf['hole_radius_m']+.112)
            if len(z)<2:raise ValueError('gap in slab')
            margins.append(z.max()-z.min())
        out.append(dict(position_m=[X,Y,h],height_m=round(float(a[:,2].max()),4),
                   obstructed=obstruction,void_probes=896,rim_probes=128,slab_probes=128,
                   crown_radius_m=np.round(radii,5).tolist(),
                   glass_allowance_m=round(float(glass_gap),4),
                   deck_allowance_m=round(float(deck_gap),4) if deck_gap is not None else None,
                   min_gap_m=np.round(delta,5).tolist(),min_slab_m=round(float(min(margins)),5)))
    return out


def occupied(triangles):
    f=triangles[:,:,:2]
    good=abs((f[:,1,0]-f[:,0,0])*(f[:,2,1]-f[:,0,1])-
             (f[:,1,1]-f[:,0,1])*(f[:,2,0]-f[:,0,0]))>1.e-9
    return sh.union_all(sh.polygons(f[good]))


def road(base,site):
    key='link_east_inner'
    before=base.data(key)
    after=site.data(key)
    edge=garden.local(before[0])[:,1]
    outside=(edge<=garden.TAPER[0,0])|(edge>=garden.TAPER[-1,0])
    if (not np.array_equal(before[0][outside],after[0][outside]) or
            any(not np.array_equal(a,b) for a,b in zip(before[1:],after[1:]))):
        raise ValueError('drive tie-in or topology changed')
    old=base.triangles(key,'asphalt')
    path=site.triangles(key,'asphalt')
    mask=(np.max(path[:,:,1],1)>-6.)&(np.min(path[:,:,1],1)<146.)
    old,path=old[mask],path[mask]
    lane=occupied(path)
    def width(t,y):
        a=slice3(t,1,y)[:,0]
        return a.min(),a.max()
    grid=np.arange(-5.5,145.,.25)
    stations=np.array([width(path,y) for y in grid])
    span=stations[:,1]-stations[:,0]
    slope=np.gradient(stations.mean(1),grid)
    # Estimate width measured normal to the local tangent.
    orth=span/np.hypot(slope,1.)
    distance=[]
    for k,i,x,y in site.placements():
        if k.startswith(('light','leaf','shrub','seat','bike')):
            pt=sh.Point(x,y)
            distance.append((sh.distance(pt,lane),k,i,x,y))
    fronts={}
    for k in ('gate_garden','east_forecourt','yuanhe_verge','link_east_wood'):
        if k not in site.parts:continue
        faces=site.triangles(k)
        faces=faces[np.max(faces[:,:,2],1)>-.042]
        # A conservative bound includes the lower vertices of bevels.
        faces=faces[(np.min(faces[:,:,0],1)<-60.)&(np.max(faces[:,:,0],1)>-90.)]
        overlap=sh.area(sh.intersection(lane,occupied(faces)))
        fronts[k]=round(float(overlap),6)
    return dict(unchanged_vertices=int(outside.sum()),total_vertices=len(outside),
        section_count=len(grid),min_normal_width_m=round(float(min(orth)),5),
        width_range_m=[round(float(min(span)),4),round(float(max(span)),4)],
        centre_old_m=width(old,57.),centre_new_m=width(path,57.),
        overlaps_2d_m2=fronts,stationary_count=len(distance),
        nearest=[dict(point=[round(float(x),3),round(float(y),3)],kind=k,index=int(i),
                      distance_m=round(float(r),4)) for r,k,i,x,y in sorted(distance)[:5]])


def inspect(before,after):
    a,b=Audit(before),Audit(after)
    if b.meta['meta']['forecourt']['axis']!=57.:
        raise ValueError('changed frame')
    result=dict(mesh=digest(after/'mesh.bin'),road=road(a,b),trees=holes(b))
    print(json.dumps(result,ensure_ascii=False),flush=True)
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('before',type=Path)
    ap.add_argument('after',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    result=inspect(args.before,args.after)
    with args.out.open('x') as dst:
        json.dump(result,dst,ensure_ascii=False,indent=1,allow_nan=False)
        dst.write('\n')
    road=result['road']
    if min(r['distance_m'] for r in road['nearest'])<.25 or max(road['overlaps_2d_m2'].values())>.001:
        raise ValueError('check intersections with the travel lane')
    if any(r['obstructed'] or min(r['min_gap_m'])<.02 or
           r['glass_allowance_m']<.02 or
           (r['deck_allowance_m'] is not None and r['deck_allowance_m']<.02)
           for r in result['trees']):
        raise ValueError('inspect tree opening and branches')
