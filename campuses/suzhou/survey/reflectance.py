"""A separate, repeatable still-rendering test for the silver coating.

Keep the motion renderer and all inputs byte-for-byte intact. Use the
material base colour in linear space to attenuate the reflected radiance.
The back of this single exterior surface stays on the clear path.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import subprocess

HERE=Path(__file__).resolve().parent
FILM=HERE.parent/'film'
BASE='ba72b41440b0156537dc77c39339a33afdc063070dcbc3ca0fa4c0bd205ae06e'
PLAIN='R=R*V{.869f,.931f,.974f}+V{.037f,.05f,.057f};'
SILVER='R=R*m.color;'


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def build(folder,include):
    origin=FILM/'preview.cpp'
    source=origin.read_text()
    if digest(origin)!=BASE or source.count(PLAIN)!=1 or SILVER in source:
        raise ValueError('wrong ray tracer')
    version=source.replace(PLAIN,SILVER)
    if version.replace(SILVER,PLAIN)!=source:
        raise ValueError('nonlocal change')
    folder.mkdir()
    unit=folder/'preview.cpp'
    with unit.open('x') as f:f.write(version)
    binary=folder/'silver'
    flags=['-std=c++17','-Wall','-Wextra','-O3','-fno-math-errno','-march=native','-fopenmp']
    subprocess.run(['g++',*flags,'-I'+str(include),unit,'-l:libembree4.so.4','-o',binary],check=True)
    report=dict(before=BASE,after=digest(unit),renderer=digest(binary),
                compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
                flags=flags,script=digest(Path(__file__)))
    if digest(origin)!=BASE or unit.read_text()!=version:
        raise ValueError('changed while compiling')
    with (folder/'build.json').open('x') as f:json.dump(report,f,indent=2)
    print(report,flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('include',type=Path,default=Path('/usr/include'),nargs='?')
    build(**vars(parser.parse_args()))
