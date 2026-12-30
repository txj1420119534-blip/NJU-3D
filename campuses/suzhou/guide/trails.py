"""Route controls on the actual modelled mountain paths, in E/N metres."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from geometry import wing
from civic import xyz


def global_line(points):
    return [[*wing(x,y),z] for x,y,z in points]


def controls(scene):
    meta=scene['meta']
    t=meta['south_hill']
    rim,grove=t['rim'],t['scholar']
    sw,se=rim['north']
    west,east=grove['junction']
    stair,fork=rim['stair'],rim['fork']
    s=global_line(t['spine'])
    ring=global_line(rim['s_lake']['centre'])
    landing=[[*xyz((951.,828.),x,y,z)[:2],z] for x,y,z in meta['lookout_walk'][:-1]]
    outlet=global_line(rim['crest']['centre'])
    g={k:global_line(grove[k]) for k in ['up','over','centre','down','lip']}
    target=scene['cameras']['At58']['eye']
    m=int(np.argmin(np.linalg.norm(np.asarray(s)[:,:2]-target[:2],axis=1)))
    if not se<m<east<west<sw:
        raise ValueError('Re-register the south walk')
    roads={v['key']:v['points'] for v in meta['routes_xy']}
    crest=roads['cross_hill']
    toward_west=g['centre'][-2::-1]+g['up'][1:]+s[west+1:]
    # End the pavilion walk on the inner side of the railing. At57 is in
    # the timber structure, before the full length of the last landing.
    return [
        (58,51,'grove',s[m+1:east]+g['over'][:-1]),
        (58,57,'summit',s[m-1:se:-1]+ring[:stair:-1]+landing),
        (58,8,'stairGate',s[m-1::-1]),
        (58,33,'stairField',s[m-1::-1]),
        (51,2,'westGrove',toward_west+roads['west_wood'][27:41:3]),
        (51,39,'groveFood',toward_west),
        (57,53,'lakeshore',landing[::-1]+ring[stair-1:fork:-1]+outlet),
        (51,57,'outer',g['centre'][-2::-1]+g['up'][1:]+s[west+1:sw]+ring[:stair]+landing),
        (8,56,'pass',crest[::2]),
        (8,1,'passOffice',crest[::2]),
        (33,56,'passField',[[11,-218.,-.04],[-9,-187.,-.04]]+crest[4::2]),
    ]


def queries(scene):
    return [dict(a=a,b=b,name=name,via=np.round(points,6).tolist(),maxStep=.295,limit=6100)
            for a,b,name,points in controls(scene)]


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('model',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--expand',type=Path,help='Use trail names in the full network request list')
    args=p.parse_args()
    rows=queries(json.loads((args.model/'campus.json').read_text()))
    if args.expand:
        named={row['name']:row for row in rows}
        rows=[named[t['trail']] if 'trail' in t else t for t in json.loads(args.expand.read_text())]
    with args.output.open('x') as out:
        json.dump(rows,out,separators=(',',':'))
