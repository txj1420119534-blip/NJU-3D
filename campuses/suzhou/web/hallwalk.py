"""Lake auditorium. Step-free inspection means virtual contact tests only."""
from math import pi,cos,sin
from civicwalk import routes
from hall_frame import CENTRE,DECK,PLINTH,HX,OUTER,foot,curve,INSET


def cases(track):
    lo=.048
    deck=DECK
    mid=(deck+lo)*.5
    u=-3.41
    plinth=[(u,-49.208,OUTER),(u,foot(u)-.252,OUTER),
            (u,curve(u)-INSET+.23,PLINTH),(u,curve(u)-.701,PLINTH)]
    bow=[(-32.98+6.472*cos(t),23.16*sin(t),.071)
         for t in [pi*(1.46-.92*i/61) for i in range(62)]]
    door=[(0.,35.19,.025),(0.,25.12,.044),(0.,20.1,lo),(0.,14.29,lo)]
    paths=[('hall_plinth',plinth,False,False),
           ('hall_north',bow,False,False),
           ('hall_enter',door,False,True),
           ('hall_door',[(4.,25.86,.044),(4.,21.42,lo)],True,False),
           ('hall_core',[(0.,15.74,lo),(0.,8.07,lo)],True,False),
           ('hall_gallery',[(-17.12,11.28,deck),(0.,11.28,deck),
               (17.55,11.28,deck)],False,True)]
    for k in (-1,1):
        side='n' if k<0 else 's'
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
                      ('hall_edge_'+side,[(29.52*k,-11.,deck),((HX+1.632)*k,-11.,deck)],True,False),
                      ('hall_rail_'+side,[(18.21*k,16.38,deck),(14.9*k,16.38,deck)],True,False),
                      ('hall_step_'+side,stair,True,True)])
        rear=[(17.442*k,-47.988,OUTER),(17.442*k,foot(17.442)-.276,OUTER),
              (17.442*k,curve(17.442)-INSET+.269,PLINTH),(17.442*k,-35.129,PLINTH),
              (12.721*k,-35.129,PLINTH),(12.721*k,-34.392,PLINTH),
              (12.721*k,-28.767,deck),(12.721*k,-28.456,deck),
              (24.43*k,-28.431,deck),(24.43*k,-22.933,deck),
              (24.62*k,-22.932,deck),(29.41*k,-22.942,deck),
              (29.401*k,-12.176,deck),(29.406*k,28.254,deck)]
        paths.extend([('hall_memorial_'+side,rear,False,False),
                      ('hall_risers_'+side,rear[:3],True,True)])
    paths.extend([('hall_balcony',[(29.48,19.554,deck),(29.472,28.399,deck),
                 (-29.49,28.381,deck),(-29.486,20.449,deck)],False,True),
                 ('hall_copper',[(0.,curve(0.)-1.893,PLINTH),(0.,curve(0.)+1.152,PLINTH)],True,False)])
    return routes(track,CENTRE,[(key,[(y,-x,z) for x,y,z in path],stop,flat)
                  for key,path,stop,flat in paths])
