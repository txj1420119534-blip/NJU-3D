"""Check the west courts on the assembled terrain and reproject the stairs."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import banks as b
import banks_fit as fit
import hoop_steps as step
from banks_check import normal,extrema
from frame import dump
from monument_check import profile
from platform_fit import project


def crossing(m,parts,colors):
    """Validate the triangulated paint, brickwork and five tree pits."""
    def read(name):
        k=parts["ball_"+name]["key"]
        return m[k+"v"].astype(float)[m[k+"f"]],m[k+"m"]
    paint,mat=read("finish")
    coat=.5*normal(paint)[:,2]
    if coat.min()<=0.:raise ValueError("Inverted paint")
    base=paint[:,0,2]<b.COURT+.001
    sqm=[float(coat[base].sum()),float(coat[~base].sum())]
    if abs(sqm[0]-4*16.47*30.7)>.002 or abs(sqm[1]-8*4.9*5.8)>.002:
        raise ValueError(("Short coating",sqm))
    band,ink=read("passage")
    if not all(b.within(x,y) for x,y,z in band.reshape(-1,3)):
        raise ValueError("Pavement outside deck")
    top=band[(normal(band)[:,2]>0.)&np.isin(ink,[colors.index("soil"),colors.index("turf_straw")])]
    if len(top)!=10:raise ValueError("Five surrounds expected")
    points=np.array([t.reshape(-1,3).mean(0) for t in top.reshape(-1,2,3,3)])
    # Manual D readings in a window enlarged for inspection.
    sample=np.array([[892.,69.],[1022.,89.],[1166.,113.],[872.,175.],[1149.,218.]])/1.24+[368.,0.]
    delta=project(fit.M["D"],points)-sample
    if abs(delta).max()>6.:raise ValueError(("Pits",delta))
    blocks,_=read("pavers")
    blocks=blocks[np.isclose(blocks[:,0,2],b.COURT+.005)]
    if len(blocks)!=2*86*15:raise ValueError("Paver count")
    centre=np.array(np.meshgrid(np.linspace(-465.,-431.47,201),np.linspace(200.65,202.54,51)))
    foot=centre.reshape(2,-1).T
    dz=profile(np.vstack([band,blocks]),foot,False)-b.COURT
    if not np.all((dz>.001)&(dz<.017)):raise ValueError(("Crossing not clear",dz.min(),dz.max()))
    return dict(area_m2=sqm,tones=len(np.unique(mat)),bricks=len(blocks)//2,
                tree_pits=fit.stats(delta),samples=len(dz),range_m=[float(dz.min()),float(dz.max())])


def check(root):
    scene=json.loads((root/"scene.json").read_text())
    parts={p["name"]:p for p in scene["parts"]}
    colors=[m["name"] for m in scene["materials"]]
    with np.load(root/"meshes.npz",allow_pickle=False) as m:
        passage=crossing(m,parts,colors)
        def top(name,mat=None):
            k=parts[name]["key"]
            t=m[k+"v"].astype(float)[m[k+"f"]]
            if mat:t=t[m[k+"m"]==colors.index(mat)]
            x,y,_=t.transpose(2,0,1)
            west,north=(-485.,272.) if mat=="rubber" else (-470.,174.)
            idx=(x.min(1)<-426.)&(x.max(1)>west)&(y.min(1)<north)&(y.max(1)>122.)
            t=t[idx]
            return t[normal(t)[:,2]>1.e-8]
        dem=top("land_terrain")
        deck=top("ball_landing")
        tread=top("ball_retaining","stair")
        court=top("ball_surfaces")
        rubber=top("ball_surfaces","rubber")
        wall=top("ball_capping","cap_warm")
        road=top("land_tracks")
        paint=top("land_marks")
        fill={k:extrema(top("ball_"+k),dem) for k in ("westbank","eastbank","landing")}
        if min(v["min_m"] for v in fill.values())<.018:raise ValueError(("Grass cut",fill))
        k=parts["ball_west"]["key"]
        body=m[k+"v"].astype(float)
        cap=np.unique(m[k+"f"][m[k+"m"]==colors.index("rig_fade")])
        if len(cap)!=8:raise ValueError("Cross member")
        cap=cap[body[cap,2]==body[cap,2].max()]
        pane=m[parts["ball_west_glazing"]["key"]+"v"].astype(float)
        if not np.allclose(np.ptp(pane,axis=0),[1.788,0.,1.042],atol=1.e-5):
            raise ValueError("Backboard sheet")
    # Shoulder, stair and foot. Sweep seven stripes from the road through
    # the opening, verifying the rise on either side of every joint.
    n=normal(deck)
    slope=float(np.linalg.norm(n[:,:2]/n[:,2,None],axis=1).max())
    if slope>.155:raise ValueError(("Review stair landing",slope))
    all_faces=np.concatenate([deck,tread,court,road,paint])
    u=step.X+np.linspace(-.814,.814,7)
    v=np.arange(128.331,137.4,.0097)
    xy=np.array(np.meshgrid(u,v)).reshape(2,-1).T
    h=profile(all_faces,xy,False)
    if not np.isfinite(h).all():raise ValueError(("Gap",xy[~np.isfinite(h)][0]))
    above=h-profile(dem,xy,False)
    if above.min()<.017:raise ValueError(("Grass in entry",xy[above.argmin()],above.min()))
    delta=np.diff(h.reshape(len(v),-1),axis=0)
    large=delta[abs(delta)>.083].reshape(-1)
    if len(large)!=4*len(u) or abs(large+step.RISE).max()>.023:
        raise ValueError(("Four drops expected",large))
    threshold=np.abs(delta[abs(delta)<.083]).max()
    if threshold>.017:raise ValueError(("Lip or extraneous curb",threshold))
    layers=[]
    for z in np.unique(tread[:,:,2]):
        pts=tread[tread[:,0,2]==z].reshape(-1,3)
        layers.append(np.array([pts.min(0),pts.max(0)]))
    layers=np.array(layers)
    if len(layers)!=step.N or abs(np.diff(layers[:,0,2])-step.RISE).max()>1.e-5:
        raise ValueError("Irregular stair")
    if abs(np.ptp(layers[:,:,0],axis=1)-step.W).max()>.0001:raise ValueError("Narrow stair")
    # The photograph is from the playing surface looking south, east at
    # image left. Compare the head of the first tread and foot of the last.
    x=layers[-1,::-1,0]
    corners=np.vstack([np.column_stack([x,[row[0,1] if i else row[1,1]]*2,
                                        [row[0,2] if i else b.COURT]*2])
                       for i,row in ((1,layers[-1]),(0,layers[0]))])
    residual=project(fit.M["H"],corners)-fit.STEPS
    if abs(residual).max()>8.:raise ValueError(("Step reprojection",residual))
    # Locate the two southern plates. Verify the foot and the projection
    # of the green top member against H. Do not transfer to southern courts.
    plates=[];contacts=[]
    for x,y,z,a,s in parts["ball_west"]["instances"]:
        c,t=np.cos(a)*s,np.sin(a)*s
        world=body@np.array([[c,t,0],[-t,c,0],[0,0,s]])+[x,y,z]
        mount=world[body[:,2]==body[:,2].min(0)]
        contacts.append(mount)
        if y<145.:
            board=pane@np.array([[c,t,0],[-t,c,0],[0,0,s]])+[x,y,z]
            plates.append([mount.mean(0),world[cap].mean(0),board.mean(0)])
    if len(contacts)!=18 or len(plates)!=2:raise ValueError("Check west baskets")
    plates=np.array(sorted(plates,key=lambda p:-p[0][0]))
    projected=project(fit.M["H"],plates.reshape(-1,3))
    tops=projected-[[569.,281.],[571.,164.],[551.,222.],
                    [1069.,351.],[1071.,227.],[1077.,292.]]
    if abs(tops).max()>11.:raise ValueError(("Check backstay",tops))
    cross=project(fit.M["A"],plates[0,1:2])-fit.POLE_A[2]
    if abs(cross).max()>24.:raise ValueError(("Opposite view",cross))
    contacts=np.vstack(contacts)
    if not all(b.within(x,y) for x,y,z in contacts):raise ValueError("Cantilever off deck")
    overlap=profile(rubber,contacts[:,:2],False)-contacts[:,2]
    if len(contacts)!=72 or not np.all((overlap>=0.)&(overlap<=.012)):
        raise ValueError(("Footing off rubber",overlap))
    path=root/"meshes.npz"
    return dict(mesh_sha256=sha256(path.read_bytes()).hexdigest(),
                fill=fill,crossing=passage,tests=len(xy),slope=slope,above=float(above.min()),
                largest_joint_m=float(threshold),drops_m=[float(large.min()),float(large.max())],
                bearing_vertices=len(contacts),bearing_m=[float(overlap.min()),float(overlap.max())],
                steps_px=fit.stats(residual),post_px=fit.stats(tops),cross_px=cross.tolist(),
                checks_px=dict(steps=residual.tolist(),plates=tops.tolist()),
                wall_cap_facets=len(wall))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    o=ap.parse_args()
    result=check(o.model)
    print({k:v for k,v in result.items() if k!="fill"})
    dump(o.report,result)
