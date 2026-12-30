"""Build the offline WebGL study from the motion-picture assembly.

Preserve building pivots, height profiles and survey coordinates. Triangle
filters work on connected parts in local metres, not a rendered image.
A near and a far set share quantised vertex positions and material indices.
Tree prototypes have an additional close range set of separate leaves.
"""
import argparse,sys,math,base64,zlib,json,hashlib,struct
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from canopy6 import kind,fitted
from exchange6 import buildings


def islands(p,t):
    """Connected shells. Measure area as well as axis length to keep thin walls."""
    n=len(p)
    a=np.concatenate((t[:,0],t[:,1]))
    b=np.concatenate((t[:,1],t[:,2]))
    count,groups=connected_components(coo_matrix((np.ones(len(a),'B'),(a,b)),shape=(n,n)),
                                      directed=False)
    lo=np.full((count,3),np.inf,dtype='f')
    hi=np.full((count,3),-np.inf,dtype='f')
    np.minimum.at(lo,groups,p)
    np.maximum.at(hi,groups,p)
    span=np.sort(hi-lo,axis=1)
    g=groups[t[:,0]]
    num=np.bincount(g,minlength=count)
    v,w,z=p[t].transpose(1,0,2)
    area=np.linalg.norm(np.cross(w-v,z-v),axis=1)*.5
    coverage=np.bincount(g,weights=area,minlength=count)
    return g,groups,num,coverage,span,(lo+hi)*.5


def family(top,name):
    if kind(name):return kind(name)
    if top.startswith('gulou_bld_osm'):return 'district'
    if top.startswith('gulou_bld_'):return top[10:-3]
    if 'terrain' in top:return 'ground'
    if top=='gulou_city_06':return 'city'
    if top=='gulou_paving_06':return 'paving'
    if top.startswith('gulou_civic'):return 'civic'
    if top.startswith('gulou_veg'):return 'bedding'
    if 'sport' in top:return 'sports'
    if 'gate' in top:return 'gate'
    return 'site'


def split(s,i):
    name=s.parts[i]['name']
    group=family(s.objects[s.users[i][0]][0],name)
    p,t,k=s.geo[i]
    if i in getattr(s,'cutaways',{}):
        return p,t,k,np.ones(len(t),bool),'room'
    if name=='gulou_gate_hankou_03':
        # The apron under the street markings is an integral part of the
        # gate. It must survive both LOD choices and the moving pass.
        return p,t,k,np.ones(len(t),bool),'gate'
    if name=='gulou_veg_verges_03':
        return p,t,k,np.zeros(len(t),bool),'bedding'
    if name.startswith('Retake | '):
        # Keep the counters and thin strokes of both inscriptions intact.
        # At a distance thin the removable little branches and flowers.
        far=np.ones(len(t),bool)
        if 'leaf_spray' in name or 'garden_mum' in name:
            far=(np.arange(len(t))//6)%5==0
        return p,t,k,far,group
    if kind(name):
        q,faces,slot=fitted(p,t,k,s.mode,s.rgb,name,i,group=='tree')
        return q,faces,slot,np.ones(len(faces),bool),group
    # The connected components of a letter are often smaller than a
    # normal fitting. Preserve complete outlines, counters and caps.
    writing=('inscription' in name.lower() or name.startswith('Door sign') or
             name.startswith(('gulou_civic_memorial_ornament','gulou_civic_lineage_ornament')))
    if writing or group in ('ground','sports') or len(t)<64:
        return (p,t,k,np.ones(len(k),bool),group)
    g,labels,count,area,span,centre=islands(p,t)
    tall=span[:,2]
    if group=='district':
        # District masonry, glazing bands and roof structure. Small fittings
        # are omitted at both distances, projections only in the distance.
        use=((area>.419)&(tall>.46))|(tall>2.88)
        distant=((area>7.15)&(tall>2.19))|(tall>8.39)
        collapse=.085 if 'details' in name else .026
    elif group=='city':
        use=(area>2.)|(tall>3.)
        distant=(area>4.65)|(tall>5.2)
        collapse=.098
    elif group in ('site','gate','civic','paving'):
        use=(area>.033)|(tall>.391)
        distant=(area>1.67)|(tall>1.978)
        collapse=.029
        if 'cycle' in name:
            use=(area>.0034)|(tall>.215)
            distant[:]=False
            collapse=.009
        if 'memorial_planting' in name or 'litter' in name:
            use=(area>.088)|(tall>.38)
            distant=(area>1.34)
    elif group=='bedding':
        use=(area>.092)|(tall>.52)
        distant=area>2.317
        collapse=.049
    else:
        use=((area>.072)&(tall>.181))|(tall>1.242)
        distant=((area>1.421)&(tall>.69))|(tall>4.19)
        collapse=.027
        if group in ('jia','bing','xin','wu','se','sw'):
            use&=(area>.152)|(tall>1.431)
            collapse=.045
        if 'roll' in name or 'tracery' in name:
            if 'tracery' in name:
                use=(area>.156)|(tall>.798)
            else:use=(area>.33)&(tall>.912)
            collapse=.074
            distant=(area>4.18)&(tall>2.27)
        if name.startswith('gulou_hall_seat'):
            use=area>.015
            distant[:]=False
            collapse=.046
        if name.startswith('Garden_Ivy') or 'lamina' in name:
            # Preserve the three-dimensional leaf fans and natural gaps.
            # Thin deterministically by island, not by arbitrary triangles.
            rng=np.random.default_rng(12214+i)
            leaf=area<.18
            use=(~leaf)|((area>.0041)&(rng.random(len(count))<.384))
            distant=use&(rng.random(len(count))<.478)
            p=p.copy()
            delta=p-centre[labels]
            p[leaf[labels]]+=delta[leaf[labels]]*.366
            collapse=.031
        if 'shoots' in name:
            use=area>.362
            distant[:]=False
            collapse=.025
        if 'roof' in name.lower():
            if name.endswith(('_roll','_tile')):
                distant[:]=False
                collapse=.093
            elif name.endswith(('_pan','_slate','_board')):
                use[:]=True
                distant[:]=True
            elif name.endswith('_ridge'):
                distant&=(area>2.2)
        if name.startswith(('Garden_Ivy','gulou_bld_north_lamina')):
            distant&=rng.random(len(count))<.354
    # Keep entry faces and small ground markings intact. Every paving
    # face here has its own disconnected vertices in the source.
    if name.startswith(('gulou_way_surface_','gulou_library_pad_')):
        use[:]=True
        distant[:]=True
        collapse=0
    if len(t)<1420:use|=(area>.007)|(tall>.152)
    if group=='gate' or 'lineage' in name:use[:]=True
    # Re-index the near geometry once and identify the far subset using
    # the material-independent component of the first remaining vertex.
    if not use.any():return None
    keep=use[g]
    mask=distant[g[keep]]
    pts,index=np.unique(t[keep].ravel(),return_inverse=True)
    faces=index.reshape(-1,3)
    q=p[pts]
    slots=k[keep]
    if collapse>0:
        cells=np.floor((q-q.min(0))/collapse+.5).astype(np.int64)
        ext=cells.max(0)+1
        key=(cells[:,0]*ext[1]+cells[:,1])*ext[2]+cells[:,2]
        volume=int(ext[0])*int(ext[1])*int(ext[2])
        if volume*len(count)<2**62:key+=labels[pts].astype(np.int64)*volume
        _,idx,remap=np.unique(key,return_index=True,return_inverse=True)
        q=q[idx]
        faces=remap[faces]
    a,b,c=q[faces].transpose(1,0,2)
    cr=np.cross(b-a,c-a)
    good=np.einsum('ij,ij->i',cr,cr)>1.e-14
    if not good.any():return None
    return q,faces[good].astype('<u4'),slots[good],mask[good],group



def sparse_tree(p,t,k):
    """Coarse closed crown for distant views. Keep the two trunk sections."""
    from scipy.spatial import ConvexHull
    cloud=p[32:]
    c=np.median(cloud,axis=0)
    d=(cloud-c)/np.maximum(np.ptp(cloud,axis=0),.0001)
    u=np.arange(39,dtype=float)
    h=1-(u+.5)*2./len(u)
    r=np.sqrt(1-h*h)
    samples=np.array([r*np.cos(2.39996*u),r*np.sin(2.39996*u),h])
    loc=np.unique((d@samples).argmax(0))+32
    if len(loc)<6:raise ValueError('Tree profile')
    hull=ConvexHull(p[loc])
    face=loc[hull.simplices]
    a,b,c=p[face].transpose(1,0,2)
    flip=(np.cross(b-a,c-a)*hull.equations[:,:3]).sum(1)<0
    face[flip]=face[flip,::-1]
    # Get a representative *leaf* colour from the fine lobes.
    paint=k[198:]
    slot=np.bincount(paint).argmax()
    return np.concatenate((t[:30],face)),np.r_[k[:30],np.full(len(face),slot)]


def original_tree(s,i):
    """Keep forks, trunk patches and a stratified selection of actual leaves.

    Whole leaf fans retain their three-dimensional fold and individual tints.
    The retained leaves expand about their own centres to recover some
    projected area. The glasshouse and skyline plantings only have proxies.
    """
    p,t,k=s.geo[i]
    name=s.parts[i]['name']
    avenue='06_plane' in name
    court='court6' in name
    g,v,num,area,span,c=islands(p,t)
    mat=s.mode[k]
    leaves=np.unique(g[(mat==1)|(mat==18)])
    if not len(leaves):raise ValueError(name+' has no foliage')
    budget=5780 if avenue else 6340 if court else 2890
    prob=min(1,budget/len(leaves))
    rng=np.random.default_rng(6120527+i)
    # Stratify by generation order along the branchlets.
    n=min(len(leaves),budget)
    chosen=leaves[np.floor((np.arange(n)+rng.random(n))*len(leaves)/n).astype(int)]
    woody=(area>.028)|(span[:,2]>.85)
    if avenue:
        patches=[j for j in np.unique(k)
                 if 'bark' in s.palette[j]['label'] and 'twig' not in s.palette[j]['label']]
        woody[np.unique(g[np.isin(k,patches)])]=True
    woody[leaves]=False
    woody[chosen]=True
    kept=woody[g]
    ids,tri=np.unique(t[kept].ravel(),return_inverse=True)
    indices=v[ids]
    leaf=np.isin(indices,chosen)
    q=p[ids].copy()
    # Limit the broadening on the lobed plane leaves. Court leaves are
    # smaller and use the full correction, with an upper bound at 2.15.
    size=min(2.15,prob**-.447)
    q[leaf]+=(q[leaf]-c[indices[leaf]])*(size-1.)
    return q,tri.reshape(-1,3),k[kept],(66 if avenue else 59 if court else 36)


def distances(name,group):
    if group=='tree':return 97
    if group=='skyline':return 0
    if group=='bed':return 56
    if group in ('ground','gate','sports'):return 0
    if group=='city':return 78
    if group=='district':return 104
    if group in ('civic','paving','site','bedding'):return 64
    if 'seat' in name or 'guard' in name or 'tracery' in name:return 43
    if 'roof' in name.lower():return 56
    if 'ivy' in name.lower() or 'lamina' in name:return 116
    return 91


def original_bounds(pts):
    low=np.min(pts,axis=0).astype(float)
    span=np.maximum(np.max(pts,axis=0).astype(float)-low,1.e-7)
    return low,span


def flatten(p,t,k):
    """One attribute block, integer vertex + flat material per corner."""
    if int(k.max())>=4096 or int(t.max())>=len(p):raise ValueError('Mesh range')
    key=(t.astype(np.uint64)<<12)|k.astype(np.uint64)[:,None]
    u,idx=np.unique(key.ravel(),return_inverse=True)
    v=np.empty((len(u),4),'<u2')
    sel=p[u>>12]
    lo,span=original_bounds(sel)
    v[:,:3]=np.rint((sel-lo)*(65535./span)).astype('<u2')
    v[:,3]=u&4095
    return v,idx.reshape(-1).astype('<u4'),lo,span


def dump_array(z,f,values,channel=True):
    def emit(a):
        for j in range(0,len(a),1<<21):
            s=z.compress(memoryview(a[j:j+(1<<21)]).cast('B'))
            if s:f.write(s)
    if values.ndim==1:values=values[:,None]
    for k in range(values.shape[1]):
        a=values[:,k].copy()
        a[1:]=a[1:]-a[:-1]
        if channel:
            raw=a.view('B').reshape(len(a),-1)
            for j in range(raw.shape[1]):emit(raw[:,j].copy())
        else:emit(a)


def world(s):
    topo=[]
    vertices=[]
    indices=[]
    poses=[]
    bucket={}
    nv=nt=ni=ground=0
    for i,m in enumerate(s.parts):
        if not len(s.users[i]):continue
        layer=split(s,i)
        if layer is None:continue
        p,t,k,mask,g=layer
        name=m['name']
        near=len(t)
        extra={}
        if i in getattr(s,'appearances',{}):
            extra['door']=s.appearances[i]
        if i in getattr(s,'cutaways',{}):
            extra['bay']=s.cutaways[i]
        if g=='tree':
            far_t,far_k=sparse_tree(p,t,k)
            ft=len(far_t)
            q,detail,tints,reach=original_tree(s,i)
            if hasattr(s,'appearances'):
                # The long east elevation is framed from about 60 m. Keep
                # individual branchlets across that facade on the second
                # draw, after an orbit or slider move has settled.
                reach=max(reach,62)
            t=np.concatenate((far_t,t,detail+len(p)))
            k=np.concatenate((far_k,k,tints))
            p=np.vstack((p,q))
            start=ft
            extra=dict(inner=reach,full=3*len(detail),first=3*(nt+ft+near))
        else:
            ordered=np.r_[np.flatnonzero(mask),np.flatnonzero(~mask)]
            t=t[ordered]
            k=k[ordered]
            ft=int(mask.sum())
            start=0
        v,idx,lo,span=flatten(p,t,k)
        users=s.users[i]
        draws=len(users)
        if name.startswith('gulou_ground_court_'):ground=len(topo)
        if not (span.max()<30000 and len(v)>0 and idx.max()<len(v)):
            raise ValueError(('Geometry',i,span))
        vertices.append(v)
        indices.append(idx+nv)
        poses.append(s.instances[users].astype('<f4'))
        n=distances(name,g) if ft!=near else 0
        topo.append(dict(key=i,label=name,group=g,low=lo.tolist(),extent=span.tolist(),
                         begin=3*nt,delta=3*start,distant=3*ft,close=3*near,at=ni,instances=draws,radius=n,**extra))
        nv+=len(v)
        nt+=len(t)
        ni+=draws
        x=bucket.setdefault(g,[0,0,0,0])
        x[0]+=near;x[1]+=ft;x[2]+=near*draws;x[3]+=ft*draws
        if len(topo)%150==0:print('Layer',len(topo),nv,nt,ni,flush=True)
    if not ground:raise ValueError('Missing site mesh')
    for k,v in bucket.items():print(k,*v,flush=True)
    stats=np.sum(list(bucket.values()),axis=0)
    print('Total triangles',*stats,flush=True)
    plant=sum(m.get('full',0)//3 for m in topo)
    return dict(mesh=topo,ground=ground,lod=stats.tolist(),botanical=plant),np.vstack(vertices),np.concatenate(indices),np.vstack(poses)


def terrain(s):
    rd=lambda name:json.loads((s.src/(name+'.json')).read_text())
    site=rd('metric')
    floor={str(b['way']):b for b in rd('district')['buildings']}
    graph=buildings(s)
    profile=[]
    for name,(m,meta,ring) in graph.items():
        label=meta['title']
        if not label or label.isnumeric():label='建筑 '+str(meta['way'])
        storey=floor.get(str(meta['way']),{}).get('levels')
        profile.append(dict(asset=name,name=label,id=str(meta['way']),code=meta['key'],
           grade=meta['tier'],source=meta['facade'],levels=storey,place=m[:3,3].tolist(),ring=ring,
           entry=meta.get('approach_xy'),outward=meta.get('outward_xy')))
    if len(profile)!=131:raise ValueError('Buildings')
    return dict(buildings=profile,border=site['border'],map=site['report']['attribution'],
                origin=site['report']['origin'])


def scene(src,cut,dest,*,model=None):
    from travelling6 import digest
    if dest.exists() or dest.with_suffix('.json').exists():raise FileExistsError(dest)
    s=Stage(src) if model is None else model
    edit=json.loads((cut/'edit.json').read_text())
    camera=np.loadtxt(cut/'camera.txt')[:,:6].astype('<f4')
    if edit['hash']!=digest(cut/'camera.txt') or len(camera)!=edit['frames']:
        raise ValueError('Cut')
    info=terrain(s)
    geometry,v,idx,tr=world(s)
    info.update(geometry)
    info.update(palette=[[*np.round(c.astype(float),6),int(tag)] for c,tag in zip(s.rgb,s.mode)],
        tones=[k['label'] for k in s.palette],camera=edit['hash'],cuts=edit['shots'])
    info['sample_count']=len(camera)
    if model is not None:info['additions']=model.additions
    header=json.dumps(info,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')
    header+=b' '*(-len(header)%4)
    preamble=struct.pack('<8s6I',b'GULOU6V2',len(header),len(v),len(idx),len(tr),len(camera),len(info['palette']))
    if memoryview(tr).nbytes!=len(tr)*48:raise ValueError('Placement')
    nbytes=len(preamble)+len(header)+v.nbytes+idx.nbytes+tr.nbytes+camera.nbytes
    print('Unpacked bytes',nbytes,'vertices',len(v),'instances',len(tr),flush=True)
    z=zlib.compressobj(level=6)
    with dest.open('xb') as f:
        f.write(z.compress(preamble+header))
        dump_array(z,f,v)
        dump_array(z,f,idx)
        f.write(z.compress(tr.tobytes()+camera.tobytes()))
        f.write(z.flush())
    data=dict(edition=2,botanical=info['botanical'],camera=info['camera'],sha256=digest(dest),size=dest.stat().st_size,
              uncompressed=nbytes,vertices=len(v),triangles=len(idx)//3,lod=info['lod'],
              mesh=len(geometry['mesh']),instances=len(tr),buildings=len(info['buildings']))
    with dest.with_suffix('.json').open('x') as f:json.dump(data,f,indent=2)
    print(data,flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for k in ('src','edit','dest'):cli.add_argument(k,type=Path)
    opt=cli.parse_args()
    scene(opt.src,opt.edit,opt.dest)
