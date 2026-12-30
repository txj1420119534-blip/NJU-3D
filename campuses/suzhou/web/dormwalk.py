"""Public ground floor only. Rehearse the approaches, desks and low obstacles."""
from geometry import AXIS,rotate
from civic import xyz
from dorm_frame import BLOCKS,ORIGIN


def cases(track):
    result=[]
    def convert(x,y):
        return *rotate(*xyz(ORIGIN,x,y,0.)[:2],-AXIS),0.
    def both(k,path):
        for dest,p in ((k,path),(k+'_back',path[::-1])):
            q=track('dorm_'+dest,[convert(*c) for c in p])
            q['stepFree']=True
            result.append(q)
    def stay(k,a,b,goal):
        result.append(track('dorm_stop_'+k,[convert(*a),convert(*b)],True,(*convert(*goal)[:2],.75)))
    # Independent spot coordinates in metres from #30, kept fixed while
    # the doors, north gardens and guard posts were being shaped.
    for key,x in [('28a',236.5),('27b',317.81),('27c',246.13),('27d',329.85),
                  ('26c',361.10),('25a',388.39),('25b',315.83)]:
        _,l,r,y,b,L,R,h,e=BLOCKS[key]
        path=[(x,y-5.29),(x,y+2.22),(x,b-1.039),(x,b+3.312)]
        if key=='25b':path.extend([(x-7.616,b+7.345),(x-7.616,max(L,R)+3.121)])
        else:path.append((x,max(L,R)+1.105))
        both(key+'_foyer',path)
        both(key+'_pair',[(x,y+4.87),(x-2.386,y+7.78),(x-2.611,y+12.41),
                           (x,b-3.374),(x,b+6.98),(r-18.58,b+6.98)])
        stay(key+'_desk',(x,y+6.585),(x+3.,y+6.585),(x+2.39,y+6.585))
        stay(key+'_glass',(x-2.62,y-.652),(x-2.62,y+4.826),(x-2.62,y+(1.847 if e else 1.044)))
        stay(key+'_pier',(x-4.23,y-5.38),(x-4.23,y-.66),(x-4.23,y-4.33))
        stay(key+'_box',(r-20.881,b+3.973),(r-14.689,b+3.973),(r-18.21,b+3.973))
    both('qin_south',[(246.13,131.),(246.13,142.45),(315.11,142.45),(317.81,142.45),
                      (317.81,163.87),(317.81,191.22)])
    both('qin_ring',[(329.85,88.64),(329.85,109.31),(337.5,109.48),(343.29,110.9),
                     (346.04,112.01),(349.93,116.5),(351.61,122.26),(351.61,128.29),
                     (350.74,134.24),(347.09,142.45),(302.,142.44)])
    both('cheng_lane',[(315.83,-86.),(315.83,-112.43),(338.47,-111.47),(349.72,-106.81),
                       (353.87,-99.57),(353.48,-82.62),(357.89,-75.41),(365.27,-71.23),
                       (388.39,-71.42),(388.39,-58.843)])
    both('pu_c',[(332.19,-11.81),(361.1,-11.27),(361.1,-1.1),(361.1,8.86),
                 (361.1,48.29),(361.1,50.693),(377.43,55.731)])
    both('zhen_clinic',[(199.953,235.16),(236.5,235.112),(236.5,251.7),(236.5,295.18)])
    return result
