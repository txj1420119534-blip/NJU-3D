"""Orthographic slices through an assembled XLstage2 scene.

Read the committed local coordinate transformations. Extract actual mesh cuts
in metres before simplifying for printing. A..D have exaggerated vertical
scale. E..F are true scale, including library stairs and five floor levels.
"""

from pathlib import Path
import argparse
from collections import defaultdict
import sys
import math
import json
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str((ROOT / 'film/miniature').resolve())]
import cache
import form
import plan as pl
from ground import dem
from alignment import OFFSET, YAW
from plan import (
    DARK,
    PAPER,
    LIGHT,
    ORANGE,
    BOOK,
    SANS,
    MONO,
    coord_text,
    rule,
    rect,
    path,
    ellipse,
    get_site,
)


class Section:
    def __init__(self, key, origin, direction, tmin, tmax, scale, height, vscale, title, names):
        self.key = key
        self.xy = np.asarray(origin, dtype='d')[:2]
        self.d = np.asarray(direction, dtype='d')[:2].copy()
        self.d /= np.linalg.norm(self.d)
        self.n = self.d[::-1] * (-1.0, 1.0)
        self.from_ = tmin
        self.to = tmax
        self.mid = (tmin + tmax) * 0.5
        self.xscale = 1000.0 / scale
        self.base = height
        self.yscale = 1000.0 / vscale
        self.is_large = scale < 1000.0
        self.title = title
        self.named = names
        self.layers = defaultdict(list)
        self.parts = defaultdict(int)
        self.top = 0.0

    def xy_at(self, u):
        return self.xy + np.asarray(u)[..., None] * self.d

    def grid(self, coords):
        p = coords[..., :2] - self.xy
        return p @ self.d, p @ self.n

    def mm(self, u, z):
        return 212 + (u - self.mid) * self.xscale, self.base - self.yscale * z


def layout():
    a = math.radians(YAW)
    along = (-math.sin(a), math.cos(a))
    across = (along[1], -along[0])
    c = np.array(OFFSET[:2])
    return [
        Section(
            'A',
            c,
            along,
            -574,
            1326,
            5200,
            112,
            1300,
            '中轴与山脊',
            [
                (-442, '南门'),
                (-266, '教学区'),
                (-69, '水岸'),
                (47, '杜厦'),
                (265, '文科组团'),
                (825, '北部山地'),
            ],
        ),
        Section(
            'B',
            c + np.array(along) * 25,
            across,
            -975,
            505,
            4000,
            195,
            1000,
            '东西两岸',
            [
                (-584, '生活区'),
                (-376, '水岸步道'),
                (-222, '敬文'),
                (-8, '杜厦'),
                (124, '湖东岸'),
                (286, '星云楼'),
            ],
        ),
        Section(
            'C',
            (-675.4, 0),
            (0, 1),
            -496,
            1404,
            5200,
            278,
            1300,
            '西侧学院与北区',
            [
                (184, '校医院'),
                (390, '环境学院'),
                (491, '化学楼'),
                (565, '香雪海园'),
                (715, '第二运动场'),
                (995, '北区公寓'),
            ],
        ),
        Section(
            'D',
            (0, 904.0),
            (1, 0),
            -963,
            517,
            4000,
            361,
            2000,
            '北区与天文台',
            [(-826, '北区南缘'), (-494, '研发区南侧'), (-194, '山地'), (31, '天文台'), (269, '校外林地')],
        ),
        Section(
            'E',
            c + np.array(across) * (-2.45),
            along,
            -62,
            103,
            450,
            459,
            450,
            '南入口纵向切片',
            [(-38, '台阶'), (-13, '入口'), (8, '大厅'), (26, '中庭'), (48, '馆内'), (85, '北侧')],
        ),
        Section(
            'F',
            c + np.array(along) * 25,
            across,
            -91,
            74,
            450,
            548,
            450,
            '图书馆横向切片',
            [(-59, '西翼'), (-30, '西部书架区'), (0, '中部'), (31, '东部连通层'), (60, '东翼')],
        ),
    ]


def intersect(v, f, u, n, lo, hi):
    # Half-open crossing includes shared edges through a vertex only once.
    mask = n >= 0
    a, b, c = mask[f].T
    ids = np.flatnonzero((a != b) | (a != c))
    if not len(ids):
        return None
    trunk = f[ids]
    signs = mask[trunk]
    rows, j = np.nonzero(signs != np.roll(signs, -1, axis=1))
    s = trunk[rows, j]
    e = trunk[rows, (j + 1) % 3]
    weight = n[s] / (n[s] - n[e])
    H = u[s] + (u[e] - u[s]) * weight
    V = v[s, 2] + (v[e, 2] - v[s, 2]) * weight
    q = np.stack([H, V], axis=-1).reshape(-1, 2, 2)
    ok = (q[:, :, 0].max(1) >= lo) & (q[:, :, 0].min(1) <= hi)
    if not ok.any():
        return None
    q = q[ok]
    # Exact crop along the requested baseline.
    x, z = q.transpose(2, 0, 1)
    den = x[:, 1] - x[:, 0]
    k = np.divide(z[:, 1] - z[:, 0], den, out=np.zeros_like(den), where=den != 0.0)
    target = np.clip(x, lo, hi)
    z += k[:, None] * (target - x)
    x[:] = target
    return q[np.linalg.norm(q[:, 0] - q[:, 1], axis=1) > 1.0e-5]


def geometry(parts, cuts):
    for p in parts:
        kind = form.kind_of(p['name'])
        if kind in ['herbs', 'horizon', 'terrain', 'inscriptions'] or p['moving']:
            continue
        source, fs, m = p['v'], p['f'], p['tx']
        if not len(m) or not len(source):
            continue
        lo, hi = source.min(0), source.max(0)
        mid = m[:, :, :3] @ ((lo + hi) * 0.5) + m[:, :, 3]
        half = np.abs(m[:, :, :3]) @ ((hi - lo) * 0.5)
        active = defaultdict(list)
        for row in cuts:
            u, n = row.grid(mid)
            rx = half[:, :2] @ np.abs(row.d)
            ry = half[:, :2] @ np.abs(row.n)
            valid = (np.abs(n) <= ry + 0.001) & (u + rx >= row.from_) & (u - rx <= row.to)
            for slot in np.flatnonzero(valid):
                active[slot].append(row)
        for i, rows in active.items():
            points = source @ m[i, :, :3].T + m[i, :, 3]
            for row in rows:
                u, n = row.grid(points)
                if n.min() > 0 or n.max() < 0:
                    continue
                edges = intersect(points, fs, u, n, row.from_, row.to)
                if edges is None or not len(edges):
                    continue
                layer = 'landmarks'
                if kind in ('trees', 'bushes'):
                    layer = 'plant'
                elif kind in ('library', 'interior', 'water'):
                    layer = kind
                elif kind == 'street':
                    layer = 'road'
                row.layers[layer].append(edges)
                row.parts[p['name']] += len(edges)
        del active
    for row in cuts:
        row.layers = {k: np.concatenate(a) for k, a in row.layers.items()}
        if (
            not row.layers.get('landmarks', np.empty(0)).size
            and not row.layers.get('library', np.empty(0)).size
        ):
            raise ValueError(row.key)
        if not all(np.isfinite(edges).all() for edges in row.layers.values()):
            raise ValueError(row.key)
        row.top = max(seg[..., 1].max() for seg in row.layers.values())
        row.parts = {k: int(v) for k, v in row.parts.items()}


def inspect(site, sections):
    measurements = {}
    for a in sections:
        x0, y0 = a.xy_at(a.from_)
        x1, y1 = a.xy_at(a.to)
        distances = np.linspace(a.from_, a.to, int(a.to - a.from_) * 2 + 1)
        pts = a.xy_at(distances)
        z = site.height(*pts.T)
        coarse = dem(site.grid, *pts.T)
        entry = dict(
            start=[x0, y0],
            end=[x1, y1],
            axis=a.d.tolist(),
            studied_length=a.to - a.from_,
            highest_cut_m=float(a.top),
            datum=[float(z.min()), float(z.max())],
            max_change=float(np.abs(z - coarse).max()),
            edges={k: int(len(v)) for k, v in a.layers.items()},
            objects=a.parts,
        )
        measurements[a.key] = entry
        print(
            'SECTION',
            a.key,
            entry['edges'],
            'top',
            round(entry['highest_cut_m'], 1),
            'surface',
            np.round(entry['datum'], 1),
            'centre',
            np.round(a.xy, 1),
            flush=True,
        )
    return measurements


def piece(xy):
    return 'M' + ' '.join(f'{x:.3f},{y:.3f}' for x, y in xy)


def ordinate(u):
    return f'{u:+.1f}' if abs(u) > 0.049 else '0'


def graph(site, cuts):
    page = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="420mm" height="594mm" viewBox="0 0 420 594"><title>南京大学仙林校区 · 校园与馆舍剖面研究 | NJU-3D</title>',
        rect(0, 0, 420, 594, PAPER),
    ]
    add = page.append
    add(coord_text(11.6, 20.7, '校园与馆舍剖面', 9.15, DARK, font=BOOK, weight=700))
    add(coord_text(12.1, 28.55, '南京大学仙林校区    /    从中轴到南雍山', 3.49, LIGHT, weight=500))
    add(rule(94, 11.7, 94, 29.5, '#bdbaa5', 0.25))
    add(coord_text(100, 16.25, 'NJU–3D     /     XIANLIN     01', 3.62, ORANGE, font=SANS, weight=700))
    add(coord_text(100, 22.8, '格网坐标按米计，原大 A2 输出', 3.06, DARK, weight=500))
    add(coord_text(100, 28.43, '±0.00 取杜厦底层参考楼面', 3.06, LIGHT))
    legend = [
        (DARK, '建筑剖切'),
        ('#ae4f2d', '杜厦主体'),
        ('#076c83', '水面'),
        ('#6da372', '植被'),
        ('#578067', '整平地形'),
        ('#8f8060', '原地形趋势'),
    ]
    for j, (col, label) in enumerate(legend):
        x, y = 180.0 + 38.6 * (j % 3), 15.9 + 10 * (j // 3)
        add(
            path(
                f'M{x:.2f},{y:.2f}h8.8',
                col,
                0.61 if j != 5 else 0.38,
                options='stroke-dasharray="1.3 .8"' if j == 5 else '',
            )
        )
        add(coord_text(x + 11, y + 1.1, label, 3.18))
    add(rule(307, 11.7, 307, 29.5, '#bdbaa5', 0.23))
    add(coord_text(313, 17.6, 'A–D  纵向放大', 3.43, DARK, weight=600))
    add(coord_text(313, 25.54, 'E–F  等比例', 3.43, DARK, weight=600))
    add(rule(353, 11.7, 353, 29.5, '#bdbaa5', 0.25))
    add(coord_text(408, 17.2, 'XL  /  01–B', 4.7, DARK, 'end', SANS, 700))
    add(coord_text(408, 24.8, '实切剖面  ·  供核查', 3.15, ORANGE, 'end', weight=600))
    add(coord_text(408, 29.6, '底图存档  2026.12.27', 2.55, LIGHT, 'end'))
    add(rule(12, 32.15, 408, 32.15, DARK, 0.34))

    def station(p):
        return '(' + ordinate(p[0]) + ' , ' + ordinate(p[1]) + ')'

    for r in cuts:
        key = r.key
        start = r.xy_at(r.from_)
        end = r.xy_at(r.to)
        y = r.base
        small = not r.is_large
        top = y - (67.6 if small else 74.2)
        x1 = r.mm(r.from_, 0)[0]
        x2 = r.mm(r.to, 0)[0]
        H = 200 if small else 40
        xlen = round(1000 / r.xscale)
        ylen = round(1000 / r.yscale)
        if key != 'A':
            add(rule(12, top - 4.1, 408, top - 3.7, '#aab9ae', 0.22))
        add(rect(12, top, 8.2, 7.35, ORANGE if r.is_large else DARK, 'rx=".8"'))
        add(coord_text(16.09, top + 5.45, key, 4.69, PAPER, 'middle', SANS, 700))
        add(coord_text(23.0, top + 5.65, r.title, 4.65, DARK, weight=700))
        add(coord_text(79.0, top + 5.38, '格网', 3.02, LIGHT))
        add(coord_text(89.0, top + 5.38, station(start) + '   →   ' + station(end), 3.3, DARK, font=MONO))
        add(coord_text(212, top + 5.38, f'水平 {r.to - r.from_:,.0f} m', 3.18, DARK))
        scales = (
            f'横向 1 ∶ {xlen}    纵向 1 ∶ {ylen}    高差 ×{xlen / ylen:.0f}'
            if small
            else f'纵横同尺 1 ∶ {xlen}    无高差放大'
        )
        add(coord_text(408, top + 5.38, scales, 3.4, LIGHT, 'end', weight=500))
        grid = 20 if small else 5
        limit = {'A': 60, 'B': 40, 'C': 60, 'D': 100, 'E': 25, 'F': 25}[key]
        zmax = r.mm(0, limit)[1]
        for i in range(0, limit + 1, grid):
            h = r.mm(0, i)[1]
            add(
                path(
                    f'M{x1:.2f},{h:.2f}H{x2:.2f}',
                    LIGHT if i == 0 else '#a5b7a9',
                    0.23 if i == 0 else 0.14,
                    options='opacity=".69" stroke-dasharray=".96 .91"',
                )
            )
            add(coord_text(x1 - 2.17, h + 0.99, '±0' if not i else '+' + str(i), 2.64, LIGHT, 'end', MONO))
        axis_labels = []
        for i in range(math.ceil(r.from_ / (H / 2)), math.floor(r.to / (H / 2)) + 1):
            u = H * i / 2.0
            x = r.mm(u, 0)[0]
            add(rule(x, zmax, x, y + 2.5, '#d6dace', 0.131))
            axis_labels.append(
                coord_text(
                    x,
                    y + 9.16,
                    ordinate(u).replace('.0', '') + ' m' if i == 0 else ordinate(u).replace('.0', ''),
                    2.62,
                    LIGHT,
                    'middle',
                    MONO,
                    400,
                    PAPER,
                )
            )
        # Compare the conditioned ground to the smoothed source grid
        # used for modelling. Neither is a geodetic benchmark.
        p = np.linspace(r.from_, r.to, round((r.to - r.from_) * 2) + 1)
        X, Y = r.xy_at(p).T
        ground = site.height(X, Y)
        before = dem(site.grid, X, Y)
        curve = np.column_stack(r.mm(p, ground))
        add(
            path(piece(curve) + f'L{x2:.2f},{y + 4.635}H{x1:.2f}Z', fill='#d3dfca', options='opacity=".83"')
        )
        add(path(piece(curve), '#578067', 0.33))
        if small:
            add(
                path(
                    piece(np.column_stack(r.mm(p, before))),
                    '#8f8060',
                    0.29,
                    options='stroke-dasharray="1.32 .74"',
                )
            )
        # Reduce small submillimetre edges in the printed sheet only.
        for kind, col, w, opacity in [
            ('plant', '#66965b', 0.14, '.68'),
            ('road', '#788a82', 0.2, '1'),
            ('landmarks', DARK, 0.19, '1'),
            ('water', '#076c83', 0.48, '1'),
            ('library', '#a44021', 0.2 if small else 0.161, '1'),
            ('interior', '#744631', 0.138, '1'),
        ]:
            if kind not in r.layers:
                continue
            edges = r.layers[kind]
            x, z = r.mm(edges[..., 0], edges[..., 1])
            lines = np.stack([x, z], axis=-1)
            lengths = np.linalg.norm(lines[:, 1] - lines[:, 0], axis=-1)
            active = lengths > (0.037 if kind not in ('plant',) else 0.024)
            if kind == 'plant' and small:
                # Keep a sparse stipple reflecting only real canopy cuts.
                delta = lines.mean(axis=1)
                unique = np.unique(np.rint(delta / 0.234).astype('i4'), axis=0, return_index=True)[1]
                lines = lines[unique]
            else:
                lines = lines[active]
            if not len(lines):
                continue
            pts = np.unique(np.round(lines, 3), axis=0)
            shape = ''.join(f'M{a:.3f},{b:.3f}L{c:.3f},{d:.3f}' for a, b, c, d in pts.reshape(-1, 4))
            add(path(shape, col, w, options=f'stroke-linecap="round" opacity="{opacity}"'))
        page.extend(axis_labels)
        if r.key in ('E', 'F'):
            for number, z in enumerate((0.0, 4.80, 9.30, 13.80, 18.30, 23.35)):
                _, h = r.mm(0.0, z)
                add(rule(x2 - 6, h, x2 + 3, h, LIGHT, 0.213))
                add(
                    coord_text(
                        x2 + 4, h + 1.02, ('±0.00' if number == 0 else f'{z:.2f}'), 2.65, LIGHT, font=MONO
                    )
                )
        for u, label in r.named:
            pad = 11 if small else 2.5
            h = max(0.0, float(np.interp(u, p, ground)))
            for typ, edges in r.layers.items():
                close = edges[np.abs(edges[..., 0] - u) <= pad]
                if len(close):
                    h = max(h, float(close[:, 1].max()))
            cx, cy = r.mm(u, h)
            anchor = min(y - 0.8, cy - 0.9)
            cap = min(y - 13.28, anchor - 1.5)
            if small:
                cap = min(cap, y - 16.2)
            add(rule(cx, cap, cx, anchor, '#909e93', 0.215))
            add(ellipse(cx, anchor, 0.424, LIGHT))
            add(coord_text(cx, cap - 1.02, label, 3.12, DARK, 'middle', pl.CJK, 600, PAPER))
    add(rule(12, 565.15, 408, 565.15, DARK, 0.32))
    add(coord_text(12, 571.36, '读图', 3.5, DARK, weight=700))
    add(
        coord_text(
            25,
            571.36,
            '剖面横轴为沿线距离，原点由两端格网坐标和轴上刻度共同定义。左轴为相对标高（米）。屋顶及内装按模型实切，植物线来自穿过切面的树冠和灌丛。',
            3.06,
        )
    )
    add(
        coord_text(
            12,
            576.24,
            '校区剖面省略草花、动态物体与远景。馆内阅览设施为布局研究。高程由场地资料与平滑地形综合推定，未接入实测控制网。请结合总图和模型核查。',
            2.94,
            LIGHT,
        )
    )
    return page


def write(site, cuts, dest):
    page = graph(site, cuts)
    original = pl.Drawing(site)
    original.furniture()
    page.extend(original.page[-2:])
    page.append('</svg>')
    with dest.open('x') as stream:
        stream.write('\n'.join(page))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('assembly', type=Path)
    parser.add_argument('movie', type=Path)
    parser.add_argument('folder', type=Path)
    a = parser.parse_args()
    a.folder.mkdir(parents=True, exist_ok=False)
    site = get_site(a.assembly)
    _, parts = cache.stage(a.movie, 580)
    cuts = layout()
    geometry(parts, cuts)
    metrics = inspect(site, cuts)
    (a.folder / 'measurements.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=1))
    write(site, cuts, a.folder / 'sections.svg')
    paper = pl.Drawing(site)
    paper.cuts = [(row.key, row.xy_at(row.from_), row.xy_at(row.to), row.is_large) for row in cuts]
    paper.output(a.folder / 'map.svg')
