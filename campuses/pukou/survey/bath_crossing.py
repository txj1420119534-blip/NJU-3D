"""Walk the 3-09 surface and remeasure the 2-10 board on the exported mesh."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import sys
import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from monument_check import profile
from frame import dump
from platform_fit import project
import bath as b
import bath_fit as fit


def faces(root,data):
    out={}
    with np.load(root/"meshes.npz",allow_pickle=False) as source:
        for obj in data["parts"]:
            name=obj["name"]
            if name not in ("land_walkways","land_tracks","land_terrain","land_marks",
                            b.GARDEN+"_notice"):continue
            key=obj["key"]
            tri=source[key+"v"][source[key+"f"]].astype(float)
            if obj["instances"]:raise ValueError(("Expected direct coordinates",name))
            lo=tri[:,:,:2].min(axis=1)
            hi=tri[:,:,:2].max(axis=1)
            out[name]=tri[np.all(lo<(-380.,-14.),axis=1)&np.all(hi>(-510.,-208.),axis=1)]
    return out


def surface(mesh,lanes):
    table={r["name"]:r for r in lanes}
    row=table[b.LANE]
    path=sh.LineString(row["points"])
    if (row["width"]!=b.WIDTH or path.hausdorff_distance(sh.LineString(b.TRACE))>.00011
            or not path.is_simple):raise ValueError("Lane definition")
    distances=np.arange(.13,path.length-.11,.083)
    def sample(t):
        return sh.get_coordinates(sh.line_interpolate_point(path,t))
    along=sample(distances+.073)-sample(distances-.073)
    right=np.c_[along[:,1],-along[:,0]]/np.linalg.norm(along,axis=1)[:,None]
    offsets=np.linspace(-b.WIDTH/2+.203,b.WIDTH/2-.203,7)
    xy=(sample(distances)[:,None,:]+right[:,None,:]*offsets[:,None]).reshape(-1,2)
    land=profile(mesh["land_terrain"],xy,False)
    way=profile(mesh["land_walkways"],xy,False)
    err=abs(way-land-b.LEVEL)
    if not np.all(np.isfinite(err)) or err.max()>.0007:
        raise ValueError(("Route does not follow terrain",xy[err.argmax()],err.max()))
    shared=profile(np.vstack([mesh["land_tracks"],mesh["land_marks"]]),xy,False)
    high=np.maximum(way,shared)
    if (high-way).max()>.009:
        raise ValueError(("Kerb on footway",xy[(high-way).argmax()],(high-way).max()))
    z=high.reshape(-1,len(offsets))
    slope=abs(np.diff(z[:,3]))/np.diff(distances)
    cross=abs(z[:,0]-z[:,-1])/(offsets[-1]-offsets[0])
    if slope.max()>.12 or cross.max()>.058:
        raise ValueError(("Shoulder grade",slope.max(),cross.max()))
    return dict(length_m=round(path.length,3),stations=len(distances),readings=len(xy),
                max_height_error_mm=round(float(err.max()*1000),5),
                junction_above_mm=round(float((high-way).max()*1000),3),
                max_grade=round(float(slope.max()),5),max_crossfall=round(float(cross.max()),5))


def approaches(mesh,lanes):
    """Measure the first stretches towards Seven and the southern ring."""
    import verge
    table={r["name"]:r for r in lanes}
    paths=(("百年亭西弯道",verge.axis(),6.11,124.,verge.HEIGHT),
           (b.SOUTH,sh.LineString(b.TAIL),7.3,46.,.083))
    summary={}
    for name,line,width,length,level in paths:
        road=sh.LineString(table[name]["points"])
        if (table[name]["width"]!=width or not road.is_simple
                or road.hausdorff_distance(line)>.00011 or road.length<length):
            raise ValueError(("Approach",name))
        t=np.arange(.11,length-.09,.081)
        def sample(u):
            return sh.get_coordinates(sh.line_interpolate_point(road,u))
        along=sample(t+.07)-sample(t-.07)
        side=np.c_[-along[:,1],along[:,0]]/np.linalg.norm(along,axis=1)[:,None]
        offs=np.linspace(.22-width/2,width/2-.22,7)
        xy=(sample(t)[:,None,:]+side[:,None,:]*offs[:,None]).reshape(-1,2)
        terrain=profile(mesh["land_terrain"],xy,False)
        tracks=profile(mesh["land_tracks"],xy,False)
        gap=tracks-terrain-level
        # The western curve is 11 mm above the local service road.
        if not np.all(np.isfinite(gap)) or gap.min()<-.0008 or gap.max()>.012:
            raise ValueError((name,"Uncovered surface",gap.min(),gap.max(),xy[gap.argmax()]))
        z=tracks.reshape(-1,7)
        along=abs(np.diff(z[:,3]))/.081
        cross=abs(z[:,0]-z[:,-1])/(width-.44)
        if along.max()>.12 or cross.max()>.058:
            raise ValueError((name,"Approach grade",along.max(),cross.max()))
        summary[name]=dict(length_m=length,readings=len(xy),max_grade=round(float(along.max()),5),
                           max_crossfall=round(float(cross.max()),5))
    return summary


def board(mesh,lanes):
    # The three centred post bases and their caps give independent
    # observations of the scene transform after float serialization.
    z=fit.board_points(b.BOARD)
    vertices=np.unique(mesh[b.GARDEN+"_notice"].reshape(-1,3),axis=0)
    tested=[]
    for x,y,base in z[0]:
        ends=[]
        for height in (base+.047,base+b.BOARD[-1]+.0355):
            idx=(np.linalg.norm(vertices[:,:2]-(x,y),axis=1)<.222)&(abs(vertices[:,2]-height)<.001)
            if idx.sum()!=4:raise ValueError(("Missing post",x,y,height,idx.sum()))
            ends.append(vertices[idx].mean(axis=0))
        tested.append(ends)
    measured=np.transpose(tested,(1,0,2))
    measured[:,:,2]-=np.array([.047,.0355])[:,None]
    corner=float(np.max(np.linalg.norm(measured-z[[0,-1]],axis=2)))
    if corner>.0001:raise ValueError(("Post alignment",corner))
    pixels=project(fit.LOOK,measured)-fit.PIX[[0,-1]]
    gaps={}
    for lane in lanes:
        if lane["name"] not in (b.LANE,"百年亭西弯道"):continue
        centre=sh.LineString(lane["points"])
        margin=sh.distance(sh.points(measured[0,:,:2]),centre)-lane["width"]*.5-.198
        if margin.min()<.21:raise ValueError(("Post near road",margin))
        gaps[lane["name"]]=margin.round(4).tolist()
    if len(gaps)!=2:raise ValueError("Missing approach")
    return dict(max_centre_error_mm=round(corner*1000,4),rms_px=round(float(np.mean(pixels**2)**.5),3),
                min_board_base_margins_m=gaps)


def check(root):
    src=root/"scene.json"
    scene=json.loads(src.read_bytes())
    mesh=faces(root,scene)
    return dict(source_sha256=sha256(src.read_bytes()).hexdigest(),surface=surface(mesh,scene["lanes"]),
                approaches=approaches(mesh,scene["lanes"]),board=board(mesh,scene["lanes"]))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    record=check(args.root)
    dump(args.out,record)
    print(record)
