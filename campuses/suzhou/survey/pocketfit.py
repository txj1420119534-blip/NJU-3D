"""West entrance apron. Independent oblique read-back and coverage."""
from pathlib import Path
import sys
import numpy as np
import shapely as sh
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from check import tri,shaft,wing_mesh
from geometry import wing,read_model
from road_frame import line
from pocket import garden,EDGE,MOUTH,slope
from glen_frame import FILM,VIEWS
from forumfit import project
from photogates import command
from visibility import hits

# At kerb, north and south limits. The last photo guided the plan.
READINGS=[np.array([(91,211),(124,276)])*630/596+[902,382],
          np.array([(117,206),(160,298)])*381/469+[907,454],
          np.array([(17,270),(73,436)])*896/703+[1024,405]]


def run(model,out=None,tool=None,spp=4):
    meta,get=read_model(model)
    parts={p['key']:p for p in meta['parts']}
    v,f,mat=wing_mesh(get(parts['mountain_apron']))
    tag=next(j for j,m in enumerate(meta['materials']) if m[0]=='joint')
    base=v[tri(f[mat==tag])]
    surface=v[tri(f[mat!=tag])]
    def area(a):
        return np.abs(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])[:,2]).sum()*.5
    floor=garden()
    assert abs(area(base)-floor.area)<.001
    windows=(-86.,-117.,-70.,-99.)
    up=shaft(np.vstack([base,surface]),windows)
    diff=[]
    sh.prepare(floor)
    for x in np.arange(-83.46,-71.98,.146):
        for y in np.arange(-115.55,-101.98,.151):
            if not sh.contains_xy(floor,x,y):continue
            h=up(x,y)
            assert len(h)
            diff.append(abs(h[-1]-slope(x,y)))
    assert max(diff)<.009
    points=[]
    for d in MOUTH:
        x,y=line(d,EDGE)
        p=v[np.argmin(np.linalg.norm(v-[x,y,slope(x,y)-.005],axis=1))]
        assert np.linalg.norm(p-[x,y,slope(x,y)-.005])<.0001
        points.append(p)
    old=[(*line(d,EDGE),-.029) for d in (105.103,110.566)]
    data={}
    for i,((label,key,*_),c,target) in enumerate(zip(VIEWS,FILM,READINGS)):
        def rms(q):
            r=project(c[:8],q,roll=c[8])-target
            return float(np.sqrt(np.sum(r*r)/len(r)))
        rays=hits(meta,get,meta['cameras'][key]['eye'],[(*wing(x,y),z) for x,y,z in points])
        data[label]=dict(fit=i==2,prior=rms(old),model_px=rms(points),
                         blocked=[r['part'] for r in rays if r['blocked']])
    print('apron',data,'samples',len(diff),'max delta',max(diff))
    return dict(area_m2=floor.area,surface_m2=float(area(surface)),samples=len(diff),
                max_delta_m=max(diff),frames=data)


if __name__=='__main__':command(run)
