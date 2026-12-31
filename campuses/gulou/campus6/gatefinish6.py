"""Add scale-calibrated PBR maps to a new copy of the corrected gate GLB.

Retain polygon winding, site transform, metres, part IDs and lettering.
Every triangle is compared with its source after packing. No external URI.
"""
import argparse
import copy
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from crosskit6 import read,write,sha

ORIGINAL='123699586ea5ee99c16d601e0c639e605624902dfcff0ce2ef6bbeafb67a4912'
# Input tile, pigment modulation, fraction of native bump, peak factor.
TILES={
    'aggregate':('granular_concrete',.48,.51,1.34),
    'render':('grey_plaster',.53,.62,1.36),
    'tarmac':('asphalt_07',.75,.76,1.48),
    'polish':('grey_plaster',.215,.18,1.14)
}
# Projection and local response of each gate element, not a global remap.
# Map, scale multiplier, desired roughness, metal fraction, relief, soil.
def finish(material):
    label=material['extras']['label']
    if label in ('gulou_mat_gate_red_03','gulou_mat_gate_gold_03'):
        return ('polish',.26,.34,.69 if 'gold' in label else .04,.44,.16)
    if 'brass' in label or 'bronze' in label:return ('polish',.39,.42,.72,.63,.37)
    if label.endswith(('black_01','zinc_01','band_01','blue_01','aluminium_04')):
        return ('polish',.73,.49,.56,.51,.38)
    if label.endswith(('white_01','light_01','cream_01')):
        return ('aggregate',.74,.62,0.,.69,.62)
    if label.endswith(('stone_01','cap_01','joint_03')):
        return ('aggregate',1.,.74,0.,.96,.82)
    if label.endswith('wall_weathered_04'):return ('render',1.,.72,0.,.83,.79)
    if label.endswith('apron_wet_04'):return ('tarmac',1.,.62,0.,.88,.84)
    if label.endswith(('ochre_03','chalk_cross')):return ('tarmac',1.,.52,0.,.46,.41)
    return None


def bytes01(a):
    return np.rint(255*np.clip(a,0,1)).astype('u1')


def encode(a):
    b=io.BytesIO()
    Image.fromarray(a).save(b,'JPEG',subsampling=0,quality=94,optimize=True)
    return b.getvalue()


def scans(folder,entry,r):
    name,amount,bump,gain=TILES[entry]
    spec=r[name]
    if spec['license']!='CC0-1.0' or len(set(spec['metres']))!=1:raise ValueError(name)
    def plane(key,mode):
        info=spec['files'][key]
        p=folder/info['url'].split('/')[-1]
        if p.stat().st_size!=info['bytes'] or sha(p)!=info['sha256']:raise ValueError(p)
        with Image.open(p) as raw:
            if raw.size!=(1024,1024):raise ValueError(raw.size)
            return np.asarray(raw.convert(mode),dtype='f')/255.
    rgb=plane('Diffuse','RGB')
    rgb=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    rel=rgb/rgb.mean(axis=(0,1),dtype=np.float64).astype('f')
    light=rel[:,:,0]*.21+rel[:,:,1]*.72+rel[:,:,2]*.07
    # Modulate the original linear pigment. Keep chroma changes much
    # smaller than the value changes for brass, paint and limestone.
    diffuse=(1-amount)+amount*(.205*rel+.795*light[:,:,None])
    if entry=='render':
        v,u=np.mgrid[:1024,:1024].astype('f')*(np.pi/512)
        runoff=(.3*np.sin(17*u+.5*np.sin(v))+.35*np.sin(9*u+v)+.35*np.sin(4*u-v))**2
        diffuse*=1.059-.16*runoff[:,:,None]-.108*np.cos(v)[:,:,None]**16
        del v,u,runoff
    c=np.clip(diffuse/gain,.015,1.)
    maps=[encode(bytes01(1.055*c**(1/2.4)-.055))]
    del rgb,rel,c,diffuse
    normal=plane('nor_gl','RGB')*2-1
    normal[:,:,:2]*=bump
    normal[:,:,2]=np.maximum(.067,normal[:,:,2])
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    maps.append(encode(bytes01(normal*.5+.5)))
    ao=plane('AO','L')
    rough=plane('Rough','L')
    variation=rough-rough.mean()+.095*(1.-light)
    # Fresnel behaviour is controlled by metallicFactor per material.
    # The packed B channel stays white, including for dielectric finishes.
    # A metal coating fills some of the substrate's micro-pits.
    # Keep its roughness variance lower than bare render.
    rough=np.clip(.78+(.31 if entry=='polish' else .75)*variation,.36,1)
    maps.append(encode(bytes01(np.stack((ao,rough,np.ones_like(ao)),axis=-1))))
    return maps


def block(blob,doc,payload,target=None):
    if len(blob)%4:raise ValueError('Misaligned buffer')
    item=dict(buffer=0,byteOffset=len(blob),byteLength=len(payload))
    if target:item['target']=target
    blob.extend(payload);blob.extend(b'\0'*(-len(payload)%4))
    doc['bufferViews'].append(item)
    return len(doc['bufferViews'])-1


def textures(doc,blob,folder):
    manifest=json.loads((HERE/'patina6.json').read_bytes())
    doc.update(textures=[],images=[],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)])
    inventory={}
    for entry,(key,*_) in TILES.items():
        tiles=[]
        for layer,data in zip(['Albedo','Normal','ORM'],scans(folder,entry,manifest)):
            title='G06_'+entry+'_'+layer
            i=len(doc['images'])
            doc['images'].append(dict(name=title,bufferView=block(blob,doc,data),mimeType='image/jpeg'))
            doc['textures'].append(dict(name=title,sampler=0,source=i))
            tiles.append(i)
        inventory[entry]=(tiles,manifest[key]['metres'][0])
    scales={}
    for i,m in enumerate(doc['materials']):
        config=finish(m)
        if not config:continue
        name,scale,r,metal,n,shade=config
        (color,normal,orm),side=inventory[name]
        p=m['pbrMetallicRoughness']
        rgba=p['baseColorFactor']
        gain=TILES[name][3]
        p['baseColorFactor']=[min(1.,c*gain) for c in rgba[:3]]+[rgba[3]]
        p.update(baseColorTexture=dict(index=color),
                 metallicRoughnessTexture=dict(index=orm),metallicFactor=metal,
                 roughnessFactor=min(1.,r/.78))
        m['normalTexture']=dict(index=normal,scale=n)
        m['occlusionTexture']=dict(index=orm,strength=shade)
        scales[i]=scale*side
        m['extras'].update(gulouSurface=name,metresPerTile=scales[i],originalPigment=rgba)
    return scales


def accessor(doc,data,i):
    spec=doc['accessors'][i]
    view=doc['bufferViews'][spec['bufferView']]
    dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[spec['componentType']]
    cols={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[spec['type']]
    a=np.frombuffer(data,dtype=dtype,offset=view.get('byteOffset',0)+spec.get('byteOffset',0),
                    count=spec['count']*cols)
    if view.get('byteStride') or len(a)*a.itemsize!=view['byteLength']:raise ValueError(view)
    return a.reshape(-1,cols)


def pack(doc,blob,array,what):
    index=what=='INDEX'
    dtype=(('<u2',5123) if int(array.max())<65535 else ('<u4',5125)) if index else ('<f4',5126)
    a=np.ascontiguousarray(array,dtype=dtype[0])
    if not np.isfinite(a).all():raise ValueError(what)
    view=block(blob,doc,a.tobytes(),34963 if index else 34962)
    spec=dict(bufferView=view,componentType=dtype[1],count=len(a),
              type='SCALAR' if index else 'VEC'+str(a.shape[1]))
    if what=='POSITION':
        spec.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
    doc['accessors'].append(spec)
    return len(doc['accessors'])-1


def unit(x):
    length=np.linalg.norm(x,axis=-1,keepdims=True)
    if np.any(length<1e-13):raise ValueError('Degenerate UV chart or triangle')
    return x/length


def matrix(node):
    if 'matrix' in node:return np.array(node['matrix']).reshape(4,4).T
    if 'rotation' in node or 'scale' in node:raise ValueError('Unaccounted node transform')
    out=np.eye(4)
    out[:3,3]=node.get('translation',[0,0,0])
    return out


def planar(local,m,side,gate):
    """Metric planar charts anchored to the same gate pivot. Clip seams
    at corners by splitting normals and texture coordinates per face.
    glTF uses Y up, +Z south and positive image V downward.
    """
    a=m[:3,:3]
    if np.linalg.det(a)<=0:raise ValueError('Reflection in input transform')
    p=(local.astype('d')@a.T+m[:3,3])@gate
    pivot=p[:,0]
    e1=p[:,1]-pivot;e2=p[:,2]-pivot
    n=unit(np.cross(e1,e2))
    # Preserve continuous wall alignment through the stone joints.
    # Opposite sides share a projection, with handedness in tangent.w.
    axis=np.argmax(np.abs(n),axis=-1)
    u=np.array([[0.,0.,1.],[1.,0.,0.],[1.,0.,0.]])[axis]
    v=np.array([[0.,-1.,0.],[0.,0.,1.],[0.,-1.,0.]])[axis]
    uv=np.stack([(p*u[:,None]).sum(axis=-1),(p*v[:,None]).sum(axis=-1)],axis=-1)/side
    q=local.astype('d')
    d1=q[:,1]-q[:,0];d2=q[:,2]-q[:,0]
    g1=uv[:,1]-uv[:,0];g2=uv[:,2]-uv[:,0]
    det=g1[:,0:1]*g2[:,1:]-g2[:,0:1]*g1[:,1:]
    if np.any(abs(det)<1e-14):raise ValueError('Singular local chart')
    N=unit(np.cross(d1,d2))
    T=unit((d1*g2[:,1:]-d2*g1[:,1:])/det)
    sign=np.sign(det)
    tangent=np.concatenate([T,sign],axis=1)
    if np.abs((N*T).sum(axis=1)).max()>1e-5:raise ValueError('Frame orthogonality')
    return dict(TEXCOORD_0=uv.reshape(-1,2),NORMAL=N.repeat(3,axis=0),
                TANGENT=tangent.repeat(3,axis=0))


def primitives(doc):
    for j,m in enumerate(doc['meshes']):
        for p in m['primitives']:yield j,p


def triangles(doc,b,p):
    pos=accessor(doc,b,p['attributes']['POSITION'])
    indices=accessor(doc,b,p['indices']).reshape(-1,3)
    return pos[indices]


def build(src,folder,dest):
    if sha(src)!=ORIGINAL:raise ValueError('Use the verified Gulou-Gate.glb')
    if dest.exists() or dest.with_suffix('.json').exists() or dest.suffix!='.glb':raise ValueError(dest)
    with src.open('rb') as f:
        original,_,size=read(f);raw=f.read()
    doc=copy.deepcopy(original)
    doc.update(buffers=[],bufferViews=[],accessors=[])
    out=bytearray()
    scales=textures(doc,out,folder)
    frames={n['mesh']:matrix(n) for n in doc['nodes'] if 'mesh' in n}
    gate=frames[0][:3,:3]
    if (len(frames)!=len(doc['meshes']) or len(frames)+1!=len(doc['nodes'])
        or np.max(np.abs(gate.T@gate-np.eye(3)))>1e-6):raise ValueError('Unexpected instancing')
    for i,p in primitives(doc):
        if p.get('mode',4)!=4 or set(p['attributes'])!={'POSITION'}:raise ValueError('Input topology')
        attrs=accessor(original,raw,p['attributes']['POSITION'])
        indices=accessor(original,raw,p['indices']).ravel()
        fields={}
        if p['material'] in scales:
            tri=attrs[indices].reshape(-1,3,3)
            fields=planar(tri,frames[i],scales[p['material']],gate)
            attrs=tri.reshape(-1,3)
            indices=np.arange(len(attrs))
        p['attributes']={k:pack(doc,out,v,k) for k,v in dict(POSITION=attrs,**fields).items()}
        p['indices']=pack(doc,out,indices,'INDEX')
    doc['buffers']=[dict(byteLength=len(out))]
    doc['asset']['generator']='NJU-3D | Gulou 06 | Hankou gate PBR'
    doc['asset']['extras']=dict(source=ORIGINAL,textureRegistry=sha(HERE/'patina6.json'),
        licence='Poly Haven CC0 https://polyhaven.com/license',note='Gate coordinate charts. Estimated finishes.')
    with dest.open('xb') as f:write(f,doc,len(out));f.write(out)
    with dest.open('rb') as f:
        saved,_,length=read(f);payload=f.read()
    if (length!=len(payload) or saved['nodes']!=original['nodes']
        or saved['scenes']!=original['scenes']):raise ValueError('Packaging or placement')
    counts=Counter();all_tris=0;observed=set()
    worst=0.
    for (a,p),(b,q) in zip(primitives(original),primitives(saved),strict=True):
        base=triangles(original,raw,p);result=triangles(saved,payload,q)
        if a!=b or p['material']!=q['material'] or not np.array_equal(base,result):
            raise ValueError('Face identity')
        k=p['material'];all_tris+=len(base)
        if k not in scales:continue
        observed.add(k)
        counts[doc['materials'][k]['extras']['gulouSurface']]+=len(base)
        normal,tangent,uv=[accessor(saved,payload,q['attributes'][v]) for v in ('NORMAL','TANGENT','TEXCOORD_0')]
        if (len(normal)!=len(base)*3 or len(uv)!=len(normal) or not np.isin(tangent[:,3],[-1,1]).all()):
            raise ValueError('Missing tangent frames')
        for vec in [normal,tangent[:,:3]]:
            worst=max(worst,float(np.max(np.abs(np.linalg.norm(vec,axis=1)-1))))
        worst=max(worst,float(np.abs((normal*tangent[:,:3]).sum(axis=1)).max()))
    if observed!=set(scales) or worst>5e-6:raise ValueError('Tangent frames')
    pictures={}
    for img in saved['images']:
        v=doc['bufferViews'][img['bufferView']]
        binary=payload[v['byteOffset']:v['byteOffset']+v['byteLength']]
        with Image.open(io.BytesIO(binary)) as pixels:
            pixels.load()
            if pixels.mode!='RGB' or pixels.size!=(1024,1024):raise ValueError('Image payload')
        pictures[img['name']]=hashlib.sha256(binary).hexdigest()
    review=dict(source=ORIGINAL,sha256=sha(dest),bytes=dest.stat().st_size,triangles=all_tris,
                textured=counts.total(),charts=dict(counts),materials=len(scales),
                images=pictures,max_tangent_error=worst)
    with dest.with_suffix('.json').open('x') as f:json.dump(review,f,indent=2,allow_nan=False)
    print(dest.name,all_tris,'unchanged triangles',counts.total(),'textured',worst,'frame error')
    print(review['bytes'],review['sha256'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('source','scans','out'):ap.add_argument(k,type=Path)
    o=ap.parse_args()
    build(o.source,o.scans,o.out)
