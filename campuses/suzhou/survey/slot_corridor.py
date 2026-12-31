"""Five west galleries between the two column lines. All units in metres."""
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from slot_site import verify,require,digest,read
from revision import write
from finite import chunks
from pool_walk import AXES
from nanyong import LEVELS

# The meeting rooms extend to x=-18.023 at the south end. The new piers
# extend to x=-14.538 from the other side. Leave 10 cm on each side.
X=-17.92
E=-14.64
S=-129.5
N=-5.1
STEP=.02
HEAD=2.22


def inspect(site,folder,out):
    data,get=verify(site,folder)
    box=sh.box(X,S,E,N)
    extent=np.array(list(product([X-2.7,E+.75],[S-.1,N+.1],[-.1,22.33])))@AXES.T
    tri=[]
    groups=[]
    for points,labels in chunks(data,get,extent.min(0),extent.max(0),False):
        t=points@AXES
        keep=(t[:,:,0].min(1)<=E+.75)&(t[:,:,0].max(1)>=X-2.7)
        if keep.any():
            tri.append(t[keep])
            groups.append(labels[keep])
    t=np.vstack(tri)
    g=np.vstack(groups)
    lo,hi=t.min(1),t.max(1)
    names=np.array([p['key'] for p in data['parts']])
    active=(hi[:,1]>=S)&(lo[:,1]<=N)
    inside=(hi[:,0]>=X)&(lo[:,0]<=E)
    rows=[]
    for z in LEVELS[:-1]:
        # Bound the clearance conservatively by whole triangle AABBs.
        place=active & (hi[:,2]>=z+STEP)&(lo[:,2]<=z+HEAD)
        cross=inside & place
        require(not cross.any(),('clearance',z,np.unique(names[g[cross,0]])))
        west=place & (hi[:,0]<X)
        east=place & (lo[:,0]>E)
        require(west.any() and east.any(),('missing side',z))
        a=np.flatnonzero(west)[hi[west,0].argmax()]
        b=np.flatnonzero(east)[lo[east,0].argmin()]
        def label(i):
            index,instance,face,side,mat=map(int,g[i])
            return [str(names[index]),instance,face,side,data['materials'][mat][0]]
        # A single face inside the enlarged band is enough to falsify a
        # naive extension to x=-14.50. Enclose the full triangle in plan
        # and check the upper and lower ends span the clearance interval.
        fail=(place & (names[g[:,0]]=='core_finishes') &
              (hi[:,0]<-14.50)&(lo[:,0]>E)&(lo[:,1]>S)&(hi[:,1]<N))
        nu=np.flatnonzero(fail)
        require(len(nu)>0 and np.all(lo[nu,2]<=z+STEP) and np.all(hi[nu,2]>=z+HEAD),
                ('widened strip',z))
        # Horizontal floor triangles have to cover the *whole* strip.
        top=active & inside & (abs(lo[:,2]-z)<.00001)&(abs(hi[:,2]-z)<.00001)
        polys=sh.polygons(t[top,:,:2])
        support=sh.union_all(polys[sh.area(polys)>1.e-10])
        gap=box.difference(support).area
        left=float(X-hi[a,0])
        right=float(lo[b,0]-E)
        require(gap<.0001 and min(left,right)>.1,('floor or border',z,gap,left,right))
        row=dict(level=z,sides_m=[left,right],nearest=[label(a),label(b)],missing_m2=gap,
                 counterexample=label(nu[0]),floor_triangles=int(top.sum()),clear=True)
        print('west',row,flush=True)
        rows.append(row)
    doc=dict(assembly=read(folder/'assembly.json'),code=digest(Path(__file__)),floors=rows,
             count=len(t),area_m2=box.area,extent=[X,S,E,N],heights=[STEP,HEAD])
    write(out,doc)
    require(read(out)==doc,'gallery result')
    print(digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','folder','out'):cli.add_argument(k,type=Path)
    inspect(**vars(cli.parse_args()))
