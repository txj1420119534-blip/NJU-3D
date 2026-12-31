"""Read back the curtain, doorway clearances, gutter and reflected rays."""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import hinge_stage
import hinge_section as hs
import lozenge_mesh as upper
import prism_joints as joint
import prism_sight as view
from check import tri,wing_mesh
from revision import digest,read,write,require,checked


def plane(points):
    return points[...,[1,2]]*[-1.,1.]


def net(data,get):
    names=[x[0] for x in data['materials']]
    v,f,m=wing_mesh(get('ridge_glass'))
    tag=data['meta']['eave']['lozenge']
    ids=np.array(tag['panels'])
    require(np.array_equal(ids[:,0],np.flatnonzero(m==names.index('eave_upper'))),'net labels')
    # Compare areas and the outline after filling only the real vent
    # openings with their unrotated full-size templates. Sum the original
    # triangles independently to test for overlap.
    faces=v[tri(f[ids[ids[:,3]==0,0]])].astype(float)
    a,b,c=faces.transpose(1,0,2)
    n=np.cross(b-a,c-a)
    require(n[:,0].max()<-1.e-7,'flipped standing pane')
    shapes=list(sh.polygons(plane(faces)))
    openings=[]
    for i,j,d in tag['vents']:
        k=ids[(ids[:,1]==i)&(ids[:,2]==j)]
        require(k.shape==(1,4) and k[0,3]==1 and .18<d<.53,'operable light')
        pts=np.array([upper.basis(u,w) for u,w in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]])
        actual=v[f[k[0,0]]].astype(float)
        closed=np.array([(hs.plane(z),-t,z) for t,z in pts])
        lengths=lambda p:np.linalg.norm(np.roll(p,1,axis=0)-p,axis=1)
        require(abs(lengths(actual)-lengths(closed)*.953).max()<.00002,'sash shape')
        # The reported projection starts at the outer corner of the
        # clear opening. Check the 33 mm stand-off separately at the hinge.
        hinge=closed-.047*(closed-closed.mean(0))
        require(abs((closed-actual)[:,0].max()-d)<.00001 and
                np.max(abs(hinge[[0,3]]-actual[[0,3]]-[.033,0.,0.]))<.00001,'vent travel')
        shapes.append(sh.Polygon(pts))
        openings.append(d)
    outline=sh.union_all(shapes)
    cover=sum(s.area for s in shapes)
    target=sh.union_all([sh.Polygon([(a,z),(b,Z),(b,hs.HEAD),(a,hs.HEAD)])
                        for a,b,x,y,z,Z,door in upper.stations()])
    missing=target.difference(outline).area
    extra=outline.difference(target).area
    overlap=cover-outline.area
    require(max(missing,extra,overlap)<.001,'clipped surface')
    return dict(area_m2=target.area,missing_m2=missing,excess_m2=extra,overlap_m2=overlap,
                peak_projection_m=max(openings),vents=len(openings),fixed_triangles=len(faces))


def portals(get):
    # Test the complete doorway volume at both physical bridge openings.
    # Bounding boxes can overcount a contact. An empty result is conclusive.
    tests=[]
    for d,D in upper.LIPS:
        lo=np.array([9.38,-D+.42,13.91])
        hi=np.array([11.38,-d-.42,16.46])
        n={}
        for key in ['ridge_glass','ridge_veil','ridge_high','ridge_pair']:
            v,f,m=wing_mesh(get(key))
            t=v[tri(f)]
            overlap=((t.max(1)>lo)&(t.min(1)<hi)).all(1)
            n[key]=int(overlap.sum())
        require(not any(n.values()),('portal',d,n))
        tests.append(dict(lo=lo.tolist(),hi=hi.tolist(),hits=n))
    return tests


def check(site,folder,out):
    data,get=hinge_stage.verify(site,folder)
    grid=net(data,get)
    print('closed projection',grid,flush=True)
    door=portals(get)
    print('passages',door,flush=True)
    i=[k[0] for k in data['materials']].index('eave_silver')
    with patch.object(joint,'pr',hs),patch.object(joint.channel,'section',hs.section):
        seams=joint.seams(get('ridge_glass'),i)
        plain,stats=joint.channel.construct()
        raw=joint.gutter.sweep(data,plain,True)
        actual=joint.gutter.sweep(data,get('ridge_eaves'),False)
    require(stats['profile']==data['meta']['eave']['channel'] and actual['errors']==0 and
            not actual['interior'].get('gap'),'covered gutter')
    shot=joint.gutter.east(data,get)
    require(not any(k and k[0]=='ridge_eaves' and k[2]=='paper' for k in shot),'exposed soffit')
    doc=checked(dict(model=read(folder/'assembly.json'),net=grid,passages=door,joints=seams,
                     raw=raw,installed=actual,east=shot,script=digest(Path(__file__)),
                     probes=digest(Path(joint.gutter.__file__))))
    write(out,doc)
    require(read(out)==doc,'boundary report')
    print('boundary report',digest(out),flush=True)


def mirror(site,prior,folder,out):
    d={}
    for key,path,verify in [('before',prior,hinge_stage.parent.verify),
                            ('after',folder,hinge_stage.verify)]:
        m=view.mirror(*verify(site,path))
        d[key]=dict(model=read(path/'assembly.json'),**m)
        print('mirror',key,m['all'],m['crown_m'],flush=True)
    d['code']=digest(Path(__file__))
    d['ray_test']=digest(Path(view.__file__))
    d['controls']=digest(Path(view.fit.__file__))
    d=checked(d)
    write(out,d)
    require(read(out)==d,'reflection readback')
    print('rays',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    mode=cli.add_subparsers(dest='mode',required=True)
    for key,inputs in [('check','site folder out'),('mirror','site prior folder out')]:
        cmd=mode.add_parser(key)
        for k in inputs.split():cmd.add_argument(k,type=Path)
    args=vars(cli.parse_args())
    method=args.pop('mode')
    (check if method=='check' else mirror)(**args)
