"""Pack an offline, pixel-registered comparison of matched Scope exposures.

Reject changed cameras, take indices, geometry, sampling and altered images.
Only use cleared input scenes for a public comparison.
"""

import argparse
import base64
import io
import json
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
            frame=new['frame'],
            shot=name,
            stage=b['stage'],
            edit=b['edit'],
            register=new['registration'],
            bank=b['materials'],
            historical=legacy,
            engines=[a['engine'], b['engine']],
            resources=[old_maps, new_maps],
            before_sha256=old['sha256'],
            after_sha256=new['sha256'],
            a=photo(before, old, a['size']),
            b=photo(after, new, b['size']),
        )


def pack(pairs, output, *, historical=False):
    if output.suffix != '.html' or output.exists() or output.is_symlink():
        raise ValueError('Choose a new .html file')
    items = [item for pair in pairs for item in match(*pair, historical=historical)]
    if not items or len(set(v['register'] for v in items)) != len(items):
        raise ValueError('Choose distinct camera exposures')
    if len(set(v['bank'] for v in items)) != 1:
        raise ValueError('Keep one material edition per review')
    template = (HERE / 'split.html').read_text(encoding='utf-8')
    if any(v['historical'] for v in items):
        template = template.replace(
            '配对锁定模型、相机、光照与采样。',
            '历史对照锁定模型、相机、时间和采样。两版渲染程序或资源清单有差异。',
        )
    header, footer = template.split('<!-- surface pairs -->')
    with output.open('x', encoding='utf-8') as out:
        out.write(header)
        out.write(json.dumps(items, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c'))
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
    args = p.parse_args()
    pack(args.pair, args.output, historical=args.historical)
