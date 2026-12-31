"""Comparison gates from the west gallery, the court and the ground floor."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from turn_gate import lens,point
from revision import read,write,expand,digest,require
from hill_views import render_set,LIT
import slot_render
import eave_render

# Local sight lines. The close camera in the west wing looks out from
# behind the first fixed pane. The south one is outside at the guard.
EYES=[
    ('WestPane',(-16.31,-106.716,6.874),(-6.539,-102.571,4.486),17.53),
    ('WestNook',(-15.722,-98.714,6.874),(-7.477,-101.958,4.539),15.44),
    ('WestCross',(-11.252,-109.549,6.867),(-10.142,-99.054,3.484),18.92),
    ('WestDown',(-10.018,-108.996,6.867),(-10.668,-102.319,1.062),16.13),
    ('WestLobby',(-5.258,-102.345,1.574),(-10.194,-97.832,2.922),16.29),
    ('WestDesk',(-6.127,-108.117,1.576),(-8.673,-103.228,1.399),19.50),
    ('WestRing',(-4.113,-106.503,1.566),(-5.649,-91.367,1.906),19.03),
    ('WestPass',(-6.21,-86.434,1.581),(-5.691,-97.867,2.629),17.48),
    ('WestEdge',(-3.372,-93.51,9.945),(-4.331,-84.771,10.024),19.31),
    ('WestTurn',(-1.097,-92.418,10.263),(-2.711,-83.841,9.112),22.86),
]


def cameras(key):
    a={k:dict(eye=point(*p),target=point(*q),lens=f) for k,p,q,f in EYES}
    groups={'exterior':({'SlitA20':lens()},(1080,891)),
            'inside':(dict(list(a.items())[:2]),(864,540)),
            'court':(a,(864,540))}
    poses,size=groups[key]
    return json.loads(json.dumps(poses)),list(size)


def capture(site,folder,exe,key,out,spp,original):
    tool=eave_render.tool if original else slot_render.tool
    gate=tool(exe)
    views,size=cameras(key)
    assembly=read(folder/'assembly.json')
    out.mkdir()
    with TemporaryDirectory(dir=out) as td:
        root=Path(td)
        data=expand(site,folder,root/'model')
        (root/'mesh.bin').symlink_to((root/'model/mesh.bin').resolve())
        write(root/'campus.json',dict(parts=data['parts'],materials=data['materials'],cameras=views))
        pictures=render_set(root,exe,out/key,views,size,spp)
    require(tool(exe)==gate and assembly==read(folder/'assembly.json'),'render inputs')
    result=dict(poses=views,size=size,pictures=pictures,gate=gate,assembly=assembly)
    write(out/(key+'.json'),result)
    require(read(out/(key+'.json'))==result,'render record')
    print('west return',digest(out/(key+'.json')),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('key',choices=['exterior','inside','court'])
    for k in ('site','folder','exe','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--spp',choices=[4,9,16],default=4,type=int)
    cli.add_argument('--original',action='store_true')
    capture(**vars(cli.parse_args()))
