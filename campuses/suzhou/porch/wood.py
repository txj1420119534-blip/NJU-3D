"""Replace the coarse ridge and perimeter trees of the installed entrance.

The western drive uses the offsets already applied to the asphalt. Densify
the display path locally so the map follows the curve at its existing 1:2
decimation. Source road data © OpenStreetMap contributors, ODbL 1.0.

The crowns are estimated from the texture and tonal range of G08/G09.
Keep every tree position and trunk. Branch order and colour are conjectural.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import ceil, cos, dist, pi, sin, sqrt
from pathlib import Path
from random import Random
import re
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from assemble import digest, index, compare, record
from geometry import Scene, read_model, wing, COLOR
from plants import bulb
from canopy import spray, tuft
import garden


# Trunk shadow / deep leaf / diffuse / sun-facing. Restrict orange to a
# few exposed tips. The camera-facing side of G09 has a dark, layered edge.
HUES={
    0:('fir','box','gan','green'),
    1:('shadow_leaf','canopy','box','gan'),
    3:('box','gan','green','flax'),
    4:('shadow_leaf','canopy','fir','box'),
    5:('box','green','flax','linden'),
    7:('fir','box','gan','maple')}
COARSE=re.compile(r'leaf_(grove|distant|context)_([0-9])')


def roads(meta):
    src,=[r for r in meta['routes_xy'] if r['key']=='east_inner']
    if src['source']!=1597405504 or src['width']!=6.2957:
        raise ValueError('review western drive')
    taper=np.array(meta['porch']['garden']['drive_xy_shift_m'])
    if not np.array_equal(taper,garden.TAPER):
        raise ValueError('mesh shift changed')
    old=np.asarray(src['points'],dtype=float)
    a,b=taper[0,0],taper[-1,0]
    local=garden.local(old)
    if not np.all(abs(local[(local[:,1]>a)&(local[:,1]<b),0]+77.)<8.):
        raise ValueError('drive outside selection')
    dense=[]
    for j,(p,q) in enumerate(zip(old[:-1],old[1:])):
        y,Y=sorted([local[j,1],local[j+1,1]])
        # Add an even number of new points and retain all original
        # vertices. Taper is zero at each tie-in.
        n=1 if y>b or Y<a else 2*ceil(dist(p,q)/1.48)+1
        dense.extend(np.linspace(p,q,n,endpoint=False))
    dense=np.array(dense+[old[-1]])
    y=garden.local(dense)[:,1]
    dense[:,:2]+=np.column_stack(wing(garden.offset(y),0.))
    points=np.round(dense,4).tolist()
    length=round(float(np.linalg.norm(np.diff(dense[:,:2],axis=0),axis=1).sum()),2)
    report=dict(key=src['key'],source=src['source'],old_points=len(old),new_points=len(points),
                original_m=src['length'],revised_m=length,knots_m=taper.tolist())
    src.update(points=points,length=length)
    return report


def crown(part,data,kind,colour):
    v,f,m,poses=data
    fine=kind=='grove'
    loci=6 if fine else 4
    if (len(v)!=10+12*loci or len(f)!=5+20*loci
            or (m[:5]!=COLOR['bark']).any() or f[:5].max()>=10):
        raise ValueError('review original canopy '+part.key)
    rng=Random(5074+colour*159+{'grove':0,'distant':10,'context':70}[kind])
    shade,dark,leaf,sun=HUES[colour]
    part.verts(v[:10])
    part.index(0,f[:5],'bark')
    base,top=v[:5].mean(0),v[5:10].mean(0)
    # Preserve the centres of the lobes using their top and bottom poles.
    for n,ring in enumerate(v[10:].reshape(-1,12,3)):
        tip=(ring[0].astype(float)+ring[-1])*.5
        x,y,z=tip
        zrad=tip[2]-ring[0,2]
        root=base+(top-base)*(.64+.35*((n+.5)/loci))
        joint=.56*root+.44*tip+[rng.uniform(-.16,.16),rng.uniform(-.21,.21),.18]
        part.tube('bark',root,joint,.104,.055,5,False)
        part.tube('bark',joint,tip,.059,.022,4,False)
        bulb(part,(shade,dark,dark),x,y,z-.128,1.44,1.37,1.31,6,4,rng,.227)
        count=9 if fine else 7
        azimuth=rng.random()*2*pi
        for j in range(count):
            az=azimuth+j*2.39996+rng.uniform(-.171,.25)
            elev=(j+.46)/count*1.81-.88
            r=rng.uniform(1.24,1.73)*sqrt(1.-elev*elev)
            bx=x+r*cos(az)
            by=y+r*sin(az)
            bz=z+zrad*.645*elev+rng.uniform(-.124,.12)
            u=(bx,by,bz)
            part.tube('bark',tip,u,.035,.008,3,False)
            high=elev>.144 or n+1==loci
            surface=(dark,leaf,leaf) if high else (shade,dark,leaf)
            highlight=(leaf,leaf,sun) if high else (dark,leaf,leaf)
            s=rng.uniform(.764,1.005)
            bulb(part,surface,bx,by,bz,s,s*.917,s*.824,5,3,rng,.272)
            tuft(part,u,highlight,s*1.11,rng,10 if fine else 7)
            for k in range(6 if fine else 4):
                t=az+2.39996*k+rng.uniform(-.32,.36)
                h=rng.uniform(-.68,1.)+.17*elev
                spray(part,u,t,h,s*rng.uniform(.841,1.071),.354,
                      surface if h<-.2 else highlight,rng,5 if fine else 4)
    # Keep the existing envelope for broad-phase culling and walk clearance.
    # Scale about the stem, excluding the buried trunk itself.
    a=np.frombuffer(part.xyz,dtype='<f4').reshape(-1,3)
    canopy=a[10:]
    origin=np.array([0.,0.,float(top[2])])
    low,high=v.min(0),v.max(0)
    canopy[:]=origin+(canopy-origin)*np.minimum(
          (high-origin)/(canopy.max(0)-origin),
          (origin-low)/(origin-canopy.min(0)))*.997
    if ((a.min(0)<low-1.e-5).any() or (a.max(0)>high+1.e-5).any()
            or not np.array_equal(v[:10],a[:10])):
        raise ValueError('canopy envelope '+part.key)
    part.transforms.extend(poses)


def replace(src,read,out):
    scene=Scene(src['seed'])
    for p in src['parts']:
        match=COARSE.fullmatch(p['key'])
        if not match:continue
        if p['tags'] or p['group']!='07_landscape_assets':
            raise ValueError('not a shared background tree')
        q=scene.part(p['group'],p['key'],p['label'],level=p['lod'],proto=True)
        crown(q,read(p),match[1],int(match[2]))
    if len(scene.parts)!=13:
        raise ValueError('unexpected canopy inventory')
    scene.save(out)
    return read_model(out)


def build(site,out):
    src,a=read_model(site)
    parent=json.loads((site/'splice.json').read_text())
    if (parent['preview'] or parent['mesh']!=digest(site/'mesh.bin')
            or parent['catalogue']!=digest(site/'campus.json')
            or 'wood' in src['meta'] or 'garden' not in src['meta']['porch']):
        raise ValueError('requires a verified full garden installation')
    out.mkdir()
    before=index(src)
    batch,b=replace(src,a,out/'prototypes')
    changes=index(batch)
    if (batch['frame']!=src['frame'] or batch['materials']!=src['materials']
            or any(changes.keys() & parent[k].keys() for k in ('changed','added','plants'))):
        raise ValueError('incompatible study')
    dest=out/'site'
    dest.mkdir()
    data=src.copy()
    data['parts']=[]
    totals=Counter()
    revised={}
    keep=sha256()
    untouched=0
    with (dest/'mesh.bin').open('xb') as f:
        for old in src['parts']:
            key=old['key']
            if key in changes:
                p=changes[key].copy()
                compare(old,a,p,b)
                buf=record(b,p)
                revised[key]=[sha256(record(a,old)).hexdigest(),sha256(buf).hexdigest()]
            else:
                p=old.copy()
                buf=record(a,old)
                if not any(key in parent[k] for k in ('changed','added','plants')):
                    keep.update(buf)
                    untouched+=1
            p['offset']=f.tell()
            data['parts'].append(p)
            f.write(buf)
            count=p['instances']
            totals.update(parts=1,polygons=p['faces']*count,instances=count,
                          unique_triangles=p['triangles'],triangles=p['triangles']*count)
    if (revised.keys()!=changes.keys() or untouched!=parent['preserved']-len(revised)
            or totals['instances']!=src['summary']['instances']):
        raise ValueError('inventory mismatch')
    data['summary']=dict(totals)
    data['meta']['wood']=dict(prototypes=list(revised),map=roads(data['meta']),
                              estimate=True,trees=sum(p['instances'] for p in changes.values()))
    with (dest/'campus.json').open('x') as dst:
        dst.write(json.dumps(data,ensure_ascii=False,indent=1,allow_nan=False)+'\n')
    check,c=read_model(dest)
    for p in check['parts']:
        key=p['key']
        expected=record(b,changes[key]) if key in changes else record(a,before[key])
        if record(c,p)!=expected:
            raise ValueError('record mismatch '+key)
    info=dict(parent,parent={k:parent[k] for k in ('catalogue','mesh')},
              changed=parent['changed']|revised,
              mesh=digest(dest/'mesh.bin'),catalogue=digest(dest/'campus.json'),
              preserved=untouched,preserved_sha256=keep.hexdigest(),summary=dict(totals))
    with (dest/'splice.json').open('x') as dst:
        dst.write(json.dumps(info,indent=1)+'\n')
    print(data['meta']['wood'],dict(totals),info['mesh'],info['catalogue'])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('site',type=Path)
    cli.add_argument('out',type=Path)
    build(**vars(cli.parse_args()))
