"""Drive the same contact surface from the west spine into both ground rooms."""
from math import sin,asin
from mountain import ROOMS
from oval import point_at,LINE,FRONT,PITCH,RISE,BASE,ROWS,centre,SHIFT


def cases(track):
    out=[]
    for name,room in zip(('north','south'),ROOMS,strict=True):
        x,y,rx,ry=room
        def both(key,points,free=True):
            for suffix,a in [('',points),('_back',points[::-1])]:
                test=track('oval_'+name+'_'+key+suffix,a)
                test['stepFree']=free
                out.append(test)
        def at(r,t,z=BASE):return point_at(room,r,t,z)
        halves=[]
        for door,side in [('a',1),('b',-1)]:
            yd=y+side*ry*sin(.606)
            if name=='north':
                h=-13.215 if side>0 else -31.26
                approach=[(-17.19,h,.008),(-47.06,h,.008),(-49.92,h,.021)]
                if side>0:approach.append((-49.92,yd,.021))
            elif side>0:
                # Cross in front of the southwest stairs, not through the first flight.
                approach=[(-17.3,-83.824,0.),(-31.77,-83.824,0.),(-35.76,-85.176,0.),
                          (-50.46,-85.176,.021),(-50.46,yd,.021)]
            else:
                approach=[(-17.2,-103.,.015),(-47.636,-103.,.015),
                          (-47.636,yd,.014),(-50.66,yd,.021)]
            t=side*LINE
            R=SHIFT+3.416
            def turn(w):
                return at(R,asin((y+w*side-centre(room))/R),.036)
            entrance=approach+[(x+rx-1.233,yd,.038),turn(6.47),
                               turn(5.448),turn(4.484),at(R,t,.036)]
            front=entrance+[at(R,.16*side,.036)]
            both(door+'_bay',front+[at(FRONT+.513,side*.16)])
            halves.append(front+[at(R,.072*side,.036)])
            aisle=entrance+[at(FRONT+PITCH*(i+.496)*.5,t,BASE+max(0,i-1)*RISE/2)
                            for i in range(2*ROWS)]
            both(door+'_steps',aisle,False)
            test=track('oval_'+name+'_'+door+'_stop',aisle,True)
            test['stepFree']=True
            out.append(test)
            out.append(track('oval_'+name+'_'+door+'_barrier',
                             [aisle[-1],at(FRONT+ROWS*PITCH+.45,t,BASE+(ROWS-1)*RISE)],True))
        both('cross',halves[0]+[at(R,0.,.036)]+halves[1][::-1])
        both('stage',halves[0]+[(x+rx-2.71,y,.057),(x+rx-2.07,y-1.792,.057)])
    return out
