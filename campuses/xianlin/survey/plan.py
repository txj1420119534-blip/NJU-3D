"""Print an A2 site plan from an assembled Xianlin folder. Entirely offline.

300 mm on the page = 1.2 km on the local grid. Text and line work are vectors.
Render with Inkscape and Noto Sans/Serif CJK SC. For attribution, distribute
with survey/NOTICE.txt. This is an orientation and construction review drawing.
"""

from pathlib import Path
import argparse
import base64
import html
import math
import sys
from collections import defaultdict
import numpy as np
import shapely as sh
import cv2 as cv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT.resolve()), str((ROOT / 'campus').resolve())]
from ground import Site, SOUTH, WEST, EAST
from cartography import width
from atlas import names_by_id

X0, Y1 = -984.0, 1396.0
LEFT, TOP = 12.0, 39.0
RIGHT, BOTTOM = 408.0, 554.0
X1 = X0 + 4 * (RIGHT - LEFT)
Y0 = Y1 - 4 * (BOTTOM - TOP)
PAPER = '#faf8f1'
DARK = '#193d37'
LIGHT = '#527168'
ORANGE = '#b54421'
CJK = 'Noto Sans CJK SC'
BOOK = 'Noto Serif CJK SC'
SANS = 'DejaVu Sans'
MONO = 'DejaVu Sans Mono'
PALETTE = {
    '重点': '#b75a36',
    '教学': '#728ea1',
    '文体': '#9c8150',
    '生活': '#937e8f',
    '院系': '#8b887a',
    '其他': '#a7a69b',
}
HIGHLIGHT = 'library gate gym jingwen museum conference observatory'.split()
TITLES = {
    'foreign': '侨裕楼',
    'museum': '沈小平楼',
    'environment': '环境学院',
    'chemistry': '化学化工学院',
    'teach1': '公教一区',
    'teach2': '公教二区',
    'jingwen': '敬文中心',
    'weihua': '炜华田径场',
    'sports2': '体育馆',
    'weather': '气象观测站',
    'conference': '星云楼',
    'res26_27': '公寓 26–27',
    'news': '新闻传播学院',
    'dining': '四至六食堂',
    'dining10': '十食堂',
    'dining89': '八、九食堂',
    'dining11': '十一、十二食堂',
    'archive': '档案馆',
    'dorm28': '公寓 28–30',
    'south': '逸夫楼组团',
    'track2': '第二运动场',
    'admin': '扬州楼',
    'life': '生命科学学院',
    'network': '信息中心',
    'relations': '国际关系学院',
    'service1': '山麓附楼',
    'weather_station': '观测台',
    'pool': '游泳馆',
    'chunpu': '淳朴亭',
    'quantum': '量子材料中心',
    'library': '杜厦图书馆',
    'astronomy': '天文学院',
    'medicine': '基础医学中心',
    'engineering': '现代工学院',
    'history': '历史学院',
    'government': '政府管理学院',
    'journalism': '新闻传播学院',
    'northwest': '研发楼西组',
    'northeast': '研发楼东组',
    'hospital': '左涤江医院',
    'dispatch': '运输中心',
    'imaging': '影像中心',
    'experiment': '基础实验楼',
    'observatory': '左涤江天文台',
    'management': '信息管理学院',
    'atmosphere': '大气科学学院',
    'glasshouse': '花房',
}


def category(key):
    if key in HIGHLIGHT:
        return '重点'
    if key.startswith(('res', 'dining', 'dorm')) or key in ('hospital', 'dispatch'):
        return '生活'
    if key in ('sports2', 'pool', 'track2', 'weihua', 'chunpu'):
        return '文体'
    if key in ('teach1', 'teach2', 'south', 'experiment', 'admin', 'office'):
        return '教学'
    if not key or key.startswith(('service', 'annex')):
        return '其他'
    return '院系'


def mm(x, y):
    return LEFT + (x - X0) / 4, TOP + (Y1 - y) / 4


def esc(s):
    return html.escape(str(s), quote=True)


def coords(xy):
    a, b = mm(*xy)
    return f'{a:.2f},{b:.2f}'


def line(points):
    return 'M' + ' '.join(coords(v[:2]) for v in points)


def vector(g):
    if g.is_empty:
        return ''
    if g.geom_type == 'Polygon':
        return ''.join(line(q.coords) + 'Z' for q in [g.exterior, *g.interiors])
    if g.geom_type == 'LineString':
        return line(g.coords)
    if g.geom_type.startswith('Multi') or g.geom_type == 'GeometryCollection':
        return ''.join(vector(q) for q in g.geoms)
    return ''


def coord_text(x, y, label, size=3.0, colour=DARK, anchor='start', font=CJK, weight=400, edge='', angle=0):
    tup = f'transform="rotate({angle:.1f} {x:.3f} {y:.3f})"' if angle else ''
    t = f'<text x="{x:.3f}" y="{y:.3f}" font-size="{size:.3f}" font-family="{font}" text-anchor="{anchor}" fill="{colour}" font-weight="{weight}" {tup}'
    value = esc(label) + '</text>'
    if not edge:
        return t + '>' + value
    return (
        t
        + f' stroke="{edge}" stroke-width="{size * 0.44:.2f}" stroke-linejoin="round">'
        + value
        + t
        + '>'
        + value
    )


def rect(x, y, w, h, col, attrs=''):
    return f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{col}" {attrs}/>'


def path(d, stroke='none', width=0.15, fill='none', options=''):
    if not d:
        return ''
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width:.3f}" fill-rule="evenodd" {options}/>'


def rule(x1, y1, x2, y2, col=DARK, w=0.24):
    return path(f'M{x1:.2f},{y1:.2f}L{x2:.2f},{y2:.2f}', col, w)


def shade(site):
    # Use continuous relief on the assembled one-metre grid. Shade from NW.
    yy, xx = np.mgrid[int(Y1) : int(Y0) : -1, int(X0) : int(X1)]
    z = site.height(xx, yy).astype('f')
    if not np.isfinite(z).all():
        raise ValueError('Non-finite grid')
    smooth = cv.GaussianBlur(z, (0, 0), 3.1)
    dy, dx = np.gradient(smooth)
    light = np.clip((0.8 * dx + 0.6 * dy) / np.sqrt(1.0 + dx * dx + dy * dy), -0.45, 0.45)
    level = np.clip((smooth + 5) / 98, 0.0, 1.0) ** 0.69
    c0 = np.array([236.0, 236.0, 219.0], dtype='f')
    c1 = np.array([131.0, 171.0, 138.0], dtype='f')
    albedo = c0 + (c1 - c0) * level[:, :, None]
    image = np.clip(albedo + light[..., None] * 81.0, 0, 255).astype('u1')
    ok, data = cv.imencode('.png', image[:, :, ::-1])
    if not ok:
        raise ValueError('Hillshade')
    png = base64.b64encode(data).decode()
    underlay = f'<image x="{LEFT}" y="{TOP}" width="{RIGHT - LEFT}" height="{BOTTOM - TOP}" preserveAspectRatio="none" xlink:href="data:image/png;base64,{png}"/>'
    strokes = []
    for height in np.arange(-5.0, 131.0, 5):
        rings = cv.findContours((smooth > height).astype('u1'), cv.RETR_LIST, cv.CHAIN_APPROX_SIMPLE)[0]
        major = height % 20 == 0
        sub = []
        for ring in rings:
            if cv.arcLength(ring, True) < 38:
                continue
            points = cv.approxPolyDP(ring, 1.13, True).reshape(-1, 2)
            if len(points) > 2:
                # Ignore the artificial closure along the crop boundary.
                chain = []
                for u, v in zip(points, np.roll(points, -1, axis=0)):
                    cut = (u[0] == v[0] and u[0] in (0, z.shape[1] - 1)) or (
                        u[1] == v[1] and u[1] in (0, z.shape[0] - 1)
                    )
                    if cut:
                        if len(chain) > 1:
                            sub.append(line(np.array(chain) * [1, -1] + [X0, Y1]))
                        chain = []
                    else:
                        if not chain:
                            chain.append(u)
                        chain.append(v)
                if len(chain) > 1:
                    sub.append(line(np.array(chain) * [1, -1] + [X0, Y1]))
        strokes.append(
            path(
                ''.join(sub),
                '#607c5b',
                0.163 if major else 0.091,
                options='opacity=".52"' if major else 'opacity=".36"',
            )
        )
    return [underlay, *strokes]


def ellipse(x, y, r, fill, border='none', weight=0.16):
    return f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r}" fill="{fill}" stroke="{border}" stroke-width="{weight}"/>'


class Drawing:
    def __init__(self, site):
        self.site = site
        self.page = [
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="420mm" height="594mm" viewBox="0 0 420 594"><title>南京大学仙林校区 · 场地研究图 | NJU-3D</title>',
            rect(0, 0, 420, 594, PAPER),
        ]
        self.add = self.page.append
        self.labels = []
        self.cuts = []
        self.boxes = []
        self.buildings = {}
        self.places = names_by_id(site, {})
        self.window = sh.box(X0 - 5, Y0 - 5, X1 + 5, Y1 + 5)
        self.streets = defaultdict(list)

    def background(self):
        s = self.site
        self.add(
            '<defs><clipPath id="map">'
            + rect(LEFT, TOP, RIGHT - LEFT, BOTTOM - TOP, 'white')
            + '</clipPath></defs>'
        )
        self.add('<g clip-path="url(#map)" stroke-linejoin="round" stroke-linecap="round">')
        self.page.extend(shade(s))
        self.add(
            path(
                vector(sh.box(X0 - 8, Y0 - 8, X1 + 8, Y1 + 8).difference(s.geo['w89910837'])),
                fill='#fcf9ee',
                options='opacity=".37"',
            )
        )
        for kind, col, border, alpha in [
            ('green', '#87b377', 'none', 0.43),
            ('pitch', '#9ab093', '#809b7c', 0.82),
            ('stadium', '#b3ab74', '#9c9354', 0.71),
            ('track', '#c5936a', '#ac7859', 0.94),
            ('parking', '#c8cbc0', 'none', 0.70),
            ('plaza', '#dccdaf', '#d4bc99', 0.95),
            ('water', '#82baba', '#4d969f', 1.0),
            ('stream', '#92bcbe', '#68a7aa', 1.0),
        ]:
            for k in s.keys(kind, where='all'):
                g = s.geo[k]
                if g.is_empty or not self.window.intersects(g):
                    continue
                g = g.intersection(self.window)
                # A stream centre line would close to a spurious lake if
                # given a face colour in SVG. Its surveyed banks win.
                if kind == 'stream':
                    self.add(path(vector(g), '#57989e', 0.23, options='opacity=".51"'))
                    continue
                if g.area:
                    self.add(path(vector(g), border, 0.18, col, f'opacity="{alpha}"'))
        for k in s.keys('road', 'bridge', 'rail', 'tunnel', where='all'):
            g = s.geo[k]
            if not self.window.intersects(g):
                continue
            g = g.intersection(self.window)
            for part in sh.get_parts(g):
                if part.geom_type == 'LineString':
                    self.streets[k].append(part)

        def foot(k):
            return s.tags[k].get('highway') in ('footway', 'cycleway', 'path', 'pedestrian', 'steps')

        keys = sorted(self.streets, key=lambda k: (s.kind[k] == 'bridge', s.kind[k] == 'rail', not foot(k)))
        for render in (0, 1):
            for k in keys:
                g = ''.join(vector(a) for a in self.streets[k])
                sk = s.kind[k]
                w = width(s, k) / 4
                if sk == 'rail':
                    self.add(
                        path(
                            g,
                            '#464a46' if render else '#f4f0df',
                            0.48 if render else 1.0,
                            options='stroke-dasharray="1.65 .58"' if render else '',
                        )
                    )
                elif foot(k):
                    if not render:
                        self.add(path(g, '#fcf9ef', max(0.41, w * 0.89)))
                    else:
                        self.add(path(g, '#be9f7c', 0.182, options='stroke-dasharray=".5 .69"'))
                else:
                    self.add(
                        path(
                            g,
                            '#fffdf7' if render else '#a8b0a3',
                            w + (0.0 if render else 0.38),
                            options='stroke-dasharray="1.2 1.4"' if sk == 'tunnel' else '',
                        )
                    )
        for i in s.keys('building', where='all'):
            g = s.footprint(i)
            if i == 'r14737621':
                shell, *holes = s.library['2f_all_rings']
                g = sh.Polygon(shell, holes)
            if g.is_empty or not self.window.intersects(g):
                continue
            key = self.places.get(i, {}).get('key', '')
            if i in s.core:
                self.buildings[i] = g
            geo = vector(sh.simplify(g.intersection(self.window), 0.36))
            if i not in s.core:
                self.add(path(geo, '#c2c3b9', 0.12, '#d4d4c7'))
                continue
            col = PALETTE[category(key)]
            self.add(path(geo, fill='#41453d', options='opacity=".27" transform="translate(.78 1.02)"'))
            self.add(path(geo, '#f5f4ea', 0.245, col))
        if hasattr(s, 'station'):
            x, y = s.station['anchor']
            self.add(
                rect(
                    mm(x, y)[0] - 16.8,
                    mm(x, y)[1] - 2.17,
                    33.6,
                    4.34,
                    '#cbc3a7',
                    f'transform="rotate({-math.degrees(s.station["yaw"]):.3f} {mm(x, y)[0]:.2f} {mm(x, y)[1]:.2f})" stroke="{LIGHT}" stroke-width=".22"',
                )
            )
        self.add(path(vector(s.geo['w89910837']), DARK, 0.365, options='stroke-dasharray="2.52 1.06"'))

    def grid(self):
        steps = 200
        for ix in range(-800, 501, steps):
            x = mm(ix, 0)[0]
            self.add(
                path(
                    f'M{x:.2f},{TOP}V{BOTTOM}',
                    LIGHT,
                    0.14,
                    options='stroke-dasharray="1.2 1.5" opacity=".51"',
                )
            )
            self.add(rule(x, TOP, x, TOP - 1.4, DARK, 0.26))
            self.add(rule(x, BOTTOM, x, BOTTOM + 1.4, DARK, 0.26))
            for edge in TOP - 2.1, BOTTOM + 4.0:
                self.add(coord_text(x, edge, f'{ix:+d}' if ix else 'E 0', 2.58, LIGHT, 'middle', MONO))
        for iy in range(-600, 1350, steps):
            y = mm(0, iy)[1]
            self.add(
                path(
                    f'M{LEFT},{y:.2f}H{RIGHT}',
                    LIGHT,
                    0.14,
                    options='stroke-dasharray="1.2 1.5" opacity=".51"',
                )
            )
            self.add(rule(LEFT - 1.4, y, LEFT, y, DARK, 0.26))
            self.add(rule(RIGHT, y, RIGHT + 1.4, y, DARK, 0.26))
            for edge in LEFT - 3.2, RIGHT + 5.4:
                self.add(
                    coord_text(edge, y, f'{iy:+d}' if iy else 'N 0', 2.58, LIGHT, 'middle', MONO, angle=-90)
                )

    def free(self, g):
        return self.inner.contains(g) and not any(b.intersects(g) for b in self.boxes)

    def placename(
        self,
        label,
        pos,
        size=3.0,
        colour=DARK,
        background=PAPER,
        bold=500,
        spot=False,
        offsets=None,
        must=False,
    ):
        x, y = mm(*pos[:2])
        extent = sum(0.594 if a.isascii() else 1.013 for a in label) * size
        if offsets is None:
            offsets = [(0, 0)]
            for i in (1, 2, 3):
                d = size * 1.34 * i
                offsets.extend(
                    [
                        (0, -d),
                        (0, d),
                        (extent / 2 + d, 0),
                        (-extent / 2 - d, 0),
                        (extent / 2 + d, -d),
                        (-extent / 2 - d, d),
                        (extent / 2 + d, d),
                        (-extent / 2 - d, -d),
                    ]
                )
        for dx, dy in offsets:
            nx, ny = x + dx, y + dy
            bounds = sh.box(
                nx - extent / 2 - 1.0,
                ny - size * 0.58 - 0.65,
                nx + extent / 2 + 1.0,
                ny + size * 0.58 + 0.65,
            )
            if not self.free(bounds):
                continue
            if abs(dx) > extent / 2 + size * 0.5 or abs(dy) > size * 0.54:
                a, b = (
                    float(np.clip(x, nx - extent / 2, nx + extent / 2)),
                    float(np.clip(y, ny - size * 0.54, ny + size * 0.54)),
                )
                leader = sh.LineString([(a, b), (x, y)]).buffer(0.38)
                if not self.free(leader):
                    continue
                self.boxes.append(leader)
                if spot:
                    self.add(rule(x, y, a, b, '#fcfbef', 0.78))
                    self.add(rule(x, y, a, b, colour, 0.28))
                    self.add(ellipse(x, y, 0.824, colour, PAPER, 0.26))
            self.boxes.append(bounds)
            self.labels.append(
                coord_text(nx, ny + size * 0.375, label, size, colour, 'middle', CJK, bold, background)
            )
            self.used.append(label)
            return True
        if must:
            raise ValueError('No label position for ' + label)
        return False

    def roadlabels(self):
        route = defaultdict(list)
        for k, v in self.streets.items():
            name = self.site.tags[k].get('name')
            if name:
                route[name].extend(v)
        main = [
            '仙林大道',
            '元化路',
            '南雍大道',
            '金大路',
            '中大路',
            '两江路',
            '三江路',
            '纬地路',
            '南高路',
            '亚明路',
            '家伦路',
            '智华桥',
            '志学路',
            '修远路',
            '远东大道',
            '南京地铁2号线',
        ]
        for name in sorted(route, key=lambda n: main.index(n) if n in main else len(main)):
            if name == '南京绕城高速':
                continue
            merged = sh.line_merge(sh.union_all(route[name]))
            size = 2.64 if name in main else 2.32
            extent = len(name) * size
            candidates = []
            for arc in sh.get_parts(merged):
                if arc.length < 4 * extent + 6:
                    continue
                for f in (0.50, 0.33, 0.67, 0.23, 0.77, 0.42, 0.58, 0.18, 0.82):
                    mid = f * arc.length
                    if mid - 2.2 * extent < 0 or mid + 2.2 * extent > arc.length:
                        continue
                    x, y = mm(*arc.interpolate(mid).coords[0])
                    a = np.array(mm(*arc.interpolate(mid - 2 * extent).coords[0]))
                    b = np.array(mm(*arc.interpolate(mid + 2 * extent).coords[0]))
                    if np.linalg.norm(b - a) < extent * 0.965:
                        continue
                    if np.linalg.norm(np.array([x, y]) - (b + a) / 2) > 0.844:
                        continue
                    angle = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                    if not -85 < angle < 95:
                        angle += 180 if angle < 0 else -180
                    poly = sh.LineString([a, b]).buffer(0.70 * size + 0.41)
                    if self.free(poly):
                        candidates.append((arc.length * (1 - 0.13 * abs(f - 0.5)), x, y, size, angle, poly))
            if candidates:
                _, x, y, size, angle, poly = max(candidates, key=lambda v: v[0])
                dx, dy = (
                    -math.sin(math.radians(angle)) * 0.361 * size,
                    math.cos(math.radians(angle)) * 0.361 * size,
                )
                self.boxes.append(poly)
                self.labels.append(
                    coord_text(x + dx, y + dy, name, size, '#526359', 'middle', CJK, 500, '#fffdf6', angle)
                )
                self.used.append(name)

    def label(self):
        s = self.site
        self.inner = sh.box(LEFT + 1, TOP + 1, RIGHT - 1, BOTTOM - 1)
        self.used = []
        self.boxes = [sh.box(340, 45, 402, 93)]
        if hasattr(s, 'station'):
            self.placename(
                '南大仙林校区站', s.station['anchor'], 3.49, DARK, PAPER, 700, True, [(0, 6.8)], True
            )
        for key, begin, end, detail in self.cuts:
            col = '#775c79' if not detail else '#ac5128'
            feature = sh.LineString([begin, end]).intersection(sh.box(X0 + 19, Y0 + 19, X1 - 19, Y1 - 19))
            self.add(path(vector(feature), PAPER, 0.71, options='opacity=".76"'))
            self.add(
                path(
                    vector(feature),
                    col,
                    0.318 if not detail else 0.465,
                    options='stroke-dasharray="5.83 .75 1.08 .75" opacity=".9"',
                )
            )
            for u in (feature.coords[0], feature.coords[-1]):
                pos = mm(*u)
                self.add(ellipse(*pos, 2.66, col, PAPER, 0.378))
                self.add(coord_text(pos[0], pos[1] + 1.15, key, 3.16, PAPER, 'middle', SANS, 700))
                self.boxes.append(sh.Point(*pos).buffer(3.0))
        self.placename('南门', SOUTH, 4.15, ORANGE, PAPER, 700, True, [(0, -6), (0, 7)], True)
        self.placename('西门', WEST, 4.15, ORANGE, PAPER, 700, True, [(-7, -3), (0, 6)], True)
        self.placename('东门', EAST, 4.15, ORANGE, PAPER, 700, True, [(7, 3), (0, 6)], True)
        self.placename('香雪海园', (-635, 562), 3.8, '#336f56', '#f2f6e6', 700, must=True)
        self.placename('南    雍    山', (-117, 928), 5.35, '#2d604b', '#ebf0dd', 600, must=True)
        self.placename('藜照湖', (92, 5), 4.3, '#0f525e', '#d1ecdf', 700, must=True)
        self.placename('菜根潭', (-342, 29), 3.18, '#135260', '#dcf3ee', 600)
        entries = {g['key']: (g['name'], g['anchor']) for g in s.groups}
        for k, v in self.places.items():
            if 'key' not in v or v['key'] == 'gate' or v['key'] in entries or v['key'] == 'parcel':
                continue
            geo = self.buildings[k]
            entries[v['key']] = (v['name'], geo.centroid.coords[0])
        for key, (name, p) in sorted(
            entries.items(),
            key=lambda e: (
                0 if e[0] in HIGHLIGHT else 2 if e[0].startswith(('service', 'res', 'annex')) else 1,
                e[0],
            ),
        ):
            if key.startswith('service') and key != 'service1' or key == 'annex25':
                continue
            name = TITLES.get(key, name)
            if key.startswith('res') and key[3:].isdigit():
                name = str(int(key[3:])) + ' 幢'
            major = key in HIGHLIGHT
            size = 3.94 if major else 2.6 if key.startswith('res') else 3.1
            if not self.placename(
                name, p, size, '#923314' if major else DARK, PAPER, 700 if major else 600, True, must=major
            ):
                print('Label omitted', key)
        self.roadlabels()
        self.spots()
        self.page.extend(self.labels)

    def north(self):
        self.add(rect(341, 46, 60, 46, PAPER, 'opacity=".97" rx="1.3"'))
        x = 353.0
        self.add(coord_text(x, 54.5, 'N', 4.1, DARK, 'middle', SANS, 700))
        self.add(path('M353,57 L357.85,74 L353,70.4 L348.15,74 Z', DARK, 0.29, PAPER))
        self.add(path('M353,57 L353,70.4 L348.15,74 Z', fill=DARK))
        self.add(coord_text(362, 56.4, '格网北', 3.06, DARK, weight=600))
        self.add(coord_text(362, 62, '真北向西偏 1.04°', 2.84, LIGHT))
        self.add(coord_text(362, 67.7, '相邻格线 200 m', 2.84, LIGHT))
        self.add(coord_text(362, 73.4, '等高距 5 m', 2.84, LIGHT))
        for k in range(4):
            self.add(rect(346 + 12.5 * k, 80, 12.5, 2.15, DARK if k % 2 == 0 else PAPER))
        self.add(rect(346, 80, 50, 2.15, 'none', f'stroke="{DARK}" stroke-width=".26"'))
        for i in range(5):
            self.add(rule(346 + 12.5 * i, 78.96, 346 + 12.5 * i, 82.4, DARK, 0.24))
            self.add(
                coord_text(
                    346 + 12.5 * i, 87, str(50 * i) + (' m' if i == 4 else ''), 2.66, DARK, 'middle', SANS
                )
            )

    def furniture(self):
        self.add(coord_text(11.55, 20.8, '南京大学仙林校区', 9.15, DARK, font=BOOK, weight=700))
        self.add(
            coord_text(
                12.1, 28.55, '空间研究总图   /   建筑 · 道路 · 水系 · 模型地形', 3.49, LIGHT, weight=500
            )
        )
        self.add(rule(94, 11.7, 94, 29.5, '#bdbaa5', 0.25))
        self.add(
            coord_text(100, 16.25, 'NJU–3D     /     XIANLIN     01', 3.62, ORANGE, font=SANS, weight=700)
        )
        self.add(coord_text(100, 23.0, '145.06 公顷    ·    UTM 50N', 3.34, DARK, weight=500))
        self.add(coord_text(100, 28.36, 'A2 原大输出    1 ∶ 4 000', 3.14, LIGHT))
        lx = 185.0
        for j, (label, c) in enumerate(PALETTE.items()):
            x, y = lx + 30.8 * (j % 3), 15.9 + 10 * (j // 3)
            self.add(rect(x, y - 2.6, 5, 3.7, c))
            self.add(
                coord_text(x + 7.1, y + 0.5, label + '建筑' if label != '重点' else '重点建筑', 3.0, DARK)
            )
        for i, (label, col, opt) in enumerate(
            [
                ('校区范围', DARK, '2.52 1.06'),
                ('轨道交通', '#464a46', '1.65 .58'),
                ('机动车道', '#82948b', ''),
                ('步行小径', '#bd875d', '.55 .55'),
            ]
        ):
            x, y = 280 + 35.2 * (i % 2), 15.5 + 10 * (i // 2)
            self.add(path(f'M{x},{y}h9', col, 0.54, options=f'stroke-dasharray="{opt}"' if opt else ''))
            self.add(coord_text(x + 11, y + 1, label, 3.05))
        self.add(rule(353, 11.7, 353, 29.5, '#bdbaa5', 0.25))
        self.add(coord_text(408, 17.2, 'XL  /  01–A', 4.7, DARK, 'end', SANS, 700))
        self.add(coord_text(408, 24.8, '场景定位用  ·  供核查', 3.15, ORANGE, 'end', weight=600))
        self.add(coord_text(408, 29.6, '底图存档  2026.12.27', 2.55, LIGHT, 'end'))
        self.add(rule(12, 32.15, 408, 32.15, DARK, 0.34))
        self.add(rule(12, 561.66, 408, 561.66, DARK, 0.34))
        self.add(coord_text(12, 568.66, '定位基准', 3.7, DARK, weight=700))
        self.add(
            coord_text(
                35,
                568.66,
                '原点  118.9550730° E     32.1160364° N     EPSG:32650    E − 684449.828 m     N − 3554970.996 m     以杜厦参考楼面为 ±0.00，藜照湖面暂定 −1.95 m。',
                3.28,
            )
        )
        self.add(
            coord_text(
                12,
                574.4,
                '地形、边界和轮廓供三维复原与现场核对，未接入测量控制网。公寓 28–30 幢属阶段性判断，按组团主用途归类。A–D 为校区剖面，E、F 为杜厦纵横剖面，详见 01–B。'
                if self.cuts
                else '地形、边界和轮廓供三维复原与现场核对，未接入测量控制网。公寓 28–30 幢属阶段性判断，按组团主用途归类。',
                3.03,
                LIGHT,
            )
        )
        self.add(
            coord_text(
                12,
                580.47,
                'Map data © OpenStreetMap contributors · openstreetmap.org/copyright · ODbL 1.0   /   Relative terrain produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.',
                2.208,
                LIGHT,
                font=SANS,
            )
        )
        self.add(
            coord_text(
                12,
                585.01,
                'The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30. No endorsement is implied. Retain these notices.   /   NJU-3D  ·  campuses/xianlin/survey/NOTICE.txt',
                2.216,
                LIGHT,
                font=SANS,
            )
        )

    def output(self, out):
        self.background()
        self.add('</g>')
        self.grid()
        self.add(rect(LEFT, TOP, RIGHT - LEFT, BOTTOM - TOP, 'none', f'stroke="{DARK}" stroke-width=".3"'))
        self.label()
        self.north()
        self.furniture()
        self.add('</svg>')
        if out.exists():
            raise FileExistsError(out)
        with out.open('x') as fp:
            fp.write('\n'.join(self.page))
        print(f'{len(self.buildings)} non-empty map features, {len(self.used)} labels including roads')

    def spots(self):
        for a, b in [
            (-372, 475),
            (-254, 499),
            (-182, 400),
            (-297, 921),
            (-72, 829),
            (73, 901),
            (25, 1018),
            (-109, 1119),
            (-147, 1099),
            (-165, 779),
            (196, 687),
            (341, 320),
            (228, 1097),
            (-477, 1146),
            (37, 1242),
            (-50, 623),
            (-779, 865),
            (-807, 105),
            (-592, -134),
            (-770, 1250),
            (-672, 215),
            (89, 314),
            (119, -345),
            (234, -403),
            (410, 116),
            (-150, -350),
            (24, -48),
            (-162, 20),
            (244, 78),
            (-522, 473),
            (-467, 11),
            (-597, 743),
            (-310, 1106),
            (-192, -284),
            (112, -190),
        ]:
            x, y = mm(a, b)
            value = int(round(self.site.height(a, b)))
            bounds = sh.box(x - 1.2, y - 2.8, x + 10.8, y + 1.6)
            if self.free(bounds):
                self.boxes.append(bounds)
                self.add(ellipse(x, y, 0.51, LIGHT, PAPER, 0.18))
                self.add(
                    coord_text(
                        x + 1.2,
                        y + 0.44,
                        f'{value:+d} m' if value else '0 m',
                        2.26,
                        LIGHT,
                        'start',
                        MONO,
                        400,
                        PAPER,
                    )
                )


def get_site(p):
    import json

    site = Site(
        p / 'inputs/map/vectors.json',
        p / 'buildings/library/library.json',
        p / 'buildings/groups.json',
        p / 'landscape/grid',
    )
    site.station = json.loads((p / 'landscape/approaches/stage.json').read_text())['rail']
    return site


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('assembly', type=Path)
    parser.add_argument('dest', type=Path)
    a = parser.parse_args()
    paper = Drawing(get_site(a.assembly))
    paper.output(a.dest)
