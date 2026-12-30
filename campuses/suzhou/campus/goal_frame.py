"""#32 west. V274 solved from D facade and goal posts, metres on field axes."""
from math import cosh
from stand_frame import FIELD,frame,ORIGIN
from civic import xyz
from two_frame import GROUND

HEM=(1.85879649,16.24080868,1.62641471,-.12734098)
DEPTH,A,LOW,OFFSET=HEM
LINE=52.42
X=3.645
Y=LINE+DEPTH
Z=2.406
BASE=-.01
POLE=4.901


def height(x):
    return LOW+A*(cosh((x-OFFSET)/A)-1.)


def views(s):
    pose=(*GROUND[:5],*[u*3840./1177 for u in GROUND[5:8]],GROUND[8])
    frame(s,ORIGIN,'GoalTight','校园影片 · 南球门局部',pose,1808.,1017.,(712.,647.))
    for key,name,a,b,f in [
            ('GoalBack','球网后',(5.94,-59.14,1.639),(-2.763,-49.421,1.285),29.68),
            ('GoalRope','张网与立柱',(-4.308,-50.426,1.668),(-.151,-54.024,1.443),24.912),
            ('GoalRight','球门边线',(3.277,-51.872,1.64),(-2.148,-54.14,1.519),21.883),
            ('GoalTrees','网球场外',(-4.217,-85.785,1.642),(14.82,-100.75,4.337),22.36)]:
        s.camera(key,'西操场 · '+name,xyz(FIELD,*a),xyz(FIELD,*b),f)
