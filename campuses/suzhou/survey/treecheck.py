"""Vertical centres of tree instances versus building slabs and overhangs.

A planning diagnostic, not a solid model of every crown. Project each
root onto all built faces using actual placements. Use a separate list
for roofs high above the specimen and distinguish low planting boxes.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from geometry import read_model,uv,category
from check import tri,apply


def bridge_crowns(meta,read,ridge=False):
    """Conservative canopy projection in the height band of each bridge group."""
    if ridge:
        from link_frame import SOFFIT,PARAPET
        floor=13.79+.019
        z0,z1=13.79-SOFFIT-.01,13.79+PARAPET
    else:
        from library_frame import MEZZ,DECK
        floor=MEZZ
        z0,z1=MEZZ-.64,DECK+1.34
    decks=[]
    walk=next(i for i,m in enumerate(meta['materials']) if m[0]=='walk')
    for p in meta['parts']:
        if ridge:
            if p['key']!='ridge_links':continue
        elif p['key']!='library_bridges' and not p['key'].startswith('platform_link_'):continue
        v,f,ma,poses=read(p)
        for pose in poses:
            xyz=apply(v,pose)[tri(f[ma==walk])]
            sel=(np.abs(xyz[:,:,2]-floor)<.001).all(axis=1)
            decks.extend(sh.polygons(xyz[sel,:,:2]))
    if not decks:return None
    # Read actual deck edges. The extra strip includes the projecting sill.
    zone=sh.set_precision(sh.union_all(decks),.001)
    grown=sh.buffer(zone,.32)
    x,y,X,Y=grown.bounds
    result=dict(decks=len(sh.get_parts(zone)),height_m=[round(z0,3),round(z1,3)],
                coping_m=.32,nearby=0,intrusions=[])
    for p in meta['parts']:
        if not p['key'].startswith('leaf_'):continue
        v,f,_,poses=read(p)
        rad=np.linalg.norm(v[:,:2],axis=1).max()
        u,w,h,a,k=poses.T
        mask=((u+rad*k>=x)&(u-rad*k<=X)&(w+rad*k>=y)&(w-rad*k<=Y)&
              (h+k*v[:,2].max()>=z0)&(h+k*v[:,2].min()<=z1))
        ids=np.flatnonzero(mask)
        if not len(ids):continue
        for j in ids:
            dist=float(sh.distance(sh.Point(float(u[j]),float(w[j])),grown))
            if dist>float(rad*k[j]):continue
            result['nearby']+=1
            xyz=apply(v,poses[j])
            corners=[xyz[(xyz[:,2]>=z0)&(xyz[:,2]<=z1),:2]]
            edges=tri(f)
            A=xyz[edges.reshape(-1)]
            B=xyz[edges[:,[1,2,0]].reshape(-1)]
            # A long edge can cross a floor even if both endpoints lie out
            # of band. Include its intersections with both limiting planes.
            for z in (z0,z1):
                crosses=(A[:,2]-z)*(B[:,2]-z)<0
                a=A[crosses]
                e=B[crosses]-a
                corners.append((a+e*((z-a[:,2])/e[:,2])[:,None])[:,:2])
            hull=sh.convex_hull(sh.multipoints(np.vstack(corners)))
            if sh.intersects(hull,grown):
                item=dict(tree=p['key'],index=int(j),
                          uv=np.round(uv(float(u[j]),float(w[j])),3).tolist(),
                          gap_to_coping_m=round(dist,3),
                          envelope_overlap_m2=round(float(sh.intersection(hull,grown).area),3))
                result['intrusions'].append(item)
    return result


def gate_braces(meta,read,part,roots,labels):
    """Verify each actual collar, three brace ends, and the stem at that height.

    Root-only checks cannot catch an orphan support after a later road pass
    removes a plant. Read the six collars from the gate mesh, not its plan.
    """
    parts={p['key']:p for p in meta['parts']}
    names=np.asarray([q[0] for q in meta['materials']])
    v,f,m,tr=read(part)
    assert len(tr)==1
    v=apply(v,tr[0])
    def centres(key,h):
        a=v[f[names[m]==key]].mean(axis=1)
        return a[abs(a[:,2]-h)<.001,:2]
    def ring(xy):
        return sh.convex_hull(sh.multipoints(xy))
    # Use the actual outer vertices. A polygon through the side centres
    # would cut between the facet planes and the support end faces.
    band=v[f[names[m]=='gunmetal']]
    faces=np.unique(band[abs(band[:,:,2]-1.906)<.001,:2],axis=0)
    ends=centres('oak',1.948)
    deck=v[tri(f[names[m]=='lawn'])]
    patches=deck[(abs(deck[:,:,2]-.12)<.001).all(axis=1)]
    lawn=sh.union_all(sh.polygons(patches[:,:,:2]))
    rows=[]
    for d in sh.get_parts(sh.union_all(sh.buffer(sh.points(faces),.033))):
        points=faces[sh.contains_xy(d,*faces.T)]
        c=points.mean(axis=0)
        i=int(np.argmin(np.linalg.norm(roots[:,:2]-c,axis=1)))
        key,idx=labels[i]
        row=dict(tree=key,index=idx,sides=len(points),ok=False)
        rows.append(row)
        if (np.linalg.norm(roots[i,:2]-c)>.24 or abs(roots[i,2]-.12)>.001 or
                not lawn.contains(sh.Point(*roots[i,:2]))):continue
        v,f,m,t=read(parts[key])
        xyz=apply(v,t[idx])[tri(f[names[m]=='bark'])]
        a=xyz.reshape(-1,3)
        b=xyz[:,[1,2,0]].reshape(-1,3)
        mask=(a[:,2]-1.948)*(b[:,2]-1.948)<0
        if not mask.any():continue
        step=b[mask]-a[mask]
        section=(a[mask]+step*((1.948-a[mask,2])/step[:,2])[:,None])[:,:2]
        # Outer twigs can drop back below the band. Only the central stem
        # should be enclosed. Intersect every crossing segment, not its hull
        # with far-away twigs. Contain the full stem contour in the collar.
        cut=sh.set_precision(sh.linestrings(section.reshape(-1,2,2)),.0001)
        loops=sh.get_parts(sh.polygonize(cut))
        inside=[p for p in loops if p.contains(sh.Point(*c))]
        if len(inside)!=1:continue
        stem=inside[0]
        collar=ring(points)
        n=int(sh.contains_xy(collar,*ends.T).sum())
        valid=bool(collar.contains(stem) and stem.contains(sh.Point(*c)))
        row.update(arms=n,stem_in_band=valid,ok=valid and n==3 and len(points)==14)
    return dict(supports=len(ends),collars=len(rows),rows=rows)


def scan(meta,read):
    roots=[]
    labels=[]
    for p in meta['parts']:
        if p['key'].startswith('leaf_'):
            v,_,_,transforms=read(p)
            high=float(v[:,2].max())
            for j,(x,y,z,a,k) in enumerate(transforms):
                roots.append((x,y,z,z+k*high))
                labels.append((p['key'],j))
    if not roots:return dict(trees=0,overlap=[],overhead=[])
    roots=np.array(roots,dtype=float)
    tree=sh.STRtree(sh.points(roots[:,0],roots[:,1]))
    hits={}
    for part in meta['parts']:
        name=part['key']
        pavilion=name.startswith(('west_garden_','east_garden_')) and name.endswith(('house','gallery'))
        if (category(part['group'],name)!='bld' and not pavilion) or name.endswith('_seat'):continue
        v,f,ma,poses=read(part)
        # Ignore foliage leaves, plants and trees authored in a building part.
        mask=np.array([row[3]!='leaf' for row in meta['materials']])[ma]
        triangles=tri(f[mask])
        if not len(triangles):continue
        for pose in poses:
            p=apply(v,pose)
            x,y,z=p.min(axis=0)
            X,Y,Z=p.max(axis=0)
            ids=tree.query(sh.box(x,y,X,Y))
            ids=ids[roots[ids,2]<Z-.38]
            if not len(ids):continue
            faces=p[triangles]
            lo,hi=faces.min(axis=1),faces.max(axis=1)
            for i in ids:
                x,y,z,h=roots[i]
                keep=(lo[:,0]<=x)&(hi[:,0]>=x)&(lo[:,1]<=y)&(hi[:,1]>=y)&(hi[:,2]>z+.38)
                if not keep.any():continue
                a,b,c=faces[keep].transpose(1,0,2)
                e=b-a
                g=c-a
                u=x-a[:,0]
                w=y-a[:,1]
                area=e[:,0]*g[:,1]-e[:,1]*g[:,0]
                inv=1/np.where(abs(area)>1.e-10,area,np.nan)
                s=(u*g[:,1]-w*g[:,0])*inv
                t=(w*e[:,0]-u*e[:,1])*inv
                H=a[:,2]+e[:,2]*s+g[:,2]*t
                above=H[(s>=-1.e-7)&(t>=-1.e-7)&(s+t<=1.+1.e-7)&(H>z+.38)]
                if len(above):
                    hits[i,name]=min(float(above.min()),hits.get((i,name),float('inf')))
    result=dict(trees=len(roots),overlap=[],overhead=[])
    gate=next((p for p in meta['parts'] if p['key']=='east_gate'),None)
    if gate:result['gate']=gate_braces(meta,read,gate,roots,labels)
    if 'west_drive' in meta.get('meta',{}):
        # A root in the excavated strip can block the downward lane even
        # if its projected point hits no roof higher than the local terrain.
        from geometry import wing
        cut=sh.Polygon([wing(*q) for q in meta['meta']['west_drive']['opening']])
        d=sh.distance(cut,sh.points(roots[:,:2]))
        result['drive']=dict(nearest_m=round(float(d.min()),3),
                             conflicts=[labels[i] for i in np.where(d<.83)[0]])
    spans=bridge_crowns(meta,read)
    if spans is not None:result['bridges']=spans
    spans=bridge_crowns(meta,read,ridge=True)
    if spans is not None:result['ridge']=spans
    for (i,k),roof in sorted(hits.items()):
        x,y,z,h=roots[i]
        item=dict(tree=labels[i][0],index=labels[i][1],part=k,
                  uv=np.round(uv(x,y),3).tolist(),base=round(z,3),top=round(h,3),face=round(roof,3))
        result['overlap' if h>roof else 'overhead'].append(item)
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    result=scan(*read_model(args.model))
    with args.output.open('x') as f:
        json.dump(result,f,indent=2,ensure_ascii=False)
        f.write('\n')
    print('Trees',result['trees'],'intersections',len(result['overlap']),
          'high overhangs',len(result['overhead']))
    if 'bridges' in result:print('Bridge canopies',result['bridges'])
    if 'ridge' in result:print('Nanyong',result['ridge'])
    if 'gate' in result:print('East gate',result['gate'])
    if args.strict:
        assert not result['overlap']
        if 'gate' in result:
            g=result['gate']
            assert g['supports']==18 and g['collars']==6 and all(r['ok'] for r in g['rows'])
        if 'drive' in result:assert not result['drive']['conflicts']
        if 'bridges' in result:
            assert result['bridges']['decks']==6
            assert not result['bridges']['intrusions']
        if 'ridge' in result:
            assert result['ridge']['decks']==2
            assert not result['ridge']['intrusions']
