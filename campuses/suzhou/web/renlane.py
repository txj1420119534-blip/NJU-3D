"""Exercise the river side entrances independently of the street mesh."""
from ren_frame import east


RING=[(76.49,30.14),(75.22,37.47),(74.31,44.69),(73.31,53.14),
      (71.64,59.31),(69.68,62.85),(63.25,71.03),(55.58,80.06),
      (50.01,87.12),(44.22,95.77),(39.1,104.85),(34.52,114.2),
      (30.63,122.16),(26.79,127.85),(23.45,131.7),(16.,138.96),
      (7.27,144.64),(1.51,147.92)]
BACK=[(1.51,147.92),(1.51,124.13),(20.61,123.95),(20.61,109.31)]
CENTER=[(55.58,80.06),(49.38,80.52),(41.61,80.62),(26.8,80.62),
        (26.8,88.67),(20.24,88.67)]
NORTH=[(30.63,122.16),(25.13,123.31),(20.61,123.95),(1.51,124.13),
       (-10.16,125.17),(-14.694,126.36),(-20.21,126.36),(-20.21,126.66)]


def cases(track):
    out=[]
    def walk(name,row):
        for suffix,points in [('',row),('_back',row[::-1])]:
            for roll in (False,True):
                key='ren_lane_'+name+suffix+('_roll' if roll else '')
                t=track(key,[(*east(x,y),.043) for x,y in points])
                t['stepFree']=roll
                out.append(t)
    walk('bend',RING)
    walk('island',BACK)
    walk('clinic',NORTH)
    walk('arcade',CENTER)
    walk('roof',[(75.29,36.44),(68.53,36.44),(64.22,36.44),(63.23,36.25),
                 (55.1,36.25),(55.1,41.17)])
    walk('courtyard',[NORTH[2],NORTH[3],(-10.71,125.15),(-10.71,116.52),(-20.21,116.52)])
    # Keep both earlier straight-line failures as negative controls. The
    # supporting columns are not to be removed to make the walks pass.
    for key,a,b,post in [('clinic',(-11.22,125.17),(-15.72,125.17),(-13.52,124.968)),
                         ('roof',(59.36,37.57),(55.32,37.57),(56.879,37.498))]:
        for roll in (False,True):
            case=track('ren_lane_pier_'+key+('_roll' if roll else ''),
                       [(*east(x,y),.047) for x,y in [a,b]],True,(*east(*post),.723))
            case['stepFree']=roll
            out.append(case)
    return out
