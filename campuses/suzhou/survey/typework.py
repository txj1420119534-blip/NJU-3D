"""Optional recreation of typeset signs, in pixels and millimetres.

No photograph, handwritten stroke, badge or external typeface is loaded in
the campus builder. Only the finished typeset signs are needed there.
This optional source uses the system Noto Serif CJK SC Bold (SIL OFL 1.1).
"""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFont, ImageDraw
import shapely as sh


def compose(font, text, spacing, em):
    # Print on a single baseline. Keep relative proportions between characters.
    outlines = []
    for char, y in zip(text, spacing, strict=True):
        page = Image.new('L', (328, 328))
        ImageDraw.Draw(page).text((164, 154), char, fill=255, anchor='mm', font=font)
        mask = (np.asarray(page) > 127).astype('uint8')
        contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        def ring(idx):
            pts = cv2.approxPolyDP(contours[idx], 1.06, True)[:, 0]
            return np.rint((pts - [164, 153]) * [em / 256, -em / 256] + [y, 0]).astype(int)
        for i, (_, _, _, parent) in enumerate(hierarchy[0]):
            if parent >= 0:
                continue
            shell = ring(i)
            if len(shell) < 3:
                continue
            holes = [r for j in np.where(hierarchy[0, :, 3] == i)[0] if len(r := ring(j)) > 2]
            geom = sh.Polygon(shell, holes).buffer(0).simplify(1.0)
            for polygon in sh.get_parts(geom):
                if polygon.area < 6:
                    continue
                outlines.append([np.rint(np.array(r.coords)[:-1]).astype(int).tolist()
                                 for r in [polygon.exterior, *polygon.interiors]])
    return outlines


def build(ttc, output, dining=False, housing=False, civic=False, field=False, tech=False,
          lookout=False, transit=False, garden=False):
    font = ImageFont.truetype(str(ttc), 256, index=2)
    assert font.getname() == ('Noto Serif CJK SC', 'Bold')
    lines = {'type': 'Noto Serif CJK SC Bold • SIL OFL 1.1',
             'font_sha256': hashlib.sha256(ttc.read_bytes()).hexdigest(),
             'motto': compose(font, '誠樸雄偉勵學敦行',
                              [-6450, -4820, -3190, -1560, 1560, 3190, 4820, 6450], 1390),
             'stone': compose(font, '南京大学', [-1830, -610, 610, 1830], 903)}
    if field:
        del lines['motto'], lines['stone']
        for char in dict.fromkeys('团结奋斗争先进位坐言起行应势而动心系国家事肩扛国家责'):
            lines[char]=compose(font,char,[0],995)
    if dining:
        del lines['motto'], lines['stone']
        for key,text in [('mains','自选餐'),('snacks','小吃'),('noodles','面点'),('daily','特色菜')]:
            positions=[(2*j+1-len(text))*128 for j in range(len(text))]
            lines[key]=compose(font,text,positions,214)
    if housing:
        del lines['motto'], lines['stone']
        for char in '仁园乙朴甲丙勤真诚己勇':
            lines[char]=compose(font,char,[0],904)
        for key,text in [('post','快递网点'),('clinic','校区门诊部'),('food','十七食堂'),
                         ('branch','校医院苏州校区分院')]:
            positions=[(2*j+1-len(text))*287 for j in range(len(text))]
            lines[key]=compose(font,text,positions,499)
    if civic:
        del lines['motto'], lines['stone']
        lines['library']=compose(font,'图书馆',[-5150,0,5150],1650)
        name='NANJING UNIVERSITY'
        letters=''.join(name.split())
        points=[(2*i+1-len(name))*477 for i,c in enumerate(name) if c!=' ']
        lines['english']=compose(font,letters,points,1040)
    if tech:
        del lines['motto'], lines['stone']
        lines['science']=compose(font,'科创大厦',[-3900,-1300,1300,3900],1980)
        name='SCIENCE INNOVATION BUILDING'
        y=[font.getlength(c)/256*482+31 for c in name]
        centers=[round(sum(y[:i])+y[i]*.5-sum(y)*.5) for i,c in enumerate(name) if c!=' ']
        lines['english']=compose(font,name.replace(' ',''),centers,482)
    if lookout:
        del lines['motto'], lines['stone']
        lines['lookout']=compose(font,'亭湖望',[-404,0,404],281)
    if transit:
        del lines['motto'], lines['stone']
        for i,name in [(49,'南京大学南'),(50,'南京大学东')]:
            lines[str(i)]=compose(font,name,[-920,-460,0,460,920],395)
            lines['line'+str(i)]=compose(font,str(i-48),[0],496)
    if garden:
        del lines['motto'], lines['stone']
        lines['violet']=compose(font,'园紫',[-338,338],562)
        lines['grove']=compose(font,'院士林',[-694,0,694],631)
        lines['university']=compose(font,'南京大学',[-300,-100,100,300],195)
        for key,name,em in [('trees',"Academicians' Trees",344),
                            ('nju','NANJING UNIVERSITY',258)]:
            advances=[font.getlength(c)/256*em+em*.026 for c in name]
            centers=[round(sum(advances[:i])+w*.5-sum(advances)*.5)
                     for i,w in enumerate(advances) if name[i]!=' ']
            lines[key]=compose(font,name.replace(' ',''),centers,em)
    with output.open('x') as f:
        f.write(json.dumps(lines, ensure_ascii=False, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('font', type=Path)
    ap.add_argument('output', type=Path)
    group=ap.add_mutually_exclusive_group()
    group.add_argument('--dining', action='store_true')
    group.add_argument('--housing', action='store_true')
    group.add_argument('--civic', action='store_true')
    group.add_argument('--field', action='store_true')
    group.add_argument('--tech', action='store_true')
    group.add_argument('--lookout', action='store_true')
    group.add_argument('--transit', action='store_true')
    group.add_argument('--garden', action='store_true')
    args = ap.parse_args()
    build(args.font, args.output, args.dining, args.housing, args.civic, args.field, args.tech,
          args.lookout, args.transit, args.garden)
