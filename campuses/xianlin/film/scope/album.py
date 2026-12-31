"""Pack matched travel/Scope stills and an optional H.264 print in a local web page."""

import argparse
import base64
from io import BytesIO
import json
from pathlib import Path
import subprocess as sp
import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from program import digest

TITLES = {
    'Library': ('弧墙借光', '杜厦图书馆南侧', '低角度日光沿金属翼片展开，东侧墙面受天空光照明。'),
    'Square': ('二源广场', '杜厦图书馆入口', '在较高太阳角度下看入口侧墙、玻璃和石阶的阴影。'),
    'Sunrise': ('列车进站', '地铁二号线 · 南大仙林校区站', '清晨的薄雾拉开站台、树冠和山脊的距离。'),
    'Morning': ('林荫道上的早课', '金大路', '焦点从车把移向林荫道深处，行人从一排树影中穿过。'),
    'Stroke': ('一笔金色', '南门 · 题名石', '看金色笔画边缘的高光和下方的投影，再看粗糙的石面。'),
    'Gate': ('入校', '南门', '镜头沿花带移动。前景的花、题名石和后方教学楼以不同速度掠过。'),
    'Axis': ('沿中轴向北', '二源广场', '清晨的斜影压低树冠亮度，让广场另一端的馆舍显出来。'),
    'Steel': (
        '光掠过格栅',
        '杜厦图书馆 · 外墙',
        '镜头沿立面移动。金属立梃映出天光，玻璃后面还能看见楼板。',
    ),
    'Letter': ('窗影与墨迹', '杜厦图书馆 · 门厅', '斜阳穿过门廊，窗棂的影子从地面延伸至题字。'),
    'Shelves': ('书脊', '杜厦图书馆 · 藏书区', '暖色灯光照出布面磨损、金属标签和书架的进深。'),
    'Planet': ('山上的穹顶', '天文台', '三座穹顶迎着阳光，山林外侧的楼群隐入雾中。'),
    'Song': ('松风水月', '香雪海园', '斜射光扫过廊下的木格、翘角和石栏。'),
    'Canal': ('叶间', '藜照湖 · 荷塘', '近看花瓣透光、叶脉和水波。焦点留在花上，远处的反光散成光斑。'),
    'Reflection': ('一段水光', '藜照湖', '傍晚的天光在涟漪间聚散。'),
    'Magic': ('最后一束光', '藜照湖 · 杜厦图书馆', '低角度夕阳绕过屋顶，西侧幕墙和水面仍留着暖光。'),
    'Water': ('暮色中的喷泉', '藜照湖 · 湖岸', '天色转蓝。喷泉的灯光照亮水柱和溅起的细雾。'),
    'Quiet': ('灯火渐远', '二源广场上空', '镜头升高，路灯、阅览室和远山留在画面里。'),
    'Blackboard': ('铃声之后', '公教楼 · 教室后排', '焦点从磨亮的桌边移向讲台，黑板和座椅逐渐清晰。'),
    'Atrium': ('伞下', '公教楼 · 中庭', '阳光落在廊檐和树梢上。伞沿下还留着一排阴影。'),
    'Sishan': ('九级外阶', '思善堂', '玻璃转角映出天光。沿着台阶看向连廊，两侧的光线有了冷暖之分。'),
    'Practice': ('树影', '校园林荫路', '从树下望向红色步道的尽头，低角度的阳光横过路面。'),
    'Office': ('藤与窗', '行政楼前', '沿爬藤留下的窗洞，看日光如何从叶缘落到墙面。'),
    'Theatre': ('剧场外墙', '敬文学生活动中心', '连桥在石面上投下斜影。看墙面拼缝和外墙题名。'),
    'Terra': ('红色格栅', '方肇周体育馆 · 东平台', '金属竖片受光的一面变红，缝隙间还看得见背后的结构。'),
    'Grove': ('隔树望去', '方肇周体育馆 · 西南侧', '同一座体育馆换到另一侧。红墙从枝叶间透出来。'),
    'Crane': ('鹤影', '香雪海园', '水面和屋顶落入焦外，斜光勾出金属饰件的轮廓。'),
    'Reed': ('穿廊', '香雪海园 · 香舟', '视线穿过瓦口和题匾下的阴影，落到廊尽头的小窗。'),
    'Window': ('借景', '香雪海园 · 香舟', '焦点从近处窗框移向隔水的屋脊。'),
    'Canteen': ('饭点', '学生餐厅', '傍晚的蓝光扫过玻璃和金属板，红色招牌映在台阶前。'),
    'Home': ('楼下', '诚园 · 02 幢 B 区', '树影框出门厅，屋檐下的玻璃留着一线天光。'),
    'Await': ('等车', '地铁二号线 · 南大仙林校区站', '天色渐暗，站台的亮部沿着车窗和湿润的地面伸向远处。'),
    'Cab': ('出站', '地铁二号线 · 高架', '从车站切到高架外侧。栏杆和车窗掠过，晚霞留在山脊上。'),
    'Stations': (
        '雨落站台',
        '地铁二号线 · 南大仙林校区站',
        '听雨声打在棚顶。屋檐下的站台比外面的路面干一些。',
    ),
    'Sign': ('雨中的校名', '南门', '沿地面滑过，石上的金色笔画在积水里一会儿聚拢，一会儿散开。'),
    'Curb': ('树隙', '金大路', '从车轮旁的低处向前看。逆光照亮路面、树隙里的雨丝和薄雾。'),
    'Pavilion': ('听雨', '香雪海园', '晴光照到墙角的松树，沿黑瓦勾出一线屋脊。'),
    'Rainwater': ('落在叶间', '藜照湖 · 荷塘', '俯视荷叶和倒影。留意雨滴接触水面时散开的细小圆环。'),
    'Amber': ('雨丝与荷花', '藜照湖 · 水际', '贴近水面，看一朵花苞和一朵盛开的荷花。阳光从叶隙间亮起来。'),
    'Open': ('日光穿过雨幕', '藜照湖 · 杜厦图书馆', '镜头缓缓升起。对岸的窗灯、栏杆和树影越过水面的反光。'),
}


def uri(mime, data):
    return 'data:' + mime + ';base64,' + base64.b64encode(data).decode('ascii')


def still(root, row, bits, size):
    f = root / f'{row["frame"]:06d}.png'
    if f.is_symlink() or digest(f) != row['sha256'] or row['bits'] != bits:
        raise ValueError('Changed plate ' + str(f))
    with f.open('rb') as stream:
        if stream.read(25)[24] != bits:
            raise ValueError('Unexpected PNG sample depth')
    with Image.open(f) as image:
        if list(image.size) != size or image.mode != 'RGB':
            raise ValueError('Size or colour channels changed')
        # Web copies only. Leave the 16-bit full-range print masters intact.
        out = BytesIO()
        image.save(out, 'JPEG', quality=95, subsampling=0, optimize=True)
        return uri('image/jpeg', out.getvalue())


def movie(path, sheet, edit):
    if not path:
        return ''
    # Different variants can have exactly the same running time. Check the
    # release, if present, before embedding a potentially large wrong print.
    receipt = path.with_name('release.json')
    if receipt.exists():
        release = json.loads(receipt.read_bytes())
        if release['edit'] != edit or release['web']['sha256'] != digest(path):
            raise ValueError('Movie does not match the edit and browser print in release.json')
    probe = sp.check_output(
        ['ffprobe', '-v', 'error', '-of', 'json', '-show_streams', '-count_frames', path]
    )
    streams = json.loads(probe)['streams']
    (v,) = [s for s in streams if s['codec_type'] == 'video']
    (a,) = [s for s in streams if s['codec_type'] == 'audio']
    if (
        v['codec_name'] != 'h264'
        or v['pix_fmt'] != 'yuv420p'
        or v['avg_frame_rate'] != '24/1'
        or int(v['nb_read_frames']) != len(sheet['frames'])
        or a['codec_name'] != 'aac'
        or a['channels'] != 2
        or int(a['sample_rate']) != 48000
        or abs(float(a['duration']) - len(sheet['frames']) / 24) > 0.025
        or v['height'] != 2 * round(v['width'] * 858 / 4096)
    ):
        raise ValueError('Use the matching full-length 8-bit browser edition')
    return path.stat().st_size


def pose(item):
    # "cut" in single.xl numbers the rows within each batch.
    return {k: v for k, v in item['camera'].items() if k != 'cut'}


def registered(row, ref):
    return ref and all(row[k] == ref[k] for k in ('shot', 'registration')) and pose(ref) == pose(row)


def pickups(roots, main):
    """Pick up a subset of pictures after a geometry or renderer revision."""
    reference = {x['frame']: x for x in main['frames']}
    replacements = {}
    for root in roots:
        batch = json.loads((root / 'stills.json').read_bytes())
        if any(batch[k] != main[k] for k in ('mode', 'edit', 'size', 'samples')):
            raise ValueError('Use a pickup from the same edit with matching size and samples')
        for row in batch['frames']:
            n = row['frame']
            if n in replacements or not registered(row, reference.get(n)):
                raise ValueError(f'Unregistered or repeated pickup at frame {n}')
            replacements[n] = (root, row, batch['stage'])
    return replacements


def enlargements(roots, after, replacements=None):
    """Optional print runs can cover any disjoint subset of the regular pairs."""

    rows = {x['frame']: x for x in after['frames']}
    result = {}
    for root in roots:
        batch = json.loads((root / 'stills.json').read_bytes())
        w, h = batch['size']
        if (
            any(batch[k] != after[k] for k in ('mode', 'edit'))
            or w <= after['size'][0]
            or h != round(w * 858 / 2048)
            or batch['samples'] < after['samples']
        ):
            raise ValueError('Use larger prints of the same scene at equal or higher sampling')
        for row in batch['frames']:
            n = row['frame']
            ref = rows.get(n)

            stage = replacements[n][2] if replacements and n in replacements else after['stage']
            if n in result or not registered(row, ref) or batch['stage'] != stage:
                raise ValueError(f'Unregistered or repeated print at frame {n}')
            result[n] = dict(
                src=still(root, row, 16, batch['size']), size=batch['size'], samples=batch['samples']
            )
    return result


def pairs(cut, control, scope, prints=(), pickup=()):
    """Read and register one original camera roll, before any reordering."""
    sheet = json.loads(cut.read_bytes())
    path = digest(cut)
    before, after = [json.loads((p / 'stills.json').read_bytes()) for p in (control, scope)]
    if (
        before['edit'] != path
        or after['edit'] != path
        or before['mode'] != 'travel'
        or after['mode'] != 'scope'
    ):
        raise ValueError('Expected the two matching contact sheets')
    if any(before[k] != after[k] for k in ['samples', 'size']):
        raise ValueError('Use identical dimensions and sampling')
    replacements = pickups(pickup, after)
    large = enlargements(prints, after, replacements)
    items = []
    seen = set()
    for a, b in zip(before['frames'], after['frames'], strict=True):
        n = b['frame']
        folder, b, _ = replacements.get(n, (scope, b, after['stage']))
        shot = b['shot']
        start = sheet['cuts'][sheet['frames'][n - 1]['cut']]
        if (
            start['name'] != shot
            or n in seen
            or n != a['frame']
            or a['shot'] != shot
            or a['registration'] != b['registration']
            or pose(b) != {k: v for k, v in sheet['frames'][n - 1].items() if k != 'cut'}
        ):
            raise ValueError('Unregistered pair at ' + str(n))
        seen.add(n)
        cam = b['camera']
        title, place, note = TITLES[shot]
        items.append(
            dict(
                title=title,
                location=place,
                note=note,
                shot=shot,
                frame=n,
                start=start['start'],
                lens=round(cam['lens'], 1),
                focus=round(cam['focus'], 2),
                stop=round(0.0005 * cam['lens'] / cam['aperture'], 1),
                old=still(control, a, 8, before['size']),
                new=still(folder, b, 16, after['size']),
                print=large.get(n),
            )
        )
    if not items:
        raise ValueError('Missing images')
    return items, before['size'], before['samples']


def pack(cut, film, out, items, size, samples):
    if out.exists():
        raise FileExistsError(out)
    sheet = json.loads(cut.read_bytes())
    path = digest(cut)
    if film and sorted(j['start'] for j in items) != [c['start'] for c in sheet['cuts']]:
        raise ValueError('Film navigation requires one matched pair per shot')
    items.sort(key=lambda item: item['frame'])
    data = dict(
        title=sheet.get('series', '仙林一日'),
        cover=sheet.get('cover', 'Magic'),
        size=size,
        samples=samples,
        images=items,
        length=len(sheet['frames']) / 24,
        movie=movie(film, sheet, path),
        credit=(Path(__file__).resolve().parents[2] / 'survey/NOTICE.txt').read_text(encoding='utf8'),
    )
    template = Path(__file__).with_name('screen.html').read_text(encoding='utf8')
    # Avoid a second, very large Unicode copy of the film. A script used
    # as a data block does not execute. Its alphabet cannot close the tag.
    first, rest = template.split('<!--MOVIE-->')
    before, after = rest.split('__PROGRAMME__')
    with out.open('x', encoding='utf8') as h:
        h.write(first)
        if film:
            with film.open('rb') as source:
                while block := source.read(3 * 256 * 1024):
                    h.write('<script type="application/octet-stream" class="packet">')
                    h.write(base64.b64encode(block).decode('ascii'))
                    h.write('</script>\n')
        h.write(before)
        encoder = json.JSONEncoder(ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        for part in encoder.iterencode(data):
            h.write(part.replace('<', r'\u003c'))
        h.write(after)
    print(len(items), 'pairs', out.name, out.stat().st_size, digest(out))


def assemble(cut, control, scope, film, out, prints=(), pickup=()):
    if out.exists():
        raise FileExistsError(out)
    pack(cut, film, out, *pairs(cut, control, scope, prints, pickup))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('cut', 'control', 'scope', 'output'):
        p.add_argument(key, type=Path)
    p.add_argument('--film', type=Path)
    p.add_argument(
        '--pickup',
        type=Path,
        action='append',
        default=[],
        help='Matched replacement Scope stills, repeatable',
    )
    p.add_argument(
        '--prints',
        type=Path,
        action='append',
        default=[],
        help='Extra high-resolution stills directory, repeatable',
    )
    a = p.parse_args()
    assemble(a.cut, a.control, a.scope, a.film, a.output, a.prints, a.pickup)
