"""Audit the west reveal, including the faces in the school wing.

Use the original trajectory and tree probe set. Require support at all
points of the crossing. Separately measure the conservative clearance
between the two jambs, including every screw at waist height.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from revision import read,write,digest,checked,require,model
import court_refit as stage
import court_detail as trim
import court_probe as probe
from pool_walk import AXES


def measure(data,t,labels):
    lo,hi=t.min(1),t.max(1)
    names=np.array([p['key'] for p in data['parts']])[labels[:,0]]
    def name(i):
        p,j,f,b,k=map(int,labels[i])
        return [str(names[i]),j,f,b,data['materials'][k][0]]
    def width(x):
        y=-.5*sum(trim.WALK)
        active=(hi[:,2]>=probe.BOTTOM)&(lo[:,2]<=probe.HEAD)
        zone=active&(lo[:,0]<=x+.244)&(hi[:,0]>=x-.244)
        require(zone.any() and not (zone&(hi[:,1]>=y)&(lo[:,1]<=y)).any(),'gate closure')
        a=np.flatnonzero(zone&(hi[:,1]<y))
        b=np.flatnonzero(zone&(lo[:,1]>y))
        A=a[hi[a,1].argmax()]
        B=b[lo[b,1].argmin()]
        return dict(left=name(A),right=name(B),coordinates=[float(hi[A,1]),float(lo[B,1])],
                    span=float(lo[B,1]-hi[A,1]))
    gates=[width(x) for x in trim.NORTH]
    require(gates[0]['span']>3.8 and gates[1]['span']>1.21,
            ('narrowed door',gates))
    return gates


def area(pair):
    # Keep the real assembly transforms, which are float32 on disk.
    # Include both the shortened platform and opaque horizontal flashings.
    t,g=probe.stream(*pair)
    keys=np.array([p['key'] for p in pair[0]['parts']])[g[:,0]]
    mask=np.isin(keys,[trim.SLAB,trim.HALL])
    flat=(t.min(1)[:,2]>=4.84)&(t.max(1)[:,2]<=5.373)
    slab=probe.covers(t[mask&flat])
    domain=trim.opening()
    edge=sh.box(trim.W,-trim.LEDGE,trim.WEST,-trim.FRONT)
    return dict(full=domain.area,masked=slab.intersection(domain).area,
                inner=slab.intersection(domain.buffer(-.138,join_style='mitre')).area,
                west=slab.intersection(edge).area)


def check(site,prior,folder,out,verify=stage.verify):
    require(digest(prior/'campus.json')==stage.PARENT,'previous court')
    before=model(site,prior)
    current=verify(site,folder)
    left=area(before)
    right=area(current)
    print('slab',left,right,flush=True)
    require(left['west']>8.56 and right['west']<1.25 and right['inner']<.0001,'light well')
    t,g=probe.stream(*current)
    gates=measure(current[0],t,g)
    route=probe.crossing(current[0],t,g)
    print('doors',gates,route,flush=True)
    with patch.object(probe,'outline',trim.opening):
        pts,tree=probe.tree(current)
    print('tree',tree,flush=True)
    actual=probe.sights(current,pts,True)
    digest_in=[read(k/'assembly.json') for k in (prior,folder)]
    doc=checked(dict(assembly=digest_in,coverage=[left,right],crossing=route,
                     tree=tree,gates=gates,sights=actual,triangles=len(t),
                     script=digest(Path(__file__))))
    write(out,doc)
    require(read(out)==doc,'readback')
    print('court cut',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','prior','folder','out'):cli.add_argument(k,type=Path)
    check(**vars(cli.parse_args()))
