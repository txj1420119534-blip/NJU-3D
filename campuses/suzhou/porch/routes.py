"""Prepare a *candidate* graph for the revised SJ01 campus.

Any result requires the complete guide replay, including all direct
segments in both directions, mesh clearance and the 59 by 58 matrix.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from geometry import wing

# Intermediate points are eye positions. Store horizontal coordinates
# in the entrance frame and support elevations relative to the common datum.
def station(x,y,z):
    return [round(v,6) for v in (*wing(x,y),z+1.63)]


def revision(a,b,old):
    if (a,b)==(8,9):
        return [*old[:22],station(-12.93,14.42,-.011),station(-12.93,32.106,-.011)]
    if (a,b)==(9,10):
        return [station(-19.84,57.,.018),station(-19.84,100.86,.012),
                station(-19.84,111.54,.038)]
    if (a,b)==(9,36):
        return [station(-19.84,57.,.018),station(-19.84,100.86,.012),
                station(-31.526,100.86,-.011),*old[6:]]
    if (a,b)==(11,44):
        return [*old[:2],station(-20.,111.54,.038),station(2.84,111.54,.038),
                station(2.84,107.07,-.011),*old[3:]]
    return old


def digest(p):
    with p.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()


def build(site,base,out,baseline):
    info=json.loads((site/'splice.json').read_text())
    g=json.loads(base.read_text())
    if (info['preview'] or info['input']!={'campus.json':g['scene'],'mesh.bin':g['model']}
            or info['mesh']!=digest(site/'mesh.bin') or info['catalogue']!=digest(site/'campus.json')):
        raise ValueError('requires a matching, full installation')
    g.update(model=info['mesh'],scene=info['catalogue'])
    revised=[]
    if not baseline:
        for e in g['edges']:
            new=revision(e['a'],e['b'],e['via'])
            if e['via']!=new:
                e['via']=new
                revised.append([e['a'],e['b']])
    with out.open('x') as dst:
        dst.write(json.dumps(g,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
    print('CANDIDATE',len(g['stops']),len(g['edges']),revised,digest(out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--base',type=Path,default=HERE.parent/'guide/pathways.json')
    p.add_argument('--baseline',action='store_true',help='Replay unchanged polylines for comparison.')
    args=p.parse_args()
    build(**vars(args))
