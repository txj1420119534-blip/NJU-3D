"""Pack an offline, pixel-registered comparison of matched Scope exposures.

Reject changed cameras, take indices, geometry, sampling and altered images.
Only use cleared input scenes for a public comparison.
"""

import argparse
import base64
import io
import json
import hashlib
import subprocess as sp
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'film/scope'))
from album import TITLES
from program import digest

# What to inspect at the same point in the two renders. Supplemental
# studies can use the camera's ordinary caption if they have no entry here.
GUIDE = {
    'Library': ('金属翼片', '沿曲面比较反光带的宽度，再看暗面墙体、玻璃和近岸荷叶。'),
    'Square': ('日光下的墙面', '对照建筑转角、入口台阶和远景反光。远景尺度下，表面颗粒应逐渐融入底色。'),
    'Sign': (
        '湿石与倒影',
        '看题名石两侧的雨痕，再沿金色笔画向下看路面。积水边缘露出的粗糙路面会打断倒影。',
    ),
    'Shelves': ('布面与烫金', '看焦内书脊的弧面、压纹和下缘的金线。层板截面与立板上的木纹各沿长边延伸。'),
    'Crane': ('铜的明暗', '从颈部的亮边看到翅下。铜绿、抛光面与羽片凹处对同一片天空的反射不同。'),
    'Canal': ('蜡质与透光', '对照逆光的花尖和暗处的叶脉。荷叶有蜡质反光，花瓣边缘有薄层透光。'),
    'Magic': (
        '曲面上的暮光',
        '顺着立面弧线比较遮阳翼片的明暗，再看湖面接住的光。细密格栅在原尺寸下较易辨别。',
    ),
    'Stroke': ('凿面与金漆', '看笔画转折处细窄的亮边。凹凸由原来的凿痕几何和细颗粒法线共同形成。'),
    'Gate': ('斜切石面', '比较题名石、侧墙和花带。粗凿面与侧墙共用石材颗粒，受水和磨损程度不同。'),
    'Steel': ('拉丝铝与玻璃', '看阳光落在弧形翼片上的宽度，以及缝隙里能看见的玻璃反射、室内灯带。'),
    'Letter': ('漆面与白墙', '看题字背面的木纹、窗棂旁的浅色墙面和右侧闸机。保留纸面笔迹与原有室内照明。'),
    'Song': ('朱漆与灰泥', '在侧光下比较木门的漆面和院墙的散射，再看栏板接缝。'),
    'Reflection': ('湖岸的反射', '比较背阴处的水色与低角度反光。岸边倒影随水面坡度变化。'),
    'Blackboard': ('浅木与饰面', '比较桌面、板边和座椅。木纹的方向取自每块板的长边。'),
    'Atrium': ('织物与石板', '从遮阳织物的亮部移到背光面，比较两版的色差和高光。'),
    'Practice': ('树荫里的铺地', '比较路面颗粒、阳光穿过的树叶和远处建筑。原有的树皮贴图仍然保留。'),
    'Theatre': ('板缝与石基', '看墙体接合处和地面受光的变化。只在可辨认的矩形构件上按四边计算磨损。'),
    'Grove': ('叶片与树影', '逆光叶片透出的暖色与阴影里的冷色分别计算，比较枝叶相叠处。'),
    'Window': ('漏窗与墙面', '沿漏窗边缘观察墙面明暗和朱漆反光。'),
    'Pavilion': ('檐下的湿气', '比较灰泥和漆木对雨天光线的响应，再看湿铺地的反光。'),
    'Amber': ('水面与岸线', '看水面高光如何落到近岸，以及暗处能否分清石基和水面。'),
    'Sunrise': (
        '晨雾里的车站',
        '远景先看高架与树林的明暗分离。对照背光侧的变化，细纹在这个距离已难以分辨。',
    ),
    'Morning': ('林下的反光', '沿车把的轮廓看反光，再看地面日照和树荫的交界。'),
    'Axis': ('广场铺地', '沿中轴向北看铺地。比较暗部的粗糙度和远处树冠的颜色。'),
    'Sishan': ('玻璃转角', '比较思善堂的玻璃转角、侧墙与台阶。近处的石面和窗里的天光变化不同。'),
    'Terra': ('体育馆的红色', '比较向光和背光的竖片。看轮廓内的红色与下方玻璃上的倒影。'),
    'Planet': ('穹顶和树冠', '比较银色穹顶的反光带与山坡上的树冠。'),
    'Reed': ('檐下朱漆', '看屋檐下木构件的明暗与侧墙的散射。'),
    'Curb': ('路边积水', '近看水膜在路面颗粒间的断续和树影。'),
    'Rainwater': ('雨中的湖面', '看细雨落入水面时，倒影如何被水纹分开。'),
    'Water': ('夜间水色', '对照喷泉、岸边灯光和水面反射。水柱仍使用原有的粒子层。'),
    'Canteen': ('玻璃与金属板', '对照餐厅外墙的倒影。比较玻璃和金属板接收蓝调天光的差别。'),
    'Home': ('宿舍入口', '比较树影下的墙面和门厅内的颜色。'),
    'Await': ('站台暮色', '沿屏蔽门看反射的亮线，再看站台地面的粗糙度。'),
    'Cab': ('列车与高架', '比较车窗反光、近处栏杆与远处的楼群。'),
    'Quiet': ('夜景远眺', '从空中比较远处的屋顶和灯下树冠。以这个距离看，表面细节对画面的影响较小。'),
}


def photo(root, row, size):
    path = root / f'{row["frame"]:06d}.png'
    if (
        path.is_symlink()
        or path.stat().st_size != row['bytes']
        or digest(path) != row['sha256']
        or row['bits'] != 16
    ):
        raise ValueError('Review unmodified 16-bit renders only')
    with path.open('rb') as f:
        if f.read(26)[24:26] != bytes([16, 2]):
            raise ValueError('Expected RGB48 PNG')
    with Image.open(path) as im:
        if im.size != tuple(size) or im.format != 'PNG':
            raise ValueError('Incorrect raster')
        # An 8-bit display copy at full pixel count. No sharpening, grading,
        # cropping or interpolation between the original two images.
        out = io.BytesIO()
        im.convert('RGB').save(out, 'WEBP', lossless=True, method=3)
    return 'data:image/webp;base64,' + base64.b64encode(out.getvalue()).decode('ascii')


def match(before, after, *, historical=False):
    a, b = (json.loads((d / 'stills.json').read_bytes()) for d in (before, after))
    same = ('mode', 'edit', 'stage', 'size', 'samples')
    if a['mode'] != 'scope' or any(a[key] != b[key] for key in same):
        raise ValueError('Expected the same shot list, geometry, raster and samples')
    assets = {'layers.xl', 'look.xl', 'fill.xl', 'spray.xl'}
    old_maps = a.get('resources', {})
    new_maps = b.get('resources', {})
    if old_maps and new_maps and old_maps != new_maps:
        raise ValueError('Lighting, base textures, spray or colour transform changed')
    legacy = a['engine'] != b['engine'] or any(m.keys() != assets for m in (old_maps, new_maps))
    if legacy and not historical:
        raise ValueError(
            'Use the same renderer and current reports, or request an explicit historical comparison'
        )
    if digest(before / 'single.xl') != digest(after / 'single.xl'):
        raise ValueError('Camera, weather, actor transforms or source timing changed')
    if a.get('optical', False) != b.get('optical', False):
        raise ValueError('Both passes must use the same sensor filter')
    if a.get('materials') or not b.get('materials'):
        raise ValueError('Supply the control first and the surface pass second')
    for old, new in zip(a['frames'], b['frames'], strict=True):
        if any(old[f] != new[f] for f in ('frame', 'camera', 'registration', 'shot')):
            raise ValueError('Unregistered frame ' + str(new['frame']))
        name = new['shot']
        title, place, default = TITLES[name]
        material, note = GUIDE.get(name, (title, default))
        yield dict(
            label=material,
            title=title,
            place=place,
            note=note,
            size=b['size'],
            samples=b['samples'],
            optical=b.get('optical', False),
            frame=new['frame'],
            shot=name,
            stage=b['stage'],
            edit=b['edit'],
            register=new['registration'],
            pose={k: v for k, v in new['camera'].items() if k not in {'cut', 'frame'}},
            bank=b['materials'],
            historical=legacy,
            engines=[a['engine'], b['engine']],
            resources=[old_maps, new_maps],
            before_sha256=old['sha256'],
            after_sha256=new['sha256'],
            a=photo(before, old, a['size']),
            b=photo(after, new, b['size']),
        )


def elementary(paths):
    """Compare frame-bearing H.264 across the two MP4 layouts.

    Remuxing can change headers and the location of SPS/PPS. Convert to
    Annex B like FFmpeg's concat demuxer. Do not run an input playlist.
    """
    acc = hashlib.sha256()
    for path in paths:
        cmd = [
            'ffmpeg',
            '-v',
            'error',
            '-nostdin',
            '-i',
            path,
            '-map',
            '0:v:0',
            '-c',
            'copy',
            '-bsf:v',
            'h264_mp4toannexb',
            '-f',
            'h264',
            '-',
        ]
        with sp.Popen(cmd, stdout=sp.PIPE) as p:
            while data := p.stdout.read(256 * 1024):
                acc.update(data)
            if p.wait():
                raise RuntimeError('Cannot extract video from ' + str(path))
    return acc.hexdigest()


def check_roll(cut, rush, release, items):
    import transfer

    sheet = json.loads(cut.read_bytes())
    plan = json.loads((rush / 'plan.json').read_bytes())
    receipts = json.loads((release / 'release.json').read_bytes())
    edit = digest(cut)
    assets = plan['inputs']
    frames = len(sheet['frames'])
    if (
        edit != receipts['edit']
        or edit != assets['manifest']
        or frames != plan['total_frames']
        or plan['params']['fps'] != 24
    ):
        raise ValueError('Mismatched timeline, footage or movie')
    files = {'layers.xl': 'maps', 'look.xl': 'grade', 'fill.xl': 'light', 'spray.xl': 'plume'}
    resources = {file: assets[slot] for file, slot in files.items()}
    items.sort(key=lambda x: x['frame'])
    for still, shot in zip(items, sheet['cuts'], strict=True):
        if (
            still['historical']
            or still['edit'] != edit
            or still['stage'] != assets['stage']
            or still['bank'] != assets.get('materials')
            or still['resources'][1] != resources
            or still['shot'] != shot['name']
            or not shot['start'] <= still['frame'] <= shot['end']
        ):
            raise ValueError('Use one matched material print per film shot')
        still.update(start=shot['start'], end=shot['end'])
    original = release / 'Scope-10.mp4'
    web = release / 'Scope.mp4'
    if (
        transfer.inspect(original, sheet, True, True) != receipts['master']
        or transfer.inspect(web, sheet, False, True) != receipts['web']
    ):
        raise ValueError('Review the release hashes and chapters')
    sources = []
    pos = 0
    for job in plan['jobs']:
        name = job['file']
        clip = rush / name
        if Path(name).name != name or clip.suffix != '.mp4' or clip.is_symlink():
            raise ValueError('Use a local camera roll')
        record = json.loads(clip.with_suffix('.json').read_bytes())
        if (
            job['start'] != pos
            or job['stop'] <= pos
            or any(record[key] != v for key, v in job.items())
            or clip.stat().st_size != record['bytes']
            or digest(clip) != record['hash']
        ):
            raise ValueError('Changed camera rushes')
        pos = job['stop']
        sources.append(clip)
    if pos != frames or elementary(sources) != elementary([original]):
        raise ValueError('10-bit master does not contain these frames in order')
    print('Verified the movie, both releases and', len(sources), 'segments')
    return web, dict(
        title=sheet.get('series', '仙林'),
        optical=plan['params'].get('optical', False),
        bytes=receipts['web']['bytes'],
        size=[receipts['web'][k] for k in ('width', 'height')],
        file=receipts['web']['sha256'],
        frames=frames,
        notice=(HERE.parent / 'survey/NOTICE.txt').read_text(encoding='utf8'),
    )


def packets(out, video):
    with video.open('rb') as source:
        while data := source.read(3 * 256 * 1024):
            out.write('<script type="application/octet-stream" class="packet">')
            out.write(base64.b64encode(data).decode('ascii'))
            out.write('</script>\n')


def encode(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).replace(
        '<', r'\u003c'
    )


def recut(items, path):
    """Reorder one print per shot from a feature made of contiguous source spans."""
    doc = json.loads(path.read_bytes())
    indexed = {(x['edit'], x['shot']): x for x in items}
    if len(indexed) != len(items) or len(items) != len(doc['cuts']):
        raise ValueError('Expected exactly one pair per shot')
    result = []
    for i, c in enumerate(doc['cuts']):
        code = c['reel']
        row = indexed.pop((doc['links'][code], c['name']), None)
        if row is None:
            raise ValueError('Missing ' + c['name'] + ' from source roll ' + code)
        number = c['start'] + row['frame'] - c['first']
        if not c['start'] <= number <= c['end'] or doc['frames'][number - 1] != dict(
            row['pose'], frame=number, cut=i
        ):
            raise ValueError('Source exposure not in timeline at ' + c['name'])
        row.update(timeline=number, roll=code)
        result.append(row)
    return result


def pack(pairs, output, *, historical=False, screen=None, feature=None):
    if output.suffix != '.html' or output.exists() or output.is_symlink():
        raise ValueError('Choose a new .html file')
    items = [item for pair in pairs for item in match(*pair, historical=historical)]
    if not items or len(set(v['register'] for v in items)) != len(items):
        raise ValueError('Choose distinct camera exposures')
    if len(set(v['bank'] for v in items)) != 1:
        raise ValueError('Keep one material edition per review')
    if feature:
        if screen:
            raise ValueError(
                'A screening requires its own matched film. Use feature order for the stills only.'
            )
        items = recut(items, feature)
    for item in items:
        item.pop('pose')
    template = (HERE / 'split.html').read_text(encoding='utf-8')
    if any(v['historical'] for v in items):
        template = template.replace(
            '配对锁定模型、相机、光照与采样。',
            '历史对照锁定模型、相机、时间和采样。两版渲染程序或资源清单有差异。',
        )
    film, info = check_roll(*screen, items) if screen else (None, None)
    top, rest = template.split('<!-- movie packets -->')
    header, footer = rest.split('<!-- surface pairs -->')
    with output.open('x', encoding='utf-8') as out:
        out.write(top)
        if film:
            packets(out, film)
        out.write(header.replace('<!-- show -->', encode(info)))
        out.write('[')
        for i, item in enumerate(items):
            if i:
                out.write(',')
            out.write(encode(item))
        out.write(']')
        out.write(footer)
    print(len(items), 'matches', output.stat().st_size, 'bytes', digest(output))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output', type=Path)
    p.add_argument(
        '--pair', action='append', nargs=2, type=Path, required=True, metavar=('BEFORE', 'AFTER')
    )
    p.add_argument(
        '--historical', action='store_true', help='Allow older renderer builds or legacy receipts'
    )
    p.add_argument(
        '--screen',
        type=Path,
        nargs=3,
        metavar=('CUT', 'RUSHES', 'RELEASE'),
        help='Embed a verified movie beside one pair per cut',
    )
    p.add_argument(
        '--feature', type=Path, help='Sort source-roll comparisons by a matching feature cut.json'
    )
    args = p.parse_args()
    pack(args.pair, args.output, historical=args.historical, screen=args.screen, feature=args.feature)
