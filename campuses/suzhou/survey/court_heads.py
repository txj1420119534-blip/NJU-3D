"""Transom and two short returns below the deck. No horizontal ledge through the planting."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import court_detail as wall
import court_refit
from court_lower import HALL,LEDGE,S,SILL,edge,blank,join,extract,curtain
from slot_form import root
from slot_rails import SHADE
from slot_site import triangles
from slot_void import covers
from revision import read,digest,require
import revision as rev
from check import tri

PARENT='fb9725cf301502595a8b850d90e08eb037dd31e03b0e67d3811e9174437f80ba'
NAME='suzhou west transom'
START=wall.BLEND
LOW=4.948
END=4.881
SPLIT=START+(SILL+.565-root(START))*(LEDGE-START)/(root(LEDGE)-root(START))


def close():
    m=blank(HALL)
    # The lower transom at Z=4.948 is not the lower edge of the top
    # sloping sash. In the last few centimetres it meets the steel lintel.
    require(108.<SPLIT<LEDGE and abs(root(SPLIT)-.565-SILL)<1.e-9,'tangent')
    anchors=[START,106.,108.,SPLIT,LEDGE]
    for d,D in zip(anchors[:-1],anchors[1:],strict=True):
        p,q=(edge(d),-d),(edge(D),-D)
        z,Z=min(SILL,root(d)-.565),min(SILL,root(D)-.565)
        m.poly('clear',[(*p,LOW),(*q,LOW),(*q,Z),(*p,z)])
        m.beam('steel',(*p,z),(*q,Z),.069,.049)
        # The cap at 108 m already reaches the iron lower flange of the
        # beam. The short posts carry on to the top of the lower wall.
        if d!=SPLIT:m.box('iron',*p,(z+LOW)*.5,.077,.12,z-LOW+.022)
    # The return under the short landing closes the east side. The
    # doorway through its southern face stays open below the header.
    p,q=(edge(LEDGE),-LEDGE),(edge(S),-S)
    curtain(m,p,q,(.066,1.073,3.28,END),2,True)
    for a,b in zip([LEDGE,110.],[110.,S],strict=True):
        h,H=max(4.917,min(5.27,root(a)-.56)),max(4.917,min(5.27,root(b)-.56))
        u,v=(edge(a),-a),(edge(b),-b)
        m.poly('anodized',[(*u,END),(*v,END),(*v,H),(*u,h)])
        m.beam('iron',(*u,END+.018),(*v,END+.018),.178,.099)
    m.box('iron',*p,5.081,.134,.12,.388)
    # A separate weather seal covers the vertical joint where the two
    # panels share a mullion under the narrowest part of the terrace.
    m.box('steel',*q,2.471,.127,.127,4.922)
    return extract(m)


def projection(row):
    # Work in the exact curtain plane. Orthogonalised d,z give a
    # conservative scaled area. Never count overhanging floor plates.
    v,f,_,_=row
    t=v[tri(f)].astype(float)
    d=-t[:,:,1]
    x=edge(d)
    plane=np.max(np.abs(x-t[:,:,0]),axis=1)<.00001
    coords=np.stack((d,t[:,:,2],t[:,:,0]),axis=2)
    return covers(coords[plane])


def audit(source,new,upper):
    glass=projection(upper)
    # Include the full pane to the sloping sill. A rectangle would
    # sample the opaque lintel near the south end and miss the last return.
    d,D=START+.003,LEDGE-.003
    band=sh.Polygon([(d,LOW+.001),(D,LOW+.001),
                     (D,root(D)-.566),(d,root(d)-.566)])
    tail=sh.box(LEDGE+.005,.067,S-.005,END-.002)
    result={}
    for key,region in [('head',band),('return',tail)]:
        errors=[region.difference(projection(row).union(glass)).area for row in (source,new)]
        print('seam',key,region.area,errors,flush=True)
        require(errors[0]>.7 and errors[1]<.0001,key)
        result[key]=dict(dz=region.area,uncovered=errors)
    return result


def verify(site,folder):
    data,get=rev.model(site,folder)
    info=read(folder/'assembly.json')
    report=read(folder/'tests.json')
    require(data['meta']['workset']==NAME and data['summary']==info['summary'] and
            info['summary']['instances']==48707 and info['exchange']==digest(folder/'campus.json')
            and report['seams']['head']['uncovered'][1]<.0001,'transom')
    return data,get


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'previous')
    data,get=court_refit.verify(site,prior)
    base=read(prior/'campus.json')
    attrs=deepcopy(base['attributes'])
    attrs['workset']=NAME
    attrs['lower_court']['transom']=[START,LEDGE,S]
    part=close()
    hall=join(get(HALL),part)
    require(np.array_equal(hall[-1],get(HALL)[-1]),'local frame')
    tests=dict(seams=audit(get(HALL),hall,get(SHADE)),added=triangles(part),
               total=triangles(hall))
    rows={k:(tag,hall if k==HALL else get(k)) for k,tag in rev.parts(base).items()}
    rev.publish(site,prior,folder,rows,attrs,tests,base['append'],[__file__],check)
    verify(site,folder)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['stage','check','cut'])
    for k in ('site','prior','folder'):p.add_argument(k,type=Path)
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.mode=='cut':
        import court_cut
        court_cut.check(a.site,a.prior,a.folder,a.out,verify)
    else:stage(a.site,a.prior,a.folder,a.mode=='check')
