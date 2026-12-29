"""South wing check. The two centre crops were measured independently.

The 1-10 heading fits landscape ties. Do not translate an image or the
model to conceal the residual at the east corner of the building.
"""
from pathlib import Path
from hashlib import sha256
import sys
import json
import argparse
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"models")]
import plaza as s
from academy import LAKE_RISE,LAKE_CUT,LAKE_LIGHTS
from minghu import FLIGHT
from platform_fit import camera_matrix,project
from plaza_check import frame,profile


def comparison(camera,face,triples,location):
    matrix=camera_matrix(camera,face,triples)
    expected=np.array([pixel for _,pixel in location])
    actual=project(matrix,[s.world(*xyz) for xyz,_ in location])
    delta=actual-expected
    return dict(raw_error_px=delta.round(2).tolist(),
                corner_relative_error_px=(delta-delta[0]).round(2).tolist(),
                rms_components_px=round(float(np.mean(delta**2)**.5),3),
                relative_rms_px=round(float(np.mean((delta-delta[0])**2)**.5),3))


def check(model):
    data=json.loads((model/"scene.json").read_text())
    key=next(p["key"] for p in data["parts"] if p["name"]=="teaching_end_towers")
    with np.load(model/"meshes.npz",allow_pickle=False) as mesh:
        local=frame(mesh[key+"v"])
        tri=local[mesh[key+"f"]][:,:,[1,2,0]]
    # Shoot in +U at four depths across the centre, either side of
    # the opening and at the head. Test the actual supporting masonry.
    d,e=LAKE_CUT
    q=[]
    for z in LAKE_RISE:
        for r in np.linspace(.179,1.717,13):
            for v in np.linspace(d+.087,e-.087,43):
                q.append((v,z+r,2.714))
        for v in (d-.421,e+.421):
            for r in np.linspace(.1,3.84,13):q.append((v,z+r,0.))
        for v in np.linspace(d+.05,e-.05,33):q.append((v,z+3.43,0.))
    v=np.array(q)
    depths=profile(tri,v[:,:2],True)+s.WALL
    errors=abs(depths-v[:,2])
    if not np.isfinite(errors).all() or errors.max()>.0001:
        i=np.argmax(errors)
        raise ValueError((v[i],depths[i]))
    # The cube looking west also shows a tiled infill over the upper beam.
    uq=np.array([[u,z] for u in np.linspace(-30.6,-25.2,28)
                 for z in np.linspace(16.81,20.22,19)])
    east=profile(tri[:,:,[1,2,0]],uq[:,::-1],True)
    # Shared slab parapets project 4.5 mm beyond the infill, and the
    # transverse return nearest x=-25.073 reaches the local v=0 plane.
    rim=uq[:,1]>20.396-.26-.473/2
    end=np.abs(uq[:,0]+25.073+.156)<.209/2
    expected=np.where(rim,np.where(end,0.,.0135),.018)
    if not np.isfinite(east).all() or np.max(np.abs(east-expected))>.0002:
        raise ValueError("East roof room")
    # Principal point (656,144) on the 1312 px half-size L3 crop.
    # The front top right is outside the crop. Its horizontal edge
    # location at the window head is used instead.
    pairs=[((-s.WALL,0.,15.9),(653.,41.)),
           ((-s.WALL,d,15.916),(599.,41.)),((-s.WALL,e,15.916),(545.,41.)),
           ((-s.WALL,10.014,15.916),(519.,41.))]
    for z,y in zip(reversed(LAKE_RISE),(82.,135.,189.)):
        pairs.append(((-s.WALL,d,z),(599.,y)))
    for (bottom,top),y in zip(reversed(LAKE_LIGHTS[1:]),(41.,95.,149.)):
        # The fourth upper storey bay, counting the narrow one at the end.
        pitch=(s.FAR-13.365)/16
        v0=13.365+2.5*pitch-.081
        pairs.extend([((-s.WALL,v0,top),(354.5,y)),((-s.WALL,v0,bottom),(354.5,y+26.))])
    front=comparison(FLIGHT,"front",(656.,144.,656.),pairs)
    # 1-11_l, L4 x0=0 y0=4608 at 69 percent, then remove 220 px left.
    other=comparison(s.campus(s.AIR),"front",(2694.56,-264.96,2914.56),[
        ((-s.WALL,0.,20.396),(122.,38.)),((-30.827,.018,16.684),(390.,345.)),
        ((-25.073,.018,16.684),(865.,358.)),((-30.827,.018,15.867),(390.,410.)),
        ((-25.073,.018,15.867),(865.,427.)),((-25.073,0.,17.879),(865.,280.)),
        ((-30.827,.018,12.742),(389.,642.)),((-25.073,.018,12.742),(864.,657.))])
    return dict(scene_sha256=sha256((model/"scene.json").read_bytes()).hexdigest(),
                rays=len(v),roof_rays=len(uq),opening_m=round(e-d,4),max_error_m=round(float(errors.max()),7),
                front_crop=front,east_crop=other)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    result=check(args.model)
    with args.out.open("x") as fh:json.dump(result,fh,indent=2)
    for k in ("front_crop","east_crop"):
        print(k,result[k]["rms_components_px"],result[k]["relative_rms_px"])
    print(result["rays"],"samples",result["max_error_m"])
