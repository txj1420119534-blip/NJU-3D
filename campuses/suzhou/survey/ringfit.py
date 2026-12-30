"""V125 ground-mark checks for the south approach, grid in metres.
The guide line derives from OSM w1596831415. © OpenStreetMap contributors,
ODbL 1.0. See NOTICE.txt. Local cuts are not a surveyed underground plan.
"""
from pathlib import Path
import sys
import numpy as np
import shapely as sh
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model
from check import apply
from canalfit import surface
from courtfit import image
from threefit import rot
from stand_frame import AIR
from three_frame import PARAM,point
from ring_road import PINS,BASE,ROT,Z
from ring_ramps import SLOPES
from photogates import command

WEST=[[8,37],[80,50],[151,61],[252,78],[369,94],[476,108],[620,125],[714,134],
      [853,146],[987,159],[1081,158],[1151,156],[1257,150]]
EAST=[[0,146],[101,162],[230,169],[362,173],[469,175],[547,174],[639,175],[781,167],[910,150],
      [1018,128],[1095,113],[1172,89],[1254,51],[1303,25]]
GAP=[[0,96],[144,91],[222,92],[322,96],[432,101],[546,110],[639,123],
     [714,129],[796,141],[864,154],[1001,178],[1104,188]]
def local_obs():
    return np.vstack((np.array(WEST)+[0.,1630.],np.array(GAP)+[1260.,1680.],
                      np.array(EAST)*(1560./1310.)+[2280.,1694.]))


def measures(axis):
    projected=image(AIR,rot(np.c_[axis,np.full(len(axis),Z)],PARAM))
    differences=sh.distance(sh.points(local_obs()),sh.LineString(projected))
    # Do not mix the two different registrations near the gate.
    counts={'west':list(range(10)),'east':list(range(25,36)),
            'transition':[10,11,12,13,14,*range(20,25),36,37,38],
            'gate':list(range(15,20))}
    return {k:dict(n=len(ii),rms_px=round(float(np.mean(differences[ii]**2)**.5),3),
                   peak_px=round(float(max(differences[ii])),3)) for k,ii in counts.items()}


def before():
    from civicroads import Scene,Park,Terrain,Network
    s=Scene()
    net=Network(s,Terrain(),Park(s))
    net.roads()
    return (np.asarray(net.routes[0][1].coords)-BASE)@ROT


def areas(meta,read):
    view=sh.Polygon([point(x,y,0.)[:2] for x,y in
                     [(-361.,-84.),(237.,-84.),(237.,89.),(-361.,89.)]])
    def region(key,labels):return surface(meta,read,key,labels,view)
    street=region('link_west_loop',['asphalt','step','walk','stone','base'])
    lake=region('lize',['lake'])
    gap=street.distance(lake)
    assert street.area>5211. and lake.area>207. and gap>1.7
    report=dict(lake_gap_m=round(gap,3))
    if any(p['key']=='ground' for p in meta['parts']):
        soil=region('ground',['moss'])
        assert soil.area>10000.
        for entry,hole in zip(SLOPES,meta['meta']['south_ring']['openings'],strict=True):
            key,xy,theta,w,d,z,label=entry
            wedge=region('ring_ramp_'+key,[label])
            shell=sh.Polygon(hole).buffer(-.317)
            assert shell.area>120. and wedge.area>130.
            report[key]=dict(surface_m2=round(float(wedge.area),2),
                             covered_by_ground=round(float(soil.intersection(shell).area),5),
                             gap_m2=round(float(shell.difference(wedge).area),5))
            assert report[key]['covered_by_ground']==report[key]['gap_m2']==0.
    return report


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    code=next(i for i,p in enumerate(meta['materials']) if p[0]=='asphalt')
    def quads(key):
        v,f,m,t=read(next(p for p in meta['parts'] if p['key']=='link_'+key))
        return apply(v,t[0])[f[m==code]]
    apron=quads('west_loop')
    local=(apron[:,:,:2]-BASE)@ROT
    pick=(local[:,:,1].mean(axis=1)<57.)&(local[:,:,0].mean(axis=1)>-363.)
    lane=apron[pick]
    assert len(lane)>300 and len(lane)%2==0
    shared=lane[::2,3]
    assert np.linalg.norm(shared-lane[1::2,0],axis=1).max()<.00012
    assert np.linalg.norm(shared[1:]-lane[::2,2][:-1],axis=1).max()<.00013
    assert np.abs(shared[:,2]-Z).max()<.00012
    junctions={}
    for ps,k in zip(PINS,['south_gate_e','south_gate_w']):
        pairs=[]
        for v in [shared,quads(k).reshape(-1,3)]:
            pairs.append(v[np.argmin(np.linalg.norm(v[:,:2]-ps,axis=1))])
        error=max(np.linalg.norm(p[:2]-ps) for p in pairs)
        diff=abs(pairs[1][2]-pairs[0][2])
        assert error<.0002 and diff<.005
        junctions[k]=dict(gap_m=round(float(error),6),step_m=round(float(diff),6))
    report=dict(legacy=measures(before()),built=measures((shared[:,:2]-BASE)@ROT),
                junctions=junctions,clearance=areas(meta,read))
    print(report,flush=True)
    assert report['built']['west']['rms_px']<2.5 and report['built']['east']['rms_px']<3.6
    assert report['built']['transition']['rms_px']<report['legacy']['transition']['rms_px']
    return report


if __name__=='__main__':command(run)
