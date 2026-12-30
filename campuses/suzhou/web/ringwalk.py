"""Join south entry, library, research courts and slope cuts in world space."""
from geometry import AXIS,rotate
from ring_frame import point,GREEN,RED,LANE,TURN
from ring_ramps import profile,SLOPES
from ring_road import Z
from four_frame import point as west
from library_frame import CENTER
from civic import xyz
from south_frame import BASE


def cases(track):
    out=[]
    def pos(p):return *rotate(*p[:2],-AXIS),p[2]
    def path(*points):return [point(x,y,h[0] if h else .042) for x,y,*h in points]
    def line(key,route,flat=True):
        row=list(map(pos,route))
        for k,g in [('',row),('_back',row[::-1])]:
            t=track('ring_'+key+k,g)
            if flat:t['stepFree']=True
            out.append(t)
    def stop(key,a,b,c):
        out.append(track('ring_stop_'+key,[*map(pos,path(a,b))],True,(*pos(path(c)[0])[:2],.829)))
    def gate(k):
        u,v=BASE
        a=u+k*18.167
        return [xyz(CENTER,x,y,z) for x,y,z in [
            (a,v-30.21,.037),(a,v-18.54,.037),(a,v-17.982,.054),
            (a,v+13.291,.054),(a,v+14.39,.059),(a,v+25.33,.059),
            (a,v+34.91,.046),(a,-192.925,.027),(k*39.686,-192.925,.029),
            (k*39.686, -167.822 if k<0 else -172.146, .029)]]
    three=path((-34.451,-13.511),(27.172,-13.522),(74.213,-13.421),
               (81.21,-13.429),(81.209,2.863),(81.199,30.513),(81.175,81.022))
    four=path((-136.314,-9.36),(-177.284,-9.247),(-220.318,-9.294))
    four.extend([west(43.871,y,.056) for y in (-2.731,3.961,29.217)])
    line('from_46_e',gate(1)+three)
    line('from_46_w',gate(-1)+four)
    line('west_lane',path((-124.613,-9.264),(-266.768,-9.298),(-289.764,-9.304),(-291.693,-4.481)))
    line('west_loop',path((-155.821,-8.316),(-151.482,-9.794),(-151.48,-24.917),
                          (-191.48,-24.916),(-191.487,-35.816),(-205.914,-35.816),
                          (-205.846,-9.308),(-222.174,-9.265)))
    line('west_garden',path((-220.103,-9.67),(-220.11,-22.815),(-248.481,-22.813),
                            (-248.911,-23.987),(-271.265,-23.989),(-271.331,-9.326)))
    line('east_garden',path((-44.161,-13.613),(-18.689,-13.618),(-18.694,-20.18),
                            (2.906,-20.183),(2.927,-34.174),(28.151,-34.148),
                            (28.159,-21.194),(56.771,-21.192),(56.769,-13.539),
                            (81.22,-13.463),(81.234,-6.551)))
    line('east_end',path((66.639,-13.411),(98.911,-13.393),(132.928,-13.371),
                         (134.333,-4.681),(135.337,38.151)))
    line('cove',path((127.326,-21.286),(127.315,-13.288),(131.726,-12.349),
                     (135.628,10.115),(177.229,10.116)))
    for key,(x,y),theta,w,d,base,tone in SLOPES:
        def floor(t,r):
            u,v=rotate(t,r,theta)
            return x+u,y+v,profile(t,d,base)+.007
        start=[(TURN,-48.43,Z),(TURN,-29.371,Z),(83.758,-23.122,Z),(86.246,-21.628,Z)]
        if key=='west':start=[(GREEN[0]+1.1,-45.381,Z),(GREEN[0]+1.1,-40.809,Z)]
        line(key+'_cut',path(*start,*[floor(t,-1.12) for t in (0.,2.102,d-2.102,d-.967)]),False)
        stop(key+'_rail',floor(d*.6,.0),floor(d*.6,w*.5+1.22),floor(d*.6,w*.5-.27))
        stop(key+'_end',floor(d-3.691,0.),floor(d+1.87,0.),floor(d-.32,0.))
    line('lane',path((LANE,-33.06,Z),(LANE,-14.227,Z),(LANE,-9.157,.042),
                     (LANE,-3.791,Z),(LANE,25.87,Z),(LANE,31.381,.046),
                     (LANE,34.988,Z),(LANE,64.131,Z),(LANE,68.623,.047)),False)
    return out
