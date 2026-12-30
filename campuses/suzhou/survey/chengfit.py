"""M1 marks, V125 and road clearance for the three #25 south pitches.

V125 pixels are read through the trees, so retain off-line errors and
any early ray hits. No new camera or campus-map similarity is estimated.
"""
import sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import shapely as sh
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import GRID,SCALE,mapxy,rotate,read_model
from photogates import command
from courtfit import image
from clubfit import stats
from pufit import hidden
from cheng_frame import (ORIGIN,AIR,PAIR,NET,W,DIV,E,NORTH,SOUTH,TOP,BOTTOM,
                         GOAL_W,GOAL_E,HALF,Y,LEVEL)

# Two north edges, the west end of the field and the presumed halfway
# line. East corner uncertain in the trees; no proxy for a measured point.
FILM=np.array([(106,67),(246,74),(302,75),(441,78),(527,69),(838,83)])*413/1176+[3085.,674.]
MARK=np.array([(84,118),(165,118),(190,118),(268,118),(298,92),(470,92),
               (641,92),(298,266),(641,266)])*156/689+[1250.,1148.]


def run(model,out=None,tool=None,spp=4):
    data,read=read_model(model)
    parts={p['key']:p for p in data['parts']}
    v,_,_,poses=read(parts['residence_courts'])
    a,b=mapxy(*ORIGIN)
    assert np.allclose(poses[0],(a,b,0.,GRID,1.),rtol=0.,atol=.0002)
    trees=cKDTree(v)
    controls=np.array([(x+s*4.5,NET+9.,LEVEL+.004) for x in PAIR for s in (-1,1)]
                     +[(x,Y+10.,LEVEL+.004) for x in (GOAL_W,HALF,GOAL_E)]
                     +[(x,Y-10.,LEVEL+.004) for x in (GOAL_W,GOAL_E)])
    near,ids=trees.query(controls)
    q=v[ids].astype(float)
    offset=image(AIR,q[:6])-FILM
    guide=(MARK*1500./3308.-ORIGIN)*[SCALE,-SCALE]
    delta=q[:,:2]-guide
    seen=hidden(data,read,'BallLine',AIR,ORIGIN,(2990.,519.,514.,289.),q[:6])
    limit=sh.union_all([sh.box(W,SOUTH,DIV,NORTH),sh.box(DIV,BOTTOM,E,TOP)])
    gaps=[]
    for r in data['meta']['routes_xy']:
        pts=[rotate(x-a,y-b,-GRID) for x,y,z in r['points']]
        path=sh.LineString(pts)
        gaps.append((round(limit.distance(path)-r['width']/2,4),r['key']))
    lines=dict(map_points=MARK.round(2).tolist(),vertices=q.round(4).tolist(),
               net_px=stats(offset[:4]),pitch_px=stats(offset[4:]),
               guide_m=dict(delta=delta.round(3).tolist(),rms=stats(delta)['rms']),
               nearest_m=near.tolist(),roads=sorted(gaps)[:4],hidden=seen)
    print('Cheng fields',lines['net_px']['rms'],lines['pitch_px']['rms'],lines['roads'],seen,flush=True)
    assert max(near)<.085 and min(gaps)[0]>.74
    return lines


if __name__=='__main__':
    command(run)
