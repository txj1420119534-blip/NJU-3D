"""Read back the root, collar, tripod and clearances in the installed campus."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import orchard as tree
from check import tri,shaft,apply,wing_mesh
from revision import write,read,require,checked,digest
from orchard_stage import verify


def divider(v,panel,k):
    """Axis bounds separate every point on both meshes, including triangle interiors."""
    pts,idx,_=wing_mesh(panel)
    t=pts[tri(idx)].astype(float)
    # Beyond this window the distance in y alone is at least one metre.
    near=(t[:,:,1].min(1)<v[:,1].max()+1.)&(t[:,:,1].max(1)>v[:,1].min()-1.)
    a=np.array([1.,0.,-.65 if k==1 else -.45])
    a/=np.linalg.norm(a)
    gap=float((t[near].reshape(-1,3)@a).min()-(v@a).max())
    require(near.any() and gap>.21,'canopy clearance')
    return dict(nearby=int(near.sum()),triangles=len(t),normal=a.tolist(),
                projected_m=gap,lower_bound_m=min(1.,gap))


def test(data,get):
    v,f,m=wing_mesh(get(tree.KEY))
    names=[a[0] for a in data['materials']]
    def select(name):return f[m==names.index(name)]
    earth=shaft(v[tri(select('moss'))].astype(float),(-4.,-86.,5.,-67.))
    def tubes(key,n):
        a=select(key).reshape(-1,n*3-4,4)
        # First n side faces store the two rings in matching order.
        return v[a[:,:n][:,:,[0,3]]].astype(float).transpose(0,2,1,3)
    toes=tubes('slate',10)
    props=tubes('teak',9)
    collars=tubes('bark',16)
    def nearest(rings,p):
        i=np.linalg.norm(rings[:,0].mean(1)-p,axis=1).argmin()
        r=rings[i]
        require(np.linalg.norm(r[0].mean(0)-p)<.000014,'tube in place')
        return r
    def ground(x,y):
        heights=earth(x,y)
        require(len(heights)>=2,'soil volume')
        return max(heights),min(heights)
    doc={}
    for k,b in tree.NEW.items():
        u,d=b[-3:-1]
        with tree.updated():
            top=tree.rim(k,-d)-.077
            legs=tree.pots.triples(k)
        ring=nearest(collars,(u,-d,top+1.81))
        centre=ring.mean(1)
        inner=np.linalg.norm(ring[0,0,:2]-centre[0,:2])*np.cos(np.pi/16)
        require(.126<inner<.127,'collar radius')
        shoes=[]
        for x,y,z in legs:
            guard=nearest(toes,(x,y,z-.044))
            stick=nearest(props,(x,y,z))
            require(np.allclose(guard[1,:,2],z+.127,atol=1.e-5,rtol=0.),'exposed sleeve')
            # Entire lower ring lies within the soil, and inside the sleeve.
            depth=[]
            for X,Y,Z in guard[0]:
                h,low=ground(X,Y)
                depth.append(h-Z)
                require(low<Z<h,'sleeve footing')
            require(np.all(np.linalg.norm(stick[0,:,:2]-[x,y],axis=1)<.0455) and
                    np.all((stick[0,:,2]>z-.044)&(stick[0,:,2]<z+.127)),'stake foot')
            head=stick[1]
            margin=inner-np.linalg.norm(head[:,:2]-[u,-d],axis=1).max()
            require(margin>.029 and np.all((head[:,2]>centre[0,2])&
                                          (head[:,2]<centre[1,2])),'head in collar')
            shoes.append(dict(anchor=[x,y,z],depth_m=[min(depth),max(depth)],
                              head_margin_m=margin))
        roots=[]
        walls={}
        items=[p for p in data['meta']['hill']['trees'] if p['bed']==k]
        for p in items:
            vertices,_,_,poses=get(p['key'])
            pose=poses[p['index']]
            w=apply(vertices,pose)@tree.AXES
            h,low=ground(*(pose[:3]@tree.AXES)[:2])
            buried=h-w[:,2].min()
            require(.031<buried<h-low,'plant footing')
            roots.append(dict(key=p['key'],index=p['index'],depth_m=buried))
            if p['key']==tree.TREE:
                for name in ('ridge_glass','ridge_veil'):
                    walls[name]=divider(w,get(name),k)
        require(len(walls)==2 and len(shoes)==3 and len(roots)==7,'bed inventory')
        doc[str(k)]=dict(shoes=shoes,plants=roots,panels=walls)
    return checked(doc)


def check(site,folder,out):
    a=test(*verify(site,folder))
    result=dict(assembly=read(folder/'assembly.json'),beds=a,code=digest(Path(__file__)))
    write(out,result)
    require(read(out)==result,'check readback')
    for k,p in a.items():
        print('bed',k,'soil',min(r['depth_m'] for r in p['plants']),
              'head',min(g['head_margin_m'] for g in p['shoes']),
              'distance',[round(w['lower_bound_m'],5) for w in p['panels'].values()])
    print('beds',digest(out))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','folder','out'):cli.add_argument(k,type=Path)
    check(**vars(cli.parse_args()))
