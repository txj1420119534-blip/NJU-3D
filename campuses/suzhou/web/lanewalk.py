"""Exercise both loops, both goals, the stand and its access from the avenue."""
from math import pi,cos,sin
from lane_frame import MAST,ground as loc
from lane_stand import START,END,Z,TOP,AISLES


def cases(track,avenue):
    tests=[]
    def both(key,pts,stepfree=False):
        for suffix,v in [('',pts),('_back',pts[::-1])]:
            case=track('field33_'+key+suffix,v)
            if stepfree:case['stepFree']=True
            tests.append(case)

    for i in range(8):
        r=(36.8 if not i else 37.11+1.22*i)
        pts=[loc(r*cos(k*pi/96),side*42.195+r*sin(k*pi/96),-.04)
             for start,side in ((0,1),(96,-1)) for k in range(start,start+97)]
        label='inside' if not i else 'outside' if i==7 else f'loop{i+1}'
        case=track('field33_'+label,pts+[pts[0]])
        case['stepFree']=True
        tests.append(case)
    both('sprint',[loc(-40.77,y,-.04) for y in (-62.104,68.84)],True)
    both('north',[(0.,-165.417,.001),(0.,-169.2,.001),(0.,-169.911,-.039),
                  loc(4.3,85.,-.04),loc(4.3,65.419,-.04),loc(7.42,55.79,-.04),
                  loc(7.42,-61.,-.04)],True)
    for i,y in enumerate(AISLES):
        both('stairs'+str(i+1),[loc(-47.95,y,Z),loc(START,y,Z),loc(END,y,TOP),
                                loc(-56.981,y,TOP)])
    both('upper',[loc(-56.917,t,TOP) for t in (-14.4,14.4)],True)
    if avenue:
        both('avenue',[loc(-83.27,23.732,-.04),loc(-50.135,23.732,Z),
                       loc(-48.277,23.732,Z),loc(-48.277,0.,Z),loc(-46.42,0.,-.04),
                       loc(0.,0.,-.024)],True)
    x,d=MAST
    for key,a,b,c in [
            ('mast',(x,-d-2.34,-.109),(x,-d+.598,-.109),(x,-d,.67)),
            ('goal',loc(3.66,50.795,-.026),loc(3.66,53.62,-.026),(*loc(3.66,52.42)[:2],.437)),
            ('stop',loc(-57.202,3.03,TOP),loc(-59.51,3.03,TOP),(*loc(-58.874,3.03)[:2],.538))]:
        tests.append(track('field33_'+key,[a,b],True,c))
    return tests
