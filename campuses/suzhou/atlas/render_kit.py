"""Compact Cycles study kit. Reuse the *unmodified* main Blender file.

The V1 reader only executes local, checked-in code. Contents of a candidate
archive must match the exact expected files, including code and instructions,
before the readback exercise can begin.
"""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from trimcheck import source, require, read

ROOT='Suzhou-Cycles/'


def digest(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def write(path,doc):
    with path.open('x',encoding='utf-8') as f:
        json.dump(doc,f,ensure_ascii=False,allow_nan=False,indent=1)
        f.write('\n')


def inventory(home,patch):
    doc=read(patch)
    model=home/'blend/Suzhou.blend'
    require(doc['model']==digest(home/'site/mesh.bin') and
            doc['scene']==digest(home/'site/campus.json') and
            doc['project']==digest(model) and
            doc['version']=='SZ01-Cycles-caps/1','wrong assembly')
    require(doc['underside']['materials']==dict(cloud=2,pearl=9,alum=6)
            and doc['underside']['slab_face']==6922 and
            doc['underside']['soffit_m']==5.074,'check underside input')
    payload={
        'caps.json':patch.read_bytes(),
        'cap_study.py':(HERE/'cap_study.py').read_bytes(),
        'NOTICE.txt':(HERE.parent/'survey/NOTICE.txt').read_bytes(),
        'README.md':(HERE/'render_kit.md').read_bytes(),
        'SOURCE.sha256':(doc['project']+'  Suzhou.blend\n').encode()
    }
    checks=[sha256(b).hexdigest()+'  '+name+'\n' for name,b in sorted(payload.items())]
    payload['SHA256SUMS']=''.join(checks).encode()
    return payload


def pack(target,files):
    with ZipFile(target,'x') as z:
        for name,data in sorted(files.items()):
            info=ZipInfo(ROOT+name,date_time=(2026,12,31,0,0,0))
            info.compress_type=ZIP_DEFLATED
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data)


def verify(target,files):
    with ZipFile(target,'r') as z:
        require(z.namelist()==[ROOT+k for k in sorted(files)] and not z.comment,'kit members')
        for key,raw in files.items():
            info=z.getinfo(ROOT+key)
            require(info.file_size==len(raw) and not info.comment and
                    info.external_attr==0o100644<<16 and z.read(info)==raw, key)
    return dict(archive=digest(target),bytes=target.stat().st_size,
                files={k:sha256(v).hexdigest() for k,v in files.items()})


def exercise(home,patch,target,files,py,out):
    # Verify a temporary reconstruction. The delivered master, kit and
    # readback records are kept. There is no unique content in the scratch file.
    proof=verify(target,files)
    # Retain the venv entry point even when it is a symlink to CPython.
    py=py.absolute()
    original=(home/'blend/Suzhou.blend').resolve()
    out.mkdir()
    with TemporaryDirectory(dir=out) as d:
        folder=Path(d).resolve()
        for key,data in files.items():
            with (folder/key).open('xb') as f:
                f.write(data)
        result=folder/'Suzhou-Cycles.blend'
        report=folder/'study.json'
        # Use the repository program, not code from the supplied archive.
        cmd=[py,'-I','-B','-u',HERE/'cap_study.py',original,folder/'caps.json',result,report]
        with (out/'read.log').open('xb') as log:
            call=subprocess.run(cmd,cwd=folder,stdout=log,stderr=subprocess.STDOUT)
        require(call.returncode==0,('Blender verification',call.returncode))
        study=source(home,folder,folder/'caps.json')
        require(study['patch']==digest(patch) and digest(original)==study['source']
                and verify(target,files)==proof,'source changed')
        write(out/'study.json',study)
        proof.update(source=study['source'],patch=study['patch'],model=study['model'],
                     scene=study['scene'],blender=study['blender'],reopened=study['reopened'],
                     reconstructed=study['project'],reconstructed_bytes=result.stat().st_size,
                     report=digest(out/'study.json'),cameras=list(study['cameras']))
        write(out/'verified.json',proof)
    return proof


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ('home','patch','archive'):
        cli.add_argument(k,type=Path)
    group=cli.add_mutually_exclusive_group()
    group.add_argument('--check',action='store_true')
    group.add_argument('--exercise',type=Path)
    cli.add_argument('--bpy',type=Path,default=Path('.venv-bpy/bin/python'))
    a=cli.parse_args()
    files=inventory(a.home,a.patch)
    if a.exercise:
        proof=exercise(a.home,a.patch,a.archive,files,a.bpy,a.exercise)
    else:
        if not a.check:
            pack(a.archive,files)
        proof=verify(a.archive,files)
    print(json.dumps(proof,ensure_ascii=False))
