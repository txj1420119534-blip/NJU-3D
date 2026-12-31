"""Reproject the western entrance and check passage through the bridge.

V129 supplies a second view from over the pool. Its pose uses the outer
envelope but none of these five heights. A17 and G14 determine a candidate
profile in the axial X-Z plane. All readbacks below use the installed mesh.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from verify import view,Measurements,hits,wing,rms
sys.path.insert(0,str(HERE))
from gardencheck import Audit,digest,shaft
import garden

# Pixel row numbers, top to bottom. Original images scaled to 1080 x 598
# (A17), 1160 x 652 (G14) and 947 x 533 (V at approximately 129 s).
# A17: west sill, G14: rear limit of the high soffit. Pairing these edges
# in the two photographs is a hypothesis, not an identified survey mark.
W=333.
E=297.9
CENTRE=57.
ROWS=[
    ('soffit','gate_garden east_arcade',(-43.597,8.584),E,322.7),
    ('rail_1','gate_garden',(-39.806,7.508),302.8,328.4),
    ('rail_2','gate_garden',(-46.679,7.785),305.9,331.4),
    ('fascia','gate_garden',(-39.704,6.092),313.7,343.3),
    ('underside','gate_garden',(-39.704,4.427),327.6,348.1)]


def axial(meta):
    west=view(meta,'HallA17')
    east=view(meta,'PondG14')
    if not np.allclose([west[3],east[3],west[4],east[4],west[8],east[8]],
                       [0.,180.,0.,0.,0.,0.],atol=1.e-6):
        raise ValueError('not axial')
    def solve(v,w):
        a=(west[7]-v)/west[5]
        b=(east[7]-w)/east[5]
        x=(east[2]-west[2]+west[0]*a+east[0]*b)/(a+b)
        return [x,west[2]+a*(x-west[0])]
    perturb=[solve(W+i,E+j) for i in (-2,2) for j in (-2,2)]
    return dict(pixel_rows=[W,E],intersection_xz_m=solve(W,E),
                plus_minus_2px_box_m=np.round([np.min(perturb,0),np.max(perturb,0)],4).tolist())


def sample_elevation(check,key):
    # Find an actual edge crossing the axis. Measure its height in image
    # space. Restrict selections to mesh edges in the named parts.
    c=view(check.meta,key)
    n=int(key=='PondV129')
    edges={}
    for part in ('east_arcade','gate_garden'):
        q=check.triangles(part)
        q=q[(q[:,:,1].min(1)<=CENTRE)&(q[:,:,1].max(1)>=CENTRE)]
        r=np.roll(q,-1,axis=1)
        keep=(q[:,:,1]<CENTRE)!=(r[:,:,1]<CENTRE)
        a,b=q[keep],r[keep]
        edges[part]=a+(b-a)*((CENTRE-a[:,1])/(b[:,1]-a[:,1]))[:,None]
    rows=[]
    for name,keys,point,e,v in ROWS:
        obs=(e,v)[n]
        def option(k):
            d=np.linalg.norm(edges[k][:,(0,2)]-point,axis=1)
            i=np.argmin(d)
            return float(d[i]),k,edges[k][i]
        err,k,xyz=min(option(k) for k in keys.split())
        if err>.086:raise ValueError((key,name,err))
        u=c[7]-(xyz[2]-c[2])*c[5]/(c[0]-xyz[0])
        rows.append(dict(key=name,source=k,mark=obs,pixel=round(float(u),4),
                         residual=round(float(u-obs),4),point=xyz.round(5).tolist(),
                         distance_m=round(err,5)))
    return dict(rows=rows,rms_px=rms([r['residual'] for r in rows]))


def from_pool(check,key):
    # Test along two image rows to the west side of the low roof. Clear
    # sheet glass transmits the ray. Tree leaves are potential obstructions.
    c=view(check.meta,key)
    widths,offset=(46,300.1) if key=='PondG14' else (41,326.1)
    coords=[(c[6]+p,offset+d) for p in np.linspace(-widths,widths,25) for d in (0.,1.1)]
    x=-56.
    targets=[(*wing(x,c[1]+(u-c[6])*(c[0]-x)/c[5]),
              c[2]+(c[7]-v)*(c[0]-x)/c[5]) for u,v in coords]
    res=hits(check.meta,check.raw,check.meta['cameras'][key]['eye'],targets,pad=.01)
    parts=Counter(r['part'] for r in res if r['blocked'])
    return dict(samples=len(targets),through=len(targets)-sum(parts.values()),
                first_obstructions=dict(parts),end_x_m=x)


def west_marks():
    # The previous registration called u=273 the inner corner of the
    # front face. At high magnification that reading is at the far end
    # of a shaded return. Preserve the earlier audit and name both edges.
    for j,side in enumerate((1.,-1.)):
        def add(key,part,x,r,z,L,R,axis=0,fit=True):
            return (key+str(j),part,(x,CENTRE+side*r,z),[L if j==0 else R],(axis,),fit and j==0)
        yield add('front','west_bond',-53.404,18.801,4.374,154,915)
        yield add('corner','west_bond',-53.404,13.61,4.374,259,812)
        yield add('return','west_bond',-52.135,13.61,4.374,277,795)
        yield add('red_side','gate_garden',-49.238,13.446,4.43,309,765)
        yield add('red_front','gate_garden',-41.925,13.446,4.43,362,711)
        yield add('red_end','gate_garden',-41.925,9.095,4.43,415,660)
        yield add('base','west_bond',-53.404,18.801,.424,458,457,1,False)
        yield add('lawn','gate_garden',-66.148,4.31,.021,286,800)
        yield add('grass','gate_garden',-66.148,4.31,.021,520,521,1,False)
        yield add('paving','gate_garden',-66.641,4.32,-.031,526,526,1)
        yield add('bed','gate_garden',-64.51,1.994,.054,438,637)
        yield add('bed_foot','gate_garden',-64.51,1.994,.054,502,502,1,False)


def connection(check):
    parts=['tianshu','tianshu_read','gate_garden','east_arcade']
    tris=np.vstack([check.triangles(k) for k in parts])
    full=shaft(tris,(-46.5,42.5,-43.33,71.5))
    h=garden.BRIDGE
    error=0.
    minimum=100.
    worst=None
    n=0
    # Include both sides of each threshold. Points exactly on a shared
    # edge would be ill-conditioned in the stored single precision grid.
    ys=np.r_[np.linspace(42.626,71.374,161),[43.389,43.391,70.609,70.611]]
    for x in np.linspace(-46.084,-43.865,13):
        for y in ys:
            z=full(x,y)
            gap=np.min(abs(z-h))
            overhead=z[z>h+.0001]
            if gap>.0001 or not len(overhead):raise ValueError((x,y,gap))
            error=max(error,float(gap))
            if overhead[0]-h<minimum:
                minimum=float(overhead[0]-h)
                worst=[float(x),float(y)]
            n+=1
    door=[]
    lo=tris.min(1)
    hi=tris.max(1)
    for y in (43.39,70.61):
        take=((lo[:,1]<y+.184)&(hi[:,1]>y-.184)&(hi[:,2]>h+.022)&(lo[:,2]<h+2.23))
        lhs=hi[take,0]
        rhs=lo[take,0]
        x=.5*sum(garden.PORTAL)
        if np.any((lhs>x)&(rhs<x)):raise ValueError(('spanning face',y))
        # Conservative width, enclosing all faces within 184 mm of the
        # opening in axis-aligned boxes including projecting handles.
        a=lhs[lhs<x].max()
        b=rhs[rhs>x].min()
        door.append(dict(y_m=y,left_m=round(a,5),right_m=round(b,5),width_m=round(b-a,5)))
    if minimum<2.23 or min(d['width_m'] for d in door)<1.7:
        raise ValueError((minimum,worst,door))
    return dict(parts=parts,level_m=h,samples=n,minimum_m=round(minimum,6),
                point_m=np.round(worst,5).tolist(),floor_error_mm=round(error*1000,6),doors=door)


def audit(site):
    model=Audit(site)
    check=Measurements(site)
    west=check.rows('HallA17',view(model.meta,'HallA17'),west_marks())
    if max(row['distance_to_hint_m'] for row in west['rows'])>.072:
        raise ValueError('check western ends')
    pools={k:dict(profile=sample_elevation(model,k),gap=from_pool(model,k))
           for k in ('PondG14','PondV129')}
    return dict(mesh=digest(site/'mesh.bin'),catalogue=digest(site/'campus.json'),
                west=west,opposed=axial(model.meta),pool=pools,bridge=connection(model))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path)
    p.add_argument('target',type=Path)
    args=p.parse_args()
    data=audit(args.site)
    with args.target.open('x') as f:
        json.dump(data,f,indent=1,ensure_ascii=False,allow_nan=False)
        f.write('\n')
    print(data['bridge'],data['opposed'],flush=True)
    for k,value in data['pool'].items():
        print(k,value,flush=True)
        if value['gap']['through']<30:raise ValueError('blocked gap')
