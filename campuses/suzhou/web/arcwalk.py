"""Independent witness path for the stair, its two gallery doors and railing."""
# The walker does not read the generating station or section arrays.
LOW=[(6.92,-97.86,0.),(6.92,-100.71,.016),(6.92,-104.71,1.863),
     (6.92,-106.12,1.863),(9.14,-106.12,1.863),(9.14,-104.71,1.863),
     (9.14,-101.05,3.557),(9.53,-98.25,3.557),(10.77,-94.62,5.25),(11.39,-92.13,5.25)]
HIGH=[(11.15,-89.18,5.25),(10.37,-87.19,6.21),(9.3,-85.13,7.221),
      (8.08,-82.51,7.221),(7.98,-80.4,7.221),(8.60,-77.91,8.38),
      (9.32,-75.46,9.52),(9.56,-73.83,9.52)]


def exits(both):
    both('floating_second',LOW+[(13.6,-92.13,5.25),(16.8,-92.13,5.25),
                               (16.8,-96.58,5.25),(22.164,-96.58,5.25),
                               (22.164,-104.043,5.25),(24.552,-104.043,5.25),
                               (24.552,-101.888,5.25)])
    both('floating_third',LOW+HIGH+[(12.7,-73.87,9.52),(16.,-73.98,9.52),
                                    (22.9,-73.98,9.52)])
    for name,d in [('outer',.473),('inner',-.473)]:
        both('arc_'+name,[(x+d,y,z) for x,y,z in LOW+HIGH])
    both('arc_gallery',[(15.93,-80.88,5.25),(15.93,-63.23,5.25)])
    both('arc_half_landing',[(6.678,-108.54,1.863),(6.97,-106.124,1.863),
                             (9.49,-106.127,1.863)]+LOW[5:])

def court(track,street=False):
    """Independent axes from the plan. Both grade and overpass are traversed."""
    checks=[]
    def both(name,pts,free=False,stop=False):
        for suffix,points in [('',pts),('_back',pts[::-1])]:
            q=track(name+suffix,points,stop)
            if free:q['stepFree']=True
            checks.append(q)
    for y in (-85.02,-85.79,-84.14):
        both('east_mid_'+str(round(-y*100)),[(64.75,y,.04),(61.77,y,.015),(18.61,y,.015),(16.96,y,.018)],True)
    if street:
        both('east_mid_street',[(65.17,-92.,.041),(65.17,-85.,.041),
                                (64.16,-85.,.039),(61.77,-85.,.015),(17.61,-85.,.018)],True)
        both('east_mid_sidewalk',[(65.17,-92.,.041),(65.17,-78.409,.041)],True)
    both('court_to_stair',[(63.,-85.,.015),(16.96,-85.,.018),(16.96,-97.86,.018),
                           (8.87,-97.86,.015)]+LOW+HIGH)
    both('court_to_studio',[(62.,-85.,.015),(16.96,-85.,.018),(16.96,-97.86,.018),
                            (1.31,-97.86,.018),(1.31,-61.71,.0)],True)
    both('court_overpass',[(47.,-69.08,9.52),(49.25,-69.08,9.52),
                           (49.25,-102.5,9.52),(44.,-102.5,9.52)],True)
    both('arc_proscenium',[(1.31,-98.82,0.),(1.31,-111.65,.0),
                             (13.73,-111.65,.0),(13.73,-98.82,.0)],True)
    both('arc_seat',[(1.31,-101.31,0.),(6.83,-101.31,.29)],False,True)
    both('arc_wall',[(6.92,-102.46,.93),(9.14,-102.46,3.06)],False,True)
    both('arc_guard',[(6.92,-106.87,1.863),(6.92,-111.4,1.863)],False,True)
    both('arc_south_wing',[(16.16,-111.42,5.25),(16.16,-92.14,5.25),
                           (11.37,-92.14,5.25)],True)
    for j,z in enumerate((5.25,9.52)):
        both('arc_balcony_'+str(2+j),[(22.,-73.98,z),(16.042,-73.98,z),
                                     (16.042,-96.58,z),(22.13,-96.58,z)],True)
        both('arc_front_'+str(2+j),[(16.25,-80.31,z),(20.22,-80.31,z),
                                    (20.22,-89.94,z),(16.25,-89.94,z)],True)
        both('arc_solid_'+str(2+j),[(16.25,-85.,z),(20.22,-85.,z)],False,True)
    both('east_mid_glass',[(16.96,-81.52,.018),(23.9,-81.52,.015)],False,True)
    both('east_mid_cross',[(35.382,-92.821,.005),(35.382,-77.278,.005)],True)
    checks.append(track('old_overpass_closed',[(40.28,-72.28,9.52),(40.28,-78.34,9.52)],True))
    checks.append(track('old_overpass_closed_back',[(40.28,-98.32,9.52),(40.28,-90.93,9.52)],True))
    return checks
