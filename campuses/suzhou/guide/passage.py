"""Compare the old and new first-floor paths in the *same* full campus.

Render eye-height diagnostics, not new model assets. Keep the original
geometry, camera list, routes and movie intact.
"""
import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'film'))
sys.path.insert(0,str(HERE.parent/'campus'))
from frame import run
from geometry import wing


def compare(tool,site,out,width,samples):
    source=json.loads((site/'campus.json').read_text())
    # Actual Nanyong local coordinates along the old chord and new detour.
    # Retain station Y, eye height, bearing and lens within each pair.
    cameras={}
    for name,y,xs in [('Seat',-85.07,(.7477,-.63627)),
                      ('Before',-90.37,(1.31,-.85)),
                      ('Close',-92.50,(1.31,-.85)),
                      ('Pass',-93.16,(1.31,-.85))]:
        for suffix,x in zip(('Old','New'),xs):
            cameras[name+suffix]=dict(eye=[*wing(x,y),1.63],
                                      target=[*wing(x,y-5.6),1.1],lens=21.5)
    out.mkdir()
    study=out/'poses'
    study.mkdir()
    # Only the auxiliary poses differ. The renderer opens the original mesh.
    (study/'mesh.bin').symlink_to((site/'mesh.bin').resolve())
    with (study/'campus.json').open('x') as f:
        json.dump(dict(cameras=cameras,parts=source['parts'],materials=source['materials']),
                  f,ensure_ascii=False,separators=(',',':'))
    run(SimpleNamespace(model=study,out=out/'views',tool=tool,cameras=list(cameras),width=width,
                        samples=samples,motion=False,threads=1,movie=False,preview_jpeg=True,
                        sun=1.,ambient=1.,exposure=1.))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('tool','site','out'):p.add_argument(k,type=Path)
    p.add_argument('-w',type=int,default=832)
    p.add_argument('-s',type=int,default=9)
    a=p.parse_args()
    compare(a.tool,a.site,a.out,a.w,a.s)
