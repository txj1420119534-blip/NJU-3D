"""Map controls for Suzhou 01. Input convention is east, north in metres.

Only observations used for the fit live here. School images are neither bundled
nor required. NW intersection uses the mean of the two carriageways.
"""
from cmath import phase
from math import degrees, radians, cos, sin, hypot, sqrt
from statistics import mean, median

# Nominal map width 1500 px. Original 3308 x 3544, y down. Road positions from
# the fresh OSM extract. Keep the held-out observations, including outliers.
POINTS = [
    ("昆仑山路西口", 165, 191, "nw"),
    ("宿舍北十字", 426, 286, "1597405505:0"),
    ("西门内", 191, 579, "1597405509:1"),
    ("山北环路", 638, 170, "1596831415:0"),
    ("东门回车", 918, 314, "1596831409:1"),
    ("东操场南", 1158, 679, "1596831417:0"),
    ("东操场北", 1033, 470, "1596831416:1"),
    ("东南弯道", 1355, 963, "1596831414:10"),
    ("北山西路", 556, 285, "1596831415:7"),
    ("山间路西端", 702, 620, "1596831422:-1"),
    ("南雍楼南", 902, 539, "1596831416:0"),
    ("商业水街南", 644, 566, "1597405509:-1"),
    ("科创大厦外环西南", 1114, 913, "1596831419:0"),
    ("科创大厦南路", 1186, 879, "1596831420:4"),
    ("西区南转弯", 540, 1041, "1596831415:40"),
    ("有轨电车 1 号线", 253, 1075, "n13592799618"),
    ("南门双车道北端", 423, 1030, "south"),
    ("有轨电车 2 号线", 980, 280, "n11266918127"),
]
USE = [0, 1, 2, 3, 5, 6, 7, 12, 14]
# Corners of E1F (image 436x895) vs detail of campus guide (native px).
# Last 2 are podium and arcade features, not used for the fit.
EAST = [
    ("南雍西北", 81, 398, 480, 772),
    ("南雍东北", 364, 444, 682, 686),
    ("南雍东南", 364, 776, 823, 896),
    ("西阶西南", 34, 730, 590, 1008),
    ("文正东北", 285, 38, 466, 464),
    ("天枢西南", 74, 345, 464, 749),
    ("天枢西北", 74, 134, 367, 587),
    ("北廊", 153, 94, 409, 560),
]
THRESHOLD = complex(210, -387)
GUIDE = complex(903.3, -385.6)
MASTER = 1500/3308


def tie(features, key):
    if key == "nw":
        return complex(-746.5, 467.5) + complex(*features["origin"])
    if key == "south":
        return (tie(features, "1597405510:1") + tie(features, "1597405511:0"))/2
    if key.startswith("n"):
        return complex(*features["nodes"][key[1:]])
    way, i = key.split(":")
    return complex(*features["ways"][way]["p"][int(i)])


def solve(src, target, labels, selected, m_per_unit=1):
    p = sum(src[i] for i in selected) / len(selected)
    q = sum(target[i] for i in selected) / len(selected)
    a = sum((src[i]-p).conjugate()*(target[i]-q) for i in selected)
    a /= sum(abs(src[i]-p)**2 for i in selected)
    t = q-a*p
    obs = []
    for i, z in enumerate(src):
        d = (z*a+t-target[i])*m_per_unit
        obs.append({"name": labels[i], "fit": i in selected,
                    "dx": round(d.real, 3), "dy": round(d.imag, 3),
                    "r": round(abs(d), 3)})
    stats = {}
    for group in [True, False]:
        err = [o["r"] for o in obs if o["fit"] == group]
        stats["fit" if group else "validation"] = {
            "count": len(err), "rms_m": round(sqrt(mean(x*x for x in err)), 3),
            "median_m": round(median(err), 3), "max_m": max(err)}
    return a, t, {**stats, "scale_m": abs(a)*m_per_unit,
                  "rotation": degrees(phase(a)), "observations": obs}


def calibrate(features):
    a, t, road = solve([complex(x, -y) for n,x,y,k in POINTS],
                       [tie(features, k) for n,x,y,k in POINTS],
                       [p[0] for p in POINTS], USE)
    b, u, east = solve([complex(x, -y) for n,x,y,X,Y in EAST],
                       [complex(X, -Y) for n,x,y,X,Y in EAST],
                       [p[0] for p in EAST], range(6), MASTER * abs(a))
    plain = (THRESHOLD * b + u + complex(1430, -135)) * MASTER
    assert abs(plain-GUIDE) < .1, "review E1F threshold before changing the origin"
    origin = a * GUIDE + t
    return {"epsg":32651, "E0":origin.real, "N0":origin.imag,
            "grid":road, "plan":east, "frame_degrees":degrees(phase(a*b)),
            "anchor":[GUIDE.real,-GUIDE.imag], "entrance":[210,387]}
