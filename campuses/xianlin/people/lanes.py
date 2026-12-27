"""Block pairs and single walkers on the four paved approaches to Du Xia.

These are illustrative extras, not recorded people or a crowd measurement.
Take crossfall from the same ground grid as the brickwork. Numerically
check each route against the final paved polygons and parking boundaries.
"""
from pathlib import Path
import json
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parent/'campus'),str(HERE.parent/'avenue')]
from ground import Site,parser
from walk import column,top
from traffic import world


# Side, initial/final station on path, lateral displacement, start/end frames,
# clothes, relative height, stride length, phase and conversational head turn.
STAGING=[
    (-1, 33., 124.,  -.96, 395,2238,1, .979,1.232,.18,-.40),
    (-1, 33.24,124.24, .05,395,2238,3,1.06,1.303,.97,.376),
    (-1,129.,  42.,  1.03, 276,2131,4, .96,1.192,.62,0.),
    ( 1, 39., 129.,  -.98, 735,2437,2,1.02,1.28,.01,0.),
    ( 1,116.,  35.,   .06, 586,2331,0,1.05,1.32,.84,.321),
    ( 1,115.63,34.63,1.01, 586,2331,5, .999,1.26,.91,-.348),
    (-1,149., 255.,  -.97, 560,2740,4, .994,1.26,.87,0.),
    (-1,256., 157.,  -.025,130,2080,2,1.056,1.29,.64,.05),
    (-1,250., 151.,  1.09, 970,3014,5,1.03,1.25,.12,0.),
    ( 1,245., 151.,  -.94, 935,3001,3,1.021,1.29,.27,0.),
    ( 1,149., 251.,   .04, 594,2740,1, .956,1.188,.72,-.344),
    ( 1,149.4,251.4, 1.08, 594,2740,0,1.013,1.29,.79,.306)
]


def place(site,path):
    raw=json.loads(path.read_text())
    paving=sh.union_all([sh.Polygon(p) for p in raw['walk']])
    avoid=sh.union_all([sh.Polygon(p) for p in raw['avoid']])
    lanes=[]
    for i,(side,a,b,u,start,end,style,height,stride,phase,look) in enumerate(STAGING):
        y=np.linspace(a,b,int(abs(a-b)*8.)+1)
        x=column(side,y)+u
        xy=world(np.column_stack((x,y)))
        line=sh.LineString(xy)
        if not paving.contains(line.buffer(.42)) or line.distance(avoid)<.57:
            raise ValueError(f'Walker {i} leaves paving')
        z=top(site,*xy.T)
        lanes.append(dict(path=np.column_stack((xy,z)).round(6).tolist(),start=start,end=end,
                          style=style,stature=height,phase=phase,stride=stride,look=look))
    return lanes


if __name__=='__main__':
    p=parser(__doc__)
    p.add_argument('paving',type=Path)
    p.add_argument('dest',type=Path)
    a=p.parse_args()
    rows=place(Site(a.vectors,a.library,a.landmarks,a.base),a.paving)
    with a.dest.open('x') as out:
        json.dump(rows,out,separators=(',',':'))
    print(len(rows),'pedestrian lanes')
