"""Local, editable front-sheet finishes. No change to geometry or lighting."""
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from revision import require

# Key, colour, roughness, and (sky blend, diffuse fill, relative passage).
# The tint of the return is eased off the low bound of the robust fit.
SHEETS={
    'slope':('eave_silver','b0bdc0',.086,(.72,.12,.8)),
    'return':('eave_recess','4b575d',.108,(.72,.12,.8)),
    'upper':('eave_upper','90a9b2',.094,(.84,.24,.69)),
    'well':('eave_well','c6e1ec',.140,(.89,.39,.66)),
}
FINISHES=[[k,h,r,'clear'] for k,h,r,p in SHEETS.values()]


def panels(data,get):
    """One face ID per real pane. Retain southern end and north gable."""
    old=data['materials']
    require(len(old)==281 and old[-1][0]=='return_coat','eave colours')
    veil=next(i for i,k in enumerate(old) if k[0]=='veilglass')
    v,f,m,t=get('ridge_glass')
    panes=np.array(data['meta']['eave']['main'])
    keep=np.array(data['meta']['field_steps']['return_panes'])
    require(np.array_equal(keep,np.flatnonzero(m==len(old)-1)),'lower return')
    n=m.copy()
    faces={'slope':panes[panes[:,2]==0,0],'return':panes[panes[:,2]==1,0],
           'upper':np.flatnonzero((m==veil)&(np.arange(len(m))>=11)&(np.arange(len(m))<=540))}
    expected={'slope':256,'return':96,'upper':477}
    for k,ids in faces.items():
        require(len(ids)==expected[k] and np.all(n[ids]==veil),k)
        if k=='upper':require(v[f[ids],2].min()>13.342,'gallery cut')
        n[ids]=len(old)+list(SHEETS).index(k)
    require(np.sum(m!=n)==sum(expected.values()) and np.array_equal(n[keep],m[keep]),
            'coated face count')
    x,y,r,s=get('ridge_skylights')
    require(len(r)==108 and np.all(r==veil),'well faces')
    return {'ridge_glass':(v,f,n,t),
            'ridge_skylights':(x,y,np.full_like(r,len(old)+list(SHEETS).index('well')),s)}
