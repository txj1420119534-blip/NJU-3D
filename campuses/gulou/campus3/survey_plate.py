"""Two same-scale terrain plates, rasterised from the actual triangulated meshes."""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'campus'), str(HERE.parent/'campus2')]
from review import font, PAPER, INK, RED, GREY, RULE
from relief import ramp
from terrain import LABELS


def plate(raw, previous_z, report):
    cv2.setNumThreads(1)
    im = Image.new('RGB', (2020, 1270), PAPER)
    d = ImageDraw.Draw(im)

    def text(x, y, caption, size=23, color=INK, anchor='lm', serif=False):
        d.text((x, y), caption, font=font(size, serif), anchor=anchor, fill=color)

    mesh = raw['surface']
    points, faces = np.array(mesh['vertices']), np.array(mesh['faces'])
    low = points[:, :2].min(axis=0)
    high = points[:, :2].max(axis=0)
    k = min(644/(high[0]-low[0]), 800/(high[1]-low[1]))

    def project(p):
        return (np.array(p)[..., :2]-[low[0], high[1]])*[k, -k]+[9, 8]

    # Interpolate Z on each triangle. Margins may extend a fraction of a pixel.
    xy = project(points)
    ids = np.full((820, 664), -1, np.int32)
    for i, tri in enumerate(np.rint(xy[faces]*16).astype('int32')):
        cv2.fillConvexPoly(ids, tri, i, shift=4)
    row, col = np.nonzero(ids >= 0)
    tri = faces[ids[row, col]]
    a, b, c = xy[tri].transpose(1, 2, 0)
    offset = np.array([col, row])-a

    def wedge(u, v):
        return u[0]*v[1]-u[1]*v[0]

    weights = np.array([wedge(offset, c-a), wedge(b-a, offset)]) / wedge(b-a, c-a)
    weights = np.clip(np.vstack([1-weights.sum(0), weights]), 0, 1)
    weights /= weights.sum(axis=0)

    text(57, 60, '鼓楼校区    /    南北地势复核', 49, serif=True)
    text(1950, 59, 'NJU–3D      /      CAMPUS   03', 24, RED, 'rm')
    text(60, 130, '两稿共用同一色标与图幅，等高距 2 m。北大楼外地坪设为零，标高均为模型推算，缺现场测量。', 24, GREY)
    d.line((60, 170, 1960, 170), fill=RULE, width=2)
    buildings = {b['asset']: b for b in raw['buildings'] if b['asset']}
    for left, grades, title in [(50, previous_z, '02    /    单一尺度滤波'), (724, points[:, 2], '03    /    多尺度滤波与坡面约束')]:
        text(left+10, 212, title, 28, RED, serif=True)
        values = np.zeros_like(ids, dtype=float)
        values[row, col] = (grades[tri.T]*weights).sum(axis=0)
        colors = ramp(values)
        for level in range(-16, 1, 2):
            contours, _ = cv2.findContours(((ids >= 0) & (values >= level)).astype('uint8'),
                                           cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(colors, contours, -1, (88, 111, 88), 1, cv2.LINE_AA)
        im.paste(Image.fromarray(colors), (left, 249), Image.fromarray((ids >= 0).astype('uint8')*255))

        def screen(coords):
            return [tuple(q) for q in project(coords)+[left, 249]]

        d.line(screen(raw['border']), fill=INK, width=2)
        for b in raw['buildings']:
            d.polygon(screen(b['ring']), fill='#fdf4dc', outline='#756f5b')
        for i, key in enumerate(LABELS, 1):
            x, y = project(buildings[key]['pose']) + [left, 249]
            d.ellipse((x-11, y-11, x+11, y+11), fill=INK, outline=PAPER)
            text(x, y, str(i), 14, 'white', 'mm')

    text(1430, 211, '主要建筑门前地坪', 29, serif=True)
    text(1950, 214, '02   →   03    /    m', 21, GREY, 'rm')
    for i, (key, name) in enumerate(LABELS.items(), 1):
        y = 230 + i*51
        x = 1449
        d.ellipse((x-14, y-14, x+14, y+14), fill=INK)
        text(x, y, str(i), 17, 'white', 'mm')
        text(1480, y, name)
        old, new = report['grade_metrics'][key]
        text(1828, y, f'{old:.2f}', 23, GREY, 'rm')
        text(1952, y, f'{new:.2f}', 24, RED, 'rm')
    d.line((1430, 825, 1950, 825), fill=RULE, width=2)
    text(1430, 866, '校内 78 点相对高程差绝对值中位数', 24, serif=True)
    for i, key in enumerate(('GLO30', 'AW3D30')):
        y = 920 + 47*i
        text(1430, y, ('Copernicus GLO-30', 'AW3D30  (JAXA)')[i], 22, GREY)
        for n, x, color in [('02', 1828, GREY), ('03', 1952, RED)]:
            text(x, y, '%.2f m' % report['comparisons'][n][key]['median_abs_m'], 22, color, 'rm')
    text(1430, 1020, '仅核对趋势，无法证明地面实测精度。', 21, GREY)
    for i in range(510):
        d.line((85+i, 1092, 85+i, 1117), fill=tuple(ramp(-17+i/509*17)))
    for n in (-17, -12, -8, -4, 0):
        text(85+(17+n)*509/17, 1146, f'{n} m', 19, GREY, 'mm')
    x = 765
    d.line((x, 1117, x+200*k, 1117), fill=INK, width=3)
    for i in (0, 1, 2):
        d.line((x+100*k*i, 1107, x+100*k*i, 1124), fill=INK, width=2)
        text(x+100*k*i, 1146, str(i*100), 18, GREY, 'mm')
    text(975, 1120, '米    /    WGS 84 · UTM 50N　　上为网格北　　建筑外框为 OSM 概化轮廓', 22, GREY)
    d.line((60, 1180, 1960, 1180), fill=RULE, width=2)
    text(60, 1220, 'SRTM data courtesy of the U.S. Geological Survey      /      © OpenStreetMap contributors    ·    openstreetmap.org/copyright    ·    ODbL 1.0', 20, GREY)
    return im
