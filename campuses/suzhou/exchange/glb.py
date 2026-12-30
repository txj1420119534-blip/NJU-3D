"""Deterministic glTF 2.0 writer for the shared, already triangulated scene.

Repeated landscaping shares mesh primitives. True parent nodes, object-scale
transforms and the material palette mirror the Blender compiler. No negative
scale or root unit conversion is needed by a standard glTF importer.
"""
from collections import defaultdict
from pathlib import Path
import argparse
import hashlib
import io
import json
from math import sin,cos,floor
import resource
import struct
import sys
import time
from types import SimpleNamespace
from zipfile import ZIP_DEFLATED,ZipFile

import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
sys.path.insert(0,str(HERE))
from geometry import read_model,SURVEY,smooth_surface
from catalog import DEFAULT,local_pose,bundles,save,select
from check import tri,apply
from tiles import PITCH,tile


def jsonout(path,obj):
    with path.open('x') as f:
        json.dump(obj,f,ensure_ascii=False,indent=1,allow_nan=False);f.write('\n')


def axis(v):
    return v[..., [0,2,1]]*np.array([1.,1.,-1.],'<f4')


def linear(hexcol,boost=1.):
    v=[int(hexcol[i:i+2],16)/255 for i in (0,2,4)]
    return [min(1.,boost*(((x+.055)/1.055)**2.4 if x>.04045 else x/12.92)) for x in v]


def norm(v):
    return v/np.maximum(1e-30,np.linalg.norm(v,axis=-1,keepdims=True))


def payload(v,faces,kind,name=''):
    """Stable per-primitive vertex reuse with hard edges and UV seams.

    A dominant orthogonal plane supplies UV0. The tangent follows the inverse UV
    transform on each face. Analytic tangents are explicit, not a normal-map bake.
    """
    pos=v[faces].astype(float)
    N=norm(np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]))
    primary=np.argmax(np.abs(N),axis=-1)
    col=np.where(primary==0,1,0);row=np.where(primary==2,1,2)
    tiled=kind in PITCH
    pitch=np.array(PITCH.get(kind,(1.,1.)))
    # Vertices sharing positions can have different facet normals. Quantise
    # only the dictionary key; output unit normals remain floating point.
    mask=np.empty((len(faces)*3,5),dtype='<i4')
    mask[:,0]=faces.ravel()
    mask[:,1:4]=np.repeat(np.rint(N*32767.).astype('i4'),3,axis=0)
    mask[:,4]=np.repeat(primary,3)
    rounded=smooth_surface(name,kind)
    if rounded:
        smooth=np.zeros_like(v,dtype=float)
        for i in range(3):np.add.at(smooth,faces[:,i],N)
        smooth=norm(smooth)
        mask[:,1:4]=0
    key=mask.view(np.dtype((np.void,mask.shape[1]*4))).ravel()
    _,first,index=np.unique(key,return_index=True,return_inverse=True)
    index=index.astype('<u2' if len(first)<65536 else '<u4')
    selected=first//3
    rows=np.arange(len(first))
    vid=mask[first,0]
    coord=v[vid]
    normal=N[selected]
    if rounded:
        loaded=smooth[vid]
        valid=np.linalg.norm(loaded,axis=1)>.99
        normal[valid]=loaded[valid]
    U=col[selected];V=row[selected]
    uv=np.column_stack((coord[rows,U],-coord[rows,V]))/pitch
    vertex=np.empty((len(coord),12 if tiled else 8),dtype='<f4')
    vertex[:,:3]=axis(coord);vertex[:,3:6]=axis(normal)
    vertex[:,6:8]=uv
    if tiled:
        A=np.eye(3,dtype=float)[U]
        B=-np.eye(3,dtype=float)[V]
        tangent=norm(np.cross(B,normal))
        tangent*=np.where(np.einsum('ij,ij->i',tangent,A)<0,-1.,1.)[:,None]
        bitangent=np.cross(normal,tangent)
        handed=np.where(np.einsum('ij,ij->i',bitangent,B)<0,-1.,1.)
        vertex[:,8:11]=axis(tangent);vertex[:,11]=handed
    if not np.isfinite(vertex).all():raise ValueError('non-finite glTF attributes')
    return vertex,index


class Container:
    def __init__(self,palette,asset,with_textures=True):
        self.buf=io.BytesIO()
        self.materials={}
        self.textures={}
        self.colors=palette
        self.asset=asset
        self.textured=with_textures
        self.count=defaultdict(int)
        self.g={'asset':{'generator':'NJU-3D Suzhou 01 | static assembly','version':'2.0',
            'copyright':'Map data © OpenStreetMap contributors, ODbL 1.0. See NOTICE.txt'},
            'scene':0,'nodes':[],'meshes':[],'materials':[],'accessors':[],'bufferViews':[],
            'extras':{'units':'m','up':'+Y','east':'+X','north':'-Z',
                      'source':'Suzhou 01','notice':(SURVEY/'NOTICE.txt').read_text()}}
        key=asset['id'] if asset else 'suzhou_bld_campus_01'
        properties={'asset_id':key}
        if asset:
            properties.update(local_forward=asset['forward'])
            if 'alternate_of' in asset:
                properties.update(alternate_of=','.join(asset['alternate_of']),
                                  source_block=asset['source_block'],label=asset['title'])
            if asset.get('local_only'):
                properties.update(local_only=True,label=asset['title'])
                for k in ('east','north'):del self.g['extras'][k]
            else:properties.update(campus_xyza=list(asset['anchor']))
        self.root=self.append('nodes',dict(name='root_'+key,extras=properties,children=[]))
        self.g['scenes']=[dict(nodes=[self.root],name=key)]
        self.groups={}

    def append(self,k,v):
        q=self.g.setdefault(k,[]);q.append(v);return len(q)-1

    def view(self,raw,**kw):
        start=self.buf.tell()
        self.buf.write(raw)
        self.buf.write(bytes(-self.buf.tell()%4))
        return self.append('bufferViews',dict(buffer=0,byteOffset=start,byteLength=len(raw),**kw))

    def texture(self,kind):
        if kind not in self.textures:
            base,normal,scale=tile(kind)
            if 'samplers' not in self.g:
                self.g['samplers']=[dict(wrapS=10497,wrapT=10497,minFilter=9987,magFilter=9729)]
            def add(raw,name):
                view=self.view(raw)
                image=self.append('images',dict(name=kind+'_'+name,bufferView=view,mimeType='image/png'))
                return self.append('textures',dict(source=image,sampler=0))
            self.textures[kind]=add(base,'base_srgb'),add(normal,'normal_linear'),scale
        return self.textures[kind]

    def material(self,i):
        i=int(i)
        if i in self.materials:return self.materials[i]
        name,color,r,kind=self.colors[i]
        metal={'metal':.72,'paint':.15,'glass':.54,'water':.23}.get(kind,0)
        tiled=kind in PITCH and self.textured
        m=dict(name='suzhou_mat_'+name+'_01',doubleSided=True,
               extras=dict(kind=kind,metric_repeat=PITCH.get(kind,(1,1))))
        opacity=.245 if kind=='clear' else 1.
        if name=='veilglass':
            opacity,metal=.515,.625
        elif name=='perforated':
            opacity,metal=.5664,.634
        elif name=='silver_frit':
            opacity,metal=.8699,.634
        pbr=dict(baseColorFactor=linear(color,1.13 if tiled else 1.)+[opacity],
                 roughnessFactor=r,metallicFactor=metal)
        if tiled:
            base,normal,strength=self.texture(kind)
            pbr['baseColorTexture']=dict(index=base)
            m['normalTexture']=dict(index=normal,scale=strength)
        m['pbrMetallicRoughness']=pbr
        if kind=='clear':m['alphaMode']='BLEND'
        if kind=='lamp':m['emissiveFactor']=linear(color)
        self.materials[i]=self.append('materials',m)
        return self.materials[i]

    def mesh(self,p,v,f,ma):
        t=tri(f);m=np.r_[ma,ma[f[:,2]!=f[:,3]]]
        primitives=[]
        for num in np.unique(m):
            material=self.material(num)
            kind=self.colors[int(num)][3]
            vertex,index=payload(v,t[m==num],kind,self.colors[int(num)][0])
            self.count['vertices']+=len(vertex)
            self.count['unique_triangles']+=index.size//3
            view=self.view(vertex.tobytes(),target=34962,byteStride=vertex.strides[0])
            def attr(start,k,**kw):
                return self.append('accessors',dict(bufferView=view,byteOffset=start*4,
                    componentType=5126,type='VEC'+str(k),count=len(vertex),**kw))
            xyz=vertex[:,:3]
            attrs=dict(POSITION=attr(0,3,min=xyz.min(0).tolist(),max=xyz.max(0).tolist()),
                       NORMAL=attr(3,3),TEXCOORD_0=attr(6,2))
            if vertex.shape[1]==12:attrs['TANGENT']=attr(8,4)
            ib=self.view(index.tobytes(),target=34963)
            index_id=self.append('accessors',dict(bufferView=ib,componentType=5123 if index.itemsize==2 else 5125,
                                                    count=index.size,type='SCALAR'))
            primitives.append(dict(material=material,attributes=attrs,indices=index_id,mode=4))
        if not primitives:raise ValueError(p['key'])
        self.count['primitives']+=len(primitives)
        return self.append('meshes',dict(name=p['asset_id']+'_lod'+str(p['lod']),primitives=primitives,
                     extras=dict(asset_id=p['asset_id'],label=p['label'],lod=p['lod'])))

    def add(self,p,v,f,m,ins):
        ins=select(self.asset,p,ins)
        key=p['group']
        if self.asset:parent=self.root
        else:
            if key not in self.groups:
                node=self.append('nodes',dict(name='suzhou_'+key,children=[]))
                self.g['nodes'][self.root]['children'].append(node)
                self.groups[key]=node
            parent=self.groups[key]
        ix=self.mesh(p,v,f,m)
        for j,a in enumerate(ins):
            x,y,z,ang,k=local_pose(a,self.asset['anchor'] if self.asset else DEFAULT)
            name=p['asset_id']+(f'_{j+1:04}' if len(ins)>1 else '')
            node=self.append('nodes',dict(name=name,mesh=ix,translation=[x,z,-y],
                rotation=[0.,sin(ang*.5),0.,cos(ang*.5)],scale=[k,k,k],
                extras=dict(asset_id=p['asset_id'],lod=p['lod'],tags=p['tags'],id=j)))
            offset=self.asset['ranges'][p['key']][0] if self.asset and 'ranges' in self.asset else 0
            self.g['nodes'][node]['extras']['source_index']=offset+j
            self.g['nodes'][parent]['children'].append(node)
            self.count['instances']+=1
            self.count['triangles']+=p['triangles']

    def export(self,path):
        self.g['buffers']=[dict(byteLength=self.buf.tell())]
        payload=json.dumps(self.g,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
        payload+=b' '*(-len(payload)%4)
        length=28+len(payload)+self.buf.tell()
        with path.open('xb') as f:
            f.write(struct.pack('<4sIIII',b'glTF',2,length,len(payload),0x4e4f534a))
            f.write(payload)
            f.write(struct.pack('<II',self.buf.tell(),0x004e4942))
            f.write(self.buf.getbuffer())
        if path.stat().st_size!=length:raise RuntimeError('truncated export')
        with path.open('rb') as src:digest=hashlib.file_digest(src,'sha256').hexdigest()
        return dict(name=path.name,sha256=digest,bytes=length,materials=len(self.materials),
                    maps=len(self.textures)*2,meshes=len(self.g['meshes']),**self.count)


def publish(data,read,target,asset=None):
    selected={p['key'] for p in asset['pieces']} if asset else None
    out=Container(data['materials'],asset)
    for p in data['parts']:
        if selected is not None and p['key'] not in selected:continue
        out.add(p,*read(p))
    report=out.export(target)
    expected=asset['triangles'] if asset else data['summary']['triangles']
    if report['triangles']!=expected:raise ValueError('incomplete geometry')
    return report


class Member:
    """Exclusive write, then reopen the actual compressed bytes to check them."""
    def __init__(self,archive,name):
        self.archive=archive
        self.name=name

    def open(self,mode):
        if mode=='rb':return self.archive.open(self.name,'r')
        if mode not in ('x','xb'):raise ValueError(mode)
        if self.name in self.archive.namelist():raise FileExistsError(self.name)
        stream=self.archive.open(self.name,'w')
        return stream if mode=='xb' else io.TextIOWrapper(stream,encoding='utf-8')

    def stat(self):
        return SimpleNamespace(st_size=self.archive.getinfo(self.name).file_size)

    def write_text(self,s):
        with self.open('x') as f:f.write(s)


def delivery(args,data,read,groups,target):
    entries=[]
    if not args.only_individual:
        a=publish(data,read,target('Suzhou.glb'))
        print(a,flush=True);entries.append(a)
    if not args.only_campus:
        save(target('catalog.json'),groups)
        for k,g in groups.items():
            a=publish(data,read,target(g['id']+'.glb'),g)
            print(k,a['bytes'],a['triangles'],flush=True);entries.append(a)
    jsonout(target('manifest.json'),dict(entries=entries,metric_repeat=PITCH,
        texture_space='sRGB base, linear tangent-space normals. Analytic local UV tangents.',
        anchor=('Local historical study, no campus placement. Unit metres.'
                if data['meta'].get('study')=='grove_event' else
                'Blender +X east +Y north +Z up. GLB +X east -Z north +Y up. Unit metres.')))
    target('NOTICE.txt').write_text((SURVEY/'NOTICE.txt').read_text())
    return len(entries)


def main(args):
    started=time.monotonic()
    data,read=read_model(args.model)
    groups=bundles(data,read)
    if args.keys:groups={k:groups[k] for k in args.keys}
    if args.out.suffix.lower()=='.zip':
        args.out.parent.mkdir(exist_ok=True,parents=True)
        with ZipFile(args.out,'x',compression=ZIP_DEFLATED,compresslevel=5) as archive:
            count=delivery(args,data,read,groups,lambda name:Member(archive,name))
    else:
        args.out.mkdir(exist_ok=False,parents=True)
        count=delivery(args,data,read,groups,lambda name:args.out/name)
    print(count,'files, seconds',round(time.monotonic()-started,2),'peak MiB',
          round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path);ap.add_argument('out',type=Path)
    grp=ap.add_mutually_exclusive_group()
    grp.add_argument('--only-individual',action='store_true')
    grp.add_argument('--only-campus',action='store_true')
    ap.add_argument('--keys',nargs='+')
    main(ap.parse_args())
