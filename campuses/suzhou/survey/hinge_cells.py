"""Triangulate the lower glass and carry the joints on the same surface.

All neighbouring strips have exactly matching samples along the long
bars. The measured oblique directions on the face control seams, not
subdivision counts. No transparent planes overlap at the boundaries.
"""
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import hinge_section as model
import prism_cells as previous
from revision import require,read
from eave_mesh import inset

COUNT=32
V=np.linspace(0.,1.,COUNT+1)
BANDS=previous.BANDS.copy()
BANDS[5:11]=np.array([
    [14.3684,1.3385,1.2375,-1.1907,.1398,.1661],
    [15.4441,1.5951,.851,-.2166,-.332,.4466],
    [16.2007,2.181,.4856,-1.9896,.2687,.1553],
    [16.0908,.8819,-.2068,-1.1109,.0096,-.1308],
    [14.8674,1.2728,-1.9424,.185,.2116,.4435],
    [12.8461,1.3251,-1.982,.9532,-1.178,.2587]])


def verify_phase(path):
    import hinge_phase
    from revision import digest
    info=read(path)
    require(info['script']==digest(Path(hinge_phase.__file__)) and
            info['surface']==digest(Path(model.__file__)),'phase version')
    a=np.array([row['model'] for row in info['results']])
    require(abs(a-BANDS[5:11]).max()<.000051,'phase controls')


def on_edge(grid,v):
    """Interpolate exactly on each edge of the installed depth strips."""
    i=np.minimum(COUNT-1,(v*COUNT).astype(int))
    h=(v*COUNT-i)[:,None]
    return grid[i]+h*(grid[i+1]-grid[i])


def lower(glass,frame):
    s,high,low=model.slices()
    rail=model.surface(model.BAYS,V[None,:])
    for edge in rail:
        for x,y in zip(edge,edge[1:]):
            frame.beam('alum',x,y,.067,.083)
            frame.beam('anodized',inset(x,.192),inset(y,.192),.112,.203)
    for x,y in zip(high,high[1:]):frame.beam('steel',x,y,.083,.109)
    for x,y in zip(low,low[1:]):frame.beam('steel',x,y,.031,.036)
    # Secondary seams terminate on a complete bay. Their cadences may
    # differ on either side of a primary bar.
    rows=[]
    strips=[]
    lengths=[]
    for j in range(len(BANDS)):
        with patch.object(previous,'profile',model),patch.object(previous,'BANDS',BANDS):
            u,_,v=previous.coordinates(j,s)
        grid=model.surface(u,V[None,:])
        require(np.max(abs(grid[[0,-1]]-rail[[j,j+1]]))<1.e-10,'ribs')
        lo=len(rows)
        for g,G,l,r in zip(grid,grid[1:],v,v[1:]):
            for k in range(COUNT):
                rows.append((len(glass.mat),j,0,k))
                glass.poly('veilglass',[g[k],g[k+1],G[k+1],G[k]])
            pos=on_edge(g,l)
            far=on_edge(G,r)
            for k in np.flatnonzero((np.diff(l)>0.)|(np.diff(r)>0.)):
                if max(l[k],r[k])==0.:continue
                x,w=pos[k],far[k]
                centre=(l[k]+r[k])*.5
                length=float(np.linalg.norm(x-w))
                if length<.003:continue
                lengths.append(length)
                frame.beam('steel',x,w,.019,.026)
                previous.fins(frame,j,x,w,centre,k)
        strips.append(dict(number=j,columns=u.tolist(),panes=len(rows)-lo))
    require(len(lengths)>600,'missing subsidiary joints')
    return rows,dict(strips=strips,majors=len(rail),quads=len(rows),depth=COUNT,
                     runs=len(lengths),length_m=sum(lengths),shortest_m=min(lengths),
                     coefficients=BANDS.tolist())
