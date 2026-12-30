"""Capture the complete 4:3 animated lens, measured placement and light cues.

Use camera.txt and the time-varying light values reported at exposure.
Write a camera-only glTF animation and a variable-focus USD camera.
The JSON is also used for an editable Blender take. No film pixels.
"""
import argparse,math,sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from firstlight6 import timing
from motion6 import A,Layer
from northlight6 import STAR,placement,optical
from develop6 import digest,store

SOURCE='https://www.openstreetmap.org/copyright'
LABEL='G06_NorthLawn'
CREDIT='NJU-3D / Gulou VI | Map data © OpenStreetMap contributors, ODbL 1.0 | '+SOURCE


def cues(o):
    doc,t,cue=timing(o.cut)
    report=json.loads((o.roll/'01-northlight.json').read_bytes())
    if (doc['finish']!='drift' or report['source']['inputs']!=dict(**doc['source'],
        camera=doc['hash'],check=digest(o.cut/'edit.json'))):raise ValueError('Not the approved lens')
    images=report['media']
    if digest(o.roll/'01-northlight.mp4')!=images['sha256']:raise ValueError('Exposure')
    # Logging rounds the four gain parameters to four decimals.
    lines=[row.split() for row in (o.roll/report['log']).read_text().splitlines() if row.startswith('Frame ')]
    if (len(lines)!=240 or any((int(r[1]),int(r[3]))!=(j,0) for j,r in enumerate(lines))):
        raise ValueError('Unordered snapshots')
    data=np.array([r[5:] for r in lines],float)
    f=t[:,12]
    def fade(x):
        a=x.clip(0.,1.)
        return a*a*(3.-2.*a)
    az=1.891-.256*f
    el=.285-.526*f
    params=np.stack([-.706+2.064*fade(1.033*f),
        1.475*fade((el+.009)*10.8)*(.667+.333*fade(el*4.73)),
        fade((f-.364)/.129),.043+.957*fade((f-.163)/.48)],axis=1)
    if (data.shape!=(240,4) or not np.isfinite(data).all()
        or np.max(abs(params-data))>.000052 or np.flatnonzero(data[:,2]>=.5)[0]!=cue):
        raise ValueError('The twilight clock and exposure diverge')
    p=doc['source']
    for k,src in [('fixtures',o.lamps),('irradiance',o.rooms)]:
        if digest(src)!=p[k]:raise ValueError(k)
    lamps=np.loadtxt(o.lamps)
    rooms=np.loadtxt(o.rooms)
    x=.98743*lamps[:,0]+.15805*lamps[:,1]
    y=.98743*lamps[:,1]-.15805*lamps[:,0]
    ids=np.flatnonzero((abs(x)<4)&(y>-30)&(y< -26)&(lamps[:,2]>1.7)&(lamps[:,2]<2.5))
    if len(ids)!=6 or lamps.shape!=(397,11) or rooms.shape!=(335,11):raise ValueError('Fixture inventory')
    probe=np.array(placement(t)['star_bounds'])
    if not np.allclose(probe,doc['shots'][0]['star_bounds'],atol=.000001):raise ValueError('Star framing')
    shape=np.stack([np.stack([right,top,-front,eye],axis=1)
                    for eye,right,front,top in map(optical,t)])
    return dict(title=doc['title'],camera=doc['hash'],credit=CREDIT,aspect=[4,3],fps=24,
        first=0,frames=240,film_gate_mm=[36.,27.],columns=['x','y','z','yaw_deg','pitch_deg',
        'lens_mm','focus_m','f_stop','ev','balance','saturation','clock_s','phase','wet','fill','cut'],
        poses=t.tolist(),star=STAR.tolist(),star_uv=probe.tolist(),
        at_half=cue,source=p,lamps=lamps.tolist(),rooms=rooms.tolist(),globes=ids.tolist(),
        light_fields=['hour','sun','lamps','windows','azimuth_rad','elevation_rad'],
        light=np.column_stack([data,az,el]).tolist()),shape


def gltf(state,shape,out):
    n=state['frames']
    lens=np.asarray(state['poses'])[:,5:9]
    layer=Layer('Gulou-North-Camera',dict(edit=state['camera'],duration=10.,origin='F0000',
        filmGateMm=[36.,27.],aspectRatio=4./3.,credit=state['credit'],
        optics=['lens_mm','focus_m','f_number','exposure_EV'],
        projection='Core glTF fixes the opening yfov. Use the node opticalSamples at 24 Hz for zoom and focus.',
        cuts=[dict(camera=0,node=1,first=0,stop=n,title=state['title'])]))
    cam=layer.add('cameras',dict(name=LABEL,type='perspective',perspective=dict(
        znear=.037,zfar=4300.,aspectRatio=4./3.,yfov=2*math.atan(13.5/lens[0,0]))))
    layer.animate(dict(name=LABEL,camera=cam,extras=dict(first=0,stop=n,opticalSamples=lens.tolist())),
                  A@shape,0,True)
    layer.save(out)


def usd(state,shape,out):
    # USD cameras use tenths of the declared length unit for lens and
    # filmback. 1 authored unit = 1 m. 1 optical unit = 100 mm.
    def matrix(p):
        m=np.vstack([p,(0.,0.,0.,1.)]).T
        return '('+', '.join('('+', '.join(format(x,'.15g') for x in v)+')' for v in m)+')'
    t=np.array(state['poses'])
    def sampled(attr,items):
        return '    '+attr+'.timeSamples = {\n'+''.join(f'        {j}: {v},\n'
            for j,v in enumerate(items,1))+'    }\n'
    head=f'''#usda 1.0
(
    defaultPrim = "{LABEL}"
    upAxis = "Z"
    startTimeCode = 1
    endTimeCode = 240
    framesPerSecond = 24
    timeCodesPerSecond = 24
    metersPerUnit = 1
)

def Camera "{LABEL}" (
    doc = "{CREDIT}"
)
{{
    custom string gulou:lensDigest = "{state['camera']}"
    uniform token projection = "perspective"
    float horizontalAperture = 0.36
    float verticalAperture = 0.27
    float2 clippingRange = (0.037, 4300)
    float fStop = 5.6
    float focalLength = {t[0,5]/100:.12g}
    float focusDistance = {t[0,6]:.12g}
    matrix4d xformOp:transform = {matrix(shape[0])}
    uniform token[] xformOpOrder = ["xformOp:transform"]
'''
    head+=sampled('matrix4d xformOp:transform',map(matrix,shape))
    head+=sampled('float focalLength',[format(v/100.,'.12g') for v in t[:,5]])
    head+=sampled('float focusDistance',[format(v,'.12g') for v in t[:,6]])
    with out.open('x',encoding='utf-8') as f:f.write(head+'}\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['cut','roll','lamps','rooms','output']:p.add_argument(k,type=Path)
    o=p.parse_args()
    state,matrices=cues(o)
    o.output.mkdir(parents=True)
    path=o.output/'Gulou-North-Camera'
    gltf(state,matrices,path.with_suffix('.glb'))
    usd(state,matrices,path.with_suffix('.usda'))
    state['files']={e:digest(path.with_suffix('.'+e)) for e in ['glb','usda']}
    store(path.with_suffix('.json'),state)
    print('Projection',state['star_uv'],'cue',state['at_half'])
    print(state['files'])
