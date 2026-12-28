"""Typeset a locally generated study of the winter exhibition, without artworks.

Use the school catalogue's title, venue and dates and the colour relationships
visible at the west approach. This is an original sign layout, no poster file
or reproduction of the exhibited works is needed. See README for typography.
"""

import argparse
from pathlib import Path
from math import sin
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TITLE = '百廿风华  南雍手泽'
SUB = '南京大学藏近现代名人书画手迹展'
IVORY = '#f2e1c4'
GOLD = '#ddaf70'
FOG = '#bba990'


class Page:
    def __init__(self, w, h, base, fonts):
        self.fonts = fonts
        self.im = Image.new('RGB', (w, h), base)
        self.g = ImageDraw.Draw(self.im)

    def row(self, xy, text, size, col=IVORY, serif=True, bold=True, track=0):
        name = 'Noto' + ('Serif' if serif else 'Sans') + 'CJK-' + ('Bold' if bold else 'Regular') + '.ttc'
        font = ImageFont.truetype(str(self.fonts / name), size=size, index=2)
        if track:
            x, y = xy
            for symbol in text:
                self.g.text((x, y), symbol, font=font, anchor='lt', fill=col)
                x += round(font.getlength(symbol)) + track
        else:
            self.g.text(xy, text, font=font, anchor='lt', fill=col)

    def press(self, target, field):
        w, h = self.im.size
        y, x = np.ogrid[:h, :w]
        a = np.array(self.im)
        rng = np.random.default_rng(432)
        for i in range(3):
            v = np.asarray(a[:, :, i], dtype='f')
            a[:, :, i] = np.uint8(np.clip(field(x / w, y / h, v) + rng.normal(0.0, 1.32, (h, w)), 0, 255))
        with target.open('xb') as out:
            Image.fromarray(a).save(out, format='PNG')


def ribbon(p):
    # An original concertina of stippled surfaces. No facsimile calligraphy.
    rng = np.random.default_rng(789)
    marks = [(-89, 0), (230, -63), (521, 123), (827, 27), (1120, 192), (1376, 81), (1571, 214), (1776, 138)]
    for i, ((a, h), (b, k)) in enumerate(zip(marks, marks[1:])):
        y0, y1 = 562 + h, 562 + k
        p.g.polygon(
            [(a, y0), (b, y1), (b, y1 + 345), (a, y0 + 345)], fill=('#524e43' if i % 2 == 0 else '#3c3c36')
        )
        p.g.line((a, y0, b, y1), fill='#9c855c', width=2)
        for x in range(a + 11, b - 5, 14):
            y = y0 + round((x - a) * (y1 - y0) / (b - a))
            f = int(rng.integers(43, 98))
            p.g.line([x, y + 23, x, y + 300], width=1, fill=(f + 5, f, f - 7))
        for j in range(2):
            line = []
            for x in range(a, b + 1, 2):
                y = (
                    y0
                    + (x - a) * (y1 - y0) / (b - a)
                    + 176
                    + 82 * sin(x / 136 + j * 0.09)
                    + 41 * sin(x / 55)
                )
                line.append((x, y))
            p.g.line(line, fill=('#ba8e59' if j == 0 else '#726246'), width=4 - j * 2)
    p.g.rectangle((515, 837, 559, 880), fill='#8b392c')
    p.g.rectangle((519, 841, 555, 876), outline='#c1a176', width=2)


def panel(root, fonts):
    p = Page(2304, 1152, '#192028', fonts)
    p.row((85, 62), TITLE, 155, track=9)
    p.row((89, 253), SUB, 59, track=14)
    p.row((93, 347), 'NANJING UNIVERSITY     /     PAINTING AND CALLIGRAPHY', 27, FOG, False, False, 2)
    p.row((93, 394), 'ART MUSEUM     •     XIANLIN', 22, FOG, False, False, 3)
    p.g.line((92, 458, 2206, 458), fill='#997d56', width=2)
    ribbon(p)
    p.row((90, 1029), '星云楼一层     南京大学美术馆', 26, FOG, False)
    p.row((1822, 93), '南京大学', 41, track=10)
    p.row((1822, 167), '美术馆', 31, FOG, False, True, 7)
    for i, (year, day) in enumerate([('2022', '12.08'), ('2023', '03.31')]):
        p.row((1880, 586 + 209 * i), year, 35, FOG, False)
        p.row((1879, 648 + 209 * i), day, 87, GOLD)
    p.g.line((1810, 577, 1810, 1016), fill=GOLD, width=2)
    for y in (594, 806, 1009):
        p.g.ellipse((1803, y - 7, 1817, y + 7), fill=GOLD)
    p.press(
        root / 'Screen.png',
        lambda x, y, v: v * (1.14 - 0.3 * y + 0.045 * np.sin(12 * x + 5 * y)) + np.maximum(0, 6 - 13 * y),
    )


def fabric(root, fonts):
    p = Page(512, 1536, '#d78f83', fonts)
    for col, words, n in ((55, '百廿风华南雍手泽', 112), (258, SUB, 42)):
        for j, k in enumerate(words):
            p.row((col, 91 + j * int(n * 1.219) + (45 if j > 3 and col == 55 else 0)), k, n)
    p.g.line((220, 91, 220, 1430), fill=IVORY, width=3)
    p.row((267, 1074), '2022', 30)
    p.row((266, 1131), '12.08', 56)
    p.row((267, 1287), '2023', 30)
    p.row((266, 1345), '03.31', 56)
    p.press(root / 'Pennant.png', lambda x, y, v: v * (1.12 - 0.16 * y + 0.063 * np.cos(14 * x + y * 3)))


def stand(root, fonts):
    p = Page(512, 720, '#125568', fonts)
    p.row((42, 50), '南京大学美术馆', 52)
    p.g.line((40, 151, 465, 151), fill=IVORY, width=2)
    p.row((42, 213), '星云楼一层', 38)
    p.row((41, 311), '百廿风华', 63)
    p.row((41, 405), '南雍手泽', 63)
    p.row((46, 615), 'ENTRANCE    →', 35, IVORY, False)
    p.press(root / 'Stand.png', lambda x, y, v: v * (1.06 - 0.15 * y))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out', type=Path)
    cli.add_argument('--fonts', type=Path, default=Path('/usr/share/fonts/opentype/noto'))
    a = cli.parse_args()
    a.out.mkdir(parents=True)
    for fn in (panel, fabric, stand):
        fn(a.out, a.fonts)
