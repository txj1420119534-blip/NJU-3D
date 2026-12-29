"""Self-contained GLB of the corrected house, court and 90-frame film camera.

Origin at the entrance on grade. Place next to (or replace) the earlier Rabe
asset in a separate copy of the campus. No existing GLB is read or modified.
"""
import argparse,json,math,struct,sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from exchange6 import A,finish,remap,trs
from motion6 import Layer,FRAME,read,sha
from lawnfit6 import BASIS
from develop6 import garden


def pivot(o):
    meta=read(o.layer/'courtyard.json')
    check=read(o.take/'sweep.json')
    track=sha(o.take/'camera.txt')
    layer_id=garden(o.layer,check['geometry_sha256'],track)
    new=meta['replacement']
    if not new or track!=check['poses_sha256'] or check['failures']:
        raise ValueError('Missing survey-house or camera verification')
    return meta,layer_id,BASIS.T@np.r_[new['porch'][:2],new['runner'][2]]


def camera(o,kit,offset):
    t=np.loadtxt(o.take/'camera.txt',skiprows=1920,max_rows=90)
    if (len(t)!=90 or not np.all(t[:,-1]==19) or np.ptp(t[:,5])>.00001):
        raise ValueError('Expect a fixed-lens Rabe take')
    a,b=np.deg2rad(t[:,3:5].T)
    u=np.stack([np.cos(a),np.sin(a),a*0],axis=1)
    forward=np.stack([-np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)],axis=1)
    eye=t[:,:3]-offset
    samples=A@np.stack([u,np.cross(u,forward),-forward,eye],axis=2)
    lens=2*math.atan(18./(FRAME*t[0,5]))
    index=kit.add('cameras',dict(name='G06_20_rabe',type='perspective',
                    perspective=dict(znear=.032,zfar=4700.,aspectRatio=FRAME,yfov=lens)))
    kit.animate(dict(name='G06_20_rabe',camera=index,extras=dict(
        first=1920,stop=2010,optics=t[:,5:9].tolist())),samples,0,True)
    return samples


def build(o):
    stage=Stage(o.layer)
    meta,layer_id,offset=pivot(o)
    h=meta['replacement']
    kit=Layer('Gulou · 拉贝旧居',dict(way=156229064,local_origin_enu=offset.tolist(),
              campus_translation_glb=(A@offset).tolist(),layer=layer_id,units='m',
              evidence=h['sources'],design='Interpretation. Gate limits, exhibits and interiors are estimates.',
              optics=['lens_mm','focus_m','f_number','exposure_EV'],origin='F1920',duration=3.75))
    kit.data['asset']['copyright']='© OpenStreetMap contributors · ODbL 1.0 · NJU-3D'
    samples=camera(o,kit,offset)
    mats={};centres=[];used=0
    for i,(v,t,m) in enumerate(stage.geo):
        centre=(v.min(0).astype(float)+v.max(0))*.5
        centres.append(centre)
        pts=np.ascontiguousarray((v-centre)@A.T,dtype='<f4')
        primitives=[]
        for j,p,ids in remap(pts,t,m):
            if j not in mats:
                mat=finish(stage,j)
                if stage.mode[j]==2:
                    mat['pbrMetallicRoughness']['baseColorFactor'][-1]=.52
                    mat['alphaMode']='BLEND'
                mats[j]=kit.add('materials',mat)
            primitives.append(dict(attributes=dict(POSITION=kit.buffer(p,34962,True)),
                material=mats[j],indices=kit.buffer(ids.astype('<u4'),34963)))
            used+=len(ids)//3
        if kit.add('meshes',dict(name=stage.parts[i]['name'],primitives=primitives))!=i:
            raise ValueError('Mesh order')
    if used!=meta['triangles']:raise ValueError('Source triangle omitted')
    groups={};refs=[]
    def named_group(title):
        if title not in groups:
            groups[title]=kit.add('nodes',dict(name=title,children=[]))
            kit.data['nodes'][0]['children'].append(groups[title])
        return groups[title]
    for i,((label,mesh,k),raw) in enumerate(zip(stage.objects,stage.instances)):
        category=('House · 51a' if label in h['objects'] else
                  'Vegetation' if 'plane_' in label or 'ground_' in label or 'spray_' in label else
                  'Exhibits' if 'memorial' in label or 'marker' in label else
                  'East lodge' if 'lodge' in label or 'gateway' in label else 'Courtyard')
        base=named_group(category)
        m=np.eye(4)
        m[:3,:]=raw
        m[:3,3]+=m[:3,:3]@centres[k]-offset
        clean,scale=trs(m)
        b=clean[:3,:3]
        scale=scale*np.linalg.norm(b,axis=0)
        rot=A@(b/np.linalg.norm(b,axis=0))@A.T
        q=Rotation.from_matrix(rot).as_quat()
        params=dict(translation=(A@m[:3,3]).tolist(),rotation=q.tolist(),scale=scale[[0,2,1]].tolist())
        n=kit.add('nodes',dict(name=label,mesh=int(k),extras=dict(instance=i),**params))
        kit.data['nodes'][base]['children'].append(n)
        refs.append(n)
    kit.save(o.out)
    return inspect(o,stage,samples,refs,offset,np.asarray(centres),meta)


def inspect(o,stage,samples,refs,offset,centres,meta):
    binary=o.out.read_bytes()
    tag,v,n,head,kind=struct.unpack_from('<4s4I',binary)
    doc=json.loads(binary[20:20+head])
    if (tag!=b'glTF' or v!=2 or len(binary)!=n or kind!=0x4e4f534a or
        len(doc['meshes'])!=meta['forms'] or len(refs)!=meta['objects'] or
        len(doc['animations'][0]['channels'])!=2 or len(doc['cameras'])!=1):raise ValueError('GLB')
    def fetch(idx):
        a=doc['accessors'][idx]
        part=doc['bufferViews'][a['bufferView']]
        p=28+head+part['byteOffset']
        dtype={5125:'<u4',5126:'<f4'}[a['componentType']]
        return np.frombuffer(binary,dtype,part['byteLength']//4,p).reshape(a['count'],-1)
    inputs=doc['animations'][0]['samplers']
    ticks=fetch(inputs[0]['input'])[:,0]
    pos=fetch(inputs[0]['output']);q=fetch(inputs[1]['output'])
    if (not np.allclose(ticks,np.arange(91)/24,atol=1.e-6) or
            not np.allclose(pos[-1],pos[-2]) or not np.allclose(q[-1],q[-2]) or
            not np.allclose(pos[:-1],samples[:,:,3],atol=1.e-6) or
            not np.allclose(Rotation.from_quat(q[:-1]).as_matrix(),samples[:,:,:3],atol=1.e-6)):
        raise ValueError('Animation keys')
    errors=[];faces=0
    for i,n in enumerate(refs):
        ob=doc['nodes'][n]
        j=ob['mesh']
        if ob['name']!=stage.objects[i][0] or j!=stage.ids[i]:raise ValueError('Mesh link')
        b=A.T@Rotation.from_quat(ob['rotation']).as_matrix()@np.diag(ob['scale'])@A
        t=A.T@np.array(ob['translation'])+offset-b@centres[j]
        m=np.column_stack([b,t])
        errors.append(np.max(abs((m-stage.instances[i])[:,:3])))
        errors.append(np.linalg.norm(m@np.r_[centres[j],1]-stage.instances[i]@np.r_[centres[j],1]))
    for i,mesh in enumerate(doc['meshes']):
        for prim in mesh['primitives']:
            v=fetch(prim['attributes']['POSITION'])
            t=fetch(prim['indices']).ravel()
            if len(t)%3 or t.max()>=len(v) or not np.all(np.isfinite(v)):raise ValueError(i)
            faces+=len(t)//3
    if faces!=meta['triangles'] or max(errors)>5.e-6:raise ValueError('Layout')
    return dict(file=o.out.name,bytes=len(binary),sha256=sha(o.out),frames=90,keys=91,
                instances=len(refs),unique_faces=faces,forms=len(doc['meshes']),drawn=meta['drawn'],
                max_transform_error=float(max(errors)),offset_enu=offset.tolist(),origin_glb=(A@offset).tolist())


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('layer','take','out'):p.add_argument(k,type=Path)
    o=p.parse_args()
    if o.out.suffix!='.glb' or o.out.with_suffix('.json').exists():raise ValueError('New GLB filename')
    record=build(o)
    with o.out.with_suffix('.json').open('x') as f:json.dump(record,f,indent=2,allow_nan=False)
    print(record)
