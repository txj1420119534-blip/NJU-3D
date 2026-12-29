"""Estimated raised pedestrian crossings next to the teaching building.

Links meet the low-level office forecourt and longitudinal walkway. Height
corresponds to the generated road surfaces, not surveyed curb heights.
"""
from civic import SCHOOL


def table(m,x0,x1,y0,y1,top,base,run,finish='asphalt'):
    m.slab(finish,x0,y0,x1,y1,base-.119,top)
    for direction,y in [(-1,y0),(1,y1)]:
        u=y+direction*run
        m.inclined(finish,[(x0,y),(x1,y),(x1,u),(x0,u)],(top,top,base,base),.133)


def school(s):
    p=s.site('09_roads','teaching_crossing','教学楼人行衔接',*SCHOOL)
    table(p,-136.836,-131.492,-2.41,2.89,.039,-.059,2.431,'walk')
    for x0,x1,y,h in [(34.038,39.463,.26,.048),(34.61,40.36,-46.82,.046)]:
        table(p,x0,x1,y-2.617,y+2.617,h,-.038,2.324)
        for j in range(6):
            x=x0+.276+(x1-x0-.687)*j/5
            p.slab('line',x-.18,y-2.11,x+.18,y+2.11,h-.008,h+.004)
    p.slab('walk',39.776,-48.911,42.417,-44.756,-.217,.039)


def library(s):
    from library_frame import CENTER
    from geometry import SCALE
    p=s.site('09_roads','library_crossing','图书馆北庭与中轴过街',*CENTER)
    x=(424.-CENTER[0])*SCALE
    p.slab('walk',x-3.371,44.392,x+3.371,62.48,-.227,.036)
    for j,v in enumerate((783.,737.)):
        y=(CENTER[1]-v)*SCALE
        a,b=y-3.392,y+3.392
        p.slab('walk',x-2.798,a,x+2.798,b,-.172,.051)
        for i in range(7):
            h=y+.852*(i-3)
            p.slab('line',x-2.199,h-.167,x+2.199,h+.167,.043,.056)
        for u in (-1,1):
            w=x+u*2.798
            r=w+u*2.16
            p.inclined('slate',[(w,a),(r,a),(r,b),(w,b)],(.051,-.038,-.038,.051),.146)
            if u<0 and not j:continue
            h=b if u>0 else a
            z=h+u*2.761
            p.inclined('walk',[(x-2.686,h),(x+2.686,h),(x+2.686,z),(x-2.686,z)],
                       (.051,.051,-.059,-.059),.188)
