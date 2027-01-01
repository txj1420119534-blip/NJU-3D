"""Rebuild the Gulou 32-camera scene from surviving, pinned release inputs.

Run under Python 3.11+ from a project checkout with the project's bpy 4.5
environment. No network, cleanup or writes to the input directory. The new
directory retains all intermediate projects and receipts for review.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = ROOT/'docs/evidence/campus-06'
sys.path.insert(0, str(HERE))
import gather6 as gather

PARTS = 'fe11dee6b16287f5f870003bd5a620fd80087bdb2e070c017e7d2d6ca6f0ff84'
STUDIO = 'Gulou-Finishes.blend'
RECEIPT = 'Gulou-Finishes.bindery.json'
BINDER = '199ea6e155fa4a75eb088e7876ee9a9e860300d30192e81a358b765bbe630e65'


def require(file, digest):
    if not file.is_file() or gather.sha(file) != digest:
        raise ValueError('Missing or unexpected input '+str(file))


def stage(source, parts, destination):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    if shutil.disk_usage(destination.parent).free < 1200 * 1024**2:
        raise ValueError('Provide 1200 MiB of free space for the scene and checks')
    index = gather.read(EVIDENCE/gather.RECORD)
    require(parts, PARTS)
    require(source/STUDIO, index['files'][STUDIO]['sha256'])
    require(source/RECEIPT, BINDER)
    require(source/gather.BASE, gather.EXPECTED)
    destination.mkdir(mode=0o700)
    with zipfile.ZipFile(source/gather.BASE) as package:
        for name in sorted(gather.SITE):
            if package.namelist().count(name) != 1:
                raise ValueError('Expected exactly one '+name)
            with package.open(name) as inp, (destination/name).open('xb') as out:
                shutil.copyfileobj(inp, out, 1<<20)
            require(destination/name, index['files'][name]['sha256'])
    for name in (STUDIO, RECEIPT):
        with (source/name).open('rb') as inp, (destination/name).open('xb') as out:
            shutil.copyfileobj(inp, out)
        require(destination/name, BINDER if name == RECEIPT else index['files'][name]['sha256'])
    return index


def build(o):
    def run(script, *args):
        print('Checking', script, *args, flush=True)
        subprocess.run([o.bpy, '-I', HERE/(script+'6.py'), *args], check=True,
                       env={**os.environ, 'PYTHONDONTWRITEBYTECODE':'1'})
    d = o.destination
    old = stage(o.source, o.parts, d)
    def project(name):
        return d/('Gulou-'+name+'.blend')
    run('bindery', d/STUDIO)
    for mode in ('--defer','--certify','--reopen'):
        run('groundedit', project('Grounded'), mode)
    for args in [('--new', o.parts, '--defer'), ('--certify',), ()]:
        run('atelier', project('Atelier'), EVIDENCE/'Surface.json', *args)
    for mode in ('make', 'check', 'reopen'):
        run('porchdesk', mode, project('South-Finish'), *(['--paint'] if mode=='make' else []))
    run('stoneplate', '--save', project('1919'), '--width', '3072', '--samples', '48',
        '--key', '-.504', '-1.065', '1.021', '--sky', '.193', '--sun', '5.908',
        '--ev', '.023', '--angle', '.513')
    run('stoneplate', '--blend', project('1919'))
    for script, name, options in [
        ('corner', 'Corner', ['--make']),
        ('crownpaint', 'Crown', ['--make','--mount']),
        ('corner', 'Reunion', ['--make','--campus',project('Crown')]),
        ('footing', 'Footing', ['--prepare']),
        ('yardmaster', 'Garden', ['--prepare'])
    ]:
        run(script, project(name), *options)
        run(script, project(name))
    record = d/gather.RECORD
    gather.index(d, record)
    current = gather.read(record)
    for key in ('version', 'edition', 'markers', 'objects'):
        if current[key] != old[key]:
            raise ValueError('Changed '+key)
    # New Blender files have their own byte hashes. Compare the scene, too.
    def inspection(folder):
        return json.loads((folder/'Gulou-Garden.garden.json').read_bytes())['inspection']
    a, b = inspection(EVIDENCE), inspection(d)
    for key in ('cameras', 'gate', 'roof', 'turf', 'layers'):
        if a[key] != b[key]:
            raise ValueError('Compare '+key+' to the original before release')
    run('gather', d, '--record', record, '--blender')
    print('Checked 18 files. Use this build’s own manifest:', record)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    absolute = lambda p: Path(p).absolute()
    cli.add_argument('source', type=absolute, help='Directory with base ZIP, Finishes and bindery JSON')
    cli.add_argument('parts', type=absolute, help='H survey.parts.json')
    cli.add_argument('destination', type=absolute, help='New folder below an existing directory')
    cli.add_argument('--bpy', type=absolute, default=ROOT/'.venv-bpy/bin/python')
    build(cli.parse_args())
