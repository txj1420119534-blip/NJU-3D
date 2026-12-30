"""Routes through the two halls of #37 in the Ren court grid."""
from ren_frame import east
from seventeen_frame import ENTRY,DECK,stair_xy,stair_z,STAIR_LENGTH,FLIGHT,LAND

SOUTH=[(55.10,35.32),(55.10,46.29),(50.15,49.15),(50.15,60.81),
       (45.41,68.029),(45.41,78.65),(42.53,80.62)]
GROUND=SOUTH+[(26.8,80.62),(26.8,88.67),(20.24,88.67)]
HIGH=[(31.56,80.62),(42.946,80.62),(42.946,74.01),
      (46.31,71.96),(46.31,60.81),(51.65,60.81),(51.65,48.14),(56.16,48.14)]
TOP=[(31.56,88.67),*HIGH]
NORTH=[(26.80,88.67),(26.80,97.47),(20.61,97.47),(20.61,120.33)]


def trip():
    return [*GROUND,'seventeen/2',*TOP]


def cases(track):
    out=[]
    def run(key,route,roll=True):
        line=[(*east(x,y),z) for x,y,z in route]
        for suffix,pts in [('',line),('_back',line[::-1])]:
            for mode in ((False,True) if roll else (False,)):
                item=track('meal17_'+key+suffix+('_roll' if mode else ''),pts)
                item['stepFree']=mode
                out.append(item)
    def planar(key,points,z):
        run(key,[(*a,z) for a in points])
    def barrier(key,a,b,hit,z,limit,mode=False):
        x,y=hit
        item=track('meal17_'+key,[(*east(*a),z),(*east(*b),z)],True,(*east(x,y),limit))
        item['stepFree']=mode
        out.append(item)
    planar('ground',GROUND,ENTRY)
    planar('both',GROUND[:-1]+NORTH[1:],ENTRY)
    planar('upper',[GROUND[-1],*TOP],DECK)
    planar('arcade',[(39.369,60.81),(50.15,60.81)],ENTRY)
    planar('north_door',[(13.72,97.47),(20.61,97.47)],ENTRY)
    planar('north_deck',[(20.24,88.67),(20.24,114.73)],DECK)
    way=[(*stair_xy(t),stair_z(t)) for t in [STAIR_LENGTH+1.133,STAIR_LENGTH,
         FLIGHT+LAND,FLIGHT,0.,-1.193]]
    run('flight',[*way,(*HIGH[0],DECK),(31.56,88.67,DECK)],False)
    barrier('closed_gate',(20.24,88.67),(17.1,88.67),(18.26,88.67),DECK,.68,True)
    barrier('upper_glass',(46.31,67.),(58.4,67.),(55.31,67.),DECK,1.53)
    barrier('rail',(37.9,81.1),(37.9,76.81),(37.9,77.46),DECK,.74)
    barrier('noslope',stair_xy(STAIR_LENGTH+1.154),stair_xy(FLIGHT),stair_xy(STAIR_LENGTH),
            ENTRY,.799,True)
    return out
