"""Find the lowest branch over each actual strip of the three hill walks.

Clip plant triangles by vertical planes through the three tread edges.
The vertical gap above a sloping triangle is affine on the clipped polygon,
so the minimum occurs at a vertex, including any new edge intersections.
Use the actual top surfaces, excluding retaining walls, rails and shoulders.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from check import apply,tri
from geometry import read_model

ROUTES={
    'n_lake':{'link_n_lake':('earth',),
              'wood_treads':('sand','stone','limestone','joint')},
    's_lake':{'link_s_lake':('earth',),
              'rim_s_lake':('sand','stone','step','joint')},
    'crest':{'link_crest':('gravel','earth')},
}
SEARCH=3.5
CLEAR=2.10


def overlap(top,floor,normal):
    """Clip a (possibly vertical) plant triangle to one CCW floor triangle."""
    pts=top
    for i,p in enumerate(floor):
        q=floor[(i+1)%3]
        x,y=q[0]-p[0],q[1]-p[1]
        dist=[x*(v[1]-p[1])-y*(v[0]-p[0]) for v in pts]
        if max(dist)<0:return None
        if min(dist)>=0:continue
        clipped=[]
        for j,v in enumerate(pts):
            a,b=dist[j-1],dist[j]
            if (a<0)!=(b<0):clipped.append(v+(pts[j-1]-v)*(b/(b-a)))
            if b>=0:clipped.append(v)
        pts=clipped
    gap=(np.asarray(pts)-floor[0])@normal
    if gap.max()<0:return None
    j=int(gap.argmin())
    return max(0.,float(gap[j])),pts[j]


def faces(parts,read,names,materials):
    blocks=[]
    for key,allowed in names.items():
        v,f,m,poses=read(parts[key])
        assert len(poses)==1
        index=tri(f[np.isin(materials[m],allowed)])
        a=apply(v,poses[0])[index]
        # The base under the 2 mm cuts belongs to the deck. Its transverse
        # span is 2.12 m. Exclude the much narrower sloping kerb bases.
        if key=='wood_treads':
            base=tri(f[materials[m]=='base'])
            b=apply(v,poses[0])[base]
            b=b[np.linalg.norm(b[:,:2,:2]-b[:,1:3,:2],axis=2).max(axis=1)>2.0]
            a=np.vstack((a,b))
        normal=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
        blocks.append(a[normal[:,2]>1e-7])
    return np.vstack(blocks)


def scan(meta,read,names):
    parts={p['key']:p for p in meta['parts']}
    materials=np.array([r[0] for r in meta['materials']])
    walks=faces(parts,read,names,materials)
    normal=np.cross(walks[:,1]-walks[:,0],walks[:,2]-walks[:,0])
    normal/=normal[:,2,None]
    patches=sh.polygons(walks[:,:,:2])
    tree=sh.STRtree(patches)
    lo,hi=walks.min(axis=1),walks.max(axis=1)
    projected=sh.union_all(patches).area
    result=dict(floor_faces=len(walks),projected_m2=round(float(projected),3),
                pairs=0,near=0,minimum=None,conflicts=[])
    nearest=SEARCH
    for key,p in parts.items():
        if not key.startswith(('leaf_','shrub_')):continue
        v,f,_,poses=read(p)
        r=np.linalg.norm(v[:,:2],axis=1).max()*poses[:,4]
        x,y=poses[:,:2].T
        indices,planes=tree.query(sh.box(x-r,y-r,x+r,y+r))
        if not len(indices):continue
        mesh=tri(f)
        for i in np.unique(indices):
            result['near']+=1
            a=apply(v,poses[i])[mesh]
            mins,maxs=a.min(axis=1),a.max(axis=1)
            best=SEARCH
            for j in planes[indices==i]:
                keep=((mins[:,0]<=hi[j,0])&(mins[:,1]<=hi[j,1])&(mins[:,2]<=hi[j,2]+best)&
                      (maxs[:,0]>=lo[j,0])&(maxs[:,1]>=lo[j,1])&(maxs[:,2]>=lo[j,2]))
                for k in np.flatnonzero(keep):
                    result['pairs']+=1
                    hit=overlap(a[k],walks[j],normal[j])
                    if hit is None or hit[0]>=best:continue
                    best,point=hit
                    item=dict(mesh=key,index=int(i),face=int(k),floor_face=int(j),
                              xy_m=point[:2].round(5).tolist(),gap_m=round(best,6))
            if best<nearest:result['minimum'],nearest=item,best
            if best<CLEAR:result['conflicts'].append(item)
    return result


def run(model):
    # Sloped tread, vertical branch piercing an edge, no triangle vertex inside.
    plane=np.array([[0.,0.,0.],[2.,0.,1.],[0.,2.,0.]])
    leaf=np.array([[-1.,1.,3.],[2.,1.,3.],[2.,1.,4.]])
    assert abs(overlap(leaf,plane,[-.5,0.,1.])[0]-2.5)<1e-9
    assert overlap(leaf+[0.,2.,0.],plane,[-.5,0.,1.]) is None
    assert overlap(leaf-[0.,0.,6.],plane,[-.5,0.,1.]) is None
    assert overlap(leaf-[0.,0.,3.],plane,[-.5,0.,1.])[0]==0
    data,read=read_model(model)
    return {name:scan(data,read,parts) for name,parts in ROUTES.items()}


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('report',type=Path)
    args=ap.parse_args()
    out=run(args.model)
    with args.report.open('x') as f:
        json.dump(dict(search_m=SEARCH,limit_m=CLEAR,routes=out),f,indent=2)
        f.write('\n')
    for k,row in out.items():
        print(k,row['floor_faces'],row['minimum'],len(row['conflicts']))
        assert not row['conflicts']
