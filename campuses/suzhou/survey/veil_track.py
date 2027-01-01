"""Inspect the suspended screen in the actual west-field shot, in panel space."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/k) for k in ('campus','film','survey')]
from check import apply
from geometry import read_model
from movie import digest,verify,jsonfile
import stand_frame as frame
import veil

WIDTH,HEIGHT=1920,1080
FIRST,LAST=5113,5208
SIZE=(WIDTH,HEIGHT)
FRAMES=LAST-FIRST+1


def require(ok,msg):
    if not ok:raise ValueError(msg)


def read(path):
    return json.loads(path.read_text())


def panels(data,streams):
    # Use the four vertices of the *outer* panel face, not the bow equation.
    part,=[p for p in data['parts'] if p['key']=='west_veil']
    vertices,faces,material,poses=streams(part)
    names=[m[0] for m in data['materials']]
    solids=vertices.reshape(-1,8,3)
    require(len(poses)==1 and faces.shape==(6*len(solids),4) and
            (material.reshape(-1,6)==material[::6,None]).all() and
            (faces.reshape(-1,24)//8==np.arange(len(solids))[:,None]).all(),'solid layout')
    # Each panel follows two rails (three at the last column) and
    # precedes one pin. Each column starts with a lower and an upper beam.
    idx=0
    ids=[]
    addresses=[]
    for i in range(veil.COLS):
        a=2*i/veil.COLS-1
        b=2*(i+1)/veil.COLS-1
        low=max(veil.edge(a),veil.edge(b))
        idx+=2
        for j in range(veil.ROWS):
            if j+.791<low:continue
            idx+=2+int(i==veil.COLS-1)
            require(names[material[6*idx]]==veil.shade(i,j,(a+b)/2) and
                    names[material[6*(idx+1)]]=='iron','panel followed by pin')
            ids.append(idx)
            addresses.append((i,j))
            idx+=2
    require(idx==len(solids) and len(ids)==data['meta']['west_screen']['panels']==1674,'count')
    points=solids[ids,4:].astype(float)
    normal=np.cross(points[:,1]-points[:,0],points[:,2]-points[:,1])
    require((normal[:,0]>0.).all(),'positive panel area')
    return points,poses[0],np.array(addresses),part


def project(cam,p,size=SIZE):
    eye=np.array(cam['eye'])
    forward=np.array(cam['target'])-eye
    forward/=np.linalg.norm(forward)
    horiz=np.cross(forward,[0,0,1])
    horiz/=np.linalg.norm(horiz)
    up=np.cross(horiz,forward)
    a=cam.get('roll',0.)
    right=horiz*np.cos(a)+up*np.sin(a)
    up=up*np.cos(a)-horiz*np.sin(a)
    relative=p-eye
    depth=relative@forward
    require(depth.min()>0 and not cam.get('ortho'),'projection')
    screen=np.stack((relative@right,-(relative@up)),axis=-1)
    centre=.5*np.array(size)+np.array(cam.get('offset',(0,0)))*size[0]
    return centre+cam['lens']*size[0]/36.*screen/depth[...,None]


def decode(src):
    # Decode native video luma directly. Keep the original limited range.
    args=['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1','-i',src,
          '-filter_threads','1','-vf','extractplanes=y','-fps_mode','passthrough',
          '-pix_fmt','gray','-an','-threads','1','-f','rawvideo','-']
    with subprocess.Popen(args,stdout=subprocess.PIPE) as proc:
        try:
            for i in range(FRAMES):
                raw=proc.stdout.read(WIDTH*HEIGHT)
                require(len(raw)==WIDTH*HEIGHT,'frame length')
                yield np.frombuffer(raw,np.uint8).reshape(HEIGHT,WIDTH)
            require(not proc.stdout.read(1) and not proc.wait(),'decoded frame count')
        finally:
            proc.stdout.close()
            if proc.poll() is None:proc.kill()


def sample(im,xy):
    p=xy-.5
    base=np.floor(p).astype('i4')
    require((base>=0).all() and (base+1<SIZE).all(),'off image')
    x,y=base[...,0],base[...,1]
    dx,dy=(p-base)[...,0],(p-base)[...,1]
    return ((im[y,x]*(1.-dx)+im[y,x+1]*dx)*(1.-dy)
            +(im[y+1,x]*(1.-dx)+im[y+1,x+1]*dx)*dy)


def stats(d,addresses):
    a=np.abs(d)
    k,j=np.unravel_index(a.argmax(),a.shape)
    return dict(mean=float(a.mean()),percentiles=np.percentile(a,[50,90,95,99,99.9]).tolist(),
                peak=float(a[k,j]),frame_pair=[FIRST+int(k),FIRST+int(k)+1],
                panel=addresses[j].tolist(),gt8=int((a>8).sum()),changes=int(a.size))


def trace(site,shot,out):
    src=shot/'shot.mp4'
    run=read(shot/'run.json')
    v=verify(src,FRAMES,*SIZE)
    stored=read(shot/'verified.json')
    require(all(stored[k]==x for k,x in v.items()) and
            run['source_sha256']==digest(site/'campus.json') and
            run['frames']==[str(k) for k in range(FIRST,LAST+1)] and
            run['motion'] and run['spp'] in (4,9),'recorded motion')
    data,streams=read_model(site)
    cameras=data['route'][FIRST-1:LAST]
    expected=np.array([[*c['eye'],*c['target'],c['lens'],0.] for c in cameras])
    require((expected==np.loadtxt(shot/'camera.txt')).all(),'film positions')
    points,pose,addresses,part=panels(data,streams)
    mask=addresses[:,1]>=8 # top ten full rows, above the canopy
    xyz=apply(points[mask],pose)
    cells=addresses[mask]
    require(len(cells)==1020,'complete upper field')
    pts=[]
    centers=xyz.mean(1)
    for x in (-.18,0.,.18):
        for y in (-.18,0.,.18):
            pts.append(centers+x*(xyz[:,1]-xyz[:,0])+y*(xyz[:,3]-xyz[:,0]))
    edge=(xyz[:,1]+xyz[:,2])*.5
    pts=np.array([*pts,edge])
    series=[]
    fixed=[]
    first=None
    raw=sha256()
    for c,im in zip(cameras,decode(src),strict=True):
        raw.update(im)
        coords=project(c,pts)
        if first is None:first=coords
        series.append(sample(im,coords))
        fixed.append(sample(im,first[4]))
    end=coords[4]-first[4]
    series=np.array(series)
    patches=series[:,:9].mean(1)
    measures={k:stats(np.diff(m,axis=0),cells) for k,m in
              (('centre',series[:,4]),('nine',patches),('edge',series[:,-1]),('fixed',fixed))}
    report=dict(shot=v,frames=FRAMES,samples=run['spp'],model=digest(site/'mesh.bin'),
                script=digest(Path(__file__)),scene=run['source_sha256'],luma=raw.hexdigest(),
                field=digest(shot/'camera.txt'),faces=part['faces'],panels=len(points),
                tracked=len(cells),drift=np.percentile(np.linalg.norm(end,axis=1),[0,50,100]).tolist(),
                range=np.percentile(patches.max(0)-patches.min(0),[50,90,95,99,100]).tolist(),
                measures=measures)
    jsonfile(out,report)
    require(read(out)==report,'result')
    print('tracked',report['tracked'],report['drift'],report['range'])
    for k,row in measures.items():print(k,row,flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','shot','out'):cli.add_argument(k,type=Path)
    trace(**vars(cli.parse_args()))
