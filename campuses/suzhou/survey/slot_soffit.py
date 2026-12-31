"""Trim the solid oak runs and paper lining beneath the west garden.

Only the left arm is shortened. Carry the two light fixtures on each
affected run. Leave all existing daylight holes open in the white and
paper lining. Keep the floor below clear.
"""
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import eave_lining as base
from slot_form import N,S,edge,root,end,floor,plane,NEGATIVE
from hill_plan import ridge,require
from hill_shell import xyz,trim,join,blank,extract,C

KEY=base.KEY


def lining():
    panel=blank(KEY)
    def profile(d,inside):
        h=min(ridge.height(d)-.79,9.38+(98-d)*.057)+.396
        if not inside:return [(-8.788,-d,h),(.911,-d,h)]
        # Keep the edit west of the first light well. End the liner
        # on the inside face of the supporting channel.
        return [(max(-8.788,edge(d)+.073),-d,h+min(0.,root(d)-floor(d))),
                (end(d),-d,h),(.911,-d,h)]
    removed=0.
    rows=[*range(90,112),S,112.]
    for d,D in zip(rows[:-1],rows[1:],strict=True):
        a=profile(d,d<S)
        b=profile(D,d<S)
        for j in range(len(a)-1):
            for p in ([a[j],b[j],b[j+1]],[a[j],b[j+1],a[j+1]]):
                poly=sh.Polygon(np.array(p)[:,:2])
                keep=poly.difference(NEGATIVE)
                removed+=poly.area-keep.area
                r,s,t=plane(np.array(p))[:,0]
                xyz(panel,'paper',keep,lambda x,y:r*x+s*y+t-.119,lambda x,y:r*x+s*y+t)
    require(8.<removed<23.,'existing light well')
    return extract(panel),removed


def arm(part,d,left):
    centre=float(base.CENTRE(d))
    y=-d+.041
    h=min(ridge.height(d)-.79,9.38+(98-d)*.057)
    depth=0. if d==N else min(0.,root(d)-floor(d))
    z=h+.014+depth
    x=centre+.192
    w=h+.188
    require(x-left>1.,('arm',d))
    part.beam('oak',(left,y,z),(x,y,w),.052,.147)
    if int(round((d-54)*4))%12==4:
        for t in (.287,.717):
            a=left+t*(x-left)
            b=z+(w-z)*t
            part.cylinder('anodized',a,y,b-.122,b-.072,.069,12)
            part.cylinder('light',a,y,b-.126,b-.121,.056,12)


def rebuild(row):
    v,f,m,t=row
    original=base.bars()[0]
    n=len(original[1])
    require(np.array_equal(v[-len(original[0]):],original[0]) and
            np.array_equal(f[-n:]-(len(v)-len(original[0])),original[1]) and
            np.array_equal(m[-n:],original[2]),'southern array')
    p=v[f]
    remove=(m==C['paper'])&(p[:,:,1].max(1)<=-N+.00001)&(p[:,:,1].min(1)>=-112.00001)
    require(remove.sum()>130,'old liner')
    owner=np.flatnonzero(m[-n:]==C['oak']).reshape(-1,2,6)+len(f)-n
    part=blank(KEY)
    ids=[]
    for j,(a,b) in enumerate(owner):
        d=N+j*.25
        if d<=N or d>=S:continue
        # Northward pitch offset of 41 mm. Keep both corners of the
        # last batten above the supporting return, including its width.
        left=max(base.WEST,edge(d-.041)+.121)
        remove[a]=True
        if j%12==4:
            lam=np.arange(a[-1]+1,b[0])
            require(len(lam)==128 and np.all(np.isin(m[lam],[C['anodized'],C['light']])),
                    'old fixtures')
            remove[lam]=True
        arm(part,d,left)
        ids.append(d)
    cap,removed=lining()
    out=join(join(trim(row,~remove),cap),extract(part))
    for k in ('oak','anodized','light','white'):
        require((m==C[k]).sum()==(out[2]==C[k]).sum(),'inventory '+k)
    return out,dict(stations=ids,removed_faces=int(remove.sum()),opening=removed)
