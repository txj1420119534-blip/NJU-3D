"""Public lobby, gallery, fan-shaped theatres and their thresholds."""
from civicwalk import routes
from civic import SCHOOL
from math import ceil


def cases(track,exterior,roads):
    bottom=.057
    top=4.913
    aisle=[(-94.,.42,bottom),(-73.1,.42,bottom),(-73.1,7.201,bottom),
           (-44.5,7.201,bottom)]
    gallery=[(-77.634,11.54,top),(-89.7,11.54,top),
             (-89.7,-22.11,top),(-49.8,-22.11,top)]
    paths=[('school_aisle',aisle,False,True),
           ('school_loop',gallery,False,True),
           ('school_guard',[(-89.72,3.42,top),(-82.9,3.42,top)],True,False),
           ('school_glass',[(-48.3,3.82,bottom),(-41.8,3.82,bottom)],True,False),
           ('school_chair',[(-70.8,4.27,bottom),(-65.12,4.27,bottom)],True,False)]
    for j,y in enumerate((12.031,15.009)):
        line=[(-72.24,8.373,bottom),(-72.24,y,bottom),(-55.1,y,bottom),
              (-46.26,y,top),(-44.819,y,top),(-44.819,18.3,top),(-77.634,18.3,top)]
        paths.extend([('school_escalator_'+str(j),line+gallery,False,False),
                      ('school_step_'+str(j),line,True,True)])
    if exterior:outdoor(paths,aisle,roads)
    return routes(track,SCHOOL,paths)


def outdoor(paths,aisle,roads):
    from lecture import local,FLIGHTS,F,STOREY,SLOTS,FRONT,ROW,RISE,COUNT
    through=[(-129.35,.42,.034),(-99.78,.42,.048)]+aisle+[
         (-41.442,7.201,.041),(-41.442,.42,.041),(32.941,.42,.033)]
    street=[(-35.71,-61.925,.033),(-35.71,-28.17,.041),
            (-35.71,28.17,.041),(-35.71,62.343,.033)]
    paths.extend([('school_axis',through,False,True),('school_street',street,False,True),
                  ('school_gate',[(-99.61,8.745,.048),(-93.71,8.745,.057)],True,False)])
    if roads:
        from civic import OFFICE,PODIUM
        from geometry import SCALE
        from civicwalk import office_paths
        link=[(-134.21,-17.35,-.059),(-134.21,-4.83,-.059),
              (-134.21,-2.37,.039),(-134.21,.42,.039)]
        road=[(36.8,.42,.048),(36.8,-2.37,.048),(36.8,-4.65,-.038),
              (36.93,-42.05,-.038),(36.93,-44.81,.046),
              (36.93,-46.82,.046),(44.2,-46.82,.029),(55.892,-46.82,.029)]
        ramp=next(line for key,line,*_ in office_paths() if key=='office_switchback')
        office=[(x+(OFFICE[0]-SCHOOL[0])*SCALE,y-(OFFICE[1]-SCHOOL[1])*SCALE,z+PODIUM)
                for x,y,z in ramp]
        paths.append(('school_to_office',link+through+road+office,False,True))
    for k in (-1,1):
        paths.append(('school_colonnade_'+str(k),[(-122.,58.82*k,.046),
                     (-41.1,58.82*k,.046)],False,True))
    def arc(k,r,t,u,b,h=0.):
        n=ceil(abs(u-t))
        return [(*local(k,r,t+(u-t)*j/n),b+j*h/n) for j in range(n+1)]
    step=[]
    for i,(a,b) in enumerate(FLIGHTS):
        z=F+STOREY*i
        if not i:step+=arc(1,25.65,a-5.,a,z)
        step+=arc(1,25.65,a,b,z,STOREY)[1:]+arc(1,25.65,b,b+10.,z+STOREY)[1:]
    cstreet=[(*local(1,r,102.9),z) for r,z in [(15.73,.033),(19.44,.033),(22.27,F)]]
    cstreet+=arc(1,22.27,102.9,85.,F)[1:]
    paths.extend([('school_c_from_garden',cstreet,False,True),
                  ('school_c_ascent',cstreet+step,False,False),
                  ('school_c_step',step,True,True),
                  ('school_c_glass',[(*local(1,r,92.2),.033) for r in (16.,22.)],True,False),
                  ('school_c_well',[(*local(1,r,96.273),F+STOREY)
                                    for r in (22.,25.62)],True,False)])
    for k in (-1,1):
        line=arc(k,23.87,71.,86.,F)
        line+=arc(k,26.012 if k<0 else 22.61,86.,158.,F)
        line+=arc(k,23.87,158.,172.,F)
        paths.append(('school_fan_'+str(k),line,False,True))
    for j,(a,b) in enumerate(SLOTS):
        t=(a+b)*.5
        stair=[(*local(-1,26.012,t),F)]
        for i in range(COUNT+1):
            stair.append((*local(-1,FRONT+ROW*i,t),F+RISE*i))
        stair.append((*local(-1,38.635,t),F+COUNT*RISE))
        paths.extend([('school_d_ascent_'+str(j),stair,False,False),
                      ('school_d_step_'+str(j),stair,True,True)])
    rear=arc(-1,38.767,95.893,148.26,F+RISE*COUNT)
    paths.extend([('school_d_top',rear,False,True),('school_d_rail',[
                 (*local(-1,r,132.5),F+COUNT*RISE) for r in (38.81,41.8)],True,False)])
