"""Centennial lawn in local metres. Coordinates in lawn_fit.py are observations.

Only the old photograph carries a documented EXIF date. A choice between
the aerial readings does not date, or attempt to explain, the covered area.
"""
from math import radians

ARCHIVE=(-290.280031,230.969955,12.537992,-26.704659,12.57641,.705641,534.880761)
BUST={
    "map":(-376.957679,-222.102412,3.963293,radians(-74.75538)),
    "covered":(-377.28739,-221.80750,3.90204,radians(-74.75538)),
    "2018":(-377.,-222.0636,3.761,radians(-53.)),
    "2012":(-293.616571,-225.654426,11.285163,radians(.991344))}
BASE=(1.49142,1.369111)
STAND=(.783003,.708497,1.393689)
HIGH=2.581209
TITLES={"map":"吴有训像 · 校图与竹山斜视候选","covered":"草坪覆盖物 · 两次航拍",
        "2018":"小广场 · 2018 年草坪浮雕石，身份未核",
        "2012":"吴有训像 · 2012 年亭前旧景"}


def metadata(era):
    formal=era in ("map","2012")
    return dict(era=era,source=TITLES[era],site=BUST[era],plinth=STAND if formal else None,
                slab=BASE if formal else None,height_m=HIGH if formal else 2.674 if era=="2018" else None,
                confidence="historical" if era in ("2012","2018") else "aerial estimate")


def grade(s,level):
    # Gentle lawn at the small plaza between the first fork and the
    # monument. The camera observations refer to the pedestal, not the soil.
    level(-391.78,-369.917,-236.49,-220.374,
          3.763+.025*(s.yy+222.)+.009*(s.xx+377.),8.976)
