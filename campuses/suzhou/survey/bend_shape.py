"""Northern return of the west garden, tied to the four far post pairs.

All station coordinates in metres. d increases to the south. Keep the
straight tangent from 92 m to the southern mitre. Continue the observed
bend beyond the last pair with a provisional return to the old roof.
"""
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import slot_form as line
import slot_rails as stock
from turn_gate import FAR,ALSO,BARS,project,solve
from slot_solve import samples,proj,design,PARAM,metrics
from hill_plan import floor,grade,trail,ridge,BEDS,island,require
from hill_shell import blank,extract

JOIN=92.
BACK=68.
FACE=90.
# Recovered in turn_gate.py. These are the centres of the post pairs
# on the top edge of the cap, not the roots of the planting.
POSTS=np.array([[-4.578985,-90.239606,9.740602],
                [-4.231756,-88.299657,10.091058],
                [-3.929993,-86.365559,10.416641],
                [-3.660877,-84.435097,10.734296]])
# Beyond the obstruction by the trees, preserve the previous width of
# the passage towards the westward kink in the stone path.
CONTROL=np.array([
    [BACK,line.OLD+.22,ridge.height(BACK)+1.2065],
    [70.,-7.66,13.635],[72.,-6.31,13.25],[74.,-5.095,12.868],
    [76.,-3.905,12.437],[78.,-3.421,11.957],[80.,-3.405,11.501],
    [82.,-3.524,11.137],
    *np.c_[-POSTS[::-1,1],POSTS[::-1,0],POSTS[::-1,2]],
    [JOIN,line.centre(JOIN),line.height(JOIN)]])
# Piecewise linear section breaks follow the elbows of the actual rails.
# Sample the unknown arc more finely than the post spacing.
CURVE=PchipInterpolator(CONTROL[:,0],CONTROL[:,1:],axis=0)
SECTIONS=sorted({*CONTROL[:,0].tolist(),FACE,*range(69,84,2)})
SECTION=np.c_[SECTIONS,CURVE(SECTIONS)]


def centre(d):return np.interp(d,*SECTION[:,[0,1]].T)
def high(d):return np.interp(d,*SECTION[:,[0,2]].T)
def base(d):return high(d)-1.076
def edge(d):return centre(d)-.212
def seam(d):return centre(d)+1.315


def xyz(d):
    return np.array([centre(d),-d,high(d)])


def post_stations():
    # Only the four measured post pairs are held fixed on the arc.
    # Lay out the remaining posts at even plan lengths.
    d=SECTION[SECTION[:,0]<=-POSTS[-1,1],0]
    arc=np.r_[0.,np.linalg.norm(np.diff(np.c_[centre(d),-d],axis=0),axis=1).cumsum()]
    spaces=np.linspace(0.,arc[-1],round(arc[-1]/2.02)+1)
    p=np.interp(spaces[1:-1],arc,d)
    return np.r_[p,-POSTS[::-1,1]]


def rail():
    part=blank(line.DECK)
    run=stock.run
    p=(line.centre(line.S),-line.S,line.height(line.S))
    q=xyz(JOIN).tolist()
    end=(line.WALL+.109,-line.S,line.height(line.S)-.021)
    stations=design(PARAM,np.arange(10))
    distances=np.linalg.norm(stations[:,:2]-p[:2],axis=1)
    require(np.linalg.norm(np.subtract(q[:2],p[:2]))>distances[-1],'tangent')
    sections=[run(part,p,q,distances),run(part,p,end,[.299,2.239,4.201])]
    posts=post_stations()
    for a,b in zip(SECTIONS[:-1],SECTIONS[1:],strict=True):
        P,Q=xyz(a),xyz(b)
        idx=posts[(posts>=a)&(posts<b)]
        points=[float(np.linalg.norm((P-xyz(d))[:2])) for d in idx]
        sections.append(run(part,P.tolist(),Q.tolist(),points))
    require(sum(s['count'] for s in sections)==13+len(posts),'post count')
    return extract(part),sections


def distances():
    d=np.linspace(BACK,JOIN,2401)
    t=np.array([trail(u) for u in d])
    c=np.c_[centre(d),-d]
    bank=sh.LineString(c)
    plants=[bank.distance(sh.Polygon(island(b))) for b in BEDS]
    clear=t-seam(d)-1.
    edge_gap=t-centre(d)-1.
    require(min(plants)>1.4 and min(clear)>.31 and min(edge_gap)>1.8,'bow clearance')
    return dict(length_m=bank.length,samples=len(t),edge_m=float(min(edge_gap)),
                inner_m=float(min(clear)),closest_d=float(d[edge_gap.argmin()]),beds_m=plants)


def survey():
    C=samples()
    P=np.array([xyz(d) for d in -POSTS[:,1]])
    delta=np.abs(P-POSTS).max()
    require(delta<1.e-7,'corner shift')
    records={}
    for name,marks in [('fit',FAR),('others',ALSO)]:
        img=proj(C[marks[:,0].astype(int)],P)
        scores=np.linalg.norm(img-marks[:,1:].reshape(img.shape),axis=2)
        records[name]=metrics(scores.ravel())
    solved=solve(2)['parameters']
    uv=project(solved,P*[1.,-1.,1.])
    records['A20']=metrics(np.linalg.norm(uv-BARS[8:12],axis=1))
    require(records['others']['mae']<.56 and records['A20']['mae']<3.72,'survey regression')
    return records
