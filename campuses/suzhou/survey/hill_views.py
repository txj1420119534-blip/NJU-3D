"""Common gates for the garden above the southern entrance hall.

Leave the original movie cameras untouched. Use independent views of
the ceiling from below to check the cut all the way through the roof.
"""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from crest_views import crest,return_coat,write,digest,require,render_set,LIT,shot
from link_frame import point

GATES=HERE/'hill_poses.json'
SHA='1f3e2b0c3711be443141cb720a9135edf752d21c957d2ed0593dd538e826be96'
CONTROL='8b80e83c239bb096b379f6dd8072dc55553aaa34517de438fc84fda1eca74db7'
INDEX=(22,10,29,35,52,74,16,25,0)
BRIDGE=('LinkDrop','LinkBack','LinkGarden')


def samples():
    require(digest(GATES)==SHA,'garden observations')
    source=crest.read(GATES)
    v=np.asarray(source['pose'])
    require(v.shape==(76,7) and np.isfinite(v).all() and
            (np.diff(v[:,1])>0.).all() and source['dimensions']==[960,540] and
            len(source['keys'])==13 and source['start']==74.2 and source['fps']==25,
            'flight controls')
    return v


def cameras(data):
    v=samples()
    result={f'Lawn{i:02}':shot(v[i]) for i in INDEX}
    result.update({k:data['cameras'][k] for k in BRIDGE})
    for k,eye,target,lens in (
            ('ShaftWest',(-3.52,-99.21,1.563),(-5.05,-105.75,5.46),20.38),
            ('ShaftEast',(-1.02,-108.91,1.569),(1.59,-114.28,4.313),19.42),
            ('ShaftHall',(-5.22,-95.42,1.568),(-2.56,-110.07,5.486),18.45)):
        result[k]=dict(eye=point(*eye),target=point(*target),lens=lens)
    return json.loads(json.dumps(result,allow_nan=False))


def capture(model,folder,renderer,out,spp,take):
    data=crest.read(model/'campus.json')
    sha=digest(model/'mesh.bin')
    scene=digest(model/'campus.json')
    if folder:
        require(sha==CONTROL and renderer==return_coat.tool(take),'control')
    views=cameras(data)
    out.mkdir()
    write(out/'lenses.json',views)
    with TemporaryDirectory(dir=out,prefix='optics-') as temp:
        lens=Path(temp)
        (lens/'mesh.bin').symlink_to((model/'mesh.bin').resolve())
        write(lens/'campus.json',dict(parts=data['parts'],materials=data['materials'],cameras=views))
        require(len(data['parts'])>=1133 and data['summary']['instances']>=48700,'full campus')
        print('model',sha,scene,'cameras',len(views),flush=True)
        photos=render_set(lens,take,out/'views',views,(960,540),spp)
    require(digest(model/'mesh.bin')==sha and digest(model/'campus.json')==scene and
            renderer['renderer']==digest(take),'changed during exposure')
    record=dict(input=sha,scene=scene,tool=renderer,photos=photos,spp=spp,
                gates=SHA,poses=digest(out/'lenses.json'),control=bool(folder),
                script=digest(Path(__file__)),light=list(LIT))
    write(out/'report.json',record)
    require(record==crest.read(out/'report.json'),'review')
    print('rendered',digest(out/'report.json'),flush=True)


def baseline(site,work,tool,out,spp):
    proof=return_coat.tool(tool)
    with TemporaryDirectory(dir=out.parent,prefix='control-') as temp:
        model=Path(temp)/'control'
        crest.expand(site,work,model)
        capture(model,work,proof,out,spp,tool)


if __name__=='__main__':
    cmd=ArgumentParser(description=__doc__)
    for k in ('site','work','tool','out'):cmd.add_argument(k,type=Path)
    cmd.add_argument('--spp',type=int,choices=[4,9,16],default=9)
    baseline(**vars(cmd.parse_args()))
