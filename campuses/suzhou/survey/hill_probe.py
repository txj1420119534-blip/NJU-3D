"""Check actual headroom, tree and shrub clearance above the roof garden."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import hill_site
from hill_plan import trail,step,require
from check import wing_mesh,shaft,tri
from trailcheck import clearance
from stair_replay import digest,write


def check(data,get):
    # Bin the complete spans of the overhead structures, keeping all
    # triangles touching the bin rather than only the face centroid.
    names=('ridge_deck','ridge_curbs','ridge_links','ridge_veil',
           'ridge_planters','ridge_furniture','ridge_high','ridge_pair',
           'ridge_glass','ridge_skylights')
    parts=[]
    for k in names:
        v,f,_=wing_mesh(get(k))
        t=v[tri(f)].astype(float)
        used=(t[:,:,0].max(1)>-10.)&(t[:,:,0].min(1)<4.8)
        parts.append(t[used])
    overhead=np.vstack(parts)
    v,f,m,t=get('ridge_garden')
    ground=shaft(v[tri(f)].astype(float),(-10.,-130.1,4.6,-4.))
    minimum=(1e6,)
    errors=[]
    probes=[]
    index=None
    for d in np.linspace(4.27,129.72,1537):
        if int(d//2)!=index:
            index=int(d//2)
            high=shaft(overhead,(-10.,-2*index-2.02,4.8,-2*index+.02))
        for dx in (-.33,-.18,0.,.18,.33):
            x=trail(d)+dx
            heights=ground(x,-d)
            require(len(heights)>0,('support',d,x))
            h=heights[-1]
            errors.append(abs(h-step(d)))
            probes.append([x,-d,h])
            above=high(x,-d)-h
            head=above[above>.035].min(initial=np.inf)
            minimum=min(minimum,(float(head),float(x),float(d),float(h)))
    print('floor and canopy',len(probes),max(errors),minimum,flush=True)
    herbs={}
    for prefix in ('leaf_','shrub_'):
        row=clearance(data,lambda tag:get(tag['key']),np.array(probes),prefix)
        print(prefix,row,flush=True)
        herbs[prefix]=row
    return dict(count=len(probes),maximum=float(max(errors)),minimum=minimum,plants=herbs)


def run(site,part,output):
    data,get=hill_site.source(site,part)
    result=check(data,get)
    result.update(script=digest(Path(__file__)),manifest=hill_site.read(part/'assembly.json'))
    require(result['minimum'][0]>2.1 and result['maximum']<.082 and
            all(row['hits']==0 for row in result['plants'].values()),'garden obstructions')
    write(output,result)
    print('checked',digest(output),flush=True)


if __name__=='__main__':
    cmd=ArgumentParser(description=__doc__)
    for k in ('site','part','output'):cmd.add_argument(k,type=Path)
    run(**vars(cmd.parse_args()))
