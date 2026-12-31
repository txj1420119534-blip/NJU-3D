"""Measure the western curtain and sloped glazing on a common ray grid."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import subprocess
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hill_sample import prepare,LIT,samples,shot,SHA
from eave_render import tool
from slot_site import verify
from revision import require,digest,read,assemble,write

STUDY='5bc1821ac03c4cc39a163ad93f26387e7cc75469ff6c3984c1542ba4c7e5b176'
SHEETS=[281,282,287,288]


def optics(site,folder,study,include,out):
    verify(site,folder)
    proof=tool(study/'panes')
    require(proof['after']==STUDY,'optics source')
    code=HERE/'slot_rays.cpp'
    out.mkdir()
    with TemporaryDirectory(dir=out) as td:
        tmp=Path(td)
        exe=tmp/'probe'
        subprocess.run(['g++',*proof['flags'],'-I'+str(include),'-I'+str(study),code,
                        '-l:libembree4.so.4','-o',exe],check=True)
        with (tmp/'mesh.bin').open('xb') as stream:
            data,model=assemble(site,folder,stream)
        require(model==read(folder/'assembly.json') and digest(tmp/'mesh.bin')==model['mesh']
                and [data['materials'][j][0] for j in SHEETS]==
                ['eave_silver','eave_recess','slot_smoke','slot_light'],'optics model')
        prepare(tmp,tmp/'layout.txt',data)
        with (tmp/'cameras.txt').open('x') as f:
            for pose in samples():
                c=shot(pose)
                print(*c['eye'],*c['target'],c['lens'],0,0.,0.,c.get('roll',0.),file=f)
        run=subprocess.run([exe,tmp/'mesh.bin',tmp/'layout.txt',tmp/'cameras.txt',
                            *map(str,LIT)],check=True,capture_output=True)
        rows=np.frombuffer(run.stdout,dtype='<f4').reshape(-1,21)
        hist={str(j):int((rows[:,3]==j).sum()) for j in SHEETS}
        print('counts',hist,'min transmitted',float(rows[:,15:18].min()),flush=True)
        require(np.isfinite(rows).all() and np.unique(rows[:,0]).tolist()==list(range(76))
                and np.unique(rows[:,3]).tolist()==SHEETS and rows[:,15:18].min()>-.00005
                and np.max(abs(np.linalg.norm(rows[:,8:11],axis=1)-1.))<.0001,
                'bad term or direction')
        doc=dict(code=digest(code),script=digest(Path(__file__)),engine=proof,tool=digest(exe),
                 poses=SHA,model=model,sun=list(LIT),surfaces=hist,counts=len(rows),
                 samples=sha256(run.stdout).hexdigest(),cameras=digest(tmp/'cameras.txt'))
        require(tool(study/'panes')==proof,'study inputs')
    with (out/'terms.npz').open('xb') as f:np.savez_compressed(f,rays=rows)
    require(np.array_equal(np.load(out/'terms.npz')['rays'],rows),'probe readback')
    write(out/'rays.json',doc)
    print('rays',digest(out/'rays.json'),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','folder','study','include','out'):cli.add_argument(k,type=Path)
    optics(**vars(cli.parse_args()))
