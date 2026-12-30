"""Complete history museum, the removable portal and 162-frame camera pair.

Same pivot as the original museum GLB in the 131-building archive. The
building is stationary. Animated cameras use local frames 0–83 and 84–161.
"""
from pathlib import Path
import argparse,sys,json,math
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from exchange6 import A,Package,buildings,pad
from motion6 import FRAME,Layer,read,sha
from develop6 import museum


NAME='gulou_bld_museum_02'


def lighting(kit,file,frame):
    data=np.loadtxt(file)
    local=(data[:,:3]-frame[:3,3])@frame[:3,:3]
    mask=(abs(local[:,0])<26)&(abs(local[:,1])<19)&(local[:,2]>0.)&(local[:,2]<24.)
    rows=np.flatnonzero(mask)
    if len(rows)!=33 or np.any(data[rows,-1]>0):raise ValueError('Museum point sources')
    ext='KHR_lights_punctual'
    kit.data['extensionsUsed']=[ext]
    lights=[]
    kit.data['extensions']={ext:dict(lights=lights)}
    group=dict(name='Museum | Ceiling and reading rooms',children=[])
    kit.data['nodes'][0]['children'].append(kit.add('nodes',group))
    # The cinematic model evaluates fixture occlusion at the luminaire.
    # A zero-size glTF point must clear the bottom of the physical housing.
    # Preserve the surveyed position alongside the emitted point.
    for n in rows:
        row=data[n]
        old=local[n].copy()
        pos=old.copy()
        power=row[3:6].max()
        if abs(old[0])<2.05 and 3.78<old[2]<3.94:pos[2]-=.128
        elif old[2]>8.:pos[2]-=.162
        if power<=0 or row[6]<=0:raise ValueError('Invalid source')
        # Convert the reference Blender watts to candela using the same
        # isotropic photometric convention as the glTF importer.
        radiant=(48. if old[2]<4. and abs(old[0])<2.05 else 29.4)*power
        item='History lamp %03d'%(n+1)
        raw=dict(name=item,type='point',color=(row[3:6]/power).tolist(),
                 intensity=float(683.*radiant/(4*math.pi)),range=float(row[6]))
        node=dict(name=item,translation=(A@pos).tolist(),extensions={ext:dict(light=len(lights))},
                  extras=dict(row=int(n),luminaire=old.tolist(),watts=float(radiant)))
        group['children'].append(kit.add('nodes',node))
        lights.append(raw)
    return dict(count=len(rows),source=sha(file),unit='cd',extension=ext,
                fixture_rows=rows.tolist(),nominal_watts='48 per unit for foyer, 29.4 elsewhere',
                offset_m='-0.128 under eight foyer luminaires, -0.162 on upper floor')


def add_camera(kit,table,shot,frame):
    start=shot['first']
    stop=shot['stop']
    rows=table[start:stop]
    if (len(rows)!=shot['frames'] or np.ptp(rows[:,-1]) or np.ptp(rows[:,5])>.0001
            or int(rows[0,-1]) not in (11,12)):raise ValueError('Fixed-lens door cut')
    az,el=np.deg2rad(rows[:,3:5].T)
    right=np.stack((np.cos(az),np.sin(az),np.zeros(len(rows))),axis=1)
    view=np.stack((-np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)),axis=1)
    up=np.cross(right,view)
    samples=A@frame[:3,:3].T@np.stack((right,up,-view,rows[:,:3]-frame[:3,3]),axis=2)
    name='G06_%02d_%s'%(int(rows[0,-1])+1,shot['name'])
    lens=2*math.atan(18./(FRAME*rows[0,5]))
    camera=kit.add('cameras',dict(name=name,type='perspective',
                 perspective=dict(znear=.032,zfar=4700.,aspectRatio=FRAME,yfov=lens)))
    local=start-1164
    kit.animate(dict(name=name,camera=camera,extras=dict(opticalSamples=rows[:,5:9].tolist(),
                first=start,stop=stop)),samples,local,True)
    return dict(first=local,stop=stop-1164,name=name,shot=shot['name'],node=len(kit.data['nodes'])-1)


def build(o):
    if o.file.suffix!='.glb' or o.file.exists() or o.file.with_suffix('.json').exists():
        raise ValueError('Use a new GLB path')
    a=Stage(o.stage)
    b=Stage(o.layer)
    schedule=read(o.take/'edit.json')
    sweep=read(o.take/'sweep.json')
    seal=museum(o.layer,sha(o.stage/'survey.geo'),sha(o.take/'camera.txt'))
    meta=read(o.layer/'brass.json')
    if (schedule['hash']!=meta['edit'] or sweep['poses_sha256']!=meta['edit'] or sweep['failures']
        or meta['base']!=sweep['geometry_sha256']):raise ValueError('Stage mismatch')
    db=buildings(a)
    base=len(a.geo)
    draw=len(a.objects)
    offset=len(a.palette)
    a.objects=a.objects+[[NAME,n,base+i] for _,n,i in b.objects]
    a.parts=a.parts+b.parts
    a.palette=a.palette+b.palette
    a.instances=np.vstack((a.instances,b.instances))
    a.rgb=np.vstack((a.rgb,b.rgb))
    a.mode=np.r_[a.mode,b.mode]
    meshes=a.geo+[(p,t,m+offset) for p,t,m in b.geo]
    pkg=Package(a,NAME,meshes,db).assemble()
    root=pkg.tree['nodes'][0]
    if root['name']!=NAME:raise ValueError('Pivot')
    extras=[i for i in root['children'] if pkg.tree['nodes'][i]['extras']['draw']>=draw]
    if len(extras)!=meta['objects']:raise ValueError('Front count')
    root['children']=[i for i in root['children'] if i not in extras]
    grp=pkg.node('Museum | VR34',children=extras,extras=dict(layer=seal,source=meta['sources'],
                 readings=meta['text'],estimated=True))
    root['children'].append(grp)
    for i in extras:
        node=pkg.tree['nodes'][i]
        node['name']=node['extras']['object']
    for m in pkg.tree['materials']:
        k=m['extras']['finish']
        if k in (31,32,33):
            values=m['pbrMetallicRoughness']
            values['metallicFactor'],values['roughnessFactor']={31:(.78,.26),32:(.28,.121),33:(0.,.386)}[k]
    frame=np.array(pkg.report['buildings'][NAME]['local_to_campus_ENU'])
    table=np.loadtxt(o.take/'camera.txt')
    kit=Layer('Gulou · 校史馆',dict(local_to_campus_ENU=frame.tolist(),edit=meta['edit'],
                layer=seal,origin='F1164',duration=162/24,frames=162,
                optics=['lens_mm','focus_m','f_number','exposure_EV'],units='m'))
    kit.data['extras'].pop('northAxis')
    kit.data['extras']['axes']='Local museum pivot. Apply local_to_campus_glb from report.'
    kit.data.update(pkg.tree)
    kit.data['scenes'][0]['name']='Gulou · 校史馆'
    kit.offset=bytearray(pad(pkg.output))
    cuts=[add_camera(kit,table,t,frame) for t in schedule['shots'][11:13]]
    if [(t['first'],t['stop']) for t in cuts]!=[(0,84),(84,162)]:raise ValueError('Shot boundaries')
    kit.data['extras']['cuts']=cuts
    if not o.unlit:
        kit.data['extras']['illumination']=lighting(kit,o.stage/'front.light',frame)
        pkg.report['lights']=kit.data['extras']['illumination']
    kit.save(o.file)
    pkg.report.update(file=o.file.name,sha256=sha(o.file),bytes=o.file.stat().st_size,insert=meta,
                      layer=seal,clips=cuts,frames=162,first=1164)
    with o.file.with_suffix('.json').open('x') as f:json.dump(pkg.report,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(pkg.report['counts'])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ['stage','layer','take','file']:cli.add_argument(k,type=Path)
    cli.add_argument('--unlit',action='store_true',help='Control pass without room lights')
    build(cli.parse_args())
