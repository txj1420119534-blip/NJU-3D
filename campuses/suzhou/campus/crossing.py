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
