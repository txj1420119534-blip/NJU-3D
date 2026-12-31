"""Removable A15 gable study for the south approach. No photographic textures.

A prepared temporary SJ01 receives one autonomous editable part. All input
meshes and all referenced material slots come from the audited N8 edition.
"""
from pathlib import Path
import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import random
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stair_replay import cameras,patch,identity,render,write,digest
from stair_frame import require,MODEL,SCENE
from geometry import Scene,NAMES,category,read_model


# Keep the old stair handrail below and the angled glass reveal to the north.
# The fourth-floor lip at x=11.729 m must stay behind the south cheek.
LOW,HIGH=6.047,24.947
SOUTH,NORTH=-149.154,-139.705
BAYS,ROWS=10,68
GAP=.012
FACE=11.658
SEED=20315
# Separate the light bars on the roof, eaves and the long gallery from
# the small riser lamps visible in F. Slot changes are local to these
# objects. Keep the original fluorescent material available for other uses.
DAY={'field_light':900,'south_trim':18,'ridge_links':728,'ridge_pair':1020}


def plate(m,tint,x,y,Y,z,Z):
    """West-facing chamfered slab. Radius of the bevel is an estimate."""
    edge=.0035
    ids=[]
    for xx,i in ((x+.028,0.),(x+edge,0.),(x,edge)):
        ids.extend([(xx,y+i,z+i),(xx,y+i,Z-i),(xx,Y-i,Z-i),(xx,Y-i,z+i)])
    faces=[(3,2,1,0),(8,9,10,11)]
    for j in (0,4):
        for i in range(4):
            a=j+i
            b=j+(i+1)%4
            faces.append((a,b,b+4,a+4))
    m.index(m.verts(ids),faces,tint)


def return_base(m,dy,rng):
    """Recess the six lower courses behind the inclined balustrade.

    The x=11.794 outer edge of its coping and the original trim at x=11.8605
    leave a narrow strip above the stair soffit. No widening of the stair.
    """
    x=11.808
    heights=np.linspace(4.410,6.011,7)
    for i,(z,Z) in enumerate(zip(heights,heights[1:])):
        for col in range(BAYS):
            y=SOUTH+col*dy
            tint=rng.choice(('tar','tar','tar','felt17','felt17','base','renash','stone'))
            plate(m,tint,x,y+GAP/2,y+dy-GAP/2,z+GAP/2,Z-GAP/2)
    m.slab('charcoal',11.839,SOUTH,11.849,NORTH,4.409,6.018)
    m.slab('steel',11.649,SOUTH,11.837,NORTH,6.015,6.033)
    for y,Y in ((SOUTH-.027,SOUTH-.003),(NORTH+.003,NORTH+.026)):
        m.slab('alum',11.802,y,11.849,Y,4.410,5.971)
    return dict(rows=6,plates=6*BAYS,x=x,z=heights.tolist())


def build(trim=False):
    g=Scene()
    m=g.east('south_cheek','南雍楼 | 宽梯东侧端墙试装 · A15',level=1)
    rng=random.Random(SEED)
    counts=Counter()
    dy=(NORTH-SOUTH)/BAYS
    dz=(HIGH-LOW)/ROWS
    for row in range(ROWS):
        z=LOW+row*dz
        prev=None
        for col in range(BAYS):
            y=SOUTH+col*dy
            a=rng.random()
            tint=('stone' if a<.106 else 'renash' if a<.202 else 'base' if a<.268 else
                  'two_slate' if a<.32 else 'felt17' if a<.53 else 'tar')
            if prev is not None and rng.random()<.104:
                tint=prev
            plate(m,tint,FACE+rng.uniform(-.001,.001),y+GAP/2,y+dy-GAP/2,
                  z+GAP/2,z+dz-GAP/2)
            prev=tint
            counts[tint]+=1
    # Recessed dark joints, two aluminium returns, folded coping and drip.
    m.slab('charcoal',11.701,SOUTH,11.718,NORTH,LOW,HIGH)
    for y,Y in ((SOUTH-.059,SOUTH-.003),(NORTH+.003,NORTH+.058)):
        m.slab('alum',11.641,y,11.724,Y,LOW-.068,HIGH+.127)
        # Close the slot at the jamb without extending the slab edge.
        for a,b in ((LOW-.066,17.63),(18.08,24.40)):
            m.slab('steel',11.725,y+.004,11.851,Y-.004,a,b)
    m.slab('iron',11.647,SOUTH-.061,11.719,NORTH+.061,LOW-.119,LOW-.074)
    m.slab('iron',11.648,SOUTH,11.719,NORTH,HIGH+.006,HIGH+.061)
    m.slab('grey_tile',11.629,SOUTH-.061,11.723,NORTH+.061,HIGH+.132,25.443)
    m.slab('alum',11.618,SOUTH-.078,11.823,NORTH+.078,25.45,25.503)
    doc=dict(pitch=[dy,dz],bays=BAYS,rows=ROWS,gap=GAP,face=FACE,
             colours=dict(counts),seed=SEED)
    if trim:
        doc['base']=return_base(m,dy,rng)
    return m,doc


def payload(m,offset):
    v=np.frombuffer(m.xyz,'<f4').reshape(-1,3)
    f=np.frombuffer(m.faces,'<u4').reshape(-1,4)
    mi=np.asarray(m.mat,dtype='<u4')
    poses=np.asarray(m.transforms,dtype='<f4')
    require(len(f)==len(mi) and f.max()==len(v)-1 and poses.shape==(1,5),'part layout')
    require(np.isfinite(v).all() and (f[:,2]!=f[:,3]).all(),'quad shell')
    desc=dict(group=m.group,key=m.key,label=m.label,tags=m.tags,lod=m.level,
              offset=offset,vertices=len(v),faces=len(f),instances=len(poses),
              asset_id=f'suzhou_{category(m.group,m.key)}_{m.key}_01',
              triangles=len(f)*2,bounds=[v.min(0).tolist(),v.max(0).tolist()])
    return desc,(v,f,mi,poses)


def attach(info,file,trim=False):
    m,design=build(trim)
    desc,blocks=payload(m,file.stat().st_size)
    require(all(p['key']!=m.key for p in info['parts']),'duplicate gable')
    require([v[0] for v in info['materials']]==NAMES,'materials changed')
    with file.open('ab') as stream:
        for blk in blocks:
            blk.tofile(stream)
    info['parts'].append(desc)
    for k,c in (('parts',1),('instances',1),('polygons',desc['faces']),
                ('triangles',desc['triangles']),('unique_triangles',desc['triangles'])):
        info['summary'][k]+=c
    return dict(design,part=desc,sha256=hashlib.sha256(b''.join(b.tobytes() for b in blocks)).hexdigest())


def dim(p,indices):
    key=p['key']
    require(key in DAY,'unknown lighting circuit')
    out=indices.copy()
    select=indices==NAMES.index('light')
    require(int(select.sum())==DAY[key],('changed light count',key))
    out[select]=NAMES.index('alloy')
    return out


def circuits(info,file):
    changes={}
    with file.open('r+b') as stream:
        for p in info['parts']:
            k=p['key']
            if k not in DAY:
                continue
            require(k not in changes and p['instances']==1,'lighting part')
            at=p['offset']+12*p['vertices']+16*p['faces']
            stream.seek(at)
            ma=np.frombuffer(stream.read(p['faces']*4),'<u4')
            new=dim(p,ma)
            stream.seek(at)
            stream.write(new.tobytes())
            changes[k]=dict(count=DAY[k],sha256=hashlib.sha256(new.tobytes()).hexdigest())
    require(set(changes)==set(DAY),'missing circuits')
    return changes


@contextmanager
def study(site,out,shots,trim=False,day=False):
    identity(site)
    info=json.loads((site/'campus.json').read_bytes())
    with TemporaryDirectory(prefix='cheek-',dir=out) as t:
        folder=Path(t)
        file=folder/'mesh.bin'
        parts=patch(site,file)
        field=digest(file)
        wall=attach(info,file,trim)
        extra={}
        if day:
            extra['off']=circuits(info,file)
        require(not (info['cameras'].keys() & shots.keys()),'camera key')
        info['cameras'].update(shots)
        write(folder/'campus.json',info)
        data,streams=read_model(folder)
        part=streams(data['parts'][-1])
        require(hashlib.sha256(b''.join(b.tobytes() for b in part)).hexdigest()==wall['sha256'],
                'wall readback')
        for p in data['parts']:
            if day and p['key'] in DAY:
                new=streams(p)[2]
                require(hashlib.sha256(new.tobytes()).hexdigest()==extra['off'][p['key']]['sha256'],
                        'circuit readback')
        del data,streams,part
        yield folder,dict(scene=SCENE,mesh=MODEL,field=field,parts=parts,cheek=wall,
                          study=digest(file),cameras=shots,**extra)
    identity(site)


def main(a):
    names={**cameras(),**cameras(True)}
    shots={k:names[k] for k in a.views}
    require(len(shots)==len(a.views) and 1<=a.spp<=64,'render arguments')
    a.out.mkdir()
    light=(.32,1.62,1.18)
    with study(a.site,a.out,shots,a.trim,a.day) as (folder,doc):
        write(a.out/'design.json',dict(doc,light=light,spp=a.spp))
        for key,size in (('oblique',(1080,769)),('flight',(960,540))):
            subset={k:v for k,v in shots.items() if (k=='Angle15')==(key=='oblique')}
            if subset:
                render(folder,a.tool,a.out/key,subset,*size,a.spp,light)
        write(a.out/'rendered.json',{str(p.relative_to(a.out)):digest(p)
                                    for p in sorted(a.out.glob('*/*')) if
                                    p.parent.name in ('oblique','flight') and p.is_file()})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('site','tool','out'):
        p.add_argument(name,type=Path)
    p.add_argument('--spp',default=9,type=int)
    p.add_argument('--trim',action='store_true',help='Add the lower six courses')
    p.add_argument('--day',action='store_true',help='Switch off the canopy and high strips only')
    p.add_argument('--views',nargs='+',default=['Angle15','F6900','F7100','Eye'])
    main(p.parse_args())
