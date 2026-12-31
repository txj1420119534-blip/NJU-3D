"""Sample linear reflected and transmitted image terms on the full campus."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys
import subprocess

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hill_views import samples,shot,LIT,digest,require,return_coat,write,SHA
from hill_site import read
from frame import prepare


def build(model,study,include,out):
    out.mkdir()
    proof=return_coat.tool(study/'panes')
    source=HERE/'hill_rays.cpp'
    flags=proof['flags']
    tool=out/'measure'
    subprocess.run(['g++',*flags,'-I'+str(include),'-I'+str(study),source,
                    '-l:libembree4.so.4','-o',tool],check=True)
    print('sample tool',digest(tool),flush=True)
    scene=read(model/'campus.json')
    require(scene['meta']['hill']['poses']==SHA,'revised campus')
    prepare(model,out/'layout.txt',scene)
    with (out/'cameras.txt').open('x') as f:
        for pose in samples():
            c=shot(pose)
            print(*c['eye'],*c['target'],c['lens'],0,0.,0.,c.get('roll',0.),file=f)
    proc=subprocess.run([tool,model/'mesh.bin',out/'layout.txt',out/'cameras.txt',
                         *map(str,LIT)],check=True,capture_output=True)
    a=np.frombuffer(proc.stdout,dtype='<f4').reshape(-1,19)
    require(np.isfinite(a).all() and len(np.unique(a[:,0]))==76,'optical probe rows')
    with (out/'terms.npz').open('xb') as f:np.savez_compressed(f,terms=a)
    doc=dict(count=len(a),code=digest(source),engine=proof,gates=SHA,sun=list(LIT),
             script=digest(Path(__file__)),mesh=digest(model/'mesh.bin'),
             scene=digest(model/'campus.json'),tool=digest(tool),data=sha256(proc.stdout).hexdigest())
    require(np.array_equal(np.load(out/'terms.npz')['terms'],a),'probe readback')
    write(out/'terms.json',doc)
    print('linear terms',doc,flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for name in ('model','study','include','out'):parser.add_argument(name,type=Path)
    build(**vars(parser.parse_args()))
