"""Clip-on stone lining and a lower sill at the end of the east wing.

The dimensions describe a study within the existing slab and glass constraints.
No changes to the original window, ceiling, support or egress prototypes.
"""
from pathlib import Path
import random
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from crown import fresh,payload,renew,require,NAMES,GLASS,TOE,T,TOP,LEFT,R,FRONT

# corner_fit.solve(bound=True), metres in the local Nanyong frame.
FITTING=(20.675786,-148.885752,24.098792,8.083807,-148.126)
LOWER=8.084
UPPER=24.099
X=20.676
Y=-148.886
EDGE=22.477
REAR=-148.481
ROWS=66


def pier(m):
    # Recessed joints and a metal corner strip between two tile fields.
    # Stop ahead of the original 74 mm sill trim, leaving the first light.
    rng=random.Random(91842)
    m.slab('charcoal',X+.036,Y+.038,EDGE-.019,REAR,LOWER+.036,UPPER-.028)
    m.slab('iron',X,Y,X+.036,Y+.038,LOWER+.036,UPPER-.028)
    m.slab('bluebrick',EDGE-.019,Y+.038,EDGE,REAR,LOWER+.036,UPPER-.028)
    m.slab('iron',X,Y,EDGE,REAR,LOWER,LOWER+.036)
    m.slab('slate',X,Y,EDGE,REAR,UPPER-.028,UPPER)
    # Thermal break and brackets carry the projection to the as-modelled
    # wall. Cut above and below the existing window band, never through it.
    m.slab('slate',X+.013,REAR,20.89,-148.428,9.269,23.919)
    m.slab('slate',20.89,REAR,EDGE-.005,-148.39,9.552,23.943)
    m.slab('iron',X+.002,REAR,EDGE-.007,-148.257,LOWER+.014,9.093)
    m.slab('shadow',X+.002,REAR,EDGE-.007,-148.257,LOWER,LOWER+.014)
    steps=np.linspace(LOWER+.036,UPPER-.028,ROWS+1)
    # Alternate a few adjacent tones rather than painting a uniform colour.
    for j,(h,H) in enumerate(zip(steps,steps[1:])):
        side=rng.choice(['felt17','tar','stone','tar','felt17'])
        m.slab(side,X,Y+.038,X+.036,REAR,h+.0045,H-.0045)
        m.slab(rng.choice(['renash','base','lightbrick','base','renash']),
               X+.036,Y,EDGE,Y+.038,h+.0045,H-.0045)
    return dict(row_pitch=steps[1]-steps[0],rows=ROWS,seam=.009,panel_depth=.038,
                fitted=FITTING,built=[X,Y,UPPER,LOWER,FITTING[4]],rear=REAR,edge=EDGE)


def envelope(body,v,ma,lining):
    # Over the solid red riser, try a dark backpan behind clear glass.
    # Stop the shadow box at the underside of the stone-clad pier and
    # keep the lower course and its original transoms separately editable.
    changed=[]
    for i,xyz in enumerate(v.reshape(-1,8,3)):
        mat=NAMES[ma[6*i]]
        x,y,z=xyz.min(0).astype(float)
        X,Y,Z=xyz.max(0).astype(float)
        if lining and abs(y-FITTING[4])<.0001 and x>18.07 and mat in ('sky','graphite'):
            require(X<20.528 and z>5.32 and Z<TOE,'riser opening')
            if z<LOWER:
                body.slab(mat,x,y,X,Y,z,LOWER)
            body.slab('clear',x,y,X,Y,max(LOWER,z),Z)
            body.slab('shadow',x,Y+.009,X,Y+.024,max(LOWER,z),Z)
            changed.append([i,'backpan'])
        elif lining and abs(y-GLASS)<.0001 and z>22.3 and mat=='sky':
            body.solid('ink',xyz)
            changed.append([i,'top'])
        else:
            body.solid(mat,xyz)
    if lining:
        require(len(changed)==8,'coated panels')
        body.slab('shadow',LEFT+.004,FRONT+.004,R-T-.022,GLASS-.073,TOP-T-.013,TOP-T-.005)
    return changed


def refit(source,*,tint='sky',lining=True):
    pcs,record=renew(source,tint=tint)
    key='ridge_high'
    desc,(v,f,ma,where)=pcs[key]
    body=fresh(key,'南端折面、通廊和东翼转角',desc['lod'])
    record['changes']=envelope(body,v,ma,lining)
    record['corner']=pier(body)
    p,rows=payload(body,0)
    require(np.array_equal(where,rows[3]) and all(
        np.array_equal(b[:k],a[:k]) for k,a,b in zip([463*8,463*6,463*6],rows,[v,f,ma])
    ),'inherited solids')
    pcs[key]=p,rows
    record['parts'][key]['new_count']=len(rows[1])//6
    return pcs,record
