"""The open lawn between Yuhui and the east arm of the entrance drive.

Readings in the 1-05 down face at half its 1024 pixel width. A rough
crown height is used in place of the hidden foot. Heights and the
number of stems within each continuous patch are not measured.
"""
KEY="yuLawn"
# Pixel u/v, approximate height at observation (not total height),
# working ground position and approximate height of the whole plant.
TOPS=(
    (301,15,2.,66.6,-329.9,2.29,"ball"),
    (255,123,2.,62.9,-340.0,2.67,"plume"),
    (287,53,1.2,65.6,-332.8,1.31,"twig"),
    (315,110,1.2,68.7,-338.0,1.42,"twig"),
    (450,62,8.,76.8,-338.0,11.34,"round"),
    (408,71,8.,73.8,-338.8,8.02,"plane"),
    (476,30,7.,79.2,-334.9,9.81,"plane"),
    (118,204,2.,49.9,-348.3,2.89,"plume"),
    (175,235,3.,55.9,-351.1,3.94,"plume"),
    (236,207,7.,61.9,-348.9,9.88,"lime"),
    (335,235,8.,69.4,-350.8,11.77,"round"),
    (332,211,8.,69.1,-349.0,8.71,"plane"),
    (480,236,8.,80.2,-350.3,10.98,"round"),
    (216,294,3.,60.0,-356.4,4.47,"plane"),
    (300,360,7.,67.6,-360.7,11.42,"round"),
    (269,397,7.,65.2,-363.9,8.13,"lime"),
    (258,146,0.,63.2,-341.2,0.,"square"),
    (286,149,0.,66.1,-341.4,0.,"square"),
    (389,25,0.,75.8,-328.6,0.,"cover"),
    (405,24,0.,77.4,-328.4,0.,"cover"),
)
# Unresolved edges of multi-stem stands. Keep the western half open.
EDGES=(
    (67.7,-327.14,2.67,"ball"),(74.81,-332.79,7.48,"plane"),
    (81.6,-340.7,11.58,"round"),(83.78,-335.31,10.69,"plane"),
    (75.02,-340.31,4.83,"lime"),(82.35,-345.9,7.49,"plane"),
    (64.82,-351.16,8.87,"plane"),(66.1,-346.05,4.3,"round"),
    (58.18,-353.46,4.74,"lime"),(65.61,-356.88,4.04,"lime"),
    (69.6,-366.13,8.75,"round"),(71.71,-364.16,7.15,"plane"),
    (54.6,-370.81,6.77,"plane"),(59.23,-371.08,7.97,"round"),
    (76.19,-368.92,8.76,"plane"),(74.71,-358.67,7.18,"round"),
    (73.81,-361.79,4.37,"lime"),(49.03,-371.65,7.27,"plane"),
)


def within(x,y):
    return ((31.95<x<78.31 and -372.81<y<-307.3) or
            (78.31<=x<92.17 and -346.17<y<-307.3))
