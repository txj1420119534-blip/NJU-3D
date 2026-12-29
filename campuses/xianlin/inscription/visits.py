"""Bound, offline contact book for one private Xianlin camera and model edition."""

import argparse
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from math import dist, isfinite
from pathlib import Path
import re

from PIL import Image

HERE = Path(__file__).resolve().parent

# Titles are location labels. Preserve the actual character forms on the meshes.
NOTES = {
    'stone1': (
        '仙林大道 · 第一石',
        '南',
        '看起笔和下缘两处转折。横排校名的四个字分刻在四块斜面上，石块的倾角和刻槽深度按影像估计。',
    ),
    'stone2': (
        '仙林大道 · 第二石',
        '京',
        '看上方的点和下部两侧的笔锋。实景中树叶和花朵也会反射金黄色，按颜色取样时要排除石块外的背景。',
    ),
    'stone3': (
        '仙林大道 · 第三石',
        '大',
        '笔画少，撇捺之间的留白大。对照石面的竖边，可以分清笔势的倾斜和摄影透视。',
    ),
    'stone4': (
        '仙林大道 · 第四石',
        '學',
        '上半部小笔画密集。放大看字腔的开口和相邻的金边，再转到档案馆，比较同一校名中的两种写法。',
    ),
    'outside': (
        '西门 · 校外一侧',
        '南京大學',
        '同一横排校名到了门楣上，四字共享一块横向石面。字距按此处两张照片单独定位。',
    ),
    'inside': (
        '西门 · 校内一侧',
        '國立中央大學',
        '从最右边的「國」向左读。门内侧保留六字横额，门内外各有独立的字面和安装位置。',
    ),
    'du': (
        '二源广场 · 杜厦南立面',
        '杜厦图书馆',
        '题名从竖向遮阳片前伸出。切到地面，观察字底与窗格的相对高度，再看玻璃后的楼层。',
    ),
    'archive': (
        '淮安楼 · 门内横额',
        '南京大学档案馆',
        '「学」字上部有三笔。按档案馆自己的门面照片定形。横额离地较低，容易受雨棚阴影影响。',
    ),
    'eaves': (
        '淮安楼 · 高处楼名',
        '淮安楼',
        '抬头看女儿墙前的楼名。它与入口的档案馆横额在不同平面，两组字分别消除透视。',
    ),
    'hall': (
        '公教一区 · 思善堂',
        '思善堂',
        '从上向下读。「思」在校方全景里跨过两个立方面，分面投影后再把各笔接回同一立面。',
    ),
    'society': (
        '社会学院 · 楼名',
        '社会学院',
        '金属字沿墙面分开安装。用相邻窗列和石缝作参照，比较字高、字间留白和边缘反光。',
    ),
    'south': (
        '南部组团 · 左涤江楼',
        '左涤江楼',
        '四字的跨度按校方全景校核。再看公教二区，两处竖题里的「楼」另有各自的字形。',
    ),
    'gym': (
        '方肇周体育馆 · 檐口',
        '方肇周体育馆',
        '取形依据为 2010 年旧照。屋顶六字和各入口的门号分别制作，门号旁的小字保留近似转写。',
    ),
    'pan': (
        '潘忠来楼 · 院名',
        '电子科学与工程学院',
        '西侧树冠接近字面。近景从枝梢上方看，地面视点沿树间空隙向上看，留意长题字两头的透视变化。',
    ),
    'zhu': (
        '朱共山楼 · 院名',
        '地球科学与工程学院',
        '以竖向构件为参照，比较整行题名的跨度。切到地面，可见树丛与字面之间的距离。',
    ),
    'kunshan': (
        '昆山楼 · 院名',
        '地理与海洋科学学院',
        '与朱共山楼的牌面长度接近。对照两组字里的「科学学院」，看字身、空隙和末笔变化。',
    ),
    'teaching': (
        '公教二区 · 北侧',
        '教学楼',
        '字形取自 2010 年北侧照片。留意「楼」的木字旁，再切到下一处，看东墙上的同一个字。',
    ),
    'siyuan': (
        '公教二区 · 东侧',
        '思源楼',
        '按全景里的东向竖题另取笔画。两组题字所据影像时期不同，不能据此断定两者悬挂的起止年份。',
    ),
    'environment_end': (
        '环境学院 · 转角竖题',
        '环境学院',
        '沿塔楼转角逐字校正竖题。以玻璃的水平分格为参照，比较四个字的间隔。',
    ),
    'environment_roof': (
        '环境学院 · 屋面横题',
        '环境学院',
        '横向四字按各自边界分离。和前一处竖题文字相同，轮廓分别来自两块实物字牌。',
    ),
    'chemistry_west': (
        '化学楼 · 西侧',
        '南京大学化学楼',
        '整行七个字按西墙实景重建。将开头四字与南门、西门和档案馆的写法对照。',
    ),
}


def read(path):
    return json.loads(path.read_bytes())


def image(path, pixels, *, thumbnail=False):
    with Image.open(path) as im:
        if im.size != pixels or im.mode != 'RGB' or im.format != 'PNG' or im.getexif().get(274, 1) != 1:
            raise ValueError('Use unrotated RGB Cycles PNGs with their own receipts')
        if thumbnail:
            im.thumbnail((360, 280), Image.Resampling.LANCZOS)
        data = BytesIO()
        im.save(data, 'WEBP', quality=87 if thumbnail else 95, method=5)
    return 'data:image/webp;base64,' + b64encode(data.getvalue()).decode('ascii')


def capture(name, cameras, folder):
    camera = read(cameras / (name + '.json'))
    if camera['format'] != 'NJU-3D/Xianlin/Camera-1' or not re.fullmatch('[0-9a-f]{64}', camera['model']):
        raise ValueError('Invalid scout ' + name)
    record = read(folder / (name + '.json'))
    shot = record['scout']
    pixels = record['width'], record['height']
    eye = camera['eye']
    aim = [x + 10 * v for x, v in zip(eye, camera['front'], strict=True)]
    if (
        record['view'] != name
        or camera['model'] != shot['model']
        or shot['pixels'] != camera['pixels']
        or not shot['follows_sun']
        or not dist(shot['direction'], camera['sun']) < 1e-6
        or min(pixels) < 240
        or max(pixels) > 6144
        or pixels[1] != round(pixels[0] / record['aspect'])
        or not abs(record['aspect'] - camera['pixels'][0] / camera['pixels'][1]) < 1e-6
        or not dist(record['eye'], eye) < 0.00018
        or not dist(record['aim'], aim) < 0.00018
        or not abs(record['lens'] - camera['lens_mm']) < 0.00002
        or not all(isfinite(v) for v in eye + aim)
    ):
        raise ValueError('Re-render ' + name + ' with the selected camera')
    source = folder / (name + '.png')
    note = {k: record[k] for k in ('width', 'height', 'samples', 'frame', 'ev', 'mood', 'denoise', 'lens')}
    note.update(sha256=sha256(source.read_bytes()).hexdigest(), name=name, camera=camera)
    return note, image(source, pixels)


def collect(a):
    result, files = [], []
    batch = None
    loc = [p for p in read(a.locations) if p['id'].startswith('ink-')]
    if len(loc) != len(NOTES) or {p['id'][4:] for p in loc} != NOTES.keys():
        raise ValueError('Use the 21-title edition of Locations.json')
    for p in loc:
        key = p['id'][4:]
        where, title, text = NOTES[key]
        views = []
        for folder, prefix in ((a.details, 'sign-'), (a.street, 'sign-street-')):
            view, src = capture(prefix + p['id'], a.cameras, folder)
            cam = view['camera']
            state = (cam['model'], view['frame'], cam['month'], cam['solar_hour'], cam['sun'])
            if batch and batch != state:
                raise ValueError('Inconsistent model, frame or lighting')
            batch = state
            if not views:
                view['thumb'] = len(files)
                files.append(
                    image(folder / (view['name'] + '.png'), (view['width'], view['height']), thumbnail=True)
                )
            view['src'] = len(files)
            files.append(src)
            views.append(view)
        if dist(*[v['camera']['eye'] for v in views]) < 0.2:
            raise ValueError('Choose two different viewpoints for ' + key)
        result.append(dict(id=key, where=where, title=title, text=text, views=views))
    return result, files


def main(a):
    entries, files = collect(a)
    notice = a.notice.read_text(encoding='utf-8')
    template = Path(__file__).with_suffix('.html').read_text(encoding='utf-8')
    template = template.replace('%%LOCATIONS%%', sha256(a.locations.read_bytes()).hexdigest())
    doc = json.dumps(dict(entries=entries, notice=notice), ensure_ascii=False, allow_nan=False)
    data = ''.join(
        f'<script type="application/octet-stream" id="photo{i}">{b}</script>' for i, b in enumerate(files)
    )
    with a.book.open('x', encoding='utf8') as stream:
        stream.write(
            template.replace('<!--FILES-->', data).replace('/*ITEMS*/null', doc.replace('<', r'\u003c'))
        )
    print(a.book.name, len(entries), len(files), a.book.stat().st_size)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('locations', 'cameras', 'details', 'street', 'notice', 'book'):
        cli.add_argument(key, type=Path)
    main(cli.parse_args())
