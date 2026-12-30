"""Traverse both edges of the low water path and the raised arch."""
from geometry import AXIS,rotate
from three_frame import point
from arch_frame import at,ramp,spline,LINE,H,WIDTH,BEAM,HALF


def cases(track,keys):
    tests=[]
    def pos(x,y,h=.048):return *rotate(*point(x,y,h)[:2],-AXIS),h
    def line(key,pts,flat=False):
        path=[pos(*p) for p in pts]
        for suffix,row in [('',path),('_back',path[::-1])]:
            case=track(key+suffix,row)
            if flat:case['stepFree']=True
            tests.append(case)
    def stop(key,a,b,c,flat=False,margin=.664):
        case=track(key,[pos(*a),pos(*b)],True,(*pos(*c)[:2],margin))
        if flat:case['stepFree']=True
        tests.append(case)

    q,n=spline(LINE)
    def node(i,v):return *(q[i]+v*n[i]),H
    for k in (-1,0,1):
        label=str(k)
        over=[at(x,k*1.103,ramp(x)) for x in [-7.983,-HALF,-4.792,-.87,.87,4.792,HALF,8.076]]
        line('north_bridge_'+label,over)
        line('lake_path_'+label,[node(i,.724*k) for i in range(0,len(q),2)],True)
        if k:
            stop('north_bridge_rail_'+label,at(0.,0.,ramp(0.)),at(0.,k*3.3,ramp(0.)),
                 at(0.,(WIDTH*.5-.105)*k))
            stop('north_bridge_riser_'+label,at(-7.991*k),at(-4.53*k),at(-HALF*k),True)
            for i in (79,152,247):
                stop(f'lake_path_edge_{i}_{label}',node(i,0.),node(i,3.45*k),node(i,BEAM*.5*k))
                stop(f'lake_path_lip_{i}_{label}',node(i,0.),node(i,3.45*k),node(i,BEAM*.5*k),True)
    if 'auditorium' in keys:
        # Two ways around the water. The small bridge itself has steps.
        a=[(107.33,214.48),(107.93,218.982),(104.145,223.71),(103.538,229.643),
           (106.121,235.632),(106.741,247.36)]
        line('lake_path_screen',a,True)
        street=[(107.33,214.48),(109.418,214.791),(118.768,214.521),
                (129.54,211.07),(142.17,207.692),(148.612,206.233),(156.916,205.345)]
        line('lake_path_colonnade',street+[(157.61,214.566),(157.664,221.671)],True)
        east=[(205.852,180.465),(205.104,193.82),(204.659,205.194),
              (203.641,232.362),(204.254,241.12),(206.183,247.789),
              (191.101,247.809),(181.208,247.71),(169.969,247.67)]
        line('lake_path_east',east,True)
        line('lake_path_whole',a[::-1]+[node(i,0.) for i in range(0,len(q),3)]+east,True)
        if 'canteen_19_hall' in keys:
            line('north_bridge_hall',[(85.181,188.316),(85.181,197.329),(91.48,203.118),
                 at(-8.872)]+[at(i,0.,ramp(i)) for i in [-HALF,-.886,.886,HALF,9.13]]+
                 street+[(157.61,214.566),(157.661,221.673)])
    return tests
