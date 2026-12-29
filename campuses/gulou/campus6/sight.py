"""Register diagnostic cameras in grid metres. Same lens, sun and eye in V and VI."""
from pathlib import Path
from math import atan2, degrees, hypot, cos, sin
import json
import sys

HERE=Path(__file__).resolve().parent
GENERAL=[
    ('site',(281,-1038,523),(-157,-273,17),28),
    ('axis',(-24,-433,258),(-49,-125,8),30),
    ('north',(41,-128,58),(-7,-2,6.95),36),
    ('street',(-28.26,-359.8,-7.8428),(-31,-342,-5.8),23.5),
    ('avenue',(-41.07,-280,-6.142),(-64,-140,1.1),31),
    ('museum1',(-32.07,-281,-6.226),(40,-260,1.7),43),
    ('cross',(-54,-202,-4.754),(-67,-139,4.116),33),
    ('plaza',(27.917,-187.2,-5.189),(7,-91,.71),27),
    ('steps',(7.28,-56.6,-.458),(0,-9.4,6.32),24),
    ('turn',(-.481,-25.181,.325),(1,-11,3.119),25),
    ('south',(116,-825,155),(45,-580,10),34),
    ('centre',(-189,-447,113),(-86,-217,15),34),
    ('library',(-85,-407,79),(52,-289,29),32),
    ('tianjin',(248,-6,76),(5,-18,15),29),
    ('west',(-571,-331,232),(-372,30,14),29),
    ('westRoof',(-247,-351,135),(-329,-95,26),30),
    ('oldsites',(-159,-324,128),(-223,-193,8),31),
    ('gallery',(1.42,-9.141,3.9),(-.11,1.22,4.15),19.5),
    ('nanjing',(-2,-205,88),(32,47,52),28),
    ('mengNear',(-39,-188,5),(110,-303,47),29)
]
STUDIES='under porch lounge foyer lib bell students zheng zhengArc class hallway northernCourt tianwen physics dome sunYat rabe swimGate room8 eightLeft tao study hostel lane'.split()


def transform(pose):
    x,y,z,a=pose
    def apply(p):
        u,v,h=p
        return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),h+z)
    return apply


def angle(eye,aim,lens):
    u,v,h=[s-t for t,s in zip(eye,aim)]
    return [*eye,degrees(atan2(-u,v)),degrees(atan2(h,hypot(u,v))),lens]


def viewpoints(district):
    buildings=json.loads((district/'district.json').read_text())['buildings']
    data={key:angle(eye,aim,lens) for key,eye,aim,lens in GENERAL}
    for label in STUDIES:
        key,name,eye,look,lens,*_=next(r for r in json.loads((HERE/'studies.json').read_text()) if r[1]==label)
        b=next(b for b in buildings if key in (b['family'],str(b['way'])))
        place=transform(b['pose'])
        data[name]=angle(place(eye),place(look),lens)
    return data


if __name__=='__main__':
    frames=viewpoints(Path(sys.argv[1]))
    selected=sys.argv[3:] or frames
    out=Path(sys.argv[2])
    with out.open('x') as f,out.with_suffix('.index').open('x') as labels:
        for key in selected:
            print(*(f'{v:.7f}' for v in frames[key]),file=f)
            print(key,file=labels)
