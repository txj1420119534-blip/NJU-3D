"""Vector annotations for five horizontal cuts through the 01 library."""

import base64
import math
from html import escape

import numpy as np
from plan import LEVEL, STAIRS
from alignment import YAW, OFFSET

# Camera positions, not surveyed points. Look directions are projected into plan.
NOTES = {
    1: (
        '庭院与临湖入口',
        [
            ('under', '室外台阶下方'),
            ('courtyard', '一层中庭'),
            ('canyon', '西侧连廊下方'),
            ('foyer', '东侧入口外'),
            ('fins', '临湖幕墙外'),
        ],
        [
            '西翼的一层通道在连廊下方留空。',
            '南侧上行梯段延伸至二层主入口。',
            '检查东侧三处门洞与外部平台的接合。',
        ],
    ),
    2: (
        '主入口与服务大厅',
        [
            ('scroll', '玻璃风斗与题壁'),
            ('lending', '总服务台'),
            ('reference', '工具书阅览区'),
            ('journals', '期刊阅览区'),
            ('archive', '校友展旧景'),
        ],
        [
            '南向玻璃风斗接入二层大厅。',
            '展柜按旧照推算，服务台前留出走道。',
            '展期和现用家具的布置可能不同。',
        ],
    ),
    3: (
        '挑空与临窗自习区',
        [
            ('mezzanine', '俯看二层大厅'),
            ('stack_k', '中文图书区'),
            ('studyline', '北连廊临窗桌'),
            ('upper', '南侧上层视点'),
        ],
        [
            '二层主厅上空保留跨层视线。',
            '东西向窗格和自习桌由影像联合定位。',
            '临窗镜头的楼层归属仍需补查。',
        ],
    ),
    4: (
        '藏书与研修间',
        [('mahogany', '木色书库'), ('seminar', '研修间过道')],
        [
            '书柜与研修间入口主要按照片推演。',
            '检查内墙、窗边座席与书架的相对位置。',
            '相机所在处可切换原库近景对照。',
        ],
    ),
    5: (
        '顶层与退台',
        [],
        [
            '本层缺少可独立定位的馆内实景。',
            '楼板缺口按馆方平面与屋顶照片推演。',
            '家具与分隔示意，不作为现状记录。',
        ],
    ),
}
INK = '#163f38'
TONE = '#586d64'
FADE = '#bfcabd'
RUST = '#a84623'
PAPER = '#fcfbf5'


def drawing(path, floor, library, plate, left, top, width, height, plane, rotation):
    z = LEVEL[floor - 1]
    name, cameras, notes = NOTES[floor]
    rows = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="420mm" height="297mm" viewBox="0 0 420 297">'
    ]
    add = rows.append

    def box(x, y, w, h, fill=PAPER):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>')

    def line(x, y, a, b, colour=INK, w=0.2, attr=''):
        add(f'<path d="M{x},{y} L{a},{b}" stroke="{colour}" stroke-width="{w}" {attr}/>')

    def word(x, y, text, sz=3.15, colour=INK, align='start', bold=False, serif=False):
        font = 'Noto Serif CJK SC' if serif else 'Noto Sans CJK SC'
        weight = 'bold' if bold else 'normal'
        add(
            f'<text x="{x}" y="{y}" font-size="{sz}" fill="{colour}" font-family="{font}" font-weight="{weight}" text-anchor="{align}">{escape(str(text))}</text>'
        )

    def dot(x, y, key, background=RUST):
        add(f'<circle cx="{x}" cy="{y}" r="2.91" fill="{background}" stroke="{PAPER}" stroke-width=".32"/>')
        word(x, y + 1.1, key, 2.7, PAPER, 'middle', True)

    def local(p):
        return 12 + 2 * (p[0] - left), 25 + 2 * (top - p[1])

    def dim(a, b, mark):
        d = np.subtract(b, a)
        mid = np.mean([a, b], 0)
        ang = 0 if d[0] else -90
        span = float(np.linalg.norm(d))
        add(f'<g transform="translate({mid[0]} {mid[1]}) rotate({ang})">')
        line(-span / 2, 0, span / 2, 0, TONE, 0.14)
        for x in (-span / 2, span / 2):
            line(x, -1.7, x, 1.7, TONE, 0.15)
            line(x - 0.62, 0.62, x + 0.62, -0.62, INK, 0.28)
        box(-14, -2.4, 28, 5)
        word(0, 1.1, mark, 3, TONE, 'middle', True)
        add('</g>')

    box(0, 0, 420, 297)
    box(12, 5, 3, 15, INK)
    word(19, 15.85, '杜厦图书馆', 7.45, INK, 'start', True, True)
    word(63, 15.4, f'{floor}F　{name}', 5.1, INK, 'start', True)
    word(308, 14.5, '南京大学  /  仙林校区       建筑模型校核', 3.55, TONE, 'end')
    line(12, 22.5, 408, 22.5, INK, 0.38)
    data = base64.b64encode(path.with_suffix('.png').read_bytes()).decode('ascii')
    add(
        f'<image x="12" y="25" width="{width * 2}" height="{height * 2}" xlink:href="data:image/png;base64,{data}"/>'
    )
    outline = np.array(plate['points'])
    lo, hi = outline.min(0), outline.max(0)
    dx, dy = hi - lo
    x0, y0 = local(lo)
    x1, y1 = local(hi)
    dim((x0, 30), (x1, 30), f'{dx:.2f} m')
    dim((19, y1), (19, y0), f'{dy:.2f} m')
    dash = 'stroke-dasharray="0.9 1.3"'
    for x in (x0, x1):
        line(x, 31.7, x, y1 - 0.45, TONE, 0.13, dash)
    for y in (y0, y1):
        line(20.7, y, x0 - 0.45, y, TONE, 0.13, dash)
    # North on a drawing with local building axes is 9.88 degrees clockwise
    # from up. The camera bearings below use local axes, not true north.
    add(f'<g transform="translate(293,258) rotate({YAW})">')
    add(f'<path d="M-3,4 L0,-8 L3,4 L0,2 Z" fill="{INK}"/><path d="M0,-6 L2,3 L0,1 Z" fill="{PAPER}"/>')
    word(0, -9.8, 'N', 3.4, INK, 'middle', True)
    add('</g>')
    word(293, 269, '格网北', 2.95, TONE, 'middle')
    word(28, 252, '1 ∶ 500', 3.35, INK, 'start', True)
    for i in range(4):
        box(28 + 10 * i, 257, 10, 1.95, INK if i % 2 == 0 else '#b9c5b6')
    for i in [0, 1, 2, 4]:
        word(28 + 10 * i, 264, str(i * 5) + (' m' if i == 4 else ''), 2.85, TONE, 'middle')
    line(313, 26.5, 313, 275, FADE, 0.27)
    word(320, 14.3, 'X L    /    D X                         0 1', 3.45, TONE, 'start', True)
    word(408, 14.3, 'A – 0' + str(floor), 4.3, INK, 'end', True)
    word(320, 36, '剖切标高', 3.6, INK, 'start', True)
    word(408, 37, f'{z + plane:+.2f} m', 6.1, RUST, 'end', True)
    line(320, 42, 408, 42, FADE)
    for label, val, y in [
        ('本层楼面', f'{z:+.2f} m', 49),
        ('至上层板面', f'{LEVEL[floor] - z:.2f} m', 56),
        ('模型楼板轮廓面积', f'{plate["area"]:,.1f} m²', 63),
    ]:
        word(320, y, label, 3.1, TONE)
        word(408, y, val, 3.28, INK, 'end')
    for i, h in enumerate(LEVEL):
        yy = 104 - 1.22 * h
        active = i + 1 == floor
        line(320, yy, 367, yy, INK if active else FADE, 0.64 if active else 0.28)
        word(
            371,
            yy + 1.1,
            '屋面' if i == 5 else str(i + 1) + ' F',
            2.85,
            INK if active else TONE,
            'start',
            active,
        )
        word(408, yy + 1.1, f'{h:+.2f}', 2.85, INK if active else TONE, 'end', active)
    yy = 104 - 1.22 * (z + plane)
    line(320, yy, 367, yy, RUST, 0.42, 'stroke-dasharray="2.5 1.3"')
    word(320, 115, '机位索引' if cameras else '楼梯开口中心', 3.65, INK, 'start', True)
    word(408, 115, '本层平面投影', 2.85, TONE, 'end')
    line(320, 119, 408, 119, FADE)
    controls = []
    if cameras:
        for i, (k, title) in enumerate(cameras):
            c = library['cameras'][k]
            eye = rotation @ c['eye']
            aim = rotation @ c['aim']
            if not z <= eye[2] < LEVEL[floor]:
                raise ValueError(('Check storey', k))
            x, y = local(eye)
            ang = math.degrees(math.atan2(aim[0] - eye[0], aim[1] - eye[1]))
            add(f'<g transform="translate({x} {y}) rotate({ang})">')
            add(f'<path d="M-1.7,-2 L0,-5.45 L1.7,-2Z" stroke="{PAPER}" stroke-width=".28" fill="{RUST}"/>')
            add('</g>')
            dot(x, y, i + 1)
            row = 126 + 9.35 * i
            dot(323, row - 1.2, i + 1)
            word(329, row, title, 3.12)
            word(408, row, 'du_' + k, 2.9, TONE, 'end')
            controls.append(
                dict(
                    id=i + 1,
                    camera='du_' + k,
                    local_eye_m=eye.tolist(),
                    grid_eye_m=(np.asarray(c['eye']) + OFFSET).tolist(),
                    drawing_angle=ang,
                )
            )
    else:
        for i, (sx, sy) in enumerate(STAIRS):
            point = (sx + 2.25, sy + 3.12)
            x, y = local(point)
            dot(x, y, i + 1, INK)
            row = 126 + 9.35 * i
            dot(323, row - 1.2, i + 1, INK)
            word(329, row, '梯井 ' + str(i + 1), 3.1)
            word(408, row, f'({point[0]:.2f}, {point[1]:.2f}) m', 3.1, TONE, 'end')
            controls.append(dict(id=i + 1, local_stair_m=list(point)))
    line(320, 172, 408, 172, FADE)
    word(320, 181, '阅读提示', 3.65, INK, 'start', True)
    for i, text in enumerate(notes):
        word(320, 189 + 6 * i, text, 3.06, TONE)
    key = [
        (INK, '水平切到的实体'),
        ('#b98b59', '木作与家具'),
        ('#7da175', '庭院植被'),
        ('#79b2b0', '玻璃与半透明构件'),
    ]
    for i, (colour, text) in enumerate(key):
        x = 320 + 43 * (i % 2)
        y = 211 + 7 * (i // 2)
        box(x, y - 2.6, 4.8, 2.6, colour)
        word(x + 7.4, y, text, 2.94, TONE)
    line(320, 225, 408, 225, FADE)
    for i, t in enumerate(
        [
            '楼板尺寸按建筑轴线外包范围标注。',
            '从楼面上方 1.30 米切开，向下观察。',
            '图中颜色按构件用途归类，不作材质样板。',
            '楼板面积包含模型内局部伸出部分。',
            '图面纵轴向格网北偏西 9.88°。',
            '标高均为相对值，平面单位为米。',
            '此图供数字模型复核，请勿用于施工。',
        ]
    ):
        word(320, 234 + 6.26 * i, t, 3.0, TONE)
    line(12, 279.5, 408, 279.5, INK, 0.34)
    word(12, 288.5, 'NJU-3D     /     仙林 01      ·      校园重建研究', 3.15, INK, 'start', True)
    word(
        162,
        288.5,
        '底图依据  © OpenStreetMap 贡献者  ·  ODbL 1.0      /      功能分区参考南京大学图书馆',
        2.82,
        TONE,
        'start',
    )
    word(408, 288.5, f'A3    ·    原大打印       {floor} / 5', 3.2, INK, 'end', True)
    add('</svg>')
    with path.with_suffix('.svg').open('x') as f:
        f.write(''.join(rows))
    return controls
