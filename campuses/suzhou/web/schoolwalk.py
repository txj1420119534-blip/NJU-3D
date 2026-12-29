"""Public lobby, gallery, fan-shaped theatres and their thresholds."""
from civicwalk import routes
from civic import SCHOOL


def cases(track):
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
    return routes(track,SCHOOL,paths)
