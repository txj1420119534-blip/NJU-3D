"""Lake auditorium. Step-free inspection means virtual contact tests only."""
from math import pi,cos,sin
from civicwalk import routes
from hall_frame import CENTRE,front_y,SZ


def cases(track):
    lo=.048
    deck=4.398
    mid=(deck+lo)*.5
    plinth=[(-3.41,front_y(y),z*SZ) for y,z in
            [(-51.28,.007),(-43.61,.047),(-38.06,1.481),(-35.03,1.481)]]
    bow=[(-29.46+6.472*cos(t),23.16*sin(t),.071)
         for t in [pi*(1.46-.92*i/61) for i in range(62)]]
    door=[(0.,35.19,.025),(0.,25.12,.044),(0.,20.1,lo),(0.,14.29,lo)]
    paths=[('hall_plinth',plinth,False,False),
           ('hall_west',bow,False,False),
           ('hall_enter',door,False,True),
           ('hall_door',[(4.,25.86,.044),(4.,21.42,lo)],True,False),
           ('hall_core',[(0.,15.74,lo),(0.,8.07,lo)],True,False),
           ('hall_gallery',[(-17.12,11.28,deck),(0.,11.28,deck),
               (17.55,11.28,deck)],False,True)]
    for k in (-1,1):
        side='w' if k<0 else 'e'
        x=14.316*k
        stair=[(x,22.472,lo),(x,21.334,lo),(x,17.512,mid),
               (x,16.252,mid),(x,12.43,deck),(x,11.28,deck)]
        wing=[(18.306*k,11.28,deck),(18.306*k,16.11,deck),
              (20.015*k,16.11,deck),(21.42*k,16.11,deck),(21.42*k,20.714,deck),
              (29.52*k,20.714,deck),(29.52*k,-23.11,deck)]
        path=door[:2]+[(0.,22.46,lo)]+stair+wing
        arcade=[(24.572*k,26.48,.039),(24.572*k,22.47,.034),(24.572*k,-22.88,.034)]
        paths.extend([('hall_arcade_'+side,arcade,False,True),
                      ('hall_terrace_'+side,path,False,False),
                      ('hall_edge_'+side,[(29.52*k,-11.,deck),(32.78*k,-11.,deck)],True,False),
                      ('hall_rail_'+side,[(18.21*k,16.38,deck),(14.9*k,16.38,deck)],True,False),
                      ('hall_step_'+side,stair,True,True)])
    return routes(track,CENTRE,paths)
