"""Twelve actual forward-facing renders on the revised and former paths.

The eye is taken from browser replay. Pairs share a bearing and lens.
Compare with an independent projection of the nearest face in plan.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from walking_scan import eyes,MODEL,NETWORK,load,digest,write,require,apply,read_model,slice_hull
from approaches import render

CASES={(8,44):'Branch',(3,25):'Stone',(1,2):'Court',
       (4,39):'North',(29,32):'Field',(53,55):'Garden'}
TARGET='6dac4c442829e24492cca633a4e3662934d3697be0b799bd88768ad27add9333'


def capture(before,after,old,axes,parts,reader):
    # Define a common longitudinal station using the first path tangent.
    # Only matched *actual* eyes up to 90 mm along the line are admissible.
    obstacle=old['closest']
    i=obstacle['step']
    p=np.array(obstacle['xy'][0])
    rad=np.linalg.norm(before[:,:2]-p,axis=1)
    trial=[]
    for a in np.flatnonzero((np.arange(len(rad))<i)&(rad>.72)&(rad<2.15)):
        u=(p-before[a,:2])/rad[a]
        v=np.array([-u[1],u[0]])
        shift=after[:,:2]-before[a,:2]
        fwd=shift@u
        left=shift@v
        ok=(abs(fwd)<=.09)&(abs(left)<.95)&(abs(after[:,2]-before[a,2])<.24)
        for b in np.flatnonzero(ok):
            score=abs(left[b])/(rad[a]+.6)-.075*abs(rad[a]-1.44)-.2*abs(fwd[b])
            trial.append((score,int(a),int(b),float(fwd[b]),float(left[b]),u))
    require(trial,'no usable match')
    _,a,b,fwd,left,u=max(trial,key=lambda t:t[0])
    require(abs(left)>.008,'coincident views')
    key=obstacle['object']
    part=parts[key]
    f=obstacle['face']
    vertices,faces,mat,placements=reader(part)
    triangle=apply(vertices[faces[f].astype(int)].astype(float),placements[obstacle['instance']])
    polygons=[]
    for tri in (triangle[:3],triangle[[0,2,3]]):
        cut=slice_hull(tri,*obstacle['z'])
        if cut is not None:polygons.append(cut)
    clip=sh.union_all(polygons)
    # Project the *same* triangles across the two lines. This comparison
    # is local and distinct from the minimum against the entire scene.
    d=[float(clip.distance(sh.LineString(path[:,:2]))) for path in (before,after)]
    require(d[0]<=obstacle['m']+.000001,'witness height')
    z=max(float(triangle[:,2].min()),obstacle['z'][0])
    Z=min(float(triangle[:,2].max()),obstacle['z'][1])
    aim=float(np.clip(((z+Z)*.5-before[a,2])/rad[a],-.77,.025))
    sight=np.array([*u,aim])
    def camera(path,idx):
        p=path[idx]
        return dict(step=idx,eye=p.tolist(),target=(p+4*sight).tolist(),lens=20.)
    return ([camera(before,a),camera(after,b)],
            dict(longitudinal_m=fwd,left_m=left,common_face_m=d,
                 clip=sh.to_wkt(clip,rounding_precision=9),
                 material=axes[int(mat[f])][0],focus=p.tolist(),axis=u.tolist()))


def report(site,before,after,first,last):
    scene,reader=read_model(site)
    parts={p['key']:p for p in scene['parts']}
    a=load(first/'receipt.json')
    b=load(last/'receipt.json')
    require(a['mode']=='source' and a['graph']==NETWORK==digest(before/'pathways.json')
            and b['mode']=='accepted' and b['graph']==TARGET==digest(after/'pathways.json')
            and a['samples']==digest(before/'verify.txt') and b['samples']==digest(after/'verify.txt')
            and a['model']==b['model']==MODEL==digest(site/'mesh.bin'),'route identity')
    paths=[]
    for root in (before,after):
        paths.append({k:v for _,k,v in eyes(root)})
    A,B=paths
    records={(r['a'],r['b']):(r,s) for r,s in zip(a['paths'],b['paths'],strict=True)}
    changed={tuple(v) for v in load(after/'changes.json')['changed']}
    require(len(records)==204 and len(changed)==24 and
            {k for k in A if k[0]<k[1] and not np.array_equal(A[k],B[k])}==changed,'changes')
    cameras={}
    pairs=[]
    for k,label in CASES.items():
        old,new=records[k]
        views,cmp=capture(A[k],B[k],old,scene['materials'],parts,reader)
        for name,shot in zip(('Old','New'),views):
            cameras[label+name]=shot
        pairs.append(dict(key=label,a=k[0],b=k[1],old=old['closest'],new=new['closest'],
                          **cmp,opposite=[r['closest']['m'] for r in records[k[::-1]]]))
    return dict(model=MODEL,scene=digest(site/'campus.json'),prior=NETWORK,graph=TARGET,
                paths=[digest(folder/'receipt.json') for folder in (first,last)],
                cameras=cameras,pairs=pairs,script=digest(Path(__file__)))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','before','after','first','last','tool','out'):cli.add_argument(k,type=Path)
    args=cli.parse_args()
    doc=report(args.site,args.before,args.after,args.first,args.last)
    args.out.mkdir()
    write(args.out/'pairs.json',doc)
    for row in doc['pairs']:
        print(row['key'],row['old']['object'],row['material'],row['left_m'],row['common_face_m'])
    render(args.site,args.tool,doc,args.out/'real')
