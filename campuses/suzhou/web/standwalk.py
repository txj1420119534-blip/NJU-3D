"""In the Nanyong frame, from the track to the lawn and both glass rooms."""
from ridge import trail,height
from stand import NOSES,RISE


def cases(track):
    routes=[]
    def both(key,points):
        routes.append(track(key,points))
        routes.append(track(key+'_back',points[::-1]))
    centre=[(0.,-168.,.001)]+[(0.,-d+.17,(i+1)*RISE) for i,d in enumerate(NOSES)]
    centre.extend([(0.,-131.3,5.435),(0.,-130.1,5.435)])
    routes.append(track('field_steps',centre))
    routes.append(track('field_return',centre[::-1]))
    ramp=track('field_step_limit',centre,True)
    ramp['stepFree']=True
    routes.append(ramp)
    routes.append(track('field_post',[(-4.1,-165.,0),(-4.1,-160.,.6)],True))
    for name,side in [('west',-1),('east',1)]:
        both('field_'+name,[(side*.857,y,z) for x,y,z in centre])
        u=.546+side*4.839
        both('field_shoulder_'+name,[(u,-166.2,0.),(u,-161.022,.604),
                              (side*.74,-161.022,.604),(side*.74,-159.78,.906)])
        x=.546+side*18.04
        both('field_room_'+name,[(x,-168.,0.),(x,-158.45,.008),
                         (.546+side*26.41,-158.45,.086),(.546+side*26.41,-159.71,.086)])
        routes.append(track('field_glass_'+name,[(x,-157.,.008),(.546+side*25.,-157.,.086)],True))
        routes.append(track('field_wall_'+name,[(x,-156.,.008),(.546+side*10.4,-156.,.2)],True))
    both('field_garden',centre+[(trail(d),-d,height(d)+.055) for d in range(129,102,-1)])
    both('field_lift',centre[:-2]+[(0.,-132.51,5.435),(13.48,-132.51,5.435),
                                 (18.22,-132.51,5.25),(23.71,-132.51,5.25)])
    for key,x,d,z in [('down',-4.02,157.81,1.208),('up',4.918,154.65,1.812),
                       ('left',-4.49,148.33,3.019),('right',4.941,144.46,3.623)]:
        routes.append(track('field_rail_'+key,[(0.,-d,z),(x,-d,z)],True))
    return routes
