"""A20. Estimate the extent of the *visible* back of the garden.

Image line bundles with a common plane coordinate. The solution does
not identify floor levels. Quantise the estimates for use on the model.
All lengths are metre estimates in Nanyong axes with d positive south.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys
from math import radians,cos,sin

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from turn_gate import GATE
from revision import digest,require,read,write
from slot_form import WALL,edge
from court_lower import LEDGE,FRONT

BAYS=[209,263,314,362,406,448,490]
LINES={
    'cap':[(226,534),(367,531),(489,528)],
    'head':[(211,589),(492,572)],
    'middle':[(212,652),(490,621)],
    'shadow':[(211,740),(490,694)]}
LIP=[(184,863),(262,844),(437,801),(554,775)]
LIP_D=100.95
CORNERS=[(209,535),(490,528),(490,694),(211,740)]
NORTH=[-13.932,-8.071]
LEVELS=[6.785,5.752,4.562,2.84]
HEADER=3.053
X,Y,Z,A,F,U,V=GATE
C,S=cos(radians(A)),sin(radians(A))


def unproject(u,v,d):
    e=(u-U)/F
    reach=(-Y-d)/(S-C*e)
    return [X+reach*(C+S*e),d,Z-reach*(v-V)/F]


def project(x,d,z):
    reach=(x-X)*C-(d+Y)*S
    return [U+F*((x-X)*S+(d+Y)*C)/reach,V+F*(Z-z)/reach]


def level(line,d):
    values=[unproject(u,v,d)[2] for u,v in line]
    return float(np.mean(values))


def unpack(d):
    marks=[unproject(u,V,d)[0] for u in BAYS]
    j=np.arange(len(marks),dtype=float)
    k,b=np.polyfit(j,marks,1)
    return dict(d=d,x=marks,first=float(b),last=float(b+6*k),pitch=float(k),
                depth_west=float(b-WALL),east_from_edge=float(b+6*k-edge(d)),
                levels=[level(points,d) for points in LINES.values()])


def solve():
    alternatives=[unpack(d) for d in [87.8,91.78,94.70,FRONT]]
    chosen=alternatives[-1]
    unit=np.linspace(*NORTH,7)
    projected=[project(x,FRONT,LEVELS[0])[0] for x in unit]
    framing=np.subtract(projected,BAYS)
    dev={}
    for (name,row),h in zip(LINES.items(),LEVELS,strict=True):
        dev[name]=[project(unproject(u,v,FRONT)[0],FRONT,h)[1]-v for u,v in row]
    lip=[project(unproject(u,v,LIP_D)[0],LIP_D,HEADER)[1]-v for u,v in LIP]
    old=[project(-13.056,FRONT,6.587),project(edge(FRONT),FRONT,6.587)]
    new=[project(x,FRONT,LEVELS[0]) for x in NORTH]
    def errors(pred):return np.linalg.norm(np.subtract(pred,CORNERS[:2]),axis=1).tolist()
    require(np.max(abs(framing))<5. and np.max(np.abs(lip))<3.5 and
            max(abs(t) for row in dev.values() for t in row)<4.1 and
            np.mean(errors(new))<np.mean(errors(old))*.16,'A20 mark sets')
    require(abs(chosen['first']-NORTH[0])<.095 and abs(chosen['last']-NORTH[1])<.095
            and abs(level(LIP,LIP_D)-HEADER)<.032,'section offsets')
    return dict(alternatives=alternatives,bays=framing.tolist(),lines=dev,rail=lip,
                first=errors(old),revised=errors(new),estimate=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    target=cli.parse_args().out
    info=solve()
    info.update(code=digest(Path(__file__)))
    write(target,info)
    require(read(target)==info,'section')
    print(info,digest(target))
