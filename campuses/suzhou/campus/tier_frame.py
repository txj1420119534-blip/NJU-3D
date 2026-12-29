"""East wing E1/E2 label 2. Keep the source rows distinct from the built grid.

d is distance toward the Nanyong south end. Sign points away from the
instructor, to the windows behind the seats. Most dimensions are inferred.
"""
from math import sin,cos
from link_frame import point

RADIUS=12.336674
CENTRE=31.811
# Front face, rear crest, sign, number of rows. The second block is shallow
# between the working stair landings and the fixed 76 m exterior wall.
SECTIONS=((31.966,23.584,-1,4),(68.515,75.433,1,3),
          (103.147,94.565,-1,4),(139.221,147.489,1,4))
PITCH=1.052
RISE=.157
BASE=.017
EDGE=.655
GAP=.063
LINE=.407
HALF=8.655
DOOR=7.259
GROUPS=((-EDGE,-LINE-GAP),(-LINE+GAP,LINE-GAP),(LINE+GAP,EDGE))
TITLES=('北端','东北院南','东南院北','南端')


def bays():
    for j,z in enumerate((0.,5.25)):
        for index,(front,rear,sign,rows) in enumerate(SECTIONS[:4-j]):
            yield j,index,z,front,rear,sign,rows


def at(index,r,a,z=0.):
    front,rear,sign,_=SECTIONS[index]
    return CENTRE+r*sin(a),-rear+sign*(RADIUS-r*cos(a)),z


def seat_plan(index):
    rows=SECTIONS[index][3]
    for j in range(rows):
        r=RADIUS-(rows-j-.622)*PITCH
        for group,(lo,hi) in enumerate(GROUPS):
            n=int((hi-lo)*r/.631)
            for i in range(n):
                q=(hi-lo)/n
                a=lo+(i+.5)*q
                if group==1 and ((j==rows-1 and abs(a)<.102)
                    or (j==0 and (i<2 or i>=n-2))):continue
                yield j,group,i,r,a,q


def views(s):
    for key,label,eye,target,lens in [
       ('TierRear','东南院北 · 阶梯教室后排',at(2,11.671,.407,2.038),
          (31.45,-102.835,1.84),17.189),
       ('TierDesk','东翼南端 · 阶梯教室前排',at(3,9.12,-.054,1.184),
          (31.782,-139.251,1.887),22.76),
       ('TierFront','东翼南端 · 从讲台看弧形课桌',(30.814,-139.941,1.536),
          (32.614,-144.841,1.462),14.689),
       ('TierStep','北端二层 · 从走道看排桌',at(0,10.974,-.407,7.122),
          (34.775,-28.47,6.914),16.428),
       ('TierShort','东北院南 · 短排教室侧门',(39.065,-69.473,6.866),
          (32.72,-72.786,6.739),16.281),
       ('TierTurn','东南院北 · 电梯厅转角',(23.649,-105.083,1.619),
          (25.128,-102.931,1.612),17.156),
       ('Welcome','南翼 · 接待室',(50.637,-134.263,1.611),
          (55.241,-131.966,1.564),17.167),
       ('WelcomeHall','南翼 · 会客走廊',(46.641,-137.128,1.633),
          (48.914,-132.091,1.483),17.467),
       ('WelcomeView','南翼 · 休息室窗边',(58.176,-138.533,1.61),
          (55.261,-136.723,1.434),16.481),
       ('TrackRoom','南翼 · 场边研讨室',(50.419,-140.696,1.638),
          (55.781,-145.723,1.526),17.61)]:
        s.camera(key,label,point(*eye),point(*target),lens)
