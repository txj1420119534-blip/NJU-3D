"""Check native placements against a fully baked copy of the same solids.

Use a sloped cap, two side colours, yaw, scale and one elevated blocker.
Compare raw RGB, material IDs, world-space floor and side probes. All input
is generated in a temporary directory. No imported assets are required.
"""
import argparse
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

import numpy as np


IDENTITY=(0.,0.,0.,0.,1.)
PALETTE=bytes((126,106,97,0,180,83,67,0,43,119,99,0,243,188,145,0,
               123,161,207,0,127,74,104,0,171,199,138,0))
POSES=[(-4.65,-1.815,.021,1.135,.714),(.4,-.83,.11,-.575,1.203),
      (4.473,.535,.015,2.357,1.551)]


def world(points,pose):
    x,y,z,a,scale=pose
    c,s=np.cos(a)*scale,np.sin(a)*scale
    mat=np.array([[c,s,0.],[-s,c,0.],[0.,0.,scale]])
    return np.array(points)@mat+[x,y,z]


def prism(dx,dy,z,tilt,ids,poses):
    xy=np.array([[-dx,-dy],[dx,-dy],[dx,dy],[-dx,dy]])
    v=[[a,b,0.] for a,b in xy]+[[a,b,z+tilt*a] for a,b in xy]
    f=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    faces=[abc for a,b,c,d in f for abc in ((a,b,c),(a,c,d))]
    return v,faces,np.repeat(ids,2),poses


def fixture():
    pieces=[prism(1.141,.937,.371,.105,[0,1,2,3,4,5],POSES),
            prism(14.,12.,.25,0.,[0]*6,[(0.,0.,-.25,0.,1.)])]
    blades=[(*world([.819,.01,.35],p),p[3],p[4]) for p in POSES]
    pieces.append(prism(.113,.80,2.156,.14,[3,4,6,2,5,1],blades))
    covers=[(*world([.061,.03,2.403],p),p[3],p[4]) for p in POSES]
    pieces.append(prism(.988,.851,.151,-.044,[4,3,1,2,6,0],covers))
    profiles=[]
    for p in POSES:
        for v in (-.408,-.169,.094,.351):
            for u in (-.13,.157,.322,.476):
                h=.371+.105*u
                pt,target=world([[u,v,h],[u+.83,v-.102,h]],p)
                profiles.append([*(pt+[0.,0.,1.66]),*(target+[0.,0.,1.66]),33.])
    # The last cameras look at different sides of the repeated geometry.
    views=[]
    for p in POSES:
        for eye in ([3.126,-2.711,1.927],[-2.41,-2.713,3.982]):
            near,seen=world([eye,[0.,0.,1.211]],p)
            views.append([*near,*seen,32.])
    return pieces,profiles+views


def write(path,pieces,cameras):
    with path.open("xb") as f:
        f.write(struct.pack("<4sIII",b"PKE2",len(PALETTE)//4,len(cameras),len(pieces)))
        f.write(PALETTE)
        f.write(np.array(cameras,dtype="<f4").tobytes())
        for v,t,m,instances in pieces:
            f.write(struct.pack("<III",len(v),len(t),len(instances)))
            for a,form in ((v,"<f4"),(t,"<u4"),(m,"<u2"),(instances,"<f4")):
                f.write(np.asarray(a,dtype=form).tobytes())


def run(engine,tmp):
    batch,views=fixture()
    flat=[(world(v,p),f,m,[IDENTITY]) for v,f,m,instances in batch for p in instances]
    rig=tmp/"rig.pkv"
    # Reverse the whole set of poses to check that the external rig is
    # actually used. Add a far shot beyond --depth's 2 km centre test.
    far=[0.,-2700.,2700.,0.,-8.,0.,32.]
    rig.write_bytes(struct.pack("<4sII",b"PKV1",len(views)+1,0)+
                    np.array(views[::-1]+[far],dtype="<f4").tobytes())
    def inspect(name,pieces):
        path=tmp/(name+".pk4")
        write(path,pieces,views)
        probe=subprocess.check_output([engine,"--profile",path],text=True)
        scan=np.loadtxt(StringIO(subprocess.check_output([engine,"--depth",path],text=True)))
        grid=subprocess.check_output([engine,"--framing",path,"--rig",rig])
        data=np.frombuffer(grid,"<f4").reshape(len(views)+1,628,2)
        if not np.isfinite(data).all():raise ValueError("Invalid sensor measurements")
        mid=1+33*9+16
        if data[-1,mid,1]!=0 or abs(data[-1,mid,0]-np.linalg.norm(np.subtract(far[:3],far[3:6])))>.005:
            raise ValueError("Distant shot or material")
        stations=data[-2::-1]
        np.testing.assert_allclose(stations[:,0],scan[:,1:3],rtol=6.e-6,atol=1.e-5)
        np.testing.assert_allclose(np.minimum(stations[:,mid,0],2000.),scan[:,3],rtol=6.e-6)
        np.testing.assert_allclose((stations[:,1:,0]<.8).mean(axis=1),scan[:,4],atol=1.e-6)
        # At scale .714 the fixed eye height clears the cover. At
        # larger scales the camera sees the west face of the upright.
        np.testing.assert_array_equal(stations[:48,mid,1],[-1]*16+[1]*32)
        rgb=subprocess.check_output([engine,path,"312","180","3","2","48","54","24","--strata"])
        return np.loadtxt(StringIO(probe))[:48],np.frombuffer(rgb,np.uint8).reshape(6,180,312,3)
    a,x=inspect("native",batch)
    b,y=inspect("world",flat)
    if np.any(a[:,[2,5,8]]!=1):raise ValueError("Missing slope or incorrect floor material")
    if not np.any((a[:,10]<.7)&(a[:,11]>0)):raise ValueError("Did not exercise closest-point query")
    if not np.any(a[:,-1]<3.):raise ValueError("Did not hit ceiling")
    d=abs(a-b)
    # The same upright is often equidistant at several heights, so
    # compare its material and clearance, not the winning sample index.
    mask=[1,2,3,4,5,6,7,8,9,10,11,13]
    err=d[:,mask].max()
    if err>.00003:raise ValueError(("Profile changed",np.unravel_index(d[:,mask].argmax(),(len(a),len(mask))),err))
    delta=abs(x.astype(float)-y)
    if delta.mean()>.23 or np.mean(delta>6)>.003:raise ValueError(("Changed image",delta.mean()))
    if float(x.std())<14:raise ValueError("No usable image")
    failures=[]
    for name,scale in (("zero",0.),("nonfinite",float("nan")),("negative",-1.)):
        path=tmp/(name+".pk4")
        write(path,[(*batch[0][:3],[(*IDENTITY[:4],scale)])],views[:1])
        test=subprocess.run([engine,"--profile",path],capture_output=True,text=True)
        if test.returncode!=1 or "invalid instance" not in test.stderr:raise ValueError(name)
        failures.append(name)
    return dict(engine_sha256=sha256(engine.read_bytes()).hexdigest(),probes=len(a),max_error=float(err),
                perspective_rays_per_scene=627*(len(views)+1),far_distance_m=float(np.linalg.norm(np.subtract(far[:3],far[3:6]))),
                frames=len(x),mean_rgb_error=float(delta.mean()),max_rgb_error=float(delta.max()),
                over_six=float(np.mean(delta>6)),rejected=failures)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("engine",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        data=run(args.engine,Path(tmp))
    print(data)
    with args.output.open("x") as f:json.dump(data,f,indent=2)
