"""Independent height checks on the two sides of the library pond.

After lake.py, run with the same Python environment:
    .venv/bin/python -I campuses/xianlin/registration/lake_levels.py \
        build/lake-check/report.json build/lake-check/levels.json

No images required. References, scales, projection and axis definition follow
lake.py and lake_obs.py. Extra reading of 418331 @70 s (1600 × 900):
https://www.nju.edu.cn/info/3401/418331.htm . Only architectural edges used.
The waterline varies. Values are approximate differences, not absolute heights.
"""
from pathlib import Path
import argparse
import json
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lake

# Upper-left origin. L09, original wall, before the lower boardwalk.
# u, coping, visible water edge. Edge contrast weak at the far shore.
OLD = [[395,407,446], [580,405,439], [730,404,436], [900,403,428],
       [1000,402,424], [1189,399,416]]

# L23, u, coping, rail and timber. Corner and building are farther from the
# camera than this rail, so use two vertical planes to evaluate the heights.
WEST = [[454,690,708,738], [521,689,707,734], [615,688,705,731],
        [698,687,704,729], [776,686,702,726], [1035,684,695,713]]

# L16, u, rail, deck rim, girder bottom, reflection of bottom, reflection
# of rim. Read on the distant side of the bank lamp in a 3840 × 2160 still.
# The edge in reflection is diffuse. The midpoint is a local approximation.
EAST = [[1300,1345,1559,1631,1666,1751], [1400,1348,1563,1635,1665,1751],
        [1500,1351,1568,1639,1665,1750], [1600,1354,1573,1645,1664,1750],
        [1700,1357,1578,1650,1663,1750], [1800,1360,1587,1656,1662,1749]]


def river_levels(cameras, wall):
    def z(key, points, x):
        return lake.intersect(cameras[key], key, points, x, 0)[:, 2]

    old = np.array(OLD)
    west = np.array(WEST)
    runs = []
    for dx in (0., -.5, .5):
        x = wall + dx
        old_wall = z('L09', old[:, [0,1]], x) - z('L09', old[:, [0,2]], x)
        cap = z('L23', west[:, [0,1]], x)
        for w in (2.15, 1.6, 2.8):
            rail = z('L23', west[:, [0,2]], x+w)
            deck = z('L23', west[:, [0,3]], x+w)
            runs.append(dict(wall_x_m=x, assumed_walk_m=w, old_cap_water_m=old_wall,
                             cap_deck_m=cap-deck, guard_m=rail-deck))

    reflection = {}
    for k in ('L09', 'L9'):
        t = lake.VIEWS[k]['ties']
        virtual_z = z(k, [t['oldRefl'][:2]], 62.8)[0]
        water_z = (virtual_z+23.95)/2.
        coping = z(k, [t['out'][:2]], wall)[0]
        reflection[k] = dict(cap_water_m=coping-water_z,
                             apparent_coping_m=coping, apparent_water_m=water_z)

    def spread(tag):
        return np.quantile([r[tag] for r in runs], [.05, .50, .95])

    return dict(profiles=runs[0], reflection=reflection, across_wall_and_width_P05_50_95_m={
        tag:spread(tag) for tag in ('old_cap_water_m', 'cap_deck_m', 'guard_m')})


def ratio_checks():
    _,rail,deck,under,mirror_under,mirror_deck = np.transpose(EAST)
    freeboard1 = ((mirror_under+under)*.5-deck)/(deck-rail)
    freeboard2 = (mirror_deck-deck)*.5/(deck-rail)
    # 418331 @70 s, u=830. 1.05 m guard assumed, without full resection.
    coping_to_deck = (638.-285.)/(638.-411.)
    return {str(h):dict(east_deck_water_from_soffit_m=freeboard1*h,
                        east_deck_water_from_rim_m=freeboard2*h,
                        west_coping_deck_418331_m=coping_to_deck*h)
            for h in (1., 1.05, 1.12)}


def nozzles(cameras, water, offset):
    """Fit a row parallel to library Y. No annual stability of water assumed
    outside this sensitivity check. At a given pixel, x is affine in height.
    """
    observed = {**lake.JETS, 'L5':lake.AERIAL_JETS}

    def xy(k, h):
        return lake.intersect(cameras[k], k, observed[k], water+h)[:, :2]

    def estimate(hold):
        samples = []
        for k in observed:
            if k == hold:
                continue
            origin = xy(k, 0.)[:, 0]
            slope = xy(k, 1.)[:, 0]-origin
            samples.append(np.column_stack([np.ones(len(slope)), -slope, origin]))
        a = np.concatenate(samples)
        (x,h), _, rank, _ = np.linalg.lstsq(a[:, :2], a[:, 2], rcond=None)
        if rank != 2:
            raise ValueError('No common nozzle axis could be determined')
        points = {k:xy(k, h) for k in observed}
        y = np.concatenate([v[:, 1] for k,v in points.items() if k != hold])
        # Absolute height in the fitted frame includes facade modelling error.
        # Retain only the difference to the apparent waterline for scene work.
        return dict(head_above_apparent_water_m=h, axis_local_x_m=x,
                    shifted_axis_x_m=x+offset[0], shifted_visible_y_m=np.array([y.min(),y.max()])+offset[1],
                    axis_rms_m={k:np.sqrt(np.mean((v[:,0]-x)**2)) for k,v in points.items()},
                    held_out=hold)

    return {k or 'all':estimate(k) for k in [None,*observed]}


def run(src, dst):
    raw = json.loads(src.read_text(encoding='utf8'))
    params = raw['parameters']
    off = raw['offset_local_m']
    out = dict(
        offset_local_m=off, ratios_by_assumed_guard_m=ratio_checks(),
        notes=[
            '馆东岸的低栈道位于湖西，雪景拍到的木桥位于湖东。湖岸压顶为局部落差的比较基准。',
            '量读剖面的分位值来自同片取点、墙线±0.50 m、栏距1.60/2.15/2.80 m 扰动，不是独立置信区间。',
            '倒影近似取同物点沿立面铅垂对称。雪片远摄仅作比例检查，灯脚与水际不可混用。',
            '建筑轮廓与相机约束关联。仅楼体定姿也沿用联合解的墙线，喷头试算采用跨季共同水面假设。',
            '喷头留出检查未用该片拟合轴线。各片轴向残差有偏，不能据此断言喷头数量、精确间距与固定水位。',
            'shifted 字段已计入 lake.py --offset 指定的局部轴平移，未转到校区世界轴。'],
    )
    for fit in ('photo_fit', 'building_only'):
        cameras = {k:np.array(v['local_camera']) for k,v in raw[fit].items()}
        out[fit] = dict(levels=river_levels(cameras, params['quay_east_x']),
                        jets=nozzles(cameras, params['water_apparent_z'], off))
        print(fit, out[fit]['levels']['across_wall_and_width_P05_50_95_m'])
        print('Jets', out[fit]['jets']['all'])
    lake.write(dst, out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('src', type=Path)
    parser.add_argument('dst', type=Path)
    args = parser.parse_args()
    run(args.src, args.dst)
