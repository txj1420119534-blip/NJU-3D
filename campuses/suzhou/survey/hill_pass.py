"""Test the entire climb from the track to the northern edge of the garden.

Exercise both directions off axis with the original web contact engine.
Load the verified N8 workset directly. Do not substitute linework, an
idealized elevation mask or an isolated roof for the assembled campus.
"""
from argparse import ArgumentParser
import hashlib
import json
from math import ceil,hypot
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import hill_site as site
from hill_plan import SKY,BEDS,trail,step,island,arcs,require,rim,ceiling
from check import shaft,tri,apply
from stair_pass import JS,WEB,PATH,base,minimum,point
from stair_replay import write,digest
import pack


def orient(points,dx=0.):
    out=[]
    for p,q in zip(points,points[1:]):
        x,y,h=p
        u,v,g=q
        n=max(1,ceil(hypot(u-x,v-y)/.081))
        for i in range(n):
            t=i/n
            d=y+(v-y)*t
            z=base(d) if d>=130.28 else h+(g-h)*t
            out.append(point(x+(u-x)*t+dx,-d,z+1.63))
    x,d,h=points[-1]
    out.append(point(x+dx,-d,h+1.63))
    return out


def routes(boards,get):
    line=[(x,d,base(d)) for x,d in PATH]
    line.extend((trail(d),d,step(d)) for d in np.linspace(129.72,4.27,1537))
    tests=[]
    for dx in (0.,-.18,.18):
        widths=minimum(PATH,boards,dx)
        require(min(widths)>.385,'southern landing')
        path=orient(line,dx)
        for way in ('north','south'):
            tests.append(dict(name=f'{way}{dx:+.2f}',points=path if way=='north' else path[::-1]))
    tests.extend([
        dict(name='axis',points=orient([(0.,166.2,0.),(0.,130.3,base(130.3))])),
        dict(name='step_free',level=True,points=orient(line)),
    ])
    for i,(x,d,w,h) in enumerate(boards):
        a=min(PATH,key=lambda val:abs(val[1]-d))[0]
        if abs(a-x)<w*.5+.4:a=0.
        require(abs(a-x)>w*.5+.385,'approach')
        tests.append(dict(name='plate'+str(i),points=orient([(a,d,base(d)),(x,d,base(d))])))
    v,f,_,_=get('ridge_garden')
    contact=shaft(v[tri(f)].astype(float),(-9.,-130.,4.,-61.))
    for i,p in enumerate([*(sh.Polygon(arcs(p)) for p in SKY),
                           *(sh.Polygon(island(b)) for b in BEDS)]):
        u,y=p.centroid.coords[0]
        d=-y
        x=trail(d)
        start=contact(x,y)
        require(len(start)>=2,'unsupported garden approach')
        path=orient([(x,d,start[-1]),(u,d,step(d))])
        entry=p.intersection(sh.LineString([(x,y),(u,y)]))
        tests.append(dict(name='glass'+str(i) if i<2 else 'planter'+str(i-2),
                          edge=abs(x-u)-entry.length,points=path))
    return tests


def guard(meta,get):
    """Derive convex exclusion loops from the actual top edge vertices."""
    from scipy.spatial import cKDTree
    groups={p['key']:p for p in meta['parts']}
    for k in ('ridge_planters','ridge_curbs'):
        v,_,_,t=get(k)
        tree=cKDTree(v)
        out=[]
        for j,b in enumerate(BEDS if k=='ridge_planters' else SKY):
            if k=='ridge_planters':
                xy=island(b)
                z=rim(j,xy[:,1])
            else:
                xy=arcs(b)
                z=ceiling(b,*xy.T)
            errors,idx=tree.query(np.c_[xy,z])
            require(errors.max()<.00001 and len(set(idx))==len(xy),'physical rim')
            xyz=apply(v[idx].astype(float),t[0])
            loop=xyz[:,:2]
            p=sh.Polygon(loop)
            require(p.is_valid and p.exterior.is_ccw and
                    abs(p.area-p.convex_hull.area)<.0001,'loop order')
            limits=[*p.bounds,float(z.min()-.91),float(z.max()+.33)]
            out.append(dict(loop=loop.tolist(),bounds=limits))
        groups[k]['gardenLimits']=out


def stream(data,get):
    # Only replace the file reader. The encoder and web contact logic
    # are byte-for-byte the ones used by the site.
    with patch.object(pack,'read_model',lambda path:(data,lambda p:get(p['key']))):
        return pack.pack_assets(None,contacts_only=True)


def run(root,folder,out):
    data,get=site.source(root,folder)
    manifest=site.read(folder/'assembly.json')
    require(manifest['exchange']==digest(folder/'campus.json'),'hill parent')
    boards=data['meta']['field_steps']['boards']
    tests=routes(boards,get)
    meta,raw=stream(data,get)
    guard(meta,get)
    spec=pack.terse(dict(meta=meta,tests=tests)).encode('utf8')
    basic=[WEB/(k+'.js') for k in JS]
    extra=[WEB/'hill_clearance.js',HERE/'hill_band.js']
    scripts=basic+extra+[HERE/'stair_pass.js']
    packet=len(spec).to_bytes(4,'little')+spec+raw
    def simulate(changed):
        source='\n'.join(p.read_text() for p in basic)
        if changed:
            source+='\nconst oldBlock=Surface.prototype.blocked;\n'
            source+='\n'.join(p.read_text() for p in extra)
        source+='\n'+scripts[-1].read_text()
        proc=subprocess.run(['node','-e',source],input=packet,capture_output=True)
        require(proc.returncode==0,proc.stderr.decode())
        return json.loads(proc.stdout),json.loads(proc.stderr or b'null')
    old,_=simulate(False)
    rows,limits=simulate(True)
    print('rim contacts',limits,'prior counts',[r['count'] for r in old],flush=True)
    require(len(rows)==len(tests)==len(old)==19,'walk cases')
    for row,test in zip(rows,tests,strict=True):
        require(row['name']==test['name'],'row order')
        row['total']=len(test['points'])-1
        if 'edge' in test:row['edge']=test['edge']
        row['left']=row['total']-row['count']
        print(row['name'],row['snapped'],row['count'],row['left'],
              np.round([row['distance'],row.get('edge',0.),row['maxZ'],row['peak']],4),
              flush=True)
    require(all(a['snapped'] and b['snapped'] for a,b in zip(old,rows,strict=True)),
            'starting floor')
    for a,b in zip(old,rows,strict=True):
        require(a['name']==b['name'],'comparison')
        if b['name'].startswith(('north','south')):
            require(b['left']==0 and b['peak']<.155 and b['finalZ']<.006 and
                    169.30<b['distance']<169.32,'longitudinal')
        else:
            require(b['count']>0 and b['left']>0,'expected obstacle')
        if 'edge' in b:
            require(.177<b['edge']-b['distance']<.36,'setback')
        else:
            require(all(b[k]==v for k,v in a.items()),'unrelated change')
    require(old[13]['count']==rows[13]['total'] and limits['edge']==3180
            and limits['available']>100,'low east window and lower floor')
    doc=dict(assembly=manifest,rows=rows,old=old,limits=limits,
             scripts={p.name:digest(p) for p in scripts+
             [Path(__file__),Path(pack.__file__)]},stream=hashlib.sha256(raw).hexdigest(),
             cases=hashlib.sha256(spec).hexdigest())
    write(out,doc)
    print('test file',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for name in ('root','folder','out'):cli.add_argument(name,type=Path)
    run(**vars(cli.parse_args()))
