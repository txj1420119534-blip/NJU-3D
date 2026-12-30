"""Bamboo courtyard in A16, right crop. Values in the wing frame."""
from link_frame import gates,point

POSE=(-47.801583,-66.508519,1.752793,.023247,-.000483,251.989313,244.314767,464.827269)
CENTRE=-67.2
FRONT=-34.68
HEIGHT,SPAN,SIDE,RETURN=23.731237,12.520476,7.618403,-32.359752
WIDTH=(SPAN-1.812)/8.
GATES=[('A16R','GroveA16',(546,563),POSE)]


def cameras(s):
    gates(s,GATES)
    for key,label,a,b,f in [
        ('BambooShade','竹院 · 北侧通行',(-45.676,-61.755,1.632),(-35.58,-63.412,2.875),20.97),
        ('BambooSide','竹院 · 南座向西',(-33.566,-72.892,1.632),(-47.681,-71.476,3.137),21.369),
        ('BambooInside','竹院 · 从中厅出院',(-27.642,-67.148,1.646),(-45.471,-66.89,1.91),21.485),
        ('BambooOrtho','竹院 · 天光与折角',(-43.869,-69.26,37.924),(-40.761,-67.372,.021),35.48),
        ('BambooRail','竹院 · 俯看院子',(-33.286,-64.631,11.146),(-45.118,-67.803,2.168),18.55)]:
        s.camera(key,label,point(*a),point(*b),f)
