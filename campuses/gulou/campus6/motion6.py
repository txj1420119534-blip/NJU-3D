"""Exchange two animation layers beside the static Gulou VI GLB.

The cycle plays locally from zero and belongs at edit F0540. Camera motion
is on the complete timeline. Core glTF has no automatic shot switching or
animated camera aperture. A cut list and exact optical samples are included
in extras. The camera-only file contains no background meshes or textures.
"""
from pathlib import Path
import argparse,math,sys,json
import numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parent))
from exchange6 import A,write_glb
from rider6 import load_rig,sha

RATE=24
FRAME=64/27


def read(f):
    return json.loads(f.read_text('utf8'))


def portrait(p,t,paint,corners):
    """Keep the exact studio split at every joint, weld and crease."""
    flat=t.ravel()
    if (corners.shape!=(len(flat),3) or
        not np.all(abs(np.linalg.norm(corners,axis=1)-1)<1.e-5)):raise ValueError('Corner normals')
    # Keep the exact solid dye on each panel. Every glTF index addresses
    # a unique (point, shading normal, colour) tuple.
    tuples=np.column_stack([flat,corners,np.repeat(paint,3,axis=0)]).astype('<f4')
    view=tuples.view('V28').ravel()
    _,first,ind=np.unique(view,return_index=True,return_inverse=True)
    xyz=(p[flat[first]]@A.T).astype('<f4')
    normals=(corners[first]@A.T).astype('<f4')
    colors=tuples[first,4:]
    if not np.array_equal(xyz[ind.ravel()],(p[flat]@A.T).astype('<f4')):raise ValueError('Shape changed')
    if not np.array_equal(normals[ind.ravel()],(corners@A.T).astype('<f4')):raise ValueError('Normals changed')
    if colors.min()<0 or colors.max()>1:raise ValueError('Dye range')
    return xyz,normals,colors,ind.ravel().astype('<u4')


class Layer:
    def __init__(self,name,meta):
        self.offset=bytearray()
        self.motion=dict(name=name,samplers=[],channels=[])
        self.data=dict(asset=dict(version='2.0',generator='NJU-3D / Gulou VI'),
                       scene=0,scenes=[dict(name=name,nodes=[0])],
                       nodes=[dict(name=name,children=[])],animations=[self.motion],
                       accessors=[],bufferViews=[],extras=dict(metres=True,northAxis='-Z',fps=RATE,**meta))
        self.grids={}

    def add(self,n,val):
        seq=self.data.setdefault(n,[])
        seq.append(val)
        return len(seq)-1

    def buffer(self,values,target=None,limits=False):
        a=np.ascontiguousarray(values)
        if not np.isfinite(a).all():raise ValueError('Non-finite key')
        kind={'<u4':5125,'<f4':5126}[a.dtype.str]
        dims=1 if a.ndim==1 else a.shape[1]
        field={1:'SCALAR',3:'VEC3',4:'VEC4'}[dims]
        if not len(a) or len(self.offset)%4:raise ValueError('Alignment')
        view=dict(buffer=0,byteOffset=len(self.offset),byteLength=a.nbytes)
        if target:view['target']=target
        self.offset.extend(a.tobytes())
        body=dict(bufferView=self.add('bufferViews',view),componentType=kind,
                  count=len(a),type=field)
        if limits:
            pts=a.reshape(-1,dims)
            body.update(min=pts.min(axis=0).tolist(),max=pts.max(axis=0).tolist())
        return self.add('accessors',body)

    def animate(self,node,poses,start,hold):
        if not len(poses):raise ValueError('No animation')
        if hold:poses=np.concatenate((poses,poses[-1:]))
        q=Rotation.from_matrix(poses[:,:,:3]).as_quat()
        # glTF stores (x,y,z,w). Keep consecutive quaternions on one hemisphere.
        sign=np.where((q[1:]*q[:-1]).sum(1)<0.,-1.,1.)
        q[1:]*=np.cumprod(sign)[:,None]
        pos=poses[:,:,3].astype('<f4')
        q=q.astype('<f4')
        node.update(translation=pos[0].tolist(),rotation=q[0].tolist())
        k=self.add('nodes',node)
        self.data['nodes'][0]['children'].append(k)
        key=start,len(pos)
        if key not in self.grids:
            seconds=((np.arange(len(pos))+start)/RATE).astype('<f4')
            if not np.all(np.diff(seconds)>0):raise ValueError('Invalid keyframe range')
            self.grids[key]=self.buffer(seconds,limits=True)
        for prop,array in [('translation',pos),('rotation',q)]:
            i=len(self.motion['samplers'])
            self.motion['samplers'].append(dict(input=self.grids[key],output=self.buffer(array),
                                                interpolation='LINEAR'))
            self.motion['channels'].append(dict(sampler=i,target=dict(node=k,path=prop)))

    def save(self,path):
        with path.open('xb') as f:size=write_glb(self.data,self.offset,f)
        if path.stat().st_size!=size:raise ValueError('Truncated GLB')
        print(path.name,size,sha(path),'nodes',len(self.data['nodes'])-1,
              'channels',len(self.motion['channels']),flush=True)


def cycle(rider,cut,dest,studio,lane=False):
    a,v,b,t,colors,poses=load_rig(rider)
    start=a['rollin']+1
    if lane:
        from lane6 import detailed,FIRST
        if not detailed(a,v,b,t,colors,poses) or a['rider']!=cut['rider'] or FIRST!=cut['clock_start']:
            raise ValueError('7-shot edit')
    if (a['track']!=(cut['source'] if lane else cut['hash']) or len(a['parts'])!=(121 if lane else 21)
            or not a.get('portrait_head') or not a.get('grips')):
        raise ValueError('Need the portrait rig and its original edit')
    if str(studio['ride'])!=a['rider']:raise ValueError('Studio normals do not match the portrait')
    first=start-FIRST if lane else start
    kit=Layer('Gulou-Lane-Cyclist' if lane else 'Gulou-06-Cyclist',
              dict(edit=cut['hash'],model=a['rider'],first=first,stop=first+a['stop']-start,
                                     studio=str(studio['blend']),
                                     localStart=0,secondsIntoFilm=first/RATE,
                                     terminalSample='Hold final exposed frame for one period'))
    if lane:kit.data['extras'].update(drive=a['drive'],sourceJ=a['track'])
    kit.add('materials',dict(name='Gulou-06 | Dye',doubleSided=True,
                   pbrMetallicRoughness=dict(baseColorFactor=[1,1,1,1],metallicFactor=0,roughnessFactor=.63)))
    for i,label in enumerate(a['parts']):
        owned=np.flatnonzero(b==i)
        use=b[t[:,0]]==i
        if np.any(np.diff(owned)!=1):raise ValueError('Vertex ownership')
        xyz,n,c,ind=portrait(v[owned],t[use].astype(int)-int(owned[0]),colors[use],studio[label])
        attrs=dict(POSITION=kit.buffer(xyz,34962,True),NORMAL=kit.buffer(n,34962),
                   COLOR_0=kit.buffer(c,34962))
        pr=dict(attributes=attrs,material=0,mode=4,indices=kit.buffer(ind,34963))
        name='rider_'+label
        mesh=kit.add('meshes',dict(name=name,primitives=[pr]))
        src=poses[1:,i].astype(float)
        samples=np.concatenate((A@src[:,:,:3]@A.T,A@src[:,:,3:4]),axis=-1)
        kit.animate(dict(name=name,mesh=mesh),samples,0,True)
    kit.save(dest)


def cameras(cut,rows,dest,lane=False):
    kit=Layer('Gulou-Lane-Cameras' if lane else 'Gulou-06-Cameras',
              dict(edit=cut['hash'],duration=cut['duration'],origin='F0000',
                   filmGateMm=[36.,36./FRAME],aspectRatio=FRAME,
                   projection='yfov holds the first key. For variable lenses apply node extras at 24 fps.',
                   optics=['lens_mm','focus_m','f_number','exposure_EV'],
                   cuts=[]))
    for i,s in enumerate(cut['shots']):
        name='G06_%02d_%s'%(i+1,s['name'])
        lo=s['first'];hi=s['stop']
        c=rows[lo:hi]
        if len(c)!=s['frames'] or np.any(c[:,-1]!=i):raise ValueError('Cut list mismatch')
        yaw,pitch=np.radians(c[:,3:5].T)
        right=np.stack((np.cos(yaw),np.sin(yaw),np.zeros(len(c))),axis=1)
        fwd=np.stack((-np.sin(yaw)*np.cos(pitch),np.cos(yaw)*np.cos(pitch),np.sin(pitch)),axis=1)
        up=np.cross(right,fwd)
        samples=A@np.stack((right,up,-fwd,c[:,:3]),axis=2)
        optics=(c[:,5:9]).tolist()
        yfov=2*math.atan(18/(FRAME*c[0,5]))
        cam=kit.add('cameras',dict(name=name,type='perspective',perspective=dict(
            znear=.032,zfar=4700.,aspectRatio=FRAME,yfov=yfov)))
        kit.animate(dict(name=name,camera=cam,extras=dict(first=lo,stop=hi,opticalSamples=optics)),
                    samples,lo,True)
        kit.data['extras']['cuts'].append(dict(camera=cam,node=cam+1,first=lo,stop=hi,title=s['title']))
    kit.save(dest)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('take',type=Path)
    p.add_argument('portrait',type=Path)
    p.add_argument('normals',type=Path,help='shading6.py readback as npz')
    p.add_argument('dest',type=Path)
    p.add_argument('--lane',action='store_true')
    o=p.parse_args()
    table=o.take/'camera.txt'
    edit=read(o.take/'edit.json')
    test=read(o.take/'sweep.json')
    rows=np.loadtxt(table)
    if o.lane:
        if len(edit['shots'])!=7 or edit['seconds']!=24.:raise ValueError('Lane cut')
        edit['duration']=edit['seconds']
    if (sha(table)!=edit['hash'] or test['poses_sha256']!=edit['hash'] or test['failures']
            or edit['fps']!=RATE or rows.shape!=((576 if o.lane else 5742),16)):raise ValueError('Not a verified edit')
    o.dest.mkdir(parents=True,exist_ok=False)
    prefix='Gulou-Lane-' if o.lane else 'Gulou-06-'
    cameras(edit,rows,o.dest/(prefix+'Cameras.glb'),o.lane)
    with np.load(o.normals,allow_pickle=False) as shading:
        cycle(o.portrait,edit,o.dest/(prefix+'Cyclist.glb'),shading,o.lane)
