"""Walk behind and past two goals and verify rear, side and pole contact."""
from geometry import AXIS,rotate
from civic import xyz
from stand_frame import FIELD
from goal_frame import Y,LINE,POLE,X


def cases(track):
    def at(x,y):
        return *rotate(*xyz(FIELD,x,y,0.)[:2],-AXIS),-.021
    out=[]
    for side,sign in [('s',-1),('n',1)]:
        def stop(key,a,b,q,r=.763):
            out.append(track('ball_stop_'+side+key,[at(*a),at(*b)],True,(*at(*q)[:2],r)))
        y=Y*sign
        stop('back',(0,y+sign*3.),(0,y-sign*4.),(0.,y))
        stop('mouth',(1.041,sign*48.89),(1.041,y+sign*2.),(1.041,y),1.011)
        for j,k in enumerate((-1.,1.)):
            stop('side'+str(j),(k*4.835,y-sign*.924),(k*1.875,y-sign*.924),
                 (k*X,y-sign*.924))
            stop('pole'+str(j),(k*POLE,y+sign*2.19),(k*POLE,y-sign*2.),(k*POLE,y))
        ends=[at(x,d*sign) for x,d in [(-6.09,49.),(-6.09,55.414),(6.09,55.414),(6.09,49.)]]
        for key,row in [('',ends),('_back',ends[::-1])]:
            test=track('ball_round_'+side+key,row)
            test['stepFree']=True
            out.append(test)
    return out
