"""South hill and Kuixing branch. Sample real solid faces in a local grid."""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import SCALE,read_model
from photogates import command
from check import wing_mesh,tri,shaft
from trailcheck import clearance
from knoll_frame import centres,pair


def tiles(triangles):
    # The bounds filter includes long triangles that cross a tile without
    # having any corner inside. Work on one cell of the actual scene at a time.
    cells={}
    def at(x,y):
        key=np.floor(np.array([x,y])/24.).astype(int)
        a,b=key
        if (a,b) not in cells:
            cells[a,b]=shaft(triangles,(24*a-.01,24*b-.01,24*a+24.01,24*b+24.01))
        return cells[a,b](x,y)
    return at


def section(route,S,probe,ground):
    def point(u,d):
        i=min(int(u),len(S)-2)
        x=S[i]*(i+1-u)+S[i+1]*(u-i)
        return x+d*(normal[i]*(i+1-u)+normal[i+1]*(u-i))
    V=np.gradient(S,axis=0)
    normal=V[:,::-1]*[-1.,1.]/np.linalg.norm(V,axis=1)[:,None]
    r=route['width']/2
    count=0
    go=[];steps=[];clear=[];flats=[];err=[]
    for f in route['flights']:
        n=f['count']
        h=f['start']
        for j in range(n+1):
            a=f['bottom']+j*f['run']
            b=a+f['run'] if j<n else f['top']
            z=f['start']+min(n,j+1)*f['rise']
            dx=min(np.linalg.norm(point(a,d)-point(b,d)) for d in (-r,r))
            (go if j<n else flats).append(float(dx))
            for d in np.linspace(-r+.067,r-.067,5):
                for u in (.36,.92):
                    p=point(a+(b-a)*u,d)
                    q=probe(*p)
                    assert len(q),(a,b,d,p)
                    alt=q[-1]
                    err.append(abs(z-alt))
                    clear.append(alt-ground(*p)[-1])
                    count+=1
            if j<n:
                p=point(.38*a+.62*b,0.)
                alt=probe(*p)[-1]
                steps.append(float(alt-h))
                h=alt
    hits=[];gap=[];samples=[]
    for i in range(len(S)-1):
        for k in (.123,.428,.746):
            for d in (-.761,0.,.761):
                xy=point(i+k,d)
                f=probe(*xy)
                if not len(f):
                    gap.append([i,k,d])
                    continue
                z=float(f[-1])
                g=ground(*xy)
                if z<g[-1]-.007:hits.append([i,k,d,round(float(g[-1]-z),3)])
                samples.append([*xy,z])
    travel=np.linalg.norm(np.diff(S,axis=0),axis=1)
    report=dict(stations=len(S),run_m=float(travel.sum()),walk_samples=len(samples),
        terrain=hits,gap=gap,flights=len(flats),treads=len(go),cross_probes=count)
    if steps:
        report.update(max_step_m=max(steps),min_going_m=min(go),min_landing_m=min(flats),
             min_above_ground_m=float(min(clear)),worst_error_m=float(max(err)),
             ascent_m=float(sum(f['finish']-f['start'] for f in route['flights'] if f['top']>f['bottom'])),
             descent_m=float(sum(f['finish']-f['start'] for f in route['flights'] if f['top']<f['bottom'])))
    return report,np.array(samples)


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    parts={p['key']:p for p in meta['parts']}
    def surfaces(*names):
        blocks=[]
        for name in names:
            v,f,_=wing_mesh(read(parts[name]))
            blocks.append(v[tri(f)])
        return tiles(np.vstack(blocks))
    ground=surfaces('ground','zhuangli')
    report={}
    info=meta['meta']['south_hill']['rim']
    report['relocated']=len(info['replanted'])
    report['low_branches']=len(info.get('canopy',[]))
    maps=[]
    def resample(path):
        s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
        return np.array([np.interp(np.linspace(0,s[-1],51),s,a) for a in path.T]).T
    for (a,b),fit in zip(pair(),centres()):
        # Keep both the initial three-junction fit and the two-end fit.
        raw=np.linalg.norm(a-b,axis=1)*SCALE
        after=2*np.linalg.norm(a-fit,axis=1)*SCALE
        arc=np.linalg.norm(resample(a)-resample(2*fit-a),axis=1)*SCALE
        maps.append(dict(n=len(a),global_rms=float(np.sqrt((raw**2).mean())),
             global_max=float(raw.max()),section_rms=float(np.sqrt((after[1:-1]**2).mean())),
             arc_rms=float(np.sqrt((arc**2).mean())),arc_max=float(arc.max()),
             section_max=float(after.max())))
    report['maps']=maps
    for name in ('s_lake','crest'):
        surface=surfaces('link_'+name,'rim_'+name)
        S=np.array(info[name]['centre'])[:,:2]
        r,P=section(info[name],S,surface,ground)
        assert not r['gap'] and not r['terrain'],(name,r['gap'][:3],r['terrain'][:3])
        if name=='s_lake':
            assert r['treads']==657 and r['flights']==66
            assert r['min_above_ground_m']>.10 and r['worst_error_m']<.004
            assert r['max_step_m']<.168 and r['min_going_m']>.279 and r['min_landing_m']>.979
        if meta['meta']['south_hill'].get('crown'):
            r['trees']=clearance(meta,read,P)
            r['shrubs']=clearance(meta,read,P,'shrub_')
            assert not r['trees']['hits'] and not r['shrubs']['hits'],(name,r)
        report[name]=r
        print(name,r['stations'],r['treads'],len(r['terrain']),len(r['gap']),
              r.get('trees',{}).get('hits'),r.get('shrubs',{}).get('hits'))
    return report


if __name__=='__main__':
    command(run)
