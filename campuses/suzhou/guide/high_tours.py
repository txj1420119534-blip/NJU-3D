"""Nanyong high galleries. Add two complete lift journeys to a separate viewer."""
from argparse import ArgumentParser
from math import sin,cos,dist,pi
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
WEB=HERE.parent/'web'
sys.path.extend(str(p) for p in (HERE,WEB,HERE.parent/'campus',HERE.parent/'survey'))
from accessible import ROUTE,WEST,NORTH,SOUTH
from circuits import local
from stair_frame import require,MODEL

NORTH_END=-23.25
SOUTH_END=-146.92
X4=15.44
X5=15.37
THRESHOLD=.015  # ridge.py, the step at local Y=0..10.


def windows(axis):
    # Enter and leave each turn by separate lanes. At either end a returning
    # visitor faces the side windows before walking back, not an instant 180.
    r=.697
    x=axis if axis==X4 else axis-.176
    def turn(y,d):
        for i in range(17):
            a=i*pi/16
            yield x-d*r*cos(a),y+d*r*sin(a)
    return [(axis,-32.),*turn(NORTH_END-r,1),(axis,-32.),
            (axis,-136.),*turn(SOUTH_END+r,-1),(axis,-136.)]


def course(meta,key,title,caption,stops,look=None,start=0.,end=0.):
    """Build the physical door, car centre and return marks used by FloorJourney."""
    cars={c['key']:c for c in meta['lifts']}
    route=local(stops)
    line=[]
    events=[]
    total=0.
    def follow(q):
        nonlocal total
        if line:
            jump=dist(line[-1],q)
            require(jump>1.e-6,'empty stride')
            total+=jump
        line.append(list(q))
    for s in route:
        if not isinstance(s,str):
            follow(s)
            continue
        code,destination=s.split('/')
        car=cars[code]
        slot=car['labels'].index(destination)
        alpha=car['angle']
        a,b=car['xy']
        landing=line[-1]
        follow((a+1.12*cos(alpha),b+1.12*sin(alpha)))
        follow((a,b))
        events.append(dict(label=car['label'],floor=destination,z=car['levels'][slot],at=total))
        follow(landing)
    require(events and not isinstance(route[-1],str),'lift and exit')
    return dict(key=key,title='南雍楼 · '+title,description=caption,route=route,dots=line,
                events=events,metres=total,look=look,start=start,end=end)


def galleries(meta):
    require(meta['model']==MODEL,'campus edition')
    # The northern gate approach and the garden departure are existing
    # connections. Never place the passenger inside a stationary car.
    gate=ROUTE[:ROUTE.index('west/4')+1]
    exit=ROUTE[ROUTE.index('south/2'):]
    require(gate[-2]==WEST and exit[0]=='south/2' and exit[-1]==(0.,-130.74),'connections')
    return [
        course(meta,'twin','四层两座横桥',
               '从北门沿西廊乘梯。过北桥，沿东侧长廊走到两端窗前，过南桥后回到西梯一层。',
               gate+[(-16.76,-46.12),(-16.76,-40.94),(X4,-40.94),*windows(X4),
               (X4,-112.1),(-16.76,-112.1),(-16.76,-46.12),WEST,'west/1',
               (-16.76,-46.12),(-16.76,-31.06),(-10.31,-31.06),(-10.31,-24.17),(0.,-24.17),(0.,3.81)],
               start=THRESHOLD,end=THRESHOLD),
        course(meta,'topwalk','五层窗带与二层花园',
               '在北梯一层候梯。上五层，看东廊北窗与南端折檐，再乘南梯到二层屋顶花园。',
               [NORTH,'north/5',(23.73,-67.),(X5,-67.),*windows(X5),
                (X5,-103.),(23.73,-103.),SOUTH]+exit,end=5.435)
    ]


def probe(contacts,output):
    # Reuse the same packed input, positions, driver and car simulator.
    # The program list is the only change. Production circuits stay frozen.
    from unittest.mock import patch
    import levelcheck
    with patch.object(levelcheck,'circuits',galleries):
        levelcheck.run(contacts/'contacts.bin',output,True,contacts/'layout.txt')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('contacts',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    probe(args.contacts,args.output)
