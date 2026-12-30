"""East footpath to the tip of the deck. Test rails, too."""
from geometry import AXIS,GRID,rotate,mapxy


def cases(track,marsh):
    origin=mapxy(1073.,922.)
    def pos(u,v,z):
        x,y=rotate(u,v,GRID)
        return (*rotate(origin[0]+x,origin[1]+y,-AXIS),z)
    def q(p):return [pos(*a) for a in p]
    run=marsh['link'][::-1]+[[13.21,0.,.0366],[11.04,0.,.1098],
                            [10.96,0.,.112],[-10.29,0.,.112]]
    out=[]
    for j,line in enumerate(marsh['approach']):
        for d in (0.,-.711,.711):
            path=q(line[::-1]+[[x,y+d,z] for x,y,z in run])
            name='wet_'+str(j)+'_'+str(d)
            for suffix,points in [('',path),('_back',path[::-1])]:
                out.append(track(name+suffix,points))
                out.append(dict(track(name+suffix+'_roll',points),stepFree=True))
    for i,(x1,y1,x2,y2) in enumerate([(-8.,0.,-8.,-2.295),(-1.,0.,-1.,2.295),
                                      (-9.,0.,-10.878,0.)]):
        out.append(track('wet_rail_'+str(i),
           [pos(x1,y1,.112),pos(x1+1.51*(x2-x1),y1+1.51*(y2-y1),.112)],
           True,(*pos(x2,y2,.112)[:2],.472)))
    return out
