"""Reassemble a checked Gulou Garden working copy. Requires Python 3.11+.

The destination must be new. Never execute a scene file as Python.
Default use only reads, hashes and reports. Supply --out to make an
independent, editable copy. Supply --blender only under the pinned bpy
environment, after verifying the hashes. Nothing is downloaded.
"""
from pathlib import Path
import argparse
import contextlib
import hashlib
import json
import shutil
import zipfile

BASE='Gulou-06-Blender.zip'
GARDEN='Gulou-Garden.blend'
RECORD='Gulou-Garden.parts.json'
EXTRA={'Gulou-'+k+'.blend' for k in ('Garden','Reunion','Footing','Finishes','Atelier','1919','Crown')}
SITE={k+'.blend' for k in ('campus','context','district','east','hall','museum','north','public','quads','street','west')}
EXPECTED='42f557349e2aee112fd4a38982e5945fd75c46a089e245cedc8afeeefda58c08'


def sha(f):
    with f.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()


def index(folder,record):
    src=json.loads((folder/'Gulou-Garden.garden.json').read_bytes())
    counts=src['inspection']
    if sha(folder/GARDEN)!=src['sha256']:raise ValueError('Unverified master')
    sizes={**counts['links'],GARDEN:src['bytes']}
    if set(sizes)!=EXTRA|SITE:raise ValueError('New library list')
    catalog={}
    for key,n in sorted(sizes.items()):
        path=folder/key
        if path.stat().st_size!=n:raise ValueError('Size '+key)
        catalog[key]=dict(bytes=n,sha256=sha(path),source=BASE if key in SITE else key)
    payload=dict(edition='Gulou VI | 鼓楼 · 砖石与秋草',main=GARDEN,version=counts['version'],
        base_sha256=EXPECTED,objects=counts['objects'],markers={str(v['frame']):k for k,v in counts['cameras'].items()},
        files=catalog,bytes=sum(sizes.values()),extra_bytes=sum(sizes[k] for k in EXTRA),
        license=['© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright',
                 'Poly Haven CC0 · https://polyhaven.com/license'])
    with record.open('x',encoding='utf-8') as f:json.dump(payload,f,indent=2,ensure_ascii=False);f.write('\n')
    print('Manifest',record.name,payload['bytes'],payload['extra_bytes'],sha(record))


def read(record):
    doc=json.loads(record.read_bytes())
    if (doc['main']!=GARDEN or doc['base_sha256']!=EXPECTED or
            set(doc['files'])!=EXTRA|SITE or len(doc['markers'])!=32 or
            sum(row['bytes'] for row in doc['files'].values())!=doc['bytes']):
        raise ValueError('Wrong release index')
    return doc


@contextlib.contextmanager
def reader(folder,unpacked):
    if unpacked:
        yield lambda key:(folder/key).open('rb')
        return
    package=folder/BASE
    if sha(package)!=EXPECTED:raise ValueError('Unexpected base archive')
    with zipfile.ZipFile(package,'r') as z:
        if any(z.namelist().count(k)!=1 for k in SITE):
            raise ValueError('Missing or duplicate library')
        def open_key(key):
            if key in SITE:return z.open(key)
            return (folder/key).open('rb')
        yield open_key


def check(source,record,output=None):
    doc=read(record)
    unpacked=all((source/k).is_file() for k in SITE)
    if output:
        if output.exists():raise FileExistsError(output)
        if shutil.disk_usage(output.parent).free<doc['bytes']+(64<<20):
            raise ValueError('Insufficient space for an independent copy')
    with reader(source,unpacked) as opener:
        # Validate every byte of all inputs before opening an output.
        for key,row in sorted(doc['files'].items()):
            with opener(key) as f:
                h=hashlib.file_digest(f,'sha256').hexdigest()
                if h!=row['sha256']:raise ValueError('Digest mismatch '+key)
        print('Verified',len(doc['files']),'files',doc['bytes'],'bytes',
              'unpacked' if unpacked else 'base archive and loose files',flush=True)
        if output:
            output.mkdir()
            for key,row in sorted(doc['files'].items()):
                path=output/key
                with opener(key) as incoming,path.open('xb') as writer:
                    shutil.copyfileobj(incoming,writer,1<<20)
                if path.stat().st_size!=row['bytes'] or sha(path)!=row['sha256']:
                    raise ValueError('Copy mismatch '+key)
            print('Open',output/GARDEN)
    return doc,output or (source if unpacked else None)


def inspect(folder,doc):
    if not folder:raise ValueError('Use --out before checking an archive with Blender')
    import bpy
    if bpy.app.version_string!=doc['version']:raise ValueError('Blender version')
    bpy.ops.wm.open_mainfile(filepath=str(folder/GARDEN),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if scene.name!=doc['edition'] or len(scene.objects)!=doc['objects']:
        raise ValueError('Active scene')
    if any(t.use_module for t in bpy.data.texts):raise ValueError('Auto-execution')
    links={}
    for lib in bpy.data.libraries:
        name=Path(lib.filepath).name
        real=Path(bpy.path.abspath(lib.filepath,library=lib.parent)).resolve()
        if lib.is_missing or name in links or real!=(folder/name).resolve():
            raise ValueError(('Wrong library',name,real))
        links[name]=real.stat().st_size
    if links!={k:d['bytes'] for k,d in doc['files'].items() if k!=GARDEN}:
        raise ValueError('Library sizes')
    for table in (bpy.data.meshes,bpy.data.objects,bpy.data.collections,bpy.data.materials,bpy.data.images):
        if any(item.is_missing for item in table):raise ValueError('Resource')
    if len(scene.timeline_markers)!=len(doc['markers']):raise ValueError('Camera count')
    for frame,key in doc['markers'].items():
        scene.frame_set(int(frame))
        if scene.camera['gulou_plate']!=key:raise ValueError('Camera '+key)
    print('Relocated',len(links),'libraries',len(scene.objects),'objects',len(scene.timeline_markers),'views')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=lambda s:Path(s).absolute())
    p.add_argument('--record',type=Path)
    p.add_argument('--out',type=lambda s:Path(s).absolute())
    p.add_argument('--index',action='store_true')
    p.add_argument('--blender',action='store_true')
    args=p.parse_args()
    f=Path(__file__).resolve().parent
    record=args.record or f/RECORD
    if not record.exists() and not args.index and not args.record:
        record=f.parents[2]/'docs/evidence/campus-06'/RECORD
    if args.index:
        if args.blender or args.out or not args.record:p.error('Use --index with --record alone')
        index(args.source,record)
    else:
        doc,target=check(args.source,record,args.out)
        if args.blender:inspect(target,doc)
