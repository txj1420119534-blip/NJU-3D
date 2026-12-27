"""Independent image observations, never used to deform OSM geometry or place a building."""
import hashlib
import math
from pathlib import Path
import sys

import numpy as np
from shapely.geometry import shape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'du_xia_01'))
from register import SOURCES

# Approximate visual centres read at native resolution on the June 2022 JJC guide.
# Columns are OSM feature ID, check label, image column, row and use in fit.
POINTS = [
    ('w448907848', '量子材料研究中心', 1996, 1269, True),
    ('w350505118', '18 幢', 668, 1496, True),
    ('r6990640', '保卫处', 922, 3080, True),
    ('w99814421', '档案馆', 2046, 3326, True),
    ('w188132828', '15 幢', 2713, 3237, True),
    ('r2553425', '炜华场', 1747, 3958, True),
    ('r2524611', '朱共山楼', 2394, 3967, True),
    ('r11985813', '新传院', 2076, 2382, True),
    ('w448907847', '天文学院', 2116, 1303, False),
    ('w350505119', '21 幢', 1069, 1474, False),
    ('w350505120', '16 幢', 639, 1828, False),
    ('w350505117', '十一餐厅', 781, 1798, False),
    ('w350505116', '第二体育馆', 670, 2102, False),
    ('w350505109', '第二运动场', 931, 2255, False),
    ('w448907855', '科源东', 925, 1981, False),
    ('w448907856', '科源西', 685, 1967, False),
    ('r2534361', '医学院', 1182, 2350, False),
    ('w914244288', '淳朴亭', 1394, 2622, False),
    ('w358289931', '历史学院', 2021, 2564, False),
    ('w99814405', '第八九餐厅', 1341, 2990, False),
    ('r8455051', '校医院', 931, 3181, False),
    ('w99814411', '信息中心', 2204, 3304, False),
    ('w99814430', '档案馆北球场', 2045, 3259, False),
    ('w99814429', '信息中心北球场', 2197, 3241, False),
    ('w188130723', '第十食堂', 2667, 3355, False),
    ('r2534286', '12幢', 2485, 3392, False),
    ('r19169869', '14幢', 2563, 3232, False),
    ('r19169870', '13幢', 2387, 3240, False),
    ('r14737621', '杜厦图书馆', 2134, 3505, False),
    ('w187478948', '行政南楼', 2654, 3926, False),
    ('r2531860', '教学一区', 2047, 4017, False),
    ('r2531861', '教学二区', 1959, 3870, False),
    ('w458031317', '二源广场', 2187, 3808, False),
    ('r13112951', '常州楼', 2683, 4127, False),
    ('w99814436', '7幢', 1517, 3393, False),
]


def compare(data, original=None):
    photo = SOURCES['campus.jpg']
    if original is not None:
        with Path(original).open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != photo['sha256']:
                raise ValueError('Not the referenced June 2022 guide')
    geoms = {item['id']: shape(item['geometry']) for item in data['items']}
    ids = [k for k, *_ in POINTS]
    if len(set(ids)) != len(ids):
        raise ValueError('A fit point cannot be reused in the hold-out set')
    obs = np.array([complex(*geoms[i].centroid.coords[0]) for i in ids])
    pixel = np.array([complex(u,-v) for _, _, u, v, _ in POINTS])
    use = np.array([fit for *_, fit in POINTS])
    a, b = np.linalg.lstsq(np.column_stack((pixel[use], np.ones(use.sum()))),
                           obs[use], rcond=None)[0]
    delta = a*pixel + b - obs
    def describe(values):
        d = np.abs(values)
        return dict(count=len(d), rms_m=round(float(np.sqrt(np.mean(d*d))), 2),
                    median_m=round(float(np.median(d)), 2), max_m=round(float(d.max()), 2))
    readings = []
    for (key,label,u,v,fit),diff in zip(POINTS,delta,strict=True):
        readings.append(dict(id=key,label=label,pixel=[u,v],fit=fit,
                             projected_minus_osm_m=[round(float(z),2) for z in (diff.real,diff.imag)],
                             residual_m=round(float(abs(diff)),2)))
    return dict(source=photo, checked_original=original is not None, attribution=data['attribution'],
                formula='X + iY = a*(u - iv) + b', a=[a.real,a.imag], b=[b.real,b.imag],
                m_per_pixel=round(float(abs(a)),6), yaw_deg=round(math.degrees(np.angle(a)),4),
                fit=describe(delta[use]), holdout=describe(delta[~use]), readings=readings)
