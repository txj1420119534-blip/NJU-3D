"""Residential courts. M1 + V125, gym-local axes, metres. NOT a site survey."""
from stand_frame import ORIGIN,AIR,frame
from civic import xyz

PAIR=(372.456,384.872)
NET=-100.963
NORTH=-87.38
SOUTH=-112.53
W=364.187
DIV=391.62
GOAL_W=393.708
GOAL_E=428.846
E=430.797
TOP=-84.065
BOTTOM=-109.616
HALF=(GOAL_E+GOAL_W)/2
Y=-97.932
GATES=(*PAIR,402.637)
LEVEL=.041


def cameras(s):
    frame(s,ORIGIN,'BallLine','诚园南 · 影片 V125',AIR,514,289,(2990.,519.))
    for k,label,a,b,f in [
            ('BallSouth','南侧全貌',(378.,-170.,55.),(396.,-95.,1.13),30.81),
            ('BallGate','网前入口',(375.8,-78.45,1.64),(382.,-90.,2.92),18.86),
            ('BallEast','环路望场地',(439.31,-111.07,6.7),(402.,-99.67,2.9),25.6),
            ('BallPlay','球门后',(431.06,-98.23,1.67),(396.,-93.21,2.46),21.29),
            ('BallGoal','小场视线',(422.2,-92.698,1.71),(430.,-96.81,1.55),23.53),
            ('BallPass','球网外',(376.62,-94.03,1.68),(371.,-105.7,2.34),19.07),
            ('BallVolley','场内',(366.,-108.02,1.75),(373.41,-96.11,2.461),22.38),
            ('BallNight','树下看台',(405.75,-76.81,1.69),(387.,-90.,3.43),21.536),
            ('BallWalk','从门厅到球场',(387.98,-68.33,1.69),(383.,-88.,2.473),23.08)]:
        s.camera(k,'诚园球场 · '+label,xyz(ORIGIN,*a),xyz(ORIGIN,*b),f)
