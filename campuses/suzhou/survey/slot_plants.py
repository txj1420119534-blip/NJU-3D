"""Re-root the grass by ray height at each blade. Keep all potted plants."""
from pathlib import Path
import sys
from random import Random

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from slot_form import N,S,TERRACE,plane,patches,centre,blank,extract,trim,join,require,C
from hill_beds import hedge
from hill_plan import SKY,arcs,island,BEDS
import shapely as sh

KEY='ridge_grass'


def datum(xy):
    z=np.full(len(xy),np.nan)
    for key,p in patches():
        if key!='turf':continue
        q=p[:,:2]
        ids=np.flatnonzero(((xy>=q.min(0)-.00001)&(xy<=q.max(0)+.00001)).all(1))
        if not len(ids):continue
        a,b,c=q
        uv=(xy[ids]-a)@np.linalg.inv(np.array([b-a,c-a]))
        inside=(uv.min(1)>=-.00001)&(uv.sum(1)<1.00001)
        j=ids[inside]
        z[j]=np.c_[xy[j],np.ones(len(j))]@plane(p)[:,0]
    return z


def edit(row):
    v,f,m,t=row
    # Select just the single-triangle blades. Each hedge has a capped
    # trunk with eight faces followed by eleven leaf quadrilaterals.
    p=v[f]
    use=(f[:,2]==f[:,3])&(m!=C['bark'])&(p[:,:,1].min(1)<-87.9)&(p[:,:,0].min(1)<-2.6)
    allowed=[C[k] for k in ('grass_dark','spring','box','gan','flax')]
    require(np.isin(m[use],allowed).all(),'unsupported leaf')
    ids=np.flatnonzero(use)
    bases=v[f[ids,:2]].mean(1).astype(float)
    x,y,z=bases.T
    d=-y
    inbed=sh.contains_xy(sh.Polygon(island(BEDS[-1],.12)),x,y)
    wall=(d>=N-.04)&(d<=S+.205)&(x<centre(d)+.329)
    keep=np.ones(len(f),bool)
    remove=wall|((d>S)&(x<TERRACE+.034))
    require(not np.any(remove&inbed),'bed affected')
    keep[ids[remove]]=False
    support=datum(bases[:,:2])
    wanted=(d>=88)&~inbed&~remove
    require(np.isfinite(support[wanted]).all(),'blade outside support')
    delta=support-z-.021
    change=wanted&(np.abs(delta)>.005)
    require(np.unique(f[ids,:3]).size==3*len(ids),'shared blade')
    w=v.copy()
    w[f[ids[change],:3],2]+=delta[change,None].astype('<f4')
    embed=support[change]-w[f[ids[change],:2],2].mean(1)
    require(min(embed)>.0209 and max(embed)<.0211,'blade contact')
    # A narrow planting strip is visible between the handrail and
    # turf. Bypass the hedge around the original western opening.
    part=blank(KEY)
    rng=Random(2598)
    roots=[]
    limit=sh.Polygon(arcs(SKY[0],-.47))
    for i in range(155):
        r=N+.2+(i+rng.random())*(S-N-.47)/155
        a=centre(r)+rng.uniform(.428,.623)
        if sh.contains_xy(limit,a,-r):continue
        roots.append((a,-r))
    heights=datum(np.array(roots))
    require(np.isfinite(heights).all(),'new root outside turf')
    for (a,b),z0 in zip(roots,heights,strict=True):
        hedge(part,rng,a,b,z0,rng.uniform(.129,.312))
    output=join(trim((w,f,m,t),keep),extract(part))
    counts=dict(blades_lifted=int(change.sum()),old_removed=int(remove.sum()),new_sprays=len(roots),
                max_shift=float(np.max(np.abs(delta[change]))))
    return output,counts
