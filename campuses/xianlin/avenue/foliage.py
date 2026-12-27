"""A static, shot-aware level of detail for Xianlin's street and garden trees.

Only the paired triangle leaves on mid-distance trees are substituted.
Existing wood, root flares, planting positions, scales and rotations survive.
"""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
from math import atan2
import json
from pathlib import Path
import shutil
import sys

import numpy as np
from scipy.spatial import cKDTree
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from botany import BLADES, TREES, hub, spray, wood
from mesh import Mesh

# Blade, number per original diamond, mean blade length as a fraction of
# the source shoot, angular spread (radians), blade half-width / length.
FORMS = {
    'plane':      ('plane',      2,.688,.596,.508),
    'maple':      ('maple',      2,.678,.541,.531),
    'camphor':    ('broad',      3,.575,.884,.329),
    'maidenhair': ('maidenhair', 3,.473,1.09,.609),
    'plum':       ('broad',      3,.571,.847,.349),
    'myrtle':     ('broad',      3,.552,.827,.368),
    'willow':     ('lance',      4,.667,.778,.146),
    'cedar':      ('lance',      5,.573,.974,.179),
    'dawn':       ('lance',      5,.593,1.10,.177),
    'petal':      ('broad',      3,.595,1.26,.486),
}


def read(path):
    return json.loads(path.read_text())


def arrays(path):
    with np.load(path,allow_pickle=False) as data:
        return {k:data[k] for k in data.files}


def is_mid(key):
    return (key.startswith('tree_') and key.endswith(('_mid','_mid2'))) or key=='maple_green'


def norm(v):
    return np.linalg.norm(v,axis=-1,keepdims=True)


def unit(v):
    return v/np.maximum(norm(v),1.e-10)


def take_cards(m,src,meta):
    """Separate the original unshared 0-1-2, 0-2-3 quads without touching the bark."""
    tags = meta['materials']
    for k in tags:
        m.id(k)
    f, mids, xyz = src['f'],src['mids'],src['v']
    leaf = np.array([k.startswith(('leaf_','petal_')) for k in tags])[mids]
    if not leaf.any() or leaf.sum()%2:
        raise ValueError('No paired foliage in '+meta['name'])
    ids = mids[leaf].reshape((-1,2))
    faces = f[leaf].reshape((-1,2,3))
    if (np.any(ids[:,0]!=ids[:,1]) or
            np.any(faces[:,0,0]!=faces[:,1,0]) or np.any(faces[:,0,2]!=faces[:,1,1])):
        raise ValueError('Check foliage topology in '+meta['name'])
    cards = np.column_stack((faces[:,0],faces[:,1,2]))
    used, remap = np.unique(f[~leaf],return_inverse=True)
    m.batch(mids[~leaf],xyz[used],remap.reshape((-1,3)),src['smooth'][~leaf])
    return xyz[cards].astype(float), ids[:,0]


@lru_cache(maxsize=16)
def shoots(key):
    """Reproduce only latent twig lines skipped by botany.crowns at mid LOD.

    A fan of seven leaves shares a shoot. Building that one line, rather
    than seven sticks to the nearest visible branch, keeps the silhouettes
    and attachment points of the nursery. Check every anchor before use.
    """
    kind = 'maple' if key=='maple_green' else key.split('_')[1]
    rng = np.random.default_rng(np.frombuffer(('XL'+key).encode(),dtype='uint8').tolist())
    a,b = np.moveaxis(wood(Mesh(),rng,kind,False),1,0)
    h,r,_,_,col = TREES[kind]
    conifer = kind in ('cedar','dawn')
    n = round((h+5)*202) if conifer else round(r**1.46*411)
    if kind=='willow':
        n //= 3
    groups = (n+6)//7
    idx = rng.integers(len(a),size=groups)
    starts = a[idx]+(b-a)[idx]*rng.uniform(.18,.999,(groups,1))
    spread = .215 if conifer else r*.081
    if kind=='dawn':
        spread = np.maximum(.079,(h+4-starts[:,2])*.015)[:,None]
    v = unit(rng.normal(0.,1.,starts.shape))
    v[:,2] += .13
    offset = v*spread*2.09
    fan = rng.integers(groups,size=n)
    where = rng.uniform(.08,1.,(n,1))
    anchors = starts[fan]+offset[fan]*where
    far = np.zeros(groups)
    np.maximum.at(far,fan,where[:,0])
    lines = list(zip(starts[far>0],(starts+offset*far[:,None])[far>0]))
    if kind in ('willow','myrtle'):
        # Advance the same generator through the first spray. The second
        # spray represents either hanging willow strands or flower tips.
        spray(Mesh(),rng,anchors,.368,['leaf_'+s for s in col.split()],flat=True)
    if kind=='willow':
        hanging = []
        for st in b:
            for _ in range(4):
                length = min(st[2]-.418,rng.uniform(.86,4.14))
                d = hub(rng.uniform(.07,.593),atan2(st[1],st[0])+rng.uniform(-1.58,1.58))
                t = np.linspace(0.,1.,max(2,int(length*1.91))+1)
                chain = st+t[:,None]**.414*d
                chain[:,2] -= length*t
                chain[:,0] += .27*t**2+.027*np.sin(15*t)
                for start,end in zip(chain,chain[1:]):
                    lines.append((start,end))
                    hanging.extend(start+(end-start)*rng.uniform(0.,1.,(4,1)))
        anchors = np.vstack([anchors,hanging])
    if kind=='myrtle':
        roots = np.repeat(b[b[:,2]>2.45],8,axis=0)
        petals = roots+rng.normal(0.,.072,roots.shape)
        lines.extend(zip(roots,petals))
        anchors = np.vstack([anchors,petals])
    return anchors,lines


def sprigs(m,kind,cards,colors,rng):
    """Invert botany.spray's asymmetric flat frame, then bend each blade."""
    outline, count, ratio, spread, width = FORMS[kind]
    n = len(cards)
    p,a,b,c = np.moveaxis(cards,1,0)
    length = (c-p+.91*(a-p))/(.583+.91*.41)
    side = .41*length-(a-p)
    w = unit(side)
    u = unit(length)
    normal = unit(np.cross(u,w))
    scale = norm(length)
    droop = np.sum((p+length-b)*normal,axis=1,keepdims=True)/scale
    index = np.arange(n)
    sweep = np.linspace(-1.,1.,count)
    # Alter the shared shoot orientation and vary the emergence along its axis.
    spin = rng.uniform(-.155,.155,(n,1))
    loop = np.array(BLADES[outline],float)
    x,y = np.vstack([loop,[.453,0.]]).T
    outline_count = len(loop)
    tri = np.array([[j,(j+1)%outline_count,outline_count] for j in range(outline_count)])
    faces = (tri[None]+index[:,None,None]*len(x)).reshape((-1,3))
    for j,pos in enumerate(sweep):
        ang = spin + pos*spread + rng.normal(0.,.137,(n,1))
        roll = rng.uniform(-.47,.47,(n,1))
        leaf = u*np.cos(ang)+w*np.sin(ang)
        lateral = (w*np.cos(ang)-u*np.sin(ang))*np.cos(roll)+normal*np.sin(roll)
        sagittal = unit(np.cross(leaf,lateral))
        # Even-numbered fans flank the shoot. Odd-numbered ones include a
        # terminal blade. Conifers carry narrow blades instead of a broad fan.
        station = .132 + .291*(1.-abs(pos))
        station += rng.uniform(-.068,.062,(n,1))
        if count == 2:
            station += .09 + .031*pos
        root = p + length*station
        size = scale*ratio*rng.uniform(.883,1.104,(n,1))
        bend = droop+rng.uniform(-.046,.107,(n,1))
        across = width*rng.uniform(.902,1.096,(n,1))
        # Midrib rises towards the tip. The margins curl independently.
        along = x[None,:]
        across_leaf = y[None,:]*across
        fold = -.068*np.abs(y)[None,:] + .031*along
        fold = fold - bend*along**2 + y[None,:]*along*rng.normal(0.,.042,(n,1))
        fold[:,-1] += .045
        verts = root[:,None]+size[:,None]*(leaf[:,None]*along[...,None]+
                    lateral[:,None]*across_leaf[...,None]+sagittal[:,None]*fold[...,None])
        # Neighbouring blades can shift one shade while retaining the palette.
        mids = colors.copy()
        if kind!='petal':
            delta = rng.choice([-1,0,1],n,p=[.15,.72,.13])
            avail = [v for k,v in m.mats.items() if k.startswith('leaf_')]
            mids = np.clip(mids.astype(int)+delta,min(avail),max(avail))
        m.batch(np.repeat(mids,outline_count),verts.reshape((-1,3)),faces,True)
    # One tapered petiole strip under the fan. Origin and overall shoot
    # direction match the old card, without leaving its opaque surface.
    offset = .0014*w
    tip = p+length*.489
    vertices = np.stack((p-offset,tip-offset*.31,tip+offset*.31,p+offset),axis=1)
    faces = np.array([[0,1,2],[0,2,3]])[None]+(4*index)[:,None,None]
    m.batch('twig',vertices.reshape((-1,3)),faces.reshape((-1,3)),True)
    return n*count,scale[:,0]*ratio


def lod_name(key):
    return key+'_walk'


def create(nursery,key):
    src = arrays(nursery/(key+'.npz'))
    meta = read(nursery/(key+'.json'))
    m = Mesh()
    cards,colors = take_cards(m,src,meta)
    anchors,lines = shoots(key)
    if anchors.shape!=cards[:,0].shape or not np.allclose(anchors,cards[:,0],atol=2.e-6,rtol=0.):
        raise ValueError('Recheck the nursery fan anchors for '+key)
    for a,b in lines:
        m.tube('twig',a,b,.0041,.0018,n=3,caps=False)
    kind = 'maple' if key=='maple_green' else key.split('_')[1]
    rng = np.random.default_rng(np.frombuffer(('Walk-'+key).encode(),dtype='uint8').tolist())
    petals = np.asarray([k.startswith('petal_') for k in meta['materials']])[colors]
    leaves,scale = sprigs(m,kind,cards[~petals],colors[~petals],rng)
    if petals.any():
        flowers,_ = sprigs(m,'petal',cards[petals],colors[petals],rng)
        leaves += flowers
    xyz,faces,_,_ = m.arrays()
    if m.collapsed_at_storage:
        raise ValueError('Unexpected collapsed blade '+key)
    record = dict(source_quads=len(cards),shoots=len(lines),blades=leaves,nominal_length_m=round(float(np.median(scale)),4),
                  triangles=len(faces),delta=len(faces)-len(src['f']))
    return m,record


def budget(nursery,key):
    meta = read(nursery/(key+'.json'))
    tags = meta['materials']
    with np.load(nursery/(key+'.npz'),allow_pickle=False) as data:
        mids = data['mids']
    kind = 'maple' if key=='maple_green' else key.split('_')[1]
    blade,count,*_ = FORMS[kind]
    total = 0
    for i,k in enumerate(tags):
        if k.startswith(('leaf_','petal_')):
            total += int((mids==i).sum())
    # All forms, including myrtle petals, keep one 2-triangle stem per card.
    extra = total//2*count*len(BLADES[blade])+6*len(shoots(key)[1])
    return meta['triangles']+extra,extra


def viewpoints(files,route):
    eyes = []
    for path in files:
        src = read(path)
        for cam in src.get('cameras',src).values():
            if isinstance(cam,dict) and 'eye' in cam:
                eyes.append(cam['eye'])
    if route:
        clip = read(route)
        for row in clip['frames']:
            eyes.append(row['eye'])
    return cKDTree(eyes) if eyes else None


def rank(avenue,grid,views):
    # Windows are broad priority areas in the project's metre grid.
    # Tree positions come only from the supplied layers.
    spec = read(avenue/'pedestrians.json')
    lanes = sh.union_all([sh.Polygon(q) for q in spec['walk']+spec['avoid']])
    data = read(grid/'layers.json')
    routes = sh.STRtree([part for tag in ('quad','side','foot','lakeside','bank')
                         for part in sh.get_parts(sh.from_wkb(bytes.fromhex(data[tag])))])
    focus = sh.union_all([sh.box(*p) for p in (
        (-177,-292,-20,-103), (30,-470,119,-374),    # teaching courts, gate
        (-708,435,-554,645), (40,-78,163,114),        # Xiangxuehai and Lizhao
        (166,-46,372,117), (-62,-99,46,63))])        # hotel and library
    sh.prepare(focus)

    def score(rows):
        xy = rows[:,:2]
        pts = sh.points(xy)
        merit = np.full(len(xy),np.inf)
        if views is not None:
            # Height-aware so an aerial or an upper-floor camera does not
            # exhaust the near-field budget at the building's footprint.
            q = rows[:,:3].copy()
            q[:,2] += 4.9*rows[:,8]
            dist = views.query(q)[0]
            merit = np.where(dist<24.,dist/21.,merit)
        lane = sh.distance(lanes,pts)
        merit = np.where(lane<8.8,np.minimum(merit,.43+.041*lane),merit)
        ids = np.flatnonzero(sh.intersects_xy(focus,*xy.T))
        if len(ids):
            dist = sh.distance(pts[ids],routes.geometries[routes.nearest(pts[ids])])
            merit[ids] = np.minimum(merit[ids],.73+.055*np.minimum(dist,10.))
        return merit
    return score


def choose(layers,nursery,score,unique,expanded):
    costs = {}
    ranked = []
    masks = {}
    for i,folder in enumerate(layers):
        for path in sorted(folder.glob('*.points.npz')):
            with np.load(path,allow_pickle=False) as data:
                for key in sorted(data.files):
                    if not is_mid(key):
                        continue
                    rows = data[key]
                    ident = i,path.name,key
                    masks[ident] = np.zeros(len(rows),bool)
                    scores = score(rows)
                    # Prefer dedicated avenue and garden plantings over the
                    # outer woodland when the expanded triangle cap binds.
                    if path.name.startswith(('Grove_Avenue.','Xiangxuehai_plants.',
                                             'Life_','Eryuan_Beds.')):
                        scores = np.minimum(scores,.59)
                    if path.name.startswith('Grove_MountainWood.'):
                        scores[scores>.63] += .31
                    if key not in costs:
                        costs[key] = budget(nursery,key)
                    ranked.extend((scores[j],ident,j) for j in np.flatnonzero(np.isfinite(scores)))
    used = Counter()
    for _,ident,j in sorted(ranked):
        key = ident[-1]
        triangles,delta = costs[key]
        charge = 0 if key in used else triangles
        if unique<charge or expanded<delta:
            continue
        masks[ident][j] = True
        used[key] += 1
        expanded -= delta
        unique -= charge
    if not used:
        raise ValueError('No eligible instances. Check the layers and budgets')
    return used,masks,len(ranked)


def replace(src,dst,i,masks):
    """Preserve all rows bit-for-bit, changing only their prototype key."""
    dst.mkdir()
    skipped = set()
    changes = Counter()
    for p in sorted(src.glob('*.points.npz')):
        ids = {k:sel for (j,f,k),sel in masks.items() if i==j and f==p.name and sel.any()}
        if not ids:
            continue
        old = arrays(p)
        new = dict(old)
        for k,sel in ids.items():
            tag = lod_name(k)
            if tag in old:
                raise ValueError('Refusing to reprocess a refined layer')
            new[tag] = old[k][sel]
            if sel.all():
                del new[k]
            else:
                new[k] = old[k][~sel]
            changes[k] += int(sel.sum())
        meta_name = p.name[:-len('.points.npz')]+'.json'
        meta = read(src/meta_name)
        if meta['points']!={k:len(v) for k,v in old.items()}:
            raise ValueError('Check point counts in '+p.name)
        meta['points'] = {k:len(v) for k,v in new.items()}
        with (dst/p.name).open('xb') as stream:
            np.savez_compressed(stream,**new)
        with (dst/meta_name).open('x') as stream:
            json.dump(meta,stream,ensure_ascii=False)
        check = arrays(dst/p.name)
        for k,base in old.items():
            rows = check.get(k)
            if k in ids:
                rows = np.empty_like(base)
                rows[ids[k]] = check[lod_name(k)]
                if not ids[k].all():
                    rows[~ids[k]] = check[k]
            if not np.array_equal(base,rows):
                raise ValueError('Plant transform changed '+k)
        skipped.update((p.name,meta_name))
    for p in sorted(src.iterdir()):
        if p.name not in skipped and p.is_file():
            shutil.copyfile(p,dst/p.name)
    return changes


def verify(nursery,out,key):
    """Read the persisted triangles and compare bark and twigs exactly."""
    before = arrays(nursery/(key+'.npz'))
    after = arrays(out/(lod_name(key)+'.npz'))
    tags = read(nursery/(key+'.json'))['materials']
    if read(out/(lod_name(key)+'.json'))['materials'] != tags:
        raise ValueError('Material mapping changed '+key)
    is_wood = ~np.array([k.startswith(('leaf_','petal_')) for k in tags])[before['mids']]
    if not np.array_equal(before['v'][before['f'][is_wood]],after['v'][after['f'][:is_wood.sum()]]):
        raise ValueError('Wood geometry changed '+key)


def build(a):
    views = viewpoints(a.views,a.route)
    ranked = rank(a.avenue,a.grid,views)
    used,masks,count = choose(a.layers,a.nursery,ranked,a.unique,a.expanded)
    a.dst.mkdir(parents=True,exist_ok=False)
    report = dict(candidates=count,upgraded=sum(used.values()),unique=0,delta=0,
                  inputs={},assets={},extra_vertices=0)
    seen = Counter()
    for i,src in enumerate(a.layers):
        changes = replace(src,a.dst/str(i),i,masks)
        seen.update(changes)
        report['inputs'][i] = dict(layer=src.name,upgraded=sum(changes.values()))
    if seen!=used:
        raise ValueError('Incomplete layer replacement')
    out = a.dst/'0'
    for key,num in sorted(used.items()):
        m,stats = create(a.nursery,key)
        obj = m.save(out,lod_name(key),'Nursery',prototype=True,note='Folded leaves · '+key)
        verify(a.nursery,out,key)
        report['unique'] += obj['triangles']
        report['extra_vertices'] += obj['verts']
        report['delta'] += num*stats['delta']
        report['assets'][key] = dict(instances=num,**stats)
    if report['unique']>a.unique or report['delta']>a.expanded:
        raise ValueError('Foliage budget exceeded')
    with (a.dst/'report.json').open('x') as out:
        json.dump(report,out,indent=2,ensure_ascii=False)
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('nursery','avenue','grid','dst'):
        p.add_argument(arg,type=Path)
    p.add_argument('--layers',type=Path,nargs='+',required=True)
    p.add_argument('--views',type=Path,nargs='+',default=[])
    p.add_argument('--route',type=Path)
    p.add_argument('--unique',type=int,default=1000000)
    p.add_argument('--expanded',type=int,default=25000000)
    build(p.parse_args())
