"""Revisit two sampled views of the lowest shoot. Inspect the western detour too."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'film')]
from leaf_site import MODEL,SCENE,expand,digest,require,write
from frame import run

CONTROL='8ca8fd45e45fb7b6526e18a7313ecab9f8b6c61b2c77d23c62747186300d40cf'
GRAPH='76b2cd94ff5955548c87bb230f914b4945ec5ebfa334cae26aac0a2002e74a65'


def read(f):
    return json.loads(f.read_bytes())


def shots(prior,detour):
    pairs=read(prior/'pairs.json')
    log=read(prior/'real'/'record.json')
    proof=read(detour/'verify.json')
    graph=detour/'pathways.json'
    require(proof['graph']==digest(graph)==GRAPH and
            log['model']==proof['model']==pairs['model']==MODEL and
            log['scene']==proof['scene']==pairs['scene']==SCENE and
            pairs['cameras']==log['cameras'] and proof['samples']==digest(detour/'verify.txt'),
            'walk sources')
    require(len(proof['results'])==2 and all(r['ok'] for r in proof['results']),'walks')
    cameras={k:pairs['cameras'][k] for k in ('BranchOld','BranchNew')}
    # A second pass through the western arcade. Use a real eye on 03 -> 25
    # at the old longitudinal coordinate, without re-aiming the old lens.
    line=np.loadtxt(detour/'verify.txt')
    A=pairs['cameras']['StoneOld']
    v=np.array(A['target'])-A['eye']
    route=line[(line[:,0]==3)&(line[:,1]==25)]
    offset=route[:,3:]-A['eye']
    tangent=v[:2]/np.linalg.norm(v[:2])
    distance=offset[:,:2]@tangent
    across=offset[:,:2]@np.array([-tangent[1],tangent[0]])
    i=int(np.argmin(abs(distance)))
    require(abs(distance[i])<=.055 and abs(offset[i,2])<.025
            and 1<abs(across[i])<3.5,'western longitudinal alignment')
    b=route[i,3:]
    cameras['StoneWide']=dict(step=int(route[i,2]),eye=b.tolist(),
                              target=(b+v).tolist(),lens=A['lens'])
    return cameras,dict(longitudinal_m=float(distance[i]),left_m=float(across[i]),
                        vertical_m=float(offset[i,2]),prior=A,views=digest(prior/'pairs.json'),
                        detour=GRAPH,stream=proof['samples'],light=log['renderer'])


def take(site,work,prior,detour,tool,out):
    cameras,geometry=shots(prior,detour)
    require(geometry['light']==digest(tool),'reproduce renderer')
    out.mkdir()
    write(out/'stations.json',dict(cameras=cameras,geometry=geometry))
    print(geometry,flush=True)
    with TemporaryDirectory(dir=out,prefix='probe-') as tmp:
        model=Path(tmp)/'control'
        data,info=expand(site,work,model)
        require(info['model']==CONTROL,'only leaf change')
        root=Path(tmp)/'view'
        root.mkdir()
        (root/'mesh.bin').symlink_to((model/'mesh.bin').resolve())
        write(root/'campus.json',dict(parts=data['parts'],materials=data['materials'],cameras=cameras))
        run(SimpleNamespace(model=root,out=out/'views',tool=tool,cameras=list(cameras),
                            width=864,height=486,samples=9,motion=False,threads=1,
                            movie=False,preview_jpeg=True,sun=1.,ambient=1.,exposure=1.))
        report=read(out/'views'/'run.json')
        require(info['model']==digest(model/'mesh.bin') and report['frames']==list(cameras)
                and report['source_sha256']==digest(root/'campus.json') and
                digest(tool)==geometry['light'],'render sources')
        write(out/'capture.json',dict(test=info,stations=digest(out/'stations.json'),
              shots=digest(out/'views'/'run.json'),script=digest(Path(__file__)),
              frames={k:digest(out/'views'/(k+'.jpg')) for k in cameras}))
        print('revisit',digest(out/'capture.json'),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','work','prior','detour','tool','out'):cli.add_argument(k,type=Path)
    take(**vars(cli.parse_args()))
