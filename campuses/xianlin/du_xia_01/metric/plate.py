"""Render the library and lake study in projected metres, with no source rasters."""
from pathlib import Path
import json
import sys
from pyproj import Transformer

ink, grey, orange, green = '#163741', '#4f666e', '#c15a23', '#08716b'
projection = Transformer.from_crs(4326, 32650, always_xy=True)
scale = 3.48


def screen(e, n):
    return round(421 + scale * (e - 684440), 2), round(460 - scale * (n - 3555000), 2)


def ring(points):
    return 'M' + ' '.join('%g,%g' % screen(*projection.transform(*p)) for p in points) + 'Z'


def diagram(g, report):
    floor = report['floor']['main']
    campus = report['campus']['main']
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1620" height="1010" viewBox="0 0 1620 1010">',
        '<rect width="1620" height="1010" fill="#f6f5ef"/>',
        '<g font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif">',
        '<rect x="56" y="165" width="904" height="640" fill="white"/>',
        '<rect x="980" y="165" width="584" height="640" fill="white"/>',
    ]
    emit = svg.append

    def label(x, y, text, size=20, color=ink, bold=False, anchor='start'):
        emit(f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{anchor}" '
             f'font-size="{size}" font-weight="{700 if bold else 400}">{text}</text>')

    def line(x, y, u, v, color=grey, width=1):
        emit(f'<path d="M{x},{y}L{u},{v}" stroke="{color}" stroke-width="{width}"/>')

    def circle(x, y, radius, color=ink, fill='white', width=2):
        emit(f'<circle cx="{x}" cy="{y}" r="{radius}" stroke="{color}" '
             f'fill="{fill}" stroke-width="{width}"/>')

    def square(x, y):
        emit(f'<rect x="{x-3}" y="{y-3}" width="6" height="6" fill="{green}"/>')

    label(52, 55, 'NJU  /  仙林校区     02    图像与地图', 21, green, True)
    label(52, 122, '杜厦图书馆    米制轮廓与西侧入口偏差', 44, ink, True)
    label(1564, 115, 'OpenStreetMap    /    UTM 50N    /    估测', 22, grey, False, 'end')
    label(88, 209, '地图点位与图纸投影', 25, ink, True)
    label(936, 207, '向上为投影北', 19, grey, False, 'end')

    features = {f['properties']['id']: f for f in g['features']}
    main = features[14737621]
    for feat, fill, stroke in ((main, '#dfedeb', green), (features[608727939], '#d5eaf1', '#538eaa')):
        path = ' '.join(ring(w) for w in feat['geometry']['coordinates'])
        emit(f'<path d="{path}" fill-rule="evenodd" fill="{fill}" stroke="{stroke}" stroke-width="2.4"/>')
    label(772, 420, '藜照湖', 20, '#315e73', True, 'middle')
    label(323, 591, '杜厦图书馆', 23, green, True, 'middle')
    north = report['chords']['P1-P2']['grid_length_m']
    label(349, 349, f'北侧两端约 {north:.0f} m', 21, green, True, 'middle')
    label(109, 460, '西侧', 17, grey, False, 'middle')

    nodes = dict(zip(main['properties']['rings'][0]['nodes'], main['geometry']['coordinates'][0],
                     strict=True))
    offsets = [(-35,-7), (-31,-13), (-38,8), (-29,30), (-42,-5), (-43,12)]
    for (name, node), (dx, dy) in zip(report['osm_control_ids'].items(), offsets, strict=True):
        e, n = projection.transform(*nodes[node])
        x, y = screen(e, n)
        circle(x, y, 7)
        u, v = floor['residuals_m'][name]
        j, k = screen(e+u, n+v)
        line(x, y, j, k, orange, 1.6)
        circle(j, k, 4, orange, orange, 0)
        u, v = campus['residuals_m'][name]
        square(*screen(e+u, n+v))
        label(x+dx, y+dy, name, 20, ink, True)

    for door in report['entrances'].values():
        x, y = screen(*door['grid_EN'])
        emit(f'<path d="M{x},{y-8}l8,8 -8,8 -8,-8Z" fill="{ink}" stroke="white" stroke-width="1.6"/>')
    label(475, 624, '南侧入口点', 17, grey, False, 'middle')
    label(575, 451, '临湖入口点', 17, grey, False, 'middle')
    u, v = screen(*report['lake']['building_EN'])
    w, t = screen(*report['lake']['bank_EN'])
    line(u, v, w, t, orange, 3)
    line((u+w)/2, (v+t)/2, 736, 563, orange)
    label(751, 561, '最短', 16, orange, True)
    label(751, 585, f'{report["lake"]["shortest_m"]:.2f} m', 19, orange, True)
    line(113, 720, 113+50*scale, 720, ink, 3)
    for distance in (0, 25, 50):
        x = 113 + distance*scale
        line(x, 714, x, 726, ink, 2)
    label(198, 708, '50 m', 18, grey, False, 'middle')
    circle(104, 769, 7)
    label(123, 776, 'OSM 原点位', 17)
    circle(293, 769, 5, orange, orange, 0)
    label(310, 776, '一层图投影', 17)
    square(470, 769)
    label(488, 776, '校园图投影', 17)

    label(1011, 209, '到 OSM 节点的距离', 24, ink, True)
    label(1533, 209, '单位 m', 19, grey, False, 'end')
    for x, text, color in [(1012,'点号',grey), (1137,'类别',grey), (1345,'一层图',orange), (1514,'校园图',green)]:
        label(x, 263, text, 19, color, True, 'start' if x < 1200 else 'end')
    for j, key in enumerate(report['osm_control_ids']):
        y = 308 + j*45
        if j == 3:
            line(1012, y-30, 1533, y-30, '#aabebd')
        label(1012, y, key, 21, ink, True)
        label(1137, y, '控制' if key in floor['fit'] else '保留', 19, grey)
        for x, data in [(1345,floor), (1514,campus)]:
            label(x, y, f"{data['distances_m'][key]:.2f}", 21, ink, j >= 3, 'end')
    line(1011, 555, 1532, 555, '#aabebd')
    for i, role in enumerate(['fit', 'check']):
        y = 599 + 45*i
        label(1012, y, ('控制' if i == 0 else '保留') + '点均方根差', 20, grey, True)
        for x, data, color in [(1345,floor,orange), (1514,campus,green)]:
            label(x, y, f"{data['rms_m'][role]:.2f}", 24, color, True, 'end')
    label(1012, 711, '西侧转角需核查一层与上部投影。', 22, ink, True)
    label(1012, 756, '地图入口标记不能确定主入口门槛。', 20, grey)
    width, depth = report['envelope']['min_area_rectangle_m']
    label(55, 861, f'地图外框约 {width:.0f} × {depth:.0f} m。临湖间距与图面残差均待现场测量核对。', 25, ink, True)
    label(56, 910, '© OpenStreetMap contributors   ·   www.openstreetmap.org/copyright   ·   ODbL 1.0'
          '   ·   relation 14737621   /   way 608727939', 18, grey)
    label(56, 953, '控制点手读来源    南京大学基本建设处《仙林校区平面图》    /    南京大学图书馆《仙林馆》一层平面图', 18, grey)
    emit('</g></svg>')
    return '\n'.join(svg) + '\n'


if __name__ == '__main__':
    source, dest = map(Path, sys.argv[1:])
    data = json.loads(source.read_text(encoding='utf8'))
    result = json.loads((dest/'study.json').read_text(encoding='utf8'))
    with (dest/'map.svg').open('x', encoding='utf8') as fp:
        fp.write(diagram(data, result))
