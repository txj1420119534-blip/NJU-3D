"""Test continuity on the modelled driveway. No public pedestrian access implied."""
from garage_drive import W,sample,stations,TOTAL
from garage_frame import LEVEL
import garagewalk


def cases(track):
    out=[]
    def both(key,row):
        for suffix,path in [('',row),('_back',row[::-1])]:
            out.append(track('drive_'+key+suffix,path))
    for j,u in enumerate((-2.439,0.,2.439)):
        # Sample both edges of the turn as well as the centre.
        path=[sample(s,u) for s in stations()]+[sample(TOTAL+31.435,u)]
        both('aisle_'+str(j),path)
        if j==1:
            # West aisle to the lower garden threshold, through the existing garage.
            both('garden',path+[(-18.339,-86.815,LEVEL)]+garagewalk.through()[6::-1])
    for name,s in [('outside',8.117),('portal',24.237),('bend',37.612),('inside',51.548)]:
        for side,j in [('right',-1),('left',1)]:
            row=[sample(s,j*u) for u in (1.436,W+.448)]
            out.append(track('drive_stop_'+name+'_'+side,row,True,(*sample(s,j*W)[:2],.49)))
    return out
