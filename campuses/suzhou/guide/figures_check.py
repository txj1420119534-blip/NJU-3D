"""Check continuous track segments against the full pose of every figure.

Superset of body contact. Compare each segment to the convex XY envelope of
all head, clothing, hand, bag, shoe and furniture-free pose vertices whenever
the vertical ranges overlap. No thin part can fall between two sampled rays.
"""
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.append(str(Path(__file__).resolve().parent.parent/'campus'))
from geometry import read_model
from check import apply


def people(model):
    data,read=read_model(model)
    keys,shapes,heights=[],[],[]
    for piece in data['parts']:
        key=piece['key']
        if not key.startswith(('person_','sitting_','canteen_17_guest_')):continue
        v,_,_,placements=read(piece)
        base=sh.get_coordinates(sh.convex_hull(sh.multipoints(v[:,:2])))[:-1]
        hull=np.c_[base,np.zeros(len(base))]
        low,high=v[:,2].min(),v[:,2].max()
        for i,t in enumerate(placements):
            keys.append([key,i])
            shapes.append(sh.Polygon(apply(hull,t)[:,:2]))
            z,scale=float(t[2]),float(t[4])
            heights.append((z+scale*low,z+scale*high))
    if len(keys)!=559:raise ValueError('Review the figure inventory')
    return keys,np.array(shapes),np.array(heights)


def swept(model,points,new):
    """points is N×3 eye positions including the start. new marks trip heads."""
    ids=np.flatnonzero(~np.asarray(new,dtype=bool))
    if not len(ids) or not new[0]:raise ValueError('Specify a first point')
    keys,shapes,heights=people(model)
    tree=sh.STRtree(shapes)
    found={}
    for start in range(0,len(ids),32000):
        ends=ids[start:start+32000]
        xy=points[ends[:,None]+[-1,0],:2]
        paths=sh.linestrings(xy)
        i,j=tree.query(paths,predicate='dwithin',distance=1.0)
        end=ends[i]
        floor=np.minimum(points[end,2],points[end-1,2])-1.63
        head=np.maximum(points[end,2],points[end-1,2])+.084
        keep=(heights[j,0]<=head)&(heights[j,1]>=floor)
        i,j=i[keep],j[keep]
        d=sh.distance(paths[i],shapes[j])
        if not np.isfinite(d).all():raise ValueError('Bad distance')
        for k in np.unique(j):
            f=np.flatnonzero(j==k)
            m=f[d[f].argmin()]
            index=int(ends[i[m]])
            if k not in found or found[k]['m']>d[m]:
                found[k]=dict(figure=keys[k],m=float(d[m]),end=index,
                              eye=points[index].round(4).tolist())
    near=sorted(found.values(),key=lambda q:q['m'])
    return dict(figures=len(keys),segments=len(ids),within_m=1.,nearest=near)


def streets(model,folder):
    import hashlib,json
    points=np.loadtxt(folder/'verify.txt')
    proof=json.loads((folder/'verify.json').read_text())
    source=folder/'pathways.json'
    graph=json.loads(source.read_text())
    with (model/'mesh.bin').open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=graph['model']:
            raise ValueError('Different scene')
    if proof['graph']!=hashlib.sha256(source.read_bytes()).hexdigest():
        raise ValueError('Unverified paths')
    chunks=[]
    start=0
    for row in proof['results']:
        n=row['count']
        excerpt=points[start:start+n]
        if (not row['ok'] or not np.array_equal(np.arange(1,n+1),excerpt[:,2]) or
            not np.all(excerpt[:,:2]==[row['a'],row['b']])):
            raise ValueError('Unverified point sequence')
        # verify.txt starts at step 1. Include the first stride in full.
        chunks.append(np.vstack([[row['a'],row['b'],0,*graph['stops'][str(row['a'])]],excerpt]))
        start+=n
    if start!=len(points) or len(chunks)!=204:raise ValueError('Incomplete routes')
    complete=np.vstack(chunks)
    audit=swept(model,complete[:,3:6],complete[:,2]==0)
    for q in audit['nearest']:
        q['link_step']=complete[q['end'],:3].astype(int).tolist()
    if audit['segments']!=start or min(q['m'] for q in audit['nearest'])<.18:
        raise ValueError('Review the walking clearance')
    audit.update(model=graph['model'],graph=proof['graph'],r=.18,
                 source=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    return audit


if __name__=='__main__':
    import argparse,json
    a=argparse.ArgumentParser()
    a.add_argument('model',type=Path)
    a.add_argument('folder',type=Path)
    a.add_argument('output',type=Path)
    args=a.parse_args()
    doc=streets(args.model,args.folder)
    with args.output.open('x') as f:json.dump(doc,f,indent=2,allow_nan=False)
    print(doc['segments'],doc['nearest'][0])
