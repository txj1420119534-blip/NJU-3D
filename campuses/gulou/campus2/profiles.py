"""Evaluate both versions against a common *assumed* 51 m scale.

Inputs a05.png and a06.png are unscaled elevation drawings in NJU Archives
article 10651. Never place a drawing or a composite in the public evidence.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
import west_profile


def compare(views,old,archive,graphics):
    west_profile.LENGTH=51.
    key='west_reverse'
    row=west_profile.DRAWINGS[key]
    west_profile.DRAWINGS[key]=(*row[:-1],-1.59*51/56.96)
    result=dict(source='https://dawww.nju.edu.cn/info/1201/10651.htm',
                definition='Orthographic top silhouette over the same 51 m x-domain, assumed wall length 51 m in both drawings.',
                stations=1001)
    if graphics:
        graphics.mkdir(parents=True,exist_ok=True)
    for k in west_profile.DRAWINGS:
        result[k]=dict(campus_01=west_profile.measure(k,old,archive,None),
                       campus_02=west_profile.measure(k,views,archive,graphics))
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('views','old','archive','dest'):
        ap.add_argument(name,type=Path)
    ap.add_argument('--private',type=Path)
    a=ap.parse_args()
    data=compare(a.views,a.old,a.archive,a.private)
    with a.dest.open('x') as f:
        json.dump(data,f,indent=2)
        f.write('\n')
    print(data)
