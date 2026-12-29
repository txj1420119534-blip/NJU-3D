"""Public west-campus routes checked on the final contact surfaces."""
from civic import OFFICE, xyz
from geometry import AXIS, rotate


def routes(track,center,paths):
    out=[]
    for name,points,stop,free in paths:
        line=[]
        for p in points:
            x,y,z=xyz(center,*p)
            line.append((*rotate(x,y,-AXIS),z))
        for key,way in [(name,line)]+([] if stop else [(name+'_back',line[::-1])]):
            test=track(key,way,stop)
            if free:test['stepFree']=True
            out.append(test)
    return out


def office(track):
    lo=.039
    top=1.14
    stair=[(0.,-79.42,lo),(0.,-77.06,lo),(0.,-70.818,top),(0.,3.47,top)]
    paths=[('office_stairs',stair,False,False),
           ('office_risers',stair,True,True),
           ('office_desk',[(0.,-.93,top),(0.,7.,top)],True,False),
           ('office_glass',[(2.17,-16.68,top),(2.17,-7.61,top)],True,False)]
    for j,side in enumerate((-1,1)):
        x=16.271*side
        paths.extend([('office_level_'+str(j),
           [(0.,-79.084,lo),(x,-79.084,lo),(x,-78.131,lo),(x,-67.386,.586),(x,-65.519,.586),(x,-54.753,top),
            (x,-53.438,top),(0.,-53.438,top),(0.,3.5,top)],False,True),
          ('office_arcade_'+str(j),[(0.,-23.19,top),(37.59*side,-23.19,top),
           (37.59*side,-13.15,top),(35.59*side,-13.15,top),(35.59*side,-5.85,top),
           (52.11*side,-5.85,top),(52.11*side,-12.43,top)],False,False),
          ('office_pier_'+str(j),[(37.84*side,-13.15,top),(37.84*side,-5.85,top)],True,False)])
    return routes(track,OFFICE,paths)
