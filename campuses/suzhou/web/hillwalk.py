"""Measure actual road crossings and the western garden approach."""
from math import sin,cos
from road_frame import line


def cases(track):
    out=[]
    def both(name,route,free=True):
        for suffix,points in [('',route),('_back',route[::-1])]:
            s=track('hill_'+name+suffix,points)
            s['stepFree']=free
            out.append(s)
    first=(-101.001,-105.276,-.043)
    last=(-105.459,-168.269,-.043)
    def road(d,dev=0):return *line(d,dev),-.043
    both('arrival',[first,road(107,-3.197),road(107),road(107,3.291),
                    (-73.876,-104.36,.019),(-70.15,-103.53,.022),
                    (-49.312,-103.251,.019),(-40.523,-103.22,.016),(-16.73,-103.1,.012)])
    for d in (108.83,112.96):
        both('apron_'+str(int(d)),[road(d,1.84),road(d,3.401),(-80.796,-d,-.025),
                     (-80.011,-107.926,-.023),(-78.936,-106.578,-.013),
                     (-77.769,-105.94,-.007),(-74.736,-104.666,.009),
                     (-70.813,-104.496,.022),(-57.556,-103.352,.022)])
    both('stadium',[last,(-94.182,-168.,-.043),(-88.379,-168.,-.043),
                    (-49.334,-168.,-.055),(-34.15,-168.,-.055),(1.24,-168.,-.055)])
    both('verge',[road(18.,2.08),road(123.2,2.08),(-87.967,-143.53,-.04),
                   (-88.931,-167.871,-.043)])
    both('trail',[first,(-103.76,-130.,-.055),(-104.541,-139.3,-.055),
                  (-105.513,-159.21,-.055),last])
    both('middle',[road(47.74),road(47.74,3.21),(-69.,-47.74,.015),
                   (-66.,-47.74,.012),(-62.534,-47.74,.011)])
    for j,d in enumerate((13.211,49.21,85.212)):
        both('balcony_'+str(j+1),[(-46.2,-d,13.79),(-50.52,-d,13.82),
                                    (-51.34,-d+7.45,13.82),(-51.54,-d-7.33,13.82)],False)
    x,y=line(97.34,3.978)
    out.append(track('hill_lamp',[(x,y+1.48,-.109),(x,y,-.109)],True,(x,y,.443)))
    # Stop short of the stem. Only the near diagonal prop crosses this line.
    j=10
    x,y=line(14.316+j*5.97,-5.182-.086*sin(.58*j))
    out.append(track('hill_tie',[(x+r*cos(.741*j),y+r*sin(.741*j),-.109)
                                 for r in (1.697,.553)],True,
                     (x+.743*cos(.741*j),y+.743*sin(.741*j),.475)))
    return out
