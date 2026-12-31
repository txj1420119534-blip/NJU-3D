"""Carry the lining, its sockets and two runs of grass to the revised section."""
from pathlib import Path
from random import Random
import sys
from unittest.mock import patch

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import slot_plants as plants
from hill_beds import hedge
from hill_plan import island,BEDS
from bend_deck import (BACK,JOIN,FACE,GRID,centre,grade,datum,facets,blank,extract,trim,join,
                       require,C)

LINING='atrium_lining'
GRASS=plants.KEY


def lift(d):
    # Unchanged straight curtain and original eastern white canopy.
    # South of 90 the earlier timber already follows the tapered soffit.
    tail=min(0.,datum(FACE)-grade(FACE))
    marks=[min(0.,datum(k)-grade(k)) if k<=FACE else tail*(JOIN-k)/(JOIN-FACE)
           for k in GRID]
    return np.interp(d,GRID,marks,left=0.,right=0.)


def lining(row):
    v,f,m,t=row
    w=v.copy()
    tally={}
    altered=np.zeros(len(v),bool)
    for key in ('oak','paper','light','anodized','white'):
        ids=np.unique(f[m==C[key]])
        x,y,z=v[ids].astype(float).T
        d=-y
        # The machined members are rigid pieces. Translate both ends of
        # each batten and each downlight by the same amount as their mount.
        if key=='oak':d=np.rint(d*4.)*.25
        if key in ('light','anodized'):d=np.rint(d)
        g=lift(d)
        if key=='white':
            # Only the underside of the upstand beside the timber. Its
            # top edge and the adjacent white soffit retain their levels.
            h=np.array([grade(u) for u in d])
            apply=(x>.83)&(x<.959)&(z<h-.927)
        else:
            apply=x<.94
        pick=apply&(g<-.00001)
        j=ids[pick]
        require(not altered[j].any(),'duplicate ceiling edit')
        altered[j]=True
        w[j,2]+=g[pick].astype('<f4')
        tally[key]=int(pick.sum())
    moves=w[:,2]-v[:,2]
    require(np.array_equal(w[:,:2],v[:,:2]) and tally['oak']>1000 and
            tally['paper']>80 and tally['light']>200 and tally['anodized']>40 and
            -.46<moves.min()<-.25 and moves.max()==0.,('drop',tally,moves.min()))
    return (w,f,m,t),dict(vertices=tally,drop_m=float(-moves.min()))


def roots(points):
    with patch.object(plants,'patches',facets):
        return plants.datum(np.asarray(points))


def old_hedges(row,keep):
    v,f,m,t=row
    stem=blank(GRASS)
    hedge(stem,Random(0),0.,0.,0.,.2)
    width=len(extract(stem)[1])
    prior=155
    selected=np.arange(len(m)-width*prior,len(m)).reshape(prior,width)
    base=v[f[selected[:,:4],0]].mean(1)
    require(np.all(m[selected[:,0]]==C['bark']) and
            (-base[:,1]).min()>89.9 and (-base[:,1]).max()<111.3,'former hedge')
    remove=(-base[:,1]<JOIN)
    keep[selected[remove]]=False
    return int(remove.sum())


def garden(row):
    v,f,m,t=row
    w=v.copy()
    keep=np.ones(len(m),bool)
    old=old_hedges(row,keep)
    ids=np.flatnonzero(keep&(f[:,2]==f[:,3])&(m!=C['bark']))
    base=v[f[ids,:2]].mean(1).astype(float)
    x,y=base[:,:2].T
    zone=(y<=-BACK)&(y>=-JOIN)&(x<.08)
    ids=ids[zone]
    xyz=base[zone]
    x,y,z=xyz.T
    require(np.unique(f[ids,:3]).size==3*len(ids),'shared grass')
    protect=sh.union_all([sh.Polygon(island(b,.326)) for b in BEDS])
    pots=sh.contains_xy(protect,x,y)
    cross=x<centre(-y)+.329
    keep[ids[cross]]=False
    require(not np.any(pots&cross),'bed overlap')
    move=(~cross)&(~pots)
    ground=roots(xyz[move,:2])
    delta=ground-z[move]-.021
    require(np.isfinite(delta).all() and len(delta)>1500,'support')
    w[f[ids[move],:3],2]+=delta[:,None].astype('<f4')
    embed=ground-w[f[ids[move],:2],2].mean(1)
    require(embed.min()>.0209 and embed.max()<.0211,'root contact')
    part=blank(GRASS)
    rng=Random(2905)
    xy=[]
    for i in range(181):
        d=BACK+.077+(i+rng.random())*(JOIN-BACK-.154)/181
        xy.append([centre(d)+rng.uniform(.428,.623),-d])
    heights=roots(xy)
    require(np.isfinite(heights).all() and not sh.contains_xy(protect,*np.array(xy).T).any(),
            'hedge setback')
    for (a,b),h in zip(xy,heights,strict=True):
        hedge(part,rng,a,b,h,rng.uniform(.166,.345))
    revised=join(trim((w,f,m,t),keep),extract(part))
    info=dict(removed_blades=int(cross.sum()),removed_hedges=old,added=len(xy),
              settled=len(delta),shift_m=float(np.max(np.abs(delta))),protected=int(pots.sum()))
    return revised,info
