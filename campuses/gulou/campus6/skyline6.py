"""Control the western neighbour of the North Building in the VR59 sightline.

Control observations are picked manually on the 8320 px rectilinear front
face. Only elevation floats. XY of both ground rings comes from the published
OSM subset. The upper envelope, glazing and rooftop details are studies.
"""
from math import cos,sin,hypot,tau
from pathlib import Path
import sys,json
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from crest6 import cast

TOWER=100949347
FLATS=88778545
# N04 is an independent check, not a constraint on either the ray or the mass.
PICKS={'vr59':[[3108,2552],[3521,2429]],'autumn':[[369,114],[507,66]]}
ROOF_PICK={'vr59':[[2955,4245],[4004,4240]]}
A=.15872


def project(cam,xy,z):
    p=np.asarray(xy)@np.array([[cos(A),-sin(A)],[sin(A),cos(A)]])
    return cast(*cam,np.c_[p,np.broadcast_to(z,len(p))])


def calibrate(data,cameras):
    byway={b['id']:b for b in data['towers']}
    result={}
    for way,segment,markers,domain in ((TOWER,[0,1],PICKS,[68.,110.]),
                                       (FLATS,[2,3],ROOF_PICK,[15.,34.])):
        t=byway[way]
        axis=np.array(t['ring'])[segment]
        heights=np.arange(*domain,.01)
        fit=cameras['vr59']
        # Solve each endpoint first. The average then represents one cornice.
        xy=np.tile(axis,(len(heights),1))
        fitted=project(fit,xy,np.repeat(heights,2)).reshape(-1,2,2)
        delta=fitted[:,:,1]-np.array(markers['vr59'])[:,1]
        z=heights[np.argmin(abs(delta),axis=0)]
        level=round(float(z.mean()),2)
        prior=t['ground']+t['z'][1]
        tests={}
        for name,obs in markers.items():
            p=np.array(obs)
            def trial(Z):
                q=project(cameras[name],axis,Z)
                return {'uv':q.round(2).tolist(),'residual':(q-p).round(2).tolist(),
                        'vertical_rms':round(float(np.sqrt(np.mean((q-p)[:,1]**2))),2)}
            tests[name]={'read':obs,'prior':trial(prior),'revised':trial(level)}
            if tests[name]['prior']['vertical_rms']<=tests[name]['revised']['vertical_rms']:
                raise ValueError(('Skyline',way,name))
        result[str(way)]={'datum':t['ground'],'prior':round(prior,3),
                          'levels':z.round(3).tolist(),'cornice':level,
                          'above_ground':round(level-t['ground'],3),'tests':tests}
    return result


if __name__=='__main__':
    src,registration,out=map(Path,sys.argv[1:])
    report=calibrate(json.loads(src.read_text()),json.loads(registration.read_text())['cameras'])
    with out.open('x') as f:json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    for key,t in report.items():
        print(key,t['levels'],t['cornice'])
        for k,j in t['tests'].items():print(k,j['prior']['vertical_rms'],j['revised'])
