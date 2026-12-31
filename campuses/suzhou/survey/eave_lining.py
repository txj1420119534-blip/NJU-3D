"""Replace the return of the oak ceiling where it crosses the white soffit.

The original parabola reaches x=7.335 m in the final bay. The short arm
should be on the east of the joint and end just before the drop at x=.895.
Model alternating tips and light trims, leaving a gap between rows.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import CubicHermiteSpline

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hill_plan import ridge,require
from garden_solids import blank,extract,geom,join,trim
from hill_shell import ceiling_cut
import moon

KEY='atrium_lining'
OLD=geom.COLOR
START=90.
WEST=-8.767
EAST=.831
CENTRE=CubicHermiteSpline([90.,96.,103.,113.,121.],
                          [-3.1432,-2.831,-3.287,-3.849,-3.94],
                          [.1624,-.023,-.074,-.023,0.])


def old_late(row):
    """Select complete bars and their two circular downlights at each bay."""
    v,f,m,_=row
    boards=np.flatnonzero(m==OLD['oak'])
    require(len(boards)==268*2*6,'timber count')
    ids=boards.reshape(-1,2,6)
    toss=np.zeros(len(m),bool)
    bypass=0
    for j,(a,b) in enumerate(ids):
        d=54.+j*.25
        if d<START:continue
        require(np.ptp(a)==5 and np.ptp(b)==5 and
                abs(v[f[a],1].mean()+d)<.0001 and abs(v[f[b],1].mean()+d)<.0001,
                'oak station')
        toss[a]=toss[b]=True
        bypass+=int(-4.28+.0058*(d-76.)**2>.884)
        if j%12!=4:continue
        for h in a,b:
            lamps=np.arange(h[-1]+1,h[-1]+27)
            require((m[lamps]==OLD['light']).all() and
                    abs(v[np.unique(f[lamps]),1].mean()+d)<.0001,'lamp mount')
            toss[lamps]=True
    return toss,bypass


def bars():
    part=blank(KEY)
    levels=[]
    left=[]
    right=[]
    for j in range(int(4*(START-54)),268):
        d=54.+j*.25
        peak=float(CENTRE(d))
        require(WEST+3.<peak<EAST-3.,'short arm')
        h=min(ridge.height(d)-.79,9.38+(98-d)*.057)
        levels.append((d,peak,h))
        for i in (0,1):
            # Stagger by 82 mm in plan. The tips pass but never touch.
            sign=1.-i*2
            l=WEST if i==0 else EAST
            x=peak+sign*.192
            delta=sign*.041
            y=-d+delta
            u=h+.014 if i==0 else h+.061
            w=h+.188
            part.beam('oak',(l,y,u),(x,y,w),.052,.147)
            (left if i==0 else right).append((x,y,w))
            if j%12!=4:continue
            for t in (.287,.717):
                m=l+t*(x-l)
                z=u+(w-u)*t
                part.cylinder('anodized',m,y,z-.122,z-.072,.069,12)
                part.cylinder('light',m,y,z-.126,z-.121,.056,12)
    require(len(levels)==124 and min(abs(a[1]-b[1]) for a,b in zip(left,right))>.08,'spacing')
    return extract(part),levels


def revise(prior):
    scene=geom.Scene()
    moon.lining(scene,ridge.height)
    previous,=scene.parts
    row=extract(previous)
    earlier,stats=ceiling_cut(row)
    require(all(np.array_equal(x,y) for x,y in zip(earlier,prior,strict=True)),
            'inherited ceiling')
    toss,reverse=old_late(row)
    pieces,tops=bars()
    kept=trim(row,~toss)
    fixed,proof=ceiling_cut(kept)
    require(stats==proof and reverse>0,'ceiling cuts')
    new=join(fixed,pieces)
    v,f,m,t=new
    oak=v[f[m==OLD['oak']]]
    high=float(oak[:,:,0].max())
    require(high<.902,'crossed soffit return')
    return new,dict(old_reversed=reverse,old_max_x=float(row[0][row[1][toss],0].max()),
                    new_max_x=high,rows=len(tops),stations=tops)
