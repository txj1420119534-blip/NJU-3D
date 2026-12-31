"""Second pass. Determine which object each roof sample reflects."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import subprocess

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from eave_pixels import MESH,CODE,require,read,write,digest,sha256,LIT
from hill_sample import return_coat
from revision import expand

# Extra rows reuse the launch point, direction, object mask and distance
# of reflected() in the unmodified still tool.
BEFORE='''        V R=reflected(p+h.n*.009f,reflect(d,h.n));'''
AFTER='''        V rd=reflect(d,h.n),origin=p+h.n*.009f;
        Hit opaque;
        bool near=hit(origin,rd,opaque,1,955);
        V R=reflected(origin,rd);'''
EXTRA='''old.x,old.y,old.z,rd.x,rd.y,rd.z,
                   near?float(opaque.mat):-1.f,near?opaque.dist:955.f};'''


def build(site,folder,samples,study,include,out):
    original=HERE/'hill_rays.cpp'
    proof=return_coat.tool(study/'panes')
    initial=read(samples/'terms.json')
    require(initial['code']==CODE==digest(original) and initial['mesh']==MESH and
            initial['engine']==proof,'pass one')
    source=original.read_text()
    text=source.replace(BEFORE,AFTER).replace('old.x,old.y,old.z};',EXTRA)
    require(text.count(AFTER)==text.count(EXTRA)==1 and
            text.replace(AFTER,BEFORE).replace(EXTRA,'old.x,old.y,old.z};')==source,'source edits')
    out.mkdir()
    with TemporaryDirectory(dir=out,prefix='sky-') as tmp:
        root=Path(tmp)
        patch=root/'sky.cpp'
        with patch.open('x') as f:f.write(text)
        tool=root/'dots'
        subprocess.run(['g++',*proof['flags'],'-I'+str(include),'-I'+str(study),patch,
                        '-l:libembree4.so.4','-o',tool],check=True)
        expand(site,folder,root/'model')
        run=subprocess.run([tool,root/'model/mesh.bin',samples/'layout.txt',samples/'cameras.txt',
                            *map(str,LIT)],check=True,capture_output=True)
        data=np.frombuffer(run.stdout,dtype='<f4').reshape(-1,24)
        old=np.ascontiguousarray(data[:,:19])
        extra=np.ascontiguousarray(data[:,19:])
        require(sha256(old).hexdigest()==initial['data'] and
                np.array_equal(np.load(samples/'terms.npz')['terms'],old),'probe mismatch')
        require(np.isfinite(extra).all() and np.max(np.abs(np.linalg.norm(extra[:,:3],axis=1)-1))<.00001,
                'invalid reflection')
        report=dict(parent=digest(samples/'terms.json'),source=digest(patch),renderer=digest(tool),
                    program=digest(Path(__file__)),count=len(data),sky=int((extra[:,3]<0).sum()),
                    sha256=sha256(extra).hexdigest())
    with (out/'reflection.npz').open('xb') as f:np.savez_compressed(f,hits=extra)
    require(np.array_equal(np.load(out/'reflection.npz')['hits'],extra),'storage')
    write(out/'report.json',report)
    print('reflection paths',report,flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','folder','samples','study','include','out'):cli.add_argument(k,type=Path)
    build(**vars(cli.parse_args()))
