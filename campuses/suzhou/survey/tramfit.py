"""Verify the 3-D stops, rail heads, platforms and nearby trees.

Derived from OpenStreetMap under ODbL 1.0. See NOTICE.txt.
"""
from pathlib import Path
import sys
import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import tri,shaft,apply
from photogates import command
from geometry import read_model,PLACES,mapxy
from tram_frame import (LINES,ROADS,PLACES as FIX,ORIGIN,NODE,WAYS,ANGLE,
                        RAMP,ENTRY,END,mid,rim,level,local,place,trace)
from tram_road import CROWN,corridor,ticks


def heads(points,faces):
    """Use the actual four vertices of each running face, including the
    horizontal orientation of sloped-in-plan chords."""
    surface=points[faces]
    top=surface[(np.abs(surface[:,:,2]-CROWN)<.00001).all(axis=1),:,:2].astype(float)
    rails=top.reshape(-1,2,4,2)
    # Centre of each pair and measured inward standoff of the two faces.
    centre=rails.mean(axis=(1,2))
    delta=rails[:,:,[1,2]].mean(axis=(1,2))-rails[:,:,[0,3]].mean(axis=(1,2))
    n=np.c_[-delta[:,1],delta[:,0]]/np.linalg.norm(delta,axis=1)[:,None]
    gap=np.sum((rails-centre[:,None,None,:])*n[:,None,None,:],axis=-1)
    v=gap[:,1].min(axis=1)-gap[:,0].max(axis=1)
    return centre,v,rails


def run(model,out=None,tool=None,spp=4):
    meta,streams=read_model(model)
    lookup={p['key']:p for p in meta['parts']}
    colors=[row[0] for row in meta['materials']]
    stations={}
    for i in (49,50):
        def load(k,mat=None):
            v,f,m,poses=streams(lookup[k])
            if mat:f=f[m==colors.index(mat)]
            assert len(poses)==1
            t=apply(v,poses[0])
            return np.c_[local(i,t[:,:2]),t[:,2]],f
        key='a' if i==49 else 'b'
        v,f=load('link_tram_'+key,'steel')
        c,g,corners=heads(v,f)
        ways=[*LINES[i]]+([1216030156,1216030157] if i==50 else [])
        lines=sh.union_all([sh.LineString(trace(i,k)) for k in ways])
        seams=[]
        start=0
        for k in ways:
            size=len(ticks(i,k,3.467) if k in LINES[i] else trace(i,k))-1
            run=corners[start:start+size]
            seams.extend(np.linalg.norm(run[:-1,:,[1,2]]-run[1:,:,[0,3]],axis=-1).ravel())
            start+=size
        assert start==len(c)
        offsets=sh.distance(lines,sh.points(c))
        gauge=np.abs(g-1.435)
        v,f=load('tram_'+str(i))
        bounds=(-46.,-8.,33.,9.)
        floor=shaft(v[tri(f)],bounds)
        v,f=load('tram_roof_'+str(i))
        upper=shaft(v[tri(f)],bounds)
        heights=[]
        probes=0
        gaps=[]
        hmin=9.
        for x in np.arange(ENTRY[i]+.043,END[i]-.651,.194):
            for d in (-1.,1.):
                y=mid(i,x)+d*(.701 if i==49 else 1.66)
                z=floor(x,y)
                assert len(z),(i,x,y)
                heights.append(abs(z[-1]-level(i,x)))
                head=upper(x,y)
                if len(head):hmin=min(hmin,head.min()-z[-1])
                if x>=RAMP[i]:
                    edge=rim(i,d,x)
                    gaps.append(lines.distance(sh.Point(x,edge)))
                probes+=1
        points=mapxy(*[float(PLACES[i][k]) for k in ('u','v')])
        axis=local(i,FIX[NODE[i]])
        span=[float(rim(i,1,x)-rim(i,-1,x)) for x in np.linspace(RAMP[i],END[i],71)]
        trees=[]
        road=[]
        rail=sh.buffer(lines,2.317)
        sh.prepare(rail)
        for j in meta['parts']:
            if not j['key'].startswith(('leaf_','shrub_')):continue
            ins=streams(j)[-1]
            xy=local(i,ins[:,:2])
            for index in np.flatnonzero(sh.contains_xy(rail,*xy.T)):
                trees.append([j['key'],int(index),*xy[index].round(3)])
            for index in np.flatnonzero(corridor(i,*xy.T,-1.855)):
                road.append([j['key'],int(index),*xy[index].round(3)])
        report=dict(rail_probes=len(c),offset_mm=float(1000*offsets.max()),
                    rail_joints=len(seams),seam_mm=float(1000*max(seams)),
                    gauge_error_mm=float(1000*gauge.max()),foot_samples=probes,
                    deck_mm=float(1000*max(heights)),overhead_m=float(hmin),
                    min_track_distance=float(min(gaps)),trees=trees,road=road,
                    verge={k:q for k,q in meta['meta']['tram'][str(i)].items() if k in ('planted','lamps','removed')},
                    guide_offset_m=float(np.linalg.norm(np.subtract(points,FIX[NODE[i]]))),
                    station_local=axis.tolist(),span_m=[min(span),max(span)],
                    boarding_m=END[i]-RAMP[i],ramp_m=RAMP[i]-ENTRY[i])
        print('station',i,str(report)[:502])
        assert report['gauge_error_mm']<.4 and report['offset_mm']<.4
        assert report['seam_mm']<.1
        assert report['deck_mm']<9. and hmin>2.1
        assert min(gaps)>1.46
        assert not trees and not road
        stations[str(i)]=report
    return stations


if __name__=='__main__':
    command(run)
