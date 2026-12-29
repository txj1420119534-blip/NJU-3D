"""East field alignment from guide M2, video V127 and fixed canopy pillars.

The projected track tests only sample the near bend. Its curvature contains
little information about the orientation of the two straights. Read that on
the guide; test the approximate centre and axis again with Sentinel-2.
"""
from math import cos,sin,radians,degrees,atan2
from pathlib import Path
import sys
import json
import argparse
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from canopyfit import observations,as_built
from field_frame import PORTICO,VIEWS
from forumfit import project
from geometry import AXIS,wing,read_model
from visibility import hits
from check import apply,tri,wing_mesh

# Both guide images rendered in the teaching grid, 5 pixels/m, origin
# x=-60 d=190. Corners NW NE SE SW on the football touch lines.
GUIDES=dict(M1=[(107,66.8),(446.4,98),(400,618),(58.9,591)],
            M2=[(129.9,62.77),(460,87.6),(420.61,600.44),(90.9,575.6)])
# White stripes from elevation 1330 down, full 3840 pixel width sampled
# at 1520 x 329. Each row ends at the outer white stripe, lane number 8.
SCAN=[
    (72,[572,621,670,718,768,817,867,918,970]),
    (86,[508,571,634,695,757,818,880,942,1005]),
    (95,[459,530,600,669,740,810,879,951,1022]),
    (109,[366,451,538,621,705,788,871,955,1039]),
    (120,[292,386,482,576,672,766,860,954,1047]),
    (136,[167,284,398,507,619,729,838,947,1056]),
    (146,[87,216,341,462,583,703,822,941,1060]),
    (161,[108,243,389,527,662,797,930,1062]),
    (183,[109,271,436,596,754,909,1063]),
    (191,[58,226,401,571,735,900,1062]),
    (222,[59,265,466,665,863,1054]),
    (238,[194,413,629,844,1051]),
    (305,[176,464,749,1024])]
LAMP=(1073.,33.)
Z=-.032
BASE=np.array(VIEWS[1][-1])
DATA=np.array([(x,y,9-len(row)+i) for y,row in SCAN for i,x in enumerate(row)])
PIXELS=(DATA[:,:2]+.5)*[1920/1520,415/329]+[-.5,664.5]
RADII=36.525+DATA[:,2]*1.22
USED=(DATA[:,2]%2==0)&(DATA[:,1]<=222)
PILLARS=observations(np.r_[VIEWS[0][-1],PORTICO,BASE],1)


def guide(corners):
    (a,b),(c,d),(e,f),(g,h)=corners
    angles=[degrees(j) for j in (atan2(d-b,c-a),atan2(f-h,e-g),atan2(a-g,h-b),atan2(c-e,f-d))]
    centre=np.mean(corners,axis=0)/5+[-60.,190.]
    return dict(angle_deg=float(np.mean(angles)),directions_deg=np.round(angles,4).tolist(),
                centre_xd=centre.round(4).tolist())


def ground(camera,pixels,z=Z):
    x,y,h,az,el,f,u,v=camera
    a,b=map(radians,(az,el))
    look=np.array([cos(a)*cos(b),sin(a)*cos(b),sin(b)])
    right=np.array([sin(a),-cos(a),0.])
    ray=look+(np.array(pixels)-[u,v])@np.stack((right,-np.cross(right,look)))/f
    assert (ray[:,2]<0.).all()
    return ([x,y]+ray[:,:2]*((z-h)/ray[:,2:]))*[1,-1]


def camera(t):
    c=BASE.copy()
    c[[2,4]]=t[2:]
    return c


def delta(t,p=PIXELS):
    return np.linalg.norm(ground(camera(t),p)-t[:2],axis=1)-RADII


def facade(c,used):
    rows=[q for q in PILLARS if q[-1]==used]
    return project(c,[q[2] for q in rows])-[q[3] for q in rows]


def rms(v):
    return round(float(np.sqrt(np.mean(np.sum(v*v,axis=1) if v.ndim==2 else v*v))),5)


def solve():
    guides={k:guide(v) for k,v in GUIDES.items()}
    b=radians(guides['M2']['angle_deg'])
    # Unknowns = north curve centre, camera height and pitch. Lock the
    # tripod x,y, lens, principal point and heading of the canopy solution.
    seed=np.array([-1.13,216.,BASE[2],BASE[4]])
    base=delta(seed)
    jac=np.hypot(*[(delta(seed,PIXELS+r)-base)/.05 for r in ([.05,0.],[0.,.05])])
    def err(t):
        return np.r_[(t-seed)/[.92,1.86,.29,1.28],facade(camera(t),True).ravel()/5.6,
                     delta(t)[USED]/(10.8*jac[USED]+.017)]
    sol=least_squares(err,seed)
    assert sol.success
    t=sol.x
    c=camera(t)
    center=t[:2]+np.array([-sin(b),cos(b)])*42.195
    return dict(guides=guides,north_xd=t[:2].round(6).tolist(),centre_xd=center.round(6).tolist(),
                pose=c.round(6).tolist(),angle_delta_deg=round(degrees(b),6),
                facade_px=[rms(facade(c,u)) for u in (True,False)],
                lane_radial_m=[rms(delta(t)[mask]) for mask in (USED,~USED)],
                lane_samples=[int(mask.sum()) for mask in (USED,~USED)])


def near_pixel(camera,p,uv):
    """Closest projected segment and perspective-correct model position."""
    a,b=np.roll(p,1,axis=0),p
    phi,h=map(radians,camera[3:5])
    direction=np.array([cos(phi)*cos(h),sin(phi)*cos(h),sin(h)])
    z=(b-camera[:3])@direction
    zz=np.c_[np.roll(z,1),z]
    valid=zz.min(1)>.16
    a,b,zz=(v[valid] for v in (a,b,zz))
    A,B=project(camera,a),project(camera,b)
    e=B-A
    t=np.clip(np.sum((uv-A)*e,axis=1)/np.sum(e*e,axis=1),0.,1.)
    offsets=A+e*t[:,None]-uv
    j=int(np.argmin(np.sum(offsets**2,axis=1)))
    w=np.array([1-t[j],t[j]])/zz[j]
    return offsets[j],(a[j]*w[0]+b[j]*w[1])/w.sum()


def clearance(data,read):
    """Conservative solid check over the full lane width, not just a path.

    Project every triangle that crosses the vertical band. The farthest
    point from the tangent axis is a vertex. Compute the nearest over the
    convex projection, so that long thin interferences are also counted.
    """
    import shapely as sh
    ref=read(next(p for p in data['parts'] if p['key']=='lane_stripes'))[-1][0]
    a=float(ref[3])
    rot=np.array([[cos(a),-sin(a)],[sin(a),cos(a)]])
    centre=sh.LineString([(0.,-42.195),(0.,42.195)])
    tested=0
    faults=[]
    for part in data['parts']:
        v,f,_,poses=read(part)
        r=np.linalg.norm(v[:,:2],axis=1).max()
        x,y,z,t,k=poses.T
        selection=((z+k*v[:,2].max()>-.014)&(z+k*v[:,2].min()<2.09)&
                   (np.linalg.norm(poses[:,:2]-ref[:2],axis=1)<89.5+k*r))
        if not selection.any():continue
        faces=tri(f)
        for j in np.flatnonzero(selection):
            b=apply(v,poses[j])
            mask=(b[faces,2].max(1)>-.014)&(b[faces,2].min(1)<2.09)
            if not mask.any():continue
            xy=((b[:,:2]-ref[:2])@rot)[faces[mask]]
            radius=np.hypot(xy[:,:,0],np.maximum(0.,np.abs(xy[:,:,1])-42.195))
            tested+=len(xy)
            lower=xy.min(1)
            upper=xy.max(1)
            x0=np.maximum(0.,np.maximum(lower[:,0],-upper[:,0]))
            y0=np.maximum(0.,np.maximum(lower[:,1],-upper[:,1])-42.195)
            selected=xy[(radius.max(1)>36.5)&(np.hypot(x0,y0)<46.31)]
            if not len(selected):continue
            distances=sh.distance(centre,sh.convex_hull(sh.multipoints(selected)))
            hit=distances<46.31
            if hit.any():
                faults.append(dict(part=part['key'],instance=int(j),faces=int(hit.sum()),
                                   sample_xy=np.round(selected[hit][0].mean(0),4).tolist()))
    return dict(tested_triangles=tested,intersections=faults)


def run(model):
    import pitches
    from photogates import assess
    from lane_frame import ADJUSTED
    fit=solve()
    camera=np.asarray(fit['pose'])
    assert np.allclose(camera,ADJUSTED[0][-1],rtol=0.,atol=1e-5)
    data,read=read_model(model)
    by_key={p['key']:p for p in data['parts']}
    raw=read(by_key['lane_stripes'])
    v,f,ma=wing_mesh(raw)
    assert np.allclose(v[:,2],Z,atol=.00001)
    # First and fourth corners are opposite edges of one stripe on the
    # same radial. Centre every line on the exported paint, not a formula.
    curves=np.mean(v[f[:,[0,3]]],axis=1).reshape((9,-1,3))
    n=curves.shape[1]//2
    north=np.mean(curves[:,[0,n-1],:2],axis=(0,1))
    south=np.mean(curves[:,[n,-1],:2],axis=(0,1))
    first=np.linalg.norm(curves[0,:n,:2]-north,axis=1).mean()-.025+.3
    axis=np.linalg.norm(north-south)
    widths=np.linalg.norm(np.diff(curves,axis=0),axis=2)
    fit['stripe_geometry']=dict(points=len(curves[0]),north_xd=(north*[1,-1]).round(5).tolist(),
        center_xd=((north+south)*[.5,-.5]).round(5).tolist(),
        max_width_delta_m=round(float(np.max(abs(widths-1.22))),6),
        tangent_m=round(float(axis),5),lane1_m=round(float(2*axis+2*np.pi*first),5))
    # Use the camera named in the model. Retain the earlier V127 camera
    # as a comparison without changing the projection after the fact.
    controls=[[a for a in as_built(PILLARS) if a[-1]]]
    held=[[a for a in as_built(PILLARS) if not a[-1]]]
    def caps(v,*_):
        return v.reshape(8,2,24,3).mean(axis=2).reshape(-1,3)
    facade_report=assess(model,ADJUSTED,camera,controls,held,None,pad=.24,
                         features={'field_posts':caps})[ADJUSTED[0][0]]
    fit['facade']=facade_report
    offsets=[]
    base=[]
    target=[]
    for uv,i in zip(PIXELS,DATA[:,2]):
        res,p=near_pixel(camera,curves[i],uv)
        offsets.append(res)
        base.append(near_pixel(BASE,curves[i],uv)[0])
        target.append([*wing(*p[:2]),p[2]])
    shaft=wing_mesh(read(by_key['lane_mast']))[0][:32].reshape(2,16,3).astype(float)
    mast=shaft[0].mean(0)
    mast[2]=.045
    target.append([*wing(*mast[:2]),mast[2]])
    camera_key=ADJUSTED[0][1]
    hit=hits(data,read,data['cameras'][camera_key]['eye'],target,pad=.108)
    blocked=np.array([q['blocked'] for q in hit[:-1]])
    def ring_report(take):
        return dict(count=int(take.sum()),blocked=int(blocked[take].sum()),
                    rms_px=rms(np.array(offsets)[take]),original_pose_px=rms(np.array(base)[take]),
                    visible_rms_px=rms(np.array(offsets)[take&~blocked]) if any(take&~blocked) else None)
    fit['projected_stripes']=[ring_report(mask) for mask in (USED,~USED)]
    fit['stripe_occlusions']=[(i,hit[i]) for i in range(len(blocked)) if blocked[i]]
    fit['mast']=dict(anchor_xyh=list(map(float,target[-1])),error_px=np.round(project(camera,[mast])[0]
                     -[LAMP[0]*1920/1520,665+LAMP[1]*415/329],3).tolist(),sight=hit[-1])
    # The metal shaft hides its own centre from the camera. Recheck on
    # the nearest actual generator of the tapered surface at eye level.
    A,B=shaft
    ring=A+(B-A)*(2.4-A[0,2])/(B[0,2]-A[0,2])
    nearest=ring[np.argmin(np.linalg.norm(ring-camera[:3],axis=1))]
    fit['mast']['face_sight']=hits(data,read,data['cameras'][camera_key]['eye'],
                                  [[*wing(*nearest[:2]),nearest[2]]],pad=.016)[0]
    fit['envelope']=clearance(data,read)
    if 'west_field' in by_key:
        fit['sentinel']=pitches.compare(model,json.loads((HERE/'pitches.json').read_text())['observations'])
    return fit


def validate(result):
    g=result['stripe_geometry']
    assert g['max_width_delta_m']<.0001
    assert abs(g['tangent_m']-84.39)<.0001 and abs(g['lane1_m']-400)<.01
    assert np.linalg.norm(np.subtract(g['north_xd'],result['north_xd']))<.0001
    for q in result['projected_stripes']:
        assert q['count']==50 and q['blocked']<5 and q['rms_px']<8.
    assert np.linalg.norm(result['mast']['error_px'])<5.
    assert not result['mast']['face_sight']['blocked']
    assert not result['envelope']['intersections']


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path,nargs='?')
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    result=run(args.model) if args.model else solve()
    out=json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)
    if args.output:
        with args.output.open('x') as f:f.write(out+'\n')
    print(out)
    if args.strict:validate(result)
