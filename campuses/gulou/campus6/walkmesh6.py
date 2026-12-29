"""First-floor occupancy bake and ground-level camera tests for the WebGL file.

Metric, regular grid at 5 cells/m; ray tracing uses the original linked
assembly. Upper floors have guided views, not a second navigation layer.
"""
from pathlib import Path
import argparse,sys,json,hashlib,zlib,subprocess
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from travelling6 import digest


def extract(src,program,dest,rate):
    s=Stage(src)
    ground,=[i for i,m in enumerate(s.parts) if m['name'].startswith('gulou_ground_court_')]
    p=s.geo[ground][0]
    pond,=[i for i,m in enumerate(s.palette) if m['label']=='gulou_mat_site_pond_01']
    mesh,=s.users[ground]
    if not np.array_equal(s.instances[mesh],np.eye(4)[:3]):raise ValueError('Ground frame')
    corner=np.floor(p[:,:2].min(0)).astype(int)
    span=np.ceil(p[:,:2].max(0)).astype(int)-corner
    subprocess.run([str(program.resolve()),str(src/'survey.geo'),str(dest),
        *map(str,(ground,pond,*corner,*(rate*span+1),rate))],check=True)


def verify(path,cut,out):
    with path.open('rb') as fp:
        header=np.fromfile(fp,'<i4',6)
        x,y,w,h,rate,scale=map(int,header)
        floor=np.fromfile(fp,'<i2').reshape(h,w)
    if not 3<=rate<=12 or scale!=200:raise ValueError('Unexpected occupancy scale')
    pose=np.loadtxt(cut/'camera.txt')
    data=json.loads((cut/'edit.json').read_text())
    if data['hash']!=digest(cut/'camera.txt'):raise ValueError('Pose digest')
    def near(a,b):
        i=np.rint((a-x)*rate).astype(int)
        j=np.rint((b-y)*rate).astype(int)
        if i.min()<0 or j.min()<0 or i.max()>=w or j.max()>=h:raise ValueError('Out of bounds')
        return floor[j,i].astype(int)
    tests={}
    for shot in data['shots']:
        if shot['name'] not in ('arch','canopy','avenue','threshold','gate','corridor'):continue
        start=shot['first']
        section=pose[start:shot['stop']]
        f=near(*section[:,:2].T)
        blocked=f==-32768
        a=np.abs(np.diff(f))/scale
        eye=section[~blocked,2]-f[~blocked]/scale
        events=a[(~blocked[:-1])&(~blocked[1:])]
        result=dict(n=len(f),blocked=int(blocked.sum()),
            obstruction=(np.flatnonzero(blocked)+start).tolist()[:16],
            peak_step=round(float(events.max()),3) if len(events) else None,
            eye=[round(float(min(eye)),3),round(float(max(eye)),3)] if len(eye) else None)
        print(shot['name'],result,flush=True)
        tests[shot['name']]=result
    diff=floor.copy()
    diff[:,1:]=floor[:,1:]-floor[:,:-1]
    stream=zlib.compress(header.tobytes()+diff.tobytes(),7)
    decoded=np.frombuffer(zlib.decompress(stream),'<i2',offset=24).reshape(h,w)
    if not np.array_equal(np.cumsum(decoded,axis=1,dtype=np.int16),floor):raise ValueError('Grid encoding')
    with out.open('xb') as f:f.write(stream)
    record=dict(width=w,height=h,origin=[x,y],per_m=rate,steps_per_m=scale,bytes=len(stream),
                free=int(np.count_nonzero(floor!=-32768)),paths=tests,camera=data['hash'],sha256=digest(out))
    with out.with_suffix('.json').open('x') as f:
        json.dump(record,f,indent=2,allow_nan=False)
    print(record['free'],len(stream),record['sha256'])


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for k in ('src','cut','temp','output'):cli.add_argument(k,type=Path)
    cli.add_argument('--ray',type=Path)
    cli.add_argument('--rate',type=int,default=5,choices=range(3,13))
    a=cli.parse_args()
    if a.output.exists() or a.output.with_suffix('.json').exists():raise FileExistsError(a.output)
    if a.ray:
        if a.temp.exists() or a.temp.is_symlink():raise FileExistsError(a.temp)
        extract(a.src,a.ray,a.temp,a.rate)
    verify(a.temp,a.cut,a.output)
