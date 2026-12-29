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
