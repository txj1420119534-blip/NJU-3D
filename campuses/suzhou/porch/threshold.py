"""Join the west ramp to the kerb and the reading stair heads to the floor."""
import argparse
from hashlib import sha256
import json
from math import floor
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from gardencheck import Audit, shaft, slice3
from assemble import digest,record

KEY='gate_garden'


def measure(site):
    # The cap remains one planar sloped face with the original inboard edge.
    v,f,_,t=site.data(KEY)
    if (len(t)!=1 or not np.array_equal(f[37],(52,53,54,55))
            or not np.allclose(v[[49,50,53,54],0],-66.15)):
        raise ValueError('review western approach mesh')
    a,b=v[52],v[55]
    if (not np.isclose(a[0],b[0]) or not np.isclose(a[2],b[2])
            or not np.isclose(b[1]-a[1],8.64)):
        raise ValueError('expected planar bevel')
    mats=['step','base','asphalt']
    street=[site.triangles('link_east_inner',m) for m in mats]
    street=[q[(q[:,:,1].min(1)<62.)&(q[:,:,1].max(1)>52.)] for q in street]
    # Include actual mesh knots in the sweep as well as every centimetre.
    ys=np.concatenate([q[:,:,1].ravel() for q in street])
    ys=np.unique(np.r_[np.linspace(a[1],b[1],865,dtype=float),ys[(ys>a[1])&(ys<b[1])]])
    edges=np.array([[slice3(q,1,y)[:,0].max() for q in street] for y in ys])
    rim=edges[:,:2].max(1)
    lip=float(a[0])
    gap=lip-rim
    return dict(samples=len(ys),width_m=round(float(b[1]-a[1]),5),toe_m=lip,
                rise_m=float(v[53,2]-a[2]),run_m=float(v[53,0]-a[0]),
                max_gap_m=float(max(0.,gap.max())),min_lap_m=float(-gap.max()),
                max_lap_m=float(-gap.min()),asphalt_clear_m=float(lip-edges[:,2].max()),
                narrowest_y_m=float(ys[gap.argmax()]),min_east_m=float(rim.min()))


def support(site):
    """Vertical rays across both stair heads, independent of the walker."""
    tris=np.vstack([site.triangles(k) for k in ('wenzheng','wenzheng_study')])
    level=site.meta['meta']['porch']['levels_m'][1]
    rows=[]
    for x in (-14.47+.892,16.23+.892):
        sample=shaft(tris,(x-.72,124.917,x+.72,125.012))
        bad=[]
        for dx in range(-7,8):
            for i in range(-82,12):
                y=125.+i*.001
                hits=sample(x+.1*dx,y)
                if not np.any(abs(hits-level)<.0001):bad.append(i)
        rows.append(dict(x_m=x,z_m=level,rays=15*94,misses=len(bad),
                         missing_y_offset_mm=[min(bad),max(bad)] if bad else []))
    return rows


def close_floor(site):
    # Move the common transverse seam of all four trays together. Leave
    # the step heights, slab thicknesses and openings' other edges alone.
    v,f,m,t=site.data('wenzheng')
    edge=np.flatnonzero(abs(v[:,1]-124.96)<.0001)
    if (len(edge)!=16 or len(t)!=1 or not np.allclose(
            np.sort(v[edge,2]),[4.33]*8+[4.62]*8,rtol=0,atol=1.e-5)):
        raise ValueError('unexpected reading floor')
    w=v.copy()
    w[edge,1]=125.
    return (w,f,m,t),dict(vertices=edge.tolist(),from_y_m=float(v[edge[0],1]),
                          to_y_m=125.,before=support(site))


def build(parent,out,landing=False):
    old=Audit(parent)
    info=json.loads((parent/'splice.json').read_text())
    if (info['preview'] or info['mesh']!=digest(parent/'mesh.bin')
            or info['catalogue']!=digest(parent/'campus.json')
            or 'wood' not in old.meta['meta'] or 'ramp_toe' in old.meta['meta']):
        raise ValueError('requires an unchanged woodland installation')
    before=measure(old)
    if not .039<before['max_gap_m']<.046:raise ValueError('check kerb change')
    # Extend under the existing edge with 6 mm nominal lap at the pinch
    # point. The asphalt sits separately, west of the kerbstone.
    x=floor((before['min_east_m']-.006)*1000.)/1000.
    edit=[48,51,52,55]
    v,faces,m,t=old.data(KEY)
    w=v.copy()
    w[edit,0]=x
    if set(np.flatnonzero(np.any(v!=w,axis=1)))!=set(edit):
        raise ValueError('unexpected change')
    edits={KEY:(w,faces,m,t)}
    if landing:
        edits['wenzheng'],seam=close_floor(old)
        if any(q['misses']==0 for q in seam['before']):
            raise ValueError('check existing stair openings')
    originals={}
    for k in edits:
        a,b=info['changed'][k]
        if b!=sha256(record(old.raw,old.parts[k])).hexdigest():
            raise ValueError('wrong version for '+k)
        originals[k]=a
    out.mkdir()
    site=out/'site'
    site.mkdir()
    data=old.meta.copy()
    bounds={k:[pts.min(0).tolist(),pts.max(0).tolist()] for k,(pts,*_) in edits.items()}
    data['parts']=[dict(q,bounds=bounds[q['key']]) if q['key'] in edits else q
                   for q in old.meta['parts']]
    data['meta']=old.meta['meta']|dict(ramp_toe=dict(x_m=x,vertices=edit,estimated=True))
    if landing:
        data['meta']['reading_landing']=dict(y_m=125.,vertices=seam['vertices'],estimated=True)
    with (site/'mesh.bin').open('xb') as dst:
        for prior in old.meta['parts']:
            if prior['offset']!=dst.tell():raise ValueError('stream order')
            if prior['key'] in edits:
                for buf in edits[prior['key']]:buf.tofile(dst)
            else:
                dst.write(record(old.raw,prior))
    with (site/'campus.json').open('x') as dst:
        dst.write(json.dumps(data,ensure_ascii=False,indent=1,allow_nan=False)+'\n')
    revised=Audit(site)
    for k,q in old.parts.items():
        expected=b''.join(a.tobytes() for a in edits[k]) if k in edits else record(old.raw,q)
        if record(revised.raw,revised.parts[k])!=expected:
            raise ValueError('write changed '+k)
    after=measure(revised)
    if after['min_lap_m']<.0059 or after['max_lap_m']>.065 or after['asphalt_clear_m']<.1:
        raise ValueError(after)
    prev={k:info[k] for k in ('mesh','catalogue')}
    info.update(mesh=digest(site/'mesh.bin'),catalogue=digest(site/'campus.json'),parent=prev)
    for k in edits:
        info['changed'][k]=[originals[k],sha256(record(revised.raw,revised.parts[k])).hexdigest()]
    doc=dict(parent=prev,mesh=info['mesh'],catalogue=info['catalogue'],
             adjusted=edit,before=before,after=after)
    if landing:
        seam['after']=support(revised)
        if any(q['misses'] for q in seam['after']):raise ValueError(seam)
        doc['reading_landing']=seam
    for path,body in [(out/'threshold.json',doc),(site/'splice.json',info)]:
        with path.open('x') as f:
            f.write(json.dumps(body,indent=1,allow_nan=False)+'\n')
    print(doc)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('parent',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--landing',action='store_true',help='also close both second-floor seams')
    build(**vars(p.parse_args()))
