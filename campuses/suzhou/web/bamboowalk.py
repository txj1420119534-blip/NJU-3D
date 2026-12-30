"""Nanyong west middle courtyard. The old centre line runs into the new bed."""
from bamboo import C,NEAR,FAR,EXTENT,TRUNK,SEAT,OFFSET


def bypass(s,x=-7.58,X=-47.7,y=-67.,Y=-67.):
    d=C+s*5.473+OFFSET*.5
    return [(x,y,0.),(-33.693,y,.004),(-33.693,d,.004),
            (-44.699,d,.004),(-44.699,Y,.004),(X,Y,.014)]


def cases(track):
    out=[]
    def trial(name,points,contact=None,free=True):
        t=track('bamboo_'+name,points,contact is not None,contact)
        t['stepFree']=free
        out.append(t)
    for s,side in ((1,'north'),(-1,'south')):
        route=bypass(s,-17.89,-51.13,C,C)
        trial(side,route)
        trial(side+'_back',route[::-1])
        trial('edge_'+side,[(-41.,C+s*5.56,0.),(-41.,C+s*3.831,0.)],
              (-41.,C+OFFSET+s*EXTENT,.579))
        trial('seat_'+side,[(-44.851,C+s*5.409,0.),(-44.851,C+s*7.087,0.)],
              (-44.851,C+s*SEAT,.612))
    trial('old_axis',[(-7.58,-67.,0.),(-47.7,-67.,0.)],(FAR,-67.,.595))
    trial('west_kerb',[(-47.7,C,0.),(-39.,C,0.)],(NEAR,C,.57))
    trial('trunk',[(TRUNK[0],C+5.55,.004),(*TRUNK,.105)],(*TRUNK,.64),False)
    for i,z in enumerate((5.25,9.52,13.79,18.06),2):
        route=[(-25.839,C,z),(-33.074,C,z),(-33.074,C-4.491,z),
               (-33.074,C+4.522,z),(-25.783,C+4.522,z)]
        trial(f'level_{i}',route)
        trial(f'level_{i}_return',route[::-1])
        trial(f'overlook_{i}',[(-32.99,C,z),(-36.431,C,z)],
              (-34.448+(.0,.213,.617,.391)[i-2],C,.54),False)
    return out
