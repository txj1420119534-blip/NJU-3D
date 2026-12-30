"""V125 photo ties and actual transverse sections at entries 45 and 47.

The camera in stand_frame was fitted on the sports complex. No adjustment
to the camera on the basis of these road, channel or roof observations.
Map data © OpenStreetMap contributors, ODbL 1.0. See NOTICE.txt.
"""
from pathlib import Path
import sys
import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import tri,shaft,apply
from photogates import command
from geometry import read_model,SCALE,mapxy,GRID,rotate,PLACES
from side_frame import (pos,TIES,CITY,ROAD,ANCHOR,CENTRE,MAJOR,MINOR,bank,
                        CROSSINGS,WATER,TOP,STEP,street,waterline,reach)
from tram_frame import WAYS
from transport import observed
from stand_frame import ORIGIN,AIR
from forumfit import project
from grovefit import ray
from visibility import hits

# V125, crop (0,166), width 911, viewed at 1034. Approximate extents of
# visible water. The right-hand bank is partly covered by tree canopies.
TIES_W=[(660,748,193),(606,687,238),(486,571,347),(427,514,394),(331,411,492),
        (272,370,539),(211,315,598),(150,234,659),(85,196,703),(23,126,744)]
# The two transverse stripes, from crop (20,372), 979 px displayed at 918.
ZEBRA=[(145,437),(318,444),(46,512),(214,521)]


def index(pixel,z):
    d=ray(AIR,pixel)
    Q=np.array(AIR[:3])+d*((z-AIR[2])/d[2])
    return np.array(ORIGIN)+Q[:2]*[1/SCALE,-1/SCALE]


def aerial(meta,read):
    centres=[]
    for h in (-.8,-2.,WATER):
        pts=np.array([[index(np.array([x,y])*911./1034+[0.,166.],h) for x in (l,r)]
                      for l,r,y in TIES_W])
        u,v=pts.mean(axis=1).T
        width=(pts[:,1,0]-pts[:,0,0])*SCALE
        diff=SCALE*(u-reach(v))
        centres.append(dict(z=h,span_m=width.round(3).tolist(),median_m=round(float(np.median(width)),3),
                  signed_offsets_m=diff.round(3).tolist(),rms_m=round(float(np.sqrt(np.mean(diff**2))),3)))
    stripes=np.array([index(np.array(q)*979/918+[20,372],.044) for q in ZEBRA])
    near=[pos(47,x,y) for x,y in [(-31.,0.),(-25.,1.),(CENTRE,0.),(11.62,2.12),
                                                      (-14.63,-23.271)]]
    selected=[(*p,h) for p,h in zip(near,[TOP]*4+[3.604])]
    selected+=[(*waterline(v),WATER) for v in np.array(pts).mean(axis=1)[:,1]]
    selected+=[(*street(j,v),.044) for v in CROSSINGS for j in (0,1)]
    world=np.array(selected)
    x,y=rotate(*(world[:,:2]-mapxy(*ORIGIN)).T,-GRID)
    images=project(AIR[:8],np.c_[x,y,world[:,2]],roll=AIR[8])
    ext=dict(meta,parts=[dict(p,group='09_roads') if p['key'].startswith('channel_')
                         else p for p in meta['parts']])
    foreground=hits(ext,read,meta['cameras']['WestMouth']['eye'],selected)
    for d,q in zip(foreground,images):d['uv']=q.round(1).tolist()
    return dict(channel=centres,corners=stripes.round(3).tolist(),
                zebra_offset_m=((stripes[:,1]-np.repeat(CROSSINGS,2))*SCALE).round(3).tolist(),
                projected=foreground)


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    scene=meta['meta']
    keys={p['key']:p for p in meta['parts']}
    def scan(names,box):
        parts=[]
        for k in names:
            v,f,_,t=read(keys[k])
            assert len(t)==1
            parts.append(apply(v,t[0])[tri(f)])
        return shaft(np.concatenate(parts),box)
    def at(bounds,i):
        a,b,A,B=bounds
        x,y=np.array([pos(i,u,v) for u in (a,A) for v in (b,B)]).T
        return x.min(),y.min(),x.max(),y.max()
    # Shared nodes, before the local rounding to the mm in city meshes.
    seams=[]
    for i,k,n in [(45,1596831414,7),(47,1596831415,59)]:
        source=WAYS[97414915][2] if i==45 else CITY[1485164304][7]
        seams.extend([float(np.linalg.norm(observed(k)[n]-ANCHOR[i])),
                      float(np.linalg.norm(source-TIES[i][0]))])
    pads=[]
    for P in ROAD:
        for t,k in zip(P[-4:],[97414915,566662578,566662591,24451029]):
            seams.append(float(np.min(np.linalg.norm(WAYS[k]-mapxy(*t),axis=1))))
            if k in (566662578,566662591):pads.append(mapxy(*t))
    assert max(seams)<.00051
    bounds=(*np.min(pads,axis=0)-3.,*np.max(pads,axis=0)+3.)
    floor=scan(['link_west_main','west_crossings','link_tram_a'],bounds)
    actual=[float(floor(*p)[-1]) for p in pads]
    assert max(abs(h-.034) for h in actual)<.0001
    from garage_cars import AXLES,TRACK
    from gym_frame import point
    from gym_ground import parking_shape
    from gym_lane import site
    bays=sh.union_all([parking_shape(sign)[0] for sign in (-1,1)])
    bounds=np.array([point(-91.,-81.,0.),point(-77.,81.,0.)])
    floor=scan(['gym_parking','link_west_main'],(*bounds[0,:2]-4.,*bounds[1,:2]+4.))
    tyres=[]
    for k in keys:
        if not k.startswith('yanxi_car_'):continue
        v,f,m,poses=read(keys[k])
        for tr in poses:
            car=apply(v,tr)
            assert bays.contains(sh.convex_hull(sh.multipoints(np.stack(site(*car[:,:2].T),axis=1))))
            for x in AXLES:
                for y in [-TRACK,TRACK]:
                    X,Y,Z=apply(np.array([[x,y,0.]]),tr)[0]
                    tyres.append(abs(floor(X,Y)[-1]-Z))
    assert len(tyres)==48 and max(tyres)<.001
    links={}
    for i in (45,47):
        gate=scene['side_entries'][str(i)]
        names=['gate_'+str(i)+'_walk']
        names.extend(['gate_47_car','link_west_loop','link_west_avenue'] if i==47
                     else ['link_se_gate_link','link_east_loop'])
        sample=scan(names,at((-48.,-40.,41.,40.),i))
        err=[];near=[]
        for tap in gate['kerbs'][:-1]:
            a,n,w=np.array(tap['point']),np.array(tap['normal']),tap['half']
            d=np.array([n[1],-n[0]])
            for r in np.linspace(-w-1.278,w+1.278,53):
                h=STEP if abs(r)>w else TOP
                for t in (-.09,-.025,.025,.09):
                    hit=sample(*pos(i,*(a+n*r+t*d)))
                    assert len(hit),(i,t,r,a,n,w)
                    err.append(abs(hit[-1]-h))
        assert max(err)<.025,(i,max(err))
        if i==47:
            for t in np.linspace(.038,6.31,191):
                x=CENTRE+(MAJOR+.551)*np.cos(t);y=(MINOR+.551)*np.sin(t)
                hit=sample(*pos(i,x,y))
                assert len(hit) and abs(hit[-1]-TOP)<.011
                near.append(hit[-1])
        else:
            for x in np.linspace(-45.,-1.,175):
                for y in [-2.,0.,2.]:
                    hit=sample(*pos(i,x,y))
                    assert len(hit) and abs(hit[-1]-TOP)<.011
                    near.append(hit[-1])
        delta=np.subtract(ANCHOR[i],mapxy(float(PLACES[i]['u']),float(PLACES[i]['v'])))
        links[str(i)]=dict(measured_kerb_points=len(err),worst_offset_mm=round(1000*float(max(err)),3),
                   extra_samples=len(near),from_guide_mark_m=round(float(np.linalg.norm(delta)),3),
                   centreline_length_m=gate['distance'],walk_m2=gate['walk_m2'],drive_m2=gate['paving_m2'])
    # Test that there is real water in the opening, without a grass or field
    # surface shutting it off. These are interior points, not bank roots.
    xy=np.array([waterline(v) for v in np.arange(296.,1032.,4.)])
    water=scan(['ground','river','fields','west_canal','yards','link_west_main'],
              (*xy.min(axis=0)-15.,*xy.max(axis=0)+15.))
    checks=[]
    for v in np.linspace(302.1,1029.8,207):
        for side in (-.843,0.,.843):
            z=water(*waterline(v,side*bank(v)))
            assert len(z) and abs(z[-1]-WATER)<.003,(v,side,z)
            checks.append(z[-1])
    report=dict(links=links,osm_join_mm=[round(m*1000,5) for m in seams],tram_crossings_z=actual,
                tyre_centres=len(tyres),tyre_contact_mm=float(max(tyres)*1000.),
                wet=len(checks),wet_z=float(np.median(checks)),photo=aerial(meta,read),
                planting=scene['side_entries']['planting'])
    print('side entrances',str(report)[:682])
    return report


if __name__=='__main__':
    command(run)
