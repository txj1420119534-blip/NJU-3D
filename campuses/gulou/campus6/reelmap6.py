"""Rehearse the film in a walkable version of the final retakes.

Write a transient survey with the office open for collision tests. Add the
closed photographic insert only in the WebGL and CPU drawing lists. Keep
the old frame numbers, pivots, building IDs and projection binding intact.
"""
import argparse,json,sys,struct,tempfile
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from develop6 import garden,museum,arts,digest
from view6 import read,assemble,catalogue
import miniature6,walkmesh6,reach6


HOME='gulou_bld_osm_156229064_06'
ARCHIVE='gulou_bld_museum_02'
EAST='gulou_bld_east_02'


def join(stage,ref,tag,prefix='Retake | '):
    """Append in the existing coordinate system, with new palette slots."""
    first=len(stage.parts)
    begin=len(stage.objects)
    offset=len(stage.palette)
    stage.parts.extend(dict(p,name=prefix+p['name']) for p in ref.parts)
    stage.geo.extend((p,t,(colour+offset).astype('<u4')) for p,t,colour in ref.geo)
    for _,_,i in ref.objects:
        name=stage.parts[first+i]['name']
        # Only the house belongs to the selectable building footprint.
        # The outer garden and commemorative wall remain separate scenery.
        group=tag
        if tag==HOME and not ref.parts[i]['name'].startswith(('rabe_','51a_','08_')):
            group='gulou_court_06'
        stage.objects.append([group,name,first+i])
    stage.palette.extend(ref.palette)
    stage.mode=np.r_[stage.mode,ref.mode]
    stage.rgb=np.vstack((stage.rgb,ref.rgb))
    stage.ids=np.r_[stage.ids,ref.ids+first]
    stage.instances=np.vstack((stage.instances,ref.instances))
    stage.inv_t=np.vstack((stage.inv_t,ref.inv_t))
    stage.users.extend(ids+begin for ids in ref.users)
    if len(stage.palette)>=2048:raise ValueError('Too many material slots')
    return first


def rooms(stage,path):
    """Carry each display set into the same space without adding collision.

    They should only replace the view at the corresponding film cameras.
    They must not enclose the original rooms during free navigation.
    """
    stage.cutaways={}
    with np.load(path,allow_pickle=False) as data:
        meta=json.loads(data['manifest'].item())
        if (meta['geometry']!=stage.additions['base'] or meta['take']!=stage.additions['track']
                or [(r['key'],r['first'],r['stop']) for r in meta['scenes']]!=
                   [('jia',2700,2790),('wu',2790,2868)]):
            raise ValueError('Camera table changed')
        for info in meta['scenes']:
            k=info['key']
            tag,id,_=stage.objects[info['origin']]
            if id!='gulou_bld_'+k+'_envelope_01':raise ValueError('Room owner')
            mat=info['palette']
            m=np.array(info['pose'])
            slots=len(info['layers'])
            ref=SimpleNamespace(parts=[],objects=[],geo=[],palette=mat,
                     mode=np.array([p['mode'] for p in mat]),
                     rgb=np.array([p['rgb'] for p in mat],'<f4'),
                     ids=np.arange(slots),instances=np.repeat(m[None],slots,axis=0),
                     inv_t=np.repeat(m[None,:,:3],slots,axis=0),
                     users=[np.array([i]) for i in range(slots)])
            for i,layer in enumerate(info['layers']):
                name=layer['label']
                v,t,c=(data[name+ch] for ch in 'VTK')
                if (v.shape!=(layer['vertices'],3) or t.shape!=(layer['faces'],3) or
                        len(c)!=len(t) or c.max()>=len(mat) or t.max()>=len(v)):
                    raise ValueError(name)
                ref.parts.append(dict(name=name,vertices=len(v),faces=len(t),wind=0))
                ref.objects.append([tag,name,i])
                ref.geo.append((v,t,c))
            base=join(stage,ref,tag,'Scene | ')
            stage.cutaways.update({base+j:info['first'] for j in range(slots)})
            stage.additions[k]=info['source']
    stage.additions['windows']=digest(path)


def single_surface(ref):
    """Remove the two front triangles on each inner door for raster display.

    The film traces the text *through* two parallel surfaces. A first-hit
    viewer cannot. Leave the printed foil and lettering at their actual
    depth. Use the back face for the reflection approximation.
    """
    changed=[]
    for i,(v,t,k) in enumerate(ref.geo):
        panes=ref.mode[k]==45
        if not panes.any():continue
        front=panes&(np.abs(v[t,0]+11.8975)<.00001).all(1)
        if (not ref.parts[i]['name'].endswith('inner door') or panes.sum()!=12
                or front.sum()!=2):raise ValueError('Door panes')
        ref.geo[i]=(v,t[~front],k[~front])
        ref.parts[i]['faces']=len(t)-2
        changed.append(i)
    if changed!=[2,5]:raise ValueError('Two closed inner doors required')
    return ref


def write_scene(s,root):
    pos=range(len(s.objects))
    with (root/'survey.geo').open('xb') as f:
        f.write(struct.pack('<2I',len(s.parts),len(s.objects)))
        for key,(v,t,c) in enumerate(s.geo):
            f.write(struct.pack('<3I',len(v),len(t),s.parts[key]['wind']))
            for a in (v,t,c):f.write(memoryview(a).cast('B'))
        for i in pos:
            f.write(struct.pack('<I',s.ids[i]))
            f.write(s.instances[i].astype('<f4').tobytes())
            f.write(s.inv_t[i].astype('<f4').tobytes())
        f.write(struct.pack('<I',len(s.palette)))
        for tint,mode in zip(s.rgb,s.mode):f.write(struct.pack('<3fI',*tint,mode))
    with (root/'survey.parts.json').open('x') as f:
        json.dump(dict(meshes=s.parts,instances=s.objects,materials=s.palette),f,ensure_ascii=False)
    for table in ('metric','rig','district','garden'):
        p=s.src/(table+'.json')
        if not p.is_file():raise FileNotFoundError(p)
        (root/p.name).symlink_to(p.resolve())
    survey=Stage(root)
    if (not np.array_equal(survey.ids,s.ids) or not np.array_equal(survey.instances,s.instances)
            or not np.array_equal(survey.inv_t,s.inv_t) or survey.objects!=s.objects):
        raise ValueError('Transient survey')
    return survey


def setup(o,work):
    stage=Stage(o.src)
    origin=digest(o.src/'survey.geo')
    edit=read(o.cut/'edit.json')
    track=digest(o.cut/'camera.txt')
    sweep=read(o.cut/'sweep.json')
    if (edit['hash']!=track or origin!=sweep['geometry_sha256'] or
            sweep['poses_sha256']!=track or sweep['failures'] or
            [(t['name'],t['first'],t['stop']) for t in edit['shots'][33:35]]
            !=[('east',3234,3336),('inscription',3336,3414)]):
        raise ValueError('Wrong film')
    layer=read(o.house/'courtyard.json')
    bike=read(o.bike/'rider.json')
    if (not layer.get('replacement') or bike['rider']!=digest(o.bike/'rider.bin') or
            len(bike['parts'])!=121 or bike['drive']['links']!=100 or bike['track']!=track):
        raise ValueError('Retakes')
    additions=dict(base=origin,track=track,court=garden(o.house,origin,track),
                   museum=museum(o.brass,origin,track),arts=arts(o.doors,origin,track),
                   bike=bike['rider'])
    ids=layer['replacement']['rows']
    if [i for i,(a,b,k) in enumerate(stage.objects) if a==HOME]!=ids:raise ValueError('House')
    insert=Stage(o.house)
    start=len(stage.objects)
    join(stage,insert,HOME)
    # Replace both old instances in place. This leaves the hall screen
    # index and every other original object number completely unchanged.
    for old,key in zip(ids,('51a_envelope','51a_roof'),strict=True):
        incoming,=[i for i in range(start,len(stage.objects)) if
                   stage.objects[i] and stage.objects[i][0]==HOME and stage.objects[i][1].endswith(key)]
        stage.objects[old]=stage.objects[incoming]
        for arr in (stage.ids,stage.instances,stage.inv_t):arr[old]=arr[incoming]
        stage.objects[incoming]=None
    keep=np.array([x is not None for x in stage.objects])
    stage.objects=[x for x in stage.objects if x is not None]
    for name in ('ids','instances','inv_t'):setattr(stage,name,getattr(stage,name)[keep])
    join(stage,Stage(o.brass),ARCHIVE)
    # Re-read the open edition. The two unreferenced old prototypes do
    # not get a placement in the collision surface or the miniatures.
    active=write_scene(stage,work)
    additions['walkable']=digest(work/'survey.geo')
    active.additions=additions
    current=read(o.doors/'arts.json')['omit']
    if any(active.objects[i][0]!=EAST or len(active.users[active.ids[i]])!=1 for i in current):
        raise ValueError('Shared leaves')
    active.appearances={active.objects[i][2]:'open' for i in current}
    offset=join(active,single_surface(Stage(o.doors)),EAST)
    additions['glass']='single-rear-v1'
    additions['foliage_m']=62
    active.appearances.update({i:'closed' for i in range(offset,len(active.parts))})
    if len(active.appearances)!=12:raise ValueError('Door geometry')
    if o.bays:rooms(active,o.bays)
    print('Ready',len(active.parts),len(active.objects),len(active.palette),additions,flush=True)
    return active


def pack(o):
    root=o.folder
    root.mkdir(exist_ok=True,parents=True)
    mesh=root/'mesh.z'
    nav=root/'floor.z'
    land=root/'landings.json'
    index=root/'sources.json'
    if o.out.exists() or o.out.with_suffix('.json').exists():raise FileExistsError(o.out)
    with tempfile.TemporaryDirectory(prefix='g06-floor-',dir=o.scratch) as loc:
        w=Path(loc)
        active=setup(o,w)
        if o.test:return
        if o.reuse:
            if read(index)!=active.additions:raise ValueError('Changed sources')
        else:
            with index.open('x') as f:json.dump(active.additions,f,indent=2)
            miniature6.scene(w,o.cut,mesh,model=active)
            tmp=w/'grid.bin'
            walkmesh6.extract(w,o.ray,tmp,5)
            walkmesh6.verify(tmp,o.cut,nav)
            reach6.assess(nav,mesh,land,o.check,w)
        meta=catalogue(mesh)
        shots=[m for m in meta['mesh'] if 'door' in m]
        if o.bays and {m['key']:m['bay'] for m in meta['mesh'] if 'bay' in m}!=active.cutaways:
            raise ValueError('Window grouping')
        if (len(shots)!=12 or sum(m['door']=='open' for m in shots)!=4 or
                sum(m['label'].startswith('Retake | ') for m in meta['mesh'])!=69):
            raise ValueError('Insert count')
        view=SimpleNamespace(src=w,cut=o.cut,render=mesh,nav=nav,wind=o.wind,bike=o.bike,
                             out=o.out,landings=land)
        assemble(view,model=active)
        summary={k:read(mesh.with_suffix('.json'))[k] for k in
                 ('triangles','vertices','instances','buildings','mesh')}
        eyes=read(land)
        with o.out.with_suffix('.json').open('x') as f:
            json.dump(dict(file=o.out.name,sha256=digest(o.out),bytes=o.out.stat().st_size,
                edition='moving',sources=active.additions,geometry=summary,closed_range=[3234,3414],
                camera=meta['camera'],placements=eyes['confirmed'],safe=eyes['clear'],
                doors=eyes['rays'],floor=read(nav.with_suffix('.json'))),f,indent=2)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('src','cut','wind','bike','house','brass','doors','folder','out','ray','check'):
        p.add_argument(k,type=Path)
    p.add_argument('--scratch',type=Path)
    p.add_argument('--bays',type=Path,help='two Blender set inserts from roomview6.py')
    p.add_argument('--reuse',action='store_true')
    p.add_argument('--test',action='store_true')
    pack(p.parse_args())
