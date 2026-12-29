"""Independent witness path for the stair, its two gallery doors and railing."""
# The walker does not read the generating station or section arrays.
LOW=[(8.91,-99.69,0.),(8.76,-97.38,.016),(8.92,-94.98,.016),
     (10.28,-90.28,2.306),(10.994,-87.81,2.306),(11.12,-85.77,2.306),
     (10.74,-82.26,4.005),(10.09,-79.69,5.25),(9.42,-77.14,5.25)]
HIGH=[(9.12,-75.36,5.25),(7.876,-71.41,7.221),(7.11,-68.61,7.221),
      (7.16,-66.93,7.221),(8.43,-62.19,9.52),(8.85,-59.38,9.52)]


def exits(both):
    both('floating_second',LOW+[(13.6,-77.14,5.25),(16.8,-77.14,5.25),
                               (16.8,-73.98,5.25),(23.64,-73.98,5.25)])
    both('floating_third',LOW+HIGH+[(11.37,-59.38,9.52),(16.,-59.97,9.52),
                                    (22.9,-60.17,9.52)])
    for name,d in [('outer',.473),('inner',-.473)]:
        both('arc_'+name,[(x+d,y,z) for x,y,z in LOW[2:]+HIGH])
    both('arc_gallery',[(15.93,-80.88,5.25),(15.93,-63.23,5.25)])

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
    both('court_to_stair',[(63.,-85.,.015),(16.96,-85.,.018),(16.96,-99.82,.018),
                           (8.87,-99.82,.015)]+LOW+HIGH)
    both('court_to_studio',[(62.,-85.,.015),(16.96,-85.,.018),(16.96,-99.82,.018),
                            (1.31,-99.82,.018),(1.31,-61.71,.0)],True)
    both('court_overpass',[(47.,-69.08,9.52),(49.25,-69.08,9.52),
                           (49.25,-102.5,9.52),(44.,-102.5,9.52)],True)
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
