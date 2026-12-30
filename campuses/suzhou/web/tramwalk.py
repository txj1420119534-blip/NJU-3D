"""From the two platforms to the public approach of gates 44 and 46."""
import numpy as np
from geometry import rotate,AXIS
from tram_frame import (ENTRY,RAMP,END,PLATFORM,mid,level,place,WALK,
                        ROADS,outside,CROSS,south_link)


def cases(track):
    cases=[]
    def pos(x,y,z=WALK):
        return (*rotate(*place(i,x,y),-AXIS),float(z))
    for i in (49,50):
        for k in (-1,1):
            off=k*(.701 if i==49 else 1.66)
            side='south' if k==-1 else 'north'
            base=ENTRY[i]
            rise=RAMP[i]
            x=np.r_[np.linspace(base,rise,11,endpoint=False),np.linspace(rise,END[i]-.916,34)]
            walk=[pos(u,mid(i,u)+off,level(i,u)) for u in x]
            if i==49:
                street=ROADS[49][0]
                u,v=south_link()
                cross=[pos(-22.176,mid(i,base)+off),pos(-22.513,1.94),pos(-22.512,8.1)]
                path=cross+[pos(j,outside(i,street,j)) for j in np.linspace(-22.5,u,146)]
                path.extend([pos(u,v-.09),pos(u-.168,v+.994,.037)])
            else:
                path=[pos(-26.472,.66+off*.854),pos(-31.957,.24+off*.521),
                      pos(-47.,.752+off*.463),pos(-91.232,.892+off*.374),
                      pos(-94.834,2.383),pos(-98.62,2.472),pos(-98.62,12.914),
                      pos(-120.,12.914,.027),pos(-124.342,12.914,.008)]
            name='tram_'+str(i)+'_'+side
            for j,pts in enumerate([walk,walk[::-1]+path]):
                for end,run in [('',pts),('_back',pts[::-1])]:
                    label=name+('_deck' if not j else '_gate')+end
                    cases.append(track(label,run))
                    cases.append(dict(track(label+'_roll',run),stepFree=True))
            x=END[i]
            cases.append(track(name+'_stop',[walk[-2],pos(x+1.31,mid(i,x)+off,PLATFORM)],
                               True,(*pos(x-.121,mid(i,x)+off)[:2],.429)))
    # A pair of pedestrian approaches either side of the two closed arms.
    # Test the complete pedestrian width, not a path through the glass booths.
    from gate_frame import ARM_X,AXIS_Y
    for side in (-1,1):
        y=AXIS_Y+side*16.122
        lane=AXIS_Y+side*7.143
        mark='island_'+('south' if side<0 else 'north')
        for line,off in enumerate((-.225,.225)):
            path=[(x,y+off,.008) for x in (48.19,42.624,37.423,32.146)]
            for suffix,run in [('',path),('_out',path[::-1])]:
                item=mark+'_'+str(line)+suffix
                cases.append(track(item,run))
                cases.append(dict(track(item+'_roll',run),stepFree=True))
        for suffix,start,end in [('',49.94,43.18),('_out',43.18,49.94)]:
            cases.append(track(mark+'_arm'+suffix,[(start,lane,.053),(end,lane,.053)],
                               True,(ARM_X,lane,.446)))
        # Travel on the outer sidewalks from the gates to the road beyond
        # the bridge. The platform route crosses the north walk separately.
        tie=([(46.,40.874,.008),(51.94,40.864,.036),(54.93,40.824,.041),
              (57.46,41.494,.041),(60.18,42.538,.041),(63.08,43.845,.041),
              (66.18,45.287,.041),(69.33,46.39,.041),(78.,46.32,.041),
              (83.,46.28,.041)] if side<0 else
             [(49.4,73.226,.043),(54.3,73.325,.044),(56.57,74.821,.044),
              (59.94,75.304,.044),(63.4,75.761,.042),(66.18,76.077,.041),
              (68.788,76.263,.041),(78.,76.624,.041),(83.,76.82,.041)])
        path=[(31.45,y,.008),(39.21,y,.008),(43.91,y,.008)]+tie
        for n,delta in enumerate((-.192,.192)):
            shifted=[(x,v+delta,z) for x,v,z in path]
            for suffix,run in [('',shifted),('_in',shifted[::-1])]:
                name=mark+'_bridge_'+str(n)+suffix
                cases.extend([track(name,run),dict(track(name+'_roll',run),stepFree=True)])
        x=63.08 if side<0 else 63.4
        outer,base=(41.863,43.843) if side<0 else (78.121,75.762)
        path=[(x,base,.042),(x,outer+.894*side,.042)]
        for suffix in ('','_roll'):
            name=mark+'_fence'+suffix
            item=track(name,path,True,(x,outer,.736 if suffix else .52))
            if suffix:item['stepFree']=True
            cases.append(item)
    return cases
