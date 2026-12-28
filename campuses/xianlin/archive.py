"""Archive a curated Xianlin release. Reject absolute paths and shared cache trees.

Only stage approved materials in the release directory. The tool verifies hashes
while streaming and never deletes the directory, old archives or failed outputs.
The file-type test is not a licence check.
"""
import argparse
from hashlib import sha256
from pathlib import Path,PurePosixPath
from shutil import disk_usage
import zipfile
import json


TYPES = ('.blend','.txt','.md','.html','.csv','.pdf','.json','.png','.jpg','.webp','.mp4','.srt','.vtt')
DIGEST = 'SHA256SUMS.txt'
LIBRARY_FILES = {'DuXia.glb','Library.md','NOTICE.txt','Rooms.html','Floors.pdf',
                 'measurements.json','source.json','readback.json','validator.json','Preview.jpg'}
GATES = {
    'South': {'Stone1','Stone2','Stone3','Stone4','Row','Lip'},
    'West': {'Portal','University','Central'},
}
GEO = {'Xianlin.gpkg','Ground.tif','Xianlin.qgz'}
GIS_FILES = GEO | {'NOTICE.txt','GIS.md','check.json','Preview.png'}
RASTER = {'Campus.tif','Heights.tif'}
ORTHO_FILES = RASTER | {'NOTICE.txt','Ortho.md','Nadir.json','Gaps.json','Inventory.json','View.jpg'}


def update(stream,dst=None):
    h=sha256()
    while block:=stream.read(4<<20):
        h.update(block)
        if dst is not None:
            dst.write(block)
    return h.hexdigest()


def file_hash(source):
    with source.open('rb') as f:
        return update(f)


def validate(name):
    path=PurePosixPath(name)
    if not path.parts or not path.name or name.startswith('/') or path.is_absolute() or '..' in path.parts:
        raise ValueError('Unsafe path '+name)
    if any(k in name for k in (':','\\','\r','\n','\0')) or any(p.startswith('.') for p in path.parts):
        raise ValueError('Invalid character '+name)
    if any(p.lower() in {'refs','reference','private','temp','tmp','__pycache__','build','cache','ref','inbox','frames'} for p in path.parts):
        raise ValueError('Reference, raw or temporary directory in release '+name)
    if path.suffix.lower() not in TYPES and path.name not in (GEO|RASTER) and path.name not in {'DuXia.glb','South.glb','West.glb'}:
        raise ValueError('Unexpected extension '+name)


def inspect_zip(result,folder=None):
    with zipfile.ZipFile(result,'r') as z:
        names=z.namelist()
        roots={PurePosixPath(n).parts[0] for n in names}
        if len(roots)!=1 or len(set(n.casefold() for n in names))!=len(names):
            raise ValueError('Expected exactly one root and no case collisions')
        prefix=next(iter(roots))+'/'
        checks=z.read(prefix+DIGEST).decode().splitlines()
        expected={}
        for row in checks:
            val,name=row.split('  ',1)
            validate(name)
            expected[prefix+name]=val
        if set(names)-{prefix+DIGEST}!=set(expected) or len(checks)!=len(expected):
            raise ValueError('Manifest differs from archive')
        if folder:
            folder.mkdir(exist_ok=False)
        for name in names:
            validate(name)
            if folder:
                dst=folder/name
                dst.parent.mkdir(parents=True,exist_ok=True)
                with dst.open('xb') as out,z.open(name) as src:
                    val=update(src,out)
            else:
                with z.open(name) as src:
                    val=update(src)
            if name!=prefix+DIGEST and val!=expected[name]:
                raise ValueError('SHA-256 mismatch '+name)
    return len(expected)


def verify_library(root,ledger):
    """Do not silently combine a newer asset with obsolete reference planes."""
    if set(ledger)!=LIBRARY_FILES:
        raise ValueError('Unexpected set of Du Xia handoff files '+str(sorted(set(ledger)^LIBRARY_FILES)))
    digest=ledger['DuXia.glb']
    def read(name):
        return json.loads((root/name).read_text('utf-8'))
    report=read('readback.json')
    source=read('source.json')
    diagram=read('measurements.json')
    if not (digest==source['sha256']==report['sha256']==diagram['glb_sha256']):
        raise ValueError('GLB differs from reports or floor plans')
    if not (report['corners']==source['unique']*3
            and 0<source.get('source_corners',0)==report.get('source_corners')<=report['corners']
            and 0<=report.get('source_normal_error',1)<.001 and 0<=report['normal_error']<.001):
        raise ValueError('Require a corner normal comparison against the unsplit Blender library')
    if sorted(f['floor'] for f in diagram['floors'])!=[1,2,3,4,5]:
        raise ValueError('Incomplete library floors')
    if ('"sha256":"'+digest+'"').encode() not in (root/'Rooms.html').read_bytes():
        raise ValueError('Expected the drawing page bound to this GLB')
    validator=read('validator.json')
    if (validator['issues']['numErrors'] or validator['issues']['numWarnings']
        or validator['info']['totalTriangleCount']!=source['unique']
        or validator['info']['materialCount']!=report['binary']['counts']['materials']):
        raise ValueError('Expected a clean Khronos verdict for this asset')
    if validator.get('sha256')!=digest:
        raise ValueError('Attach the SHA-256 of the actual validation input to validator.json')


def verify_gates(root,ledger):
    """Bind the two meshes to their original bake, import and lighting tests."""
    names={'NOTICE.txt','Gates.md'}
    def read(name):
        return json.loads((root/name).read_text('utf-8'))
    for key,plates in GATES.items():
        names.update(key+t for t in ('.glb','.json','-validator.json','-readback.json'))
        directory='Plates/'
        names.add(directory+key+'.json')
        digest=ledger[key+'.glb']
        source=read(key+'.json')
        report=read(key+'-readback.json')
        validator=read(key+'-validator.json')
        evidence=read(directory+key+'.json')
        if not all(file['sha256']==digest for file in (source,report,validator,evidence)):
            raise ValueError('Gate GLB differs from the checked asset')
        binary=report['binary']
        if not (validator['issues']['numErrors']==validator['issues']['numWarnings']==0
                and validator['info']['totalTriangleCount']==source['total']==binary['triangles']
                and validator['info']['materialCount']==len(source['materials'])==binary['materials']
                and binary['texture_hashes']==binary['images']==15):
            raise ValueError('Recheck the gate textures, topology and glTF container')
        rows=report['checked']
        if {'xl_'+k for k in source['source']}!=set(rows) or set(rows)!={
                'xl_'+k for k in source['meshes']}:
            raise ValueError('Mismatch between source and imported components')
        if key=='South':
            face=rows['xl_FourTablets']
            if face['area_min']<=0 or not 0<face['continuous_corners']<=face['corners']:
                raise ValueError('Review the incision unwrap')
        for part,mesh in source['meshes'].items():
            row=rows['xl_'+part]
            if not (row['corners']==3*mesh['faces']==3*source['source'][part]['faces']
                    and 0<=row['normal']<0.001 and 0<=row['analytic']<0.001
                    and 0<=row['assembly_mm']<0.01
                    and 0<=row['uv']<0.00002 and 0<=mesh['normal_max']<0.001):
                raise ValueError('Review gate round trip '+part)
        if set(evidence['shots'])!=plates:
            raise ValueError('Expect all nine gate detail views across both locations')
        for shot,row in evidence['shots'].items():
            path=directory+shot+'.png'
            names.add(path)
            if ledger[path]!=row['sha256']:
                raise ValueError('Stale shot '+path)
    if 'Gates.html' in ledger:
        names.add('Gates.html')
        page=(root/'Gates.html').read_text('utf-8')
        if not all(ledger[key+'.glb'] in page for key in GATES) or 'type="application/octet-stream"' in page:
            raise ValueError('Use the companion page generated for these two gate models')
    if names!=set(ledger):
        raise ValueError('Unexpected gate archive contents '+str(sorted(names^set(ledger))))


def verify_ortho(root,ledger):
    if set(ledger)!=ORTHO_FILES:
        raise ValueError('Expected the model mosaic, profiles, inventory and notices')
    def read(name):
        return json.loads((root/name).read_text('utf-8'))
    survey=read('Nadir.json')
    gaps=read('Gaps.json')
    checks=read('Inventory.json')
    if any(ledger[k]!=survey['sha256'][k] for k in RASTER|{'Gaps.json'}):
        raise ValueError('Ortho files changed since readback')
    if (checks['sha256']['Heights.tif']!=ledger['Heights.tif'] or
        any(checks[k]!=survey[k] for k in ('bounds','ppm','vertical','source'))):
        raise ValueError('Inventory does not cover these readings')
    if not (len(gaps['rows'])==gaps['count']==survey['void_px']):
        raise ValueError('Gap accounting mismatch')
    if not (survey['crs']=='EPSG:32650' and survey['spp']>0 and checks['working_footprints']):
        raise ValueError('Missing orthophoto, footprint data or registration')


def create(root,target,*,gis=False,library=False,ortho=False,gates=False):
    if target.is_relative_to(root):
        raise ValueError('Archive must be outside the input folder')
    if target.exists() or (root/DIGEST).exists():
        raise FileExistsError('Use a new release folder and archive name')
    ledger={}
    files=[]
    size=0
    for p in sorted(root.rglob('*')):
        if p.is_symlink():
            raise ValueError('No symlinks '+str(p))
        if p.is_file():
            name=p.relative_to(root).as_posix()
            validate(name)
            n=p.stat().st_size
            if not n:
                raise ValueError('Empty '+name)
            size+=n
            ledger[name]=file_hash(p)
            files.append(p)
    if len(set(n.casefold() for n in ledger))!=len(ledger):
        raise ValueError('Case collision')
    if ortho:
        verify_ortho(root,ledger)
    elif any(p.name in RASTER for p in files):
        raise ValueError('Use --ortho with a separate orthophoto directory')
    elif gates:
        verify_gates(root,ledger)
    elif library:
        verify_library(root,ledger)
    elif any(p.suffix=='.glb' for p in files):
        raise ValueError('Use --library or --gates for a reviewed GLB set')
    elif gis:
        if set(ledger)!=GIS_FILES:
            raise ValueError('Expected only the reviewed GIS files: '+str(sorted(GIS_FILES)))
    elif any(p.name in GEO for p in files):
        raise ValueError('Use --gis with a separate spatial dataset directory')
    elif not any(p.suffix=='.blend' for p in files) or not any(p.name=='NOTICE.txt' for p in files):
        raise ValueError('Missing scene or attribution')
    if disk_usage(target.parent).free<size*1.012+1.2*(1<<30):
        raise RuntimeError('Insufficient headroom for archive')
    sums=root/DIGEST
    with sums.open('x',encoding='utf8',newline='\n') as fh:
        for n,h in ledger.items():
            fh.write(h+'  '+n+'\n')
    with zipfile.ZipFile(target,'x',allowZip64=True) as z:
        for p in [*files,sums]:
            method=zipfile.ZIP_DEFLATED if p.suffix in ('.html','.txt','.json','.csv','.md','.gpkg') else zipfile.ZIP_STORED
            z.write(p,p.relative_to(root.parent).as_posix(),compress_type=method)
    return size


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    kind=p.add_mutually_exclusive_group()
    kind.add_argument('--library',action='store_true',help='Pack a verified five-storey GLB and its drawings')
    kind.add_argument('--gates',action='store_true',help='Verify both gate GLBs and nine Cycles studies')
    kind.add_argument('--ortho',action='store_true',help='Pack the separate model mosaic and height readings')
    kind.add_argument('--gis',action='store_true',help='Pack just the seven files of the reviewed QGIS dataset')
    p.add_argument('--create',type=Path)
    p.add_argument('--extract',type=Path)
    q=p.parse_args()
    target=q.archive.resolve()
    if (q.gis or q.library or q.ortho or q.gates) and not q.create:
        p.error('--gis, --library, --gates and --ortho require --create')
    if q.create:
        create(q.create.resolve(),target,gis=q.gis,library=q.library,ortho=q.ortho,gates=q.gates)
    n=inspect_zip(target,q.extract)
    print(json.dumps(dict(archive=target.name,files=n,bytes=target.stat().st_size,sha256=file_hash(target))))
