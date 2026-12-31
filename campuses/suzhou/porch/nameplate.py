"""Set the east-facing Tianshu name vertically using the same type as the motto.

G14, upper right pier beside the passage. This is an independent setting,
not a trace of the lettering. The three finished outlines are stored in mm.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import shapely as sh

HERE=Path(__file__).resolve().parent


def prepare(ttc,out):
    sys.path.insert(0,str(HERE.parent/'survey'))
    from typework import compose,ImageFont
    font=ImageFont.truetype(str(ttc),256,index=2)
    if font.getname()!=('Noto Serif CJK SC','Bold'):raise ValueError('SC bold required')
    lines=dict(type='Noto Serif CJK SC Bold • SIL OFL 1.1',
               font_sha256=hashlib.sha256(ttc.read_bytes()).hexdigest())
    for char in '天枢楼':
        lines[char]=compose(font,char,[0],516)
    with out.open('x') as dst:
        dst.write(json.dumps(lines,ensure_ascii=False,separators=(',',':'))+'\n')


def raised(p,blades):
    from contour import extrude
    data=json.loads((HERE/'nameplate.json').read_text())
    x,y=blades[:2]
    y+=.871
    for j,char in enumerate('天枢楼'):
        z=4.984-j*.616
        for face in data[char]:
            poly=sh.Polygon(face[0],face[1:])
            if not poly.is_valid:raise ValueError('repair typesetting')
            extrude(p,'ivory',poly,-.004,.046,edge='pearl',
                    place=lambda u,v,h:(x+h,y+.001*u,z+.001*v))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ttc',type=Path)
    parser.add_argument('out',type=Path)
    opt=parser.parse_args()
    prepare(opt.ttc,opt.out)
