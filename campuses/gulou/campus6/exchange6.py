"""Write a static, metre-scale GLB with an editable building hierarchy.

Read the same evaluated assembly used for film6. No Blender job is required
at this stage. Decorations and roof tiles retain their geometry. Distant
vegetation keeps instance transforms and is refitted before serialization.
Cameras, light sources and film effects stay in their production documents.
"""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,hashlib,io,json,struct,sys,zipfile
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from canopy6 import kind,fitted
from geometry6 import Stage

C=np.array([[1.,0.,0.,0.],[0.,0.,1.,0.],[0.,-1.,0.,0.],[0.,0.,0.,1.]])
A=C[:3,:3]


def json_data(item):
    return json.dumps(item,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')


def read(src,name):return json.loads((src/(name+'.json')).read_text('utf8'))


def pose(x,y,z,yaw):
    co=np.cos(yaw)
    si=np.sin(yaw)
    return np.array([[co,-si,0.,x],[si,co,0.,y],[0.,0.,1.,z],[0.,0.,0.,1.]])


def buildings(s):
    metrics=read(s.src,'metric')
    rig=read(s.src,'rig')['frames']
    district={b['way']:b for b in read(s.src,'district')['buildings']}
    rows={}
    entries={b['way']:b for b in read(s.src,'garden')['inventory']}
    for b in metrics['buildings']:
        k=b['asset']
        osm=b['id']
        if k:
            name='gulou_bld_'+k+'_02'
            m=np.array(rig[k])
            quality='heritage'
            title=b['label']
            facade='individual study'
            level='per asset, partly estimated'
        else:
            info=district[osm]
            name=info['object']
            m=pose(*info['pose'])
            title=info['name'] or str(osm)
            quality=info['tier']
            facade=info['facade']
            level=info['level_basis']
        tag=k or str(osm)
        if name in rows:raise ValueError(name)
        extra=dict(key=tag,way=osm,title=title,tier=quality,facade=facade,levels=level)
        if osm in entries:
            p=entries[osm]
            extra.update(approach_xy=p['xy'],outward_xy=p['direction'])
        rows[name]=(m,extra,b['ring'])
    if len(rows)!=131:raise ValueError('Missing building')
    return rows


def finish(s,i):
    mode=int(s.mode[i])
    name=s.palette[i]['label']
    colour=np.clip(s.rgb[i],0,1)
    alpha=.219 if mode==19 else 1.
    metal={6:.68,15:.61,20:.72,25:.78,26:.23,27:.18}.get(mode,.0)
    rough={2:.29,6:.46,8:.39,10:.6,15:.36,19:.13,20:.61,25:.26,26:.42,27:.19}.get(mode,.804)
    output=dict(name=f'gulou_mat_{i:04d}_06',doubleSided=True,
        pbrMetallicRoughness=dict(baseColorFactor=colour.tolist()+[alpha],
                                metallicFactor=metal,roughnessFactor=rough),
        extras=dict(label=name,slot=int(i),finish=mode))
    if mode==8:output['emissiveFactor']=(colour*.53).tolist()
    if mode==19:output['alphaMode']='BLEND'
    return output


def trs(m):
    # Orthogonalise the basis before giving it to strict importers.
    basis=m[:3,:3]
    scale=np.linalg.norm(basis,axis=0)
    q=basis/scale
    if (np.linalg.det(q)<.99999 or np.max(abs(q.T@q-np.eye(3)))>4.e-6
                or np.any(scale<1.e-6)):
        raise ValueError(('Basis',m))
    x=q[:,0]
    z=np.cross(x,q[:,1])
    z/=np.linalg.norm(z)
    y=np.cross(z,x)
    r=m.copy()
    r[:3,:3]=np.stack((x,y,z),axis=1)
    if np.ptp(scale)<1.e-6:
        r[:3,:3]*=scale.mean()
        scale=np.ones(3)
    return r,scale


def geometry(s,fine=True):
    """Refit the shared plants once in prototype space."""
    for i,(p,t,k) in enumerate(s.geo):
        label=s.parts[i]['name']
        if kind(label):
            yield fitted(p,t,k,s.mode,s.rgb,label,i,fine)
        else:yield p,t,k


def pad(data,s=b'\0'):return data+s*(-len(data)%4)


def write_glb(tree,payload,f):
    tree['buffers']=[{'byteLength':len(payload)}]
    head=pad(json_data(tree),b' ')
    rest=-len(payload)%4
    size=len(head)+len(payload)+rest+28
    f.write(struct.pack('<4s4I',b'glTF',2,size,len(head),0x4e4f534a))
    f.write(head)
    f.write(struct.pack('<2I',len(payload)+rest,0x004e4942))
    f.write(payload)
    f.write(bytes(rest))
    return size


def category(name,mesh):
    if name=='gulou_city_06':return 'surroundings'
    if name.startswith('gulou_veg') or kind(mesh):return 'plants'
    if name.startswith('gulou_civic'):return 'memorials'
    if name.startswith('gulou_sports'):return 'sports'
    if 'terrain' in name or 'ground' in name:return 'ground'
    return 'street'


def remap(p,t,slot):
    """Remove exactly degenerate faces, then separate 16-bit primitives by material.

    glTF uses flat face normals in the absence of NORMAL. Request that behaviour
    to preserve hard edges, including shared roof profiles and masonry profiles.
    Each accessor owns only its vertices. Vertex 65535 is reserved by glTF.
    """
    if not np.isfinite(p).all() or t.max()>=len(p):raise ValueError('Source geometry')
    order=slot.argsort(kind='stable')
    groups,offset=np.unique(slot[order],return_index=True)
    stops=np.r_[offset[1:],len(order)]
    for v,start,stop in zip(groups,offset,stops):
        for i in range(start,stop,21845):
            faces=t[order[i:min(stop,i+21845)]]
            a,b,c=p[faces].astype(float).transpose(1,0,2)
            mag=np.cross(b-a,c-a)
            keep=np.einsum('ij,ij->i',mag,mag)>1.e-28
            if not keep.any():continue
            vert,tri=np.unique(faces[keep].ravel(),return_inverse=True)
            if len(vert)>65535:raise ValueError('Index')
            yield int(v),p[vert],tri.reshape(-1).astype('<u2')


class Package:
    def __init__(self,s,standalone=None,geo=None,landmarks=None):
        self.s=s
        self.database=landmarks if landmarks is not None else buildings(s)
        self.selected=standalone
        self.geo=list(geometry(s)) if geo is None else geo
        meta=read(s.src,'metric')['report']
        self.tree=dict(asset=dict(version='2.0',generator='NJU-3D | Gulou 06',copyright=meta['attribution']),
           scene=0,scenes=[dict(name='gulou_campus_06',nodes=[0])],
           nodes=[],materials=[],meshes=[],accessors=[],bufferViews=[])
        self.output=bytearray()
        self.materials={}
        self.meshes={}
        self.limits={}
        self.memo={}
        self.counts=Counter()
        self.report=dict(source='Gulou 06. Survey frame 1',attribution=meta['attribution'],
             units='m',axes='GLB +X east +Y up -Z grid north. Column vectors.',
             frame='EPSG:32650 local ENU. Height is relative to the North Building datum.',
             enu_to_glb=C.tolist(),origin_xy=meta['origin'],
             scope='local building pivot' if standalone else 'campus',
             lod='LOD0 structures. LOD1 fitted botanical crowns. LOD2 urban vegetation.',
             collision='render geometry only, no gameplay collision bodies',
             normals='flat per triangle, calculated by importer',
             materials='embedded linear PBR factors, no external textures',
             dependencies=[],buildings={})

    def add(self,key,value):
        n=len(self.tree[key])
        self.tree[key].append(value)
        return n

    def node(self,name,matrix=None,**options):
        node=dict(name=name,**options)
        if matrix is not None:
            local=C@matrix@C.T
            if not np.allclose(local,np.eye(4),atol=1.e-11):
                node['matrix']=local.T.ravel().tolist()
        return self.add('nodes',node)

    def attach(self,parent,child):
        self.tree['nodes'][parent].setdefault('children',[]).append(child)

    def attribute(self,data,position):
        q=np.ascontiguousarray(data)
        count=len(q)
        self.output.extend(bytes(-len(self.output)%4))
        view=dict(buffer=0,byteOffset=len(self.output),byteLength=q.nbytes,target=34962 if position else 34963)
        self.output.extend(memoryview(q).cast('B'))
        table=dict(bufferView=self.add('bufferViews',view),componentType=5126 if position else 5123,
                   count=count,type='VEC3' if position else 'SCALAR')
        if position:table.update(min=q.min(0).tolist(),max=q.max(0).tolist())
        return self.add('accessors',table)

    def mesh(self,i,scale):
        key=(i,tuple(scale))
        cached=self.meshes.get(key)
        if cached is not None:return cached
        name=self.s.parts[i]['name']
        pts,t,k=self.geo[i]
        p=((pts*scale)@A.T).astype('<f4')
        part=[]
        triangles=0
        for j,positions,faces in remap(p,t,k):
            if j not in self.materials:
                self.materials[j]=self.add('materials',finish(self.s,j))
            part.append(dict(attributes=dict(POSITION=self.attribute(positions,True)),
                        indices=self.attribute(faces,False),material=self.materials[j]))
            triangles+=len(faces)//3
        if not part:
            self.memo[key]=name
            return None
        mode=kind(name)
        lod=2 if mode=='skyline' else int(bool(mode))
        identity=f'gulou_{"veg" if mode else "part"}_{i:04d}_{len(self.meshes):04d}_lod{lod}'
        extras=dict(prototype=i,source=name,lod=lod,baked_scale=scale.tolist())
        index=self.add('meshes',dict(name=identity,primitives=part,extras=extras))
        self.limits[index]=(p.min(0).astype(float),p.max(0).astype(float),triangles)
        self.meshes[key]=index
        self.counts['unique_triangles']+=triangles
        self.counts['degenerate_removed']+=len(t)-triangles
        return index

    def assemble(self):
        groups=defaultdict(list)
        for j,(root,part,i) in enumerate(self.s.objects):
            if self.selected and self.selected!=root:continue
            label=root if root in self.database else category(root,self.s.parts[i]['name'])
            groups[label].append(j)
        if self.selected:
            if self.selected not in groups:raise ValueError('No such building: '+str(self.selected))
        else:
            if self.database.keys()-groups.keys():raise ValueError('Missing buildings')
            root=self.node('gulou_campus_06',extras=dict(units='m',grid='EPSG:32650',
                origin=self.report['origin_xy'],up='+Y',north='-Z',attribution=self.report['attribution']))
        world_bounds=[]
        for label,indices in groups.items():
            bld=label in self.database
            if bld:
                matrix,data,_=self.database[label]
                clean,_=trs(matrix)
                parent=self.node(label,clean if not self.selected else None,extras=data)
            else:
                clean=np.eye(4)
                parent=self.node('gulou_'+label+'_06')
            inverse=np.linalg.inv(clean)
            if not self.selected:self.attach(root,parent)
            box=[]
            ntri=0
            for j in indices:
                name,part,i=self.s.objects[j]
                m=np.eye(4)
                m[:3,:4]=self.s.instances[j]
                local,scale=trs(inverse@m)
                mid=self.mesh(i,scale)
                if mid is None:continue
                node=self.node('gulou_part_%05d_06'%j,local,mesh=mid,extras=dict(
                    draw=j,root=name,object=part))
                self.attach(parent,node)
                self.counts['drawable_nodes']+=1
                lo,hi,n=self.limits[mid]
                ntri+=n
                # These are conservative transformed boxes. Avoid flattening
                # the 10,417 instance hierarchy to find exact extrema.
                scene=C@(local if self.selected else clean@local)@C.T
                for tr,store in [(C@local@C.T,box),(scene,world_bounds)]:
                    centre=tr[:3,:3]@((lo+hi)*.5)+tr[:3,3]
                    half=np.abs(tr[:3,:3])@((hi-lo)*.5)
                    store.extend((centre-half,centre+half))
            self.counts['triangles']+=ntri
            if not box:raise ValueError(('No geometry in group',label))
            if bld:
                self.report['buildings'][label]=dict(**data,local_to_campus_ENU=clean.tolist(),
                    local_to_campus_glb=(C@clean@C.T).tolist(),
                    local_glb_box=[np.min(box,axis=0).tolist(),np.max(box,axis=0).tolist()],
                    parts=len(indices),triangles=ntri)
        self.counts.update(meshes=len(self.meshes),materials=len(self.materials),
                           buildings=len(self.report['buildings']),omitted_meshes=len(self.memo))
        if self.memo:raise ValueError(('Empty prototypes',self.memo))
        self.report['counts']=dict(self.counts)
        self.report['glb_box']=[np.min(world_bounds,axis=0).tolist(),np.max(world_bounds,axis=0).tolist()]
        return self

    def write(self,f):
        size=write_glb(self.tree,self.output,f)
        self.report['bytes']=size
        return self.report


def archive(s,file):
    """One independent GLB per building. World transforms are in index.json."""
    db=buildings(s)
    result={}
    mode=zipfile.ZIP_DEFLATED
    with zipfile.ZipFile(file,'x',mode,compresslevel=3) as z:
        for i,label in enumerate(db):
            filename=label+'.glb'
            package=Package(s,label,s.geo,db).assemble()
            # Buildings have the same evaluated geometry with or without
            # refitting the grove. No vegetation instances are in these groups.
            dst=io.BytesIO()
            record=package.write(dst)
            buf=dst.getbuffer()
            record['sha256']=hashlib.sha256(buf).hexdigest()
            z.writestr(filename,buf)
            result[filename]=record
            if i%20==0:print('Building',i+1,label,record['bytes'],flush=True)
        z.writestr('index.json',json_data(result))
        z.writestr('README.txt',(
            '南京大学鼓楼校区 · 分栋交换件\n\n'
            '每个 GLB 在相应建筑的局部坐标中，可单独导入。index.json 给出回迁到校园的矩阵。\n'
            '矩阵按行存储，列向量左乘。已进入 glTF 坐标系的节点用 local_to_campus_glb。\n'
            '在 Blender 通过标准导入器回到 Z 向上后，用 local_to_campus_ENU。单位米。\n'
            '建筑位置、外观、楼层、内装存在估测。引擎材质为线性基础色及近似 PBR 参数。\n'
            '不含碰撞壳、光照、风动和摄影后期。\n\n'
            '© OpenStreetMap contributors • https://www.openstreetmap.org/copyright • ODbL 1.0\n'
        ).encode('utf8'))
    print('Archive',len(db),file.stat().st_size)


def standalone(s,label):
    for name,(_,b,_) in buildings(s).items():
        if label in (name,b['key'],str(b['way']),b['title']):return name
    raise KeyError(label)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--building')
    group.add_argument('--split',action='store_true')
    a=p.parse_args()
    s=Stage(a.src)
    out=a.out
    out.parent.mkdir(parents=True,exist_ok=True)
    if a.split:
        if out.suffix.lower()!='.zip':raise ValueError('Specify a .zip')
        archive(s,out)
    else:
        if out.suffix.lower()!='.glb':raise ValueError('Specify a .glb')
        if out.exists() or out.with_suffix('.json').exists():raise FileExistsError(out)
        if a.building:
            pkg=Package(s,standalone(s,a.building),s.geo)
        else:pkg=Package(s)
        print('Prepared geometry',flush=True)
        with out.open('xb') as f:report=pkg.assemble().write(f)
        with out.open('rb') as f:report['sha256']=hashlib.file_digest(f,'sha256').hexdigest()
        with out.with_suffix('.json').open('xb') as f:f.write(json_data(report))
        print(out,report['bytes'],report['counts'],flush=True)


if __name__=='__main__':main()
