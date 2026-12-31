"""Keep the full south return in silhouette and reopen its gallery view.

One north assembly and the 16 vision panels in the south return change
material slots only. All shadow panels, spandrels and rails stay in place.
"""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import corner_skin
from crown_site import encoded,require
from geometry import NAMES

KEY='ridge_high'
NORTH=33
SOUTH=tuple(range(529,560,2))
FOLD='3e3860da9c40ea500e7b3be895707f53e34de7f573985b87b376b6c1ef7efab4'


def band(row,coat):
    require(coat in ('clear','veilglass'),'glass coating')
    v,f,mat,w=row
    require((len(v),len(f),len(mat),len(w))==(5928,4446,4446,1),'fold edition')
    revised=mat.copy()
    seen=[]
    for i in (NORTH,)+SOUTH:
        start=i*6
        pick=slice(start,start+6)
        a=v[8*i:8*(i+1)]
        old='graphite' if i==NORTH else 'sky'
        require(np.all(mat[pick]==NAMES.index(old)) and
                set(f[pick].flat)==set(range(8*i,8*(i+1))),'original slot')
        # The south-facing surface has the minimum local Y.
        front=v[f[start+2]]
        require(np.ptp(front[:,1])==0 and front[0,1]==a[:,1].min() and
                abs(front[0,1]-(-21.896 if i==NORTH else -148.066))<.001,
                ('south face',i))
        revised[pick]=NAMES.index('clear')
        if i!=NORTH:revised[start+2]=NAMES.index(coat)
        seen.extend(range(start,start+6))
    require(seen==np.flatnonzero(mat!=revised).tolist(),'independent material slots')
    new=v,f,revised,w
    proof=dict(north=NORTH,south=list(SOUTH),coating=coat,faces=len(seen),
               geometry=encoded((v,f,w)),before=encoded(row),after=encoded(new))
    return new,proof


def refit(source,*,tint='clear'):
    pcs,design=corner_skin.refit(source)
    label,old=pcs[KEY]
    new,design['windows']=band(old,tint)
    pcs[KEY]=label,new
    return pcs,design
