"""Private research viewer for precomputed photograph and render pairs.

Run in GIS Python. Keep input images, book manifest and output outside
version control. No network fetch, warping or relighting. Optionally make display
copies without camera metadata for a compact internal reference edition.
"""

import argparse
from io import BytesIO
import base64
import json
import math
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image


def source(folder, name, max_edge=0):
    full=(folder/name).resolve(strict=True)
    with Image.open(full) as im:
        if im.format == 'MPO':
            # Drone JPEGs can also carry a second picture. Only show the
            # registered primary exposure. Never package a hidden auxiliary.
            if not max_edge:
                raise ValueError('Use --max-edge to display only the primary MPO picture')
            im.seek(0)
        elif im.format not in ('JPEG','PNG','WEBP'):
            raise ValueError('Use PNG, JPEG or WebP, or make a display copy of an MPO')
        if im.getexif().get(274,1)!=1:
            raise ValueError('Use positively oriented input images')
        size=im.size
        mime=Image.MIME[im.format]
        if max_edge:
            im.thumbnail((max_edge,max_edge),Image.Resampling.LANCZOS)
            out=BytesIO()
            im.save(out,format='WEBP',quality=93,method=4,exif=b'',xmp=b'',icc_profile=b'')
            blob=out.getvalue()
            mime='image/webp'
        else:
            blob=full.read_bytes()
    data=base64.b64encode(blob).decode('ascii')
    return f'data:{mime};base64,{data}',size


def render_pair(folder, item, current_size, max_edge):
    # Optional third plate. Require adjacent capture records for *both*
    # renders, including ordinary pairs that differ only by illumination.
    if not item['locked'] or not isinstance(item.get('revision'), str) or not item['revision'].strip():
        raise ValueError('An earlier render needs registration and a note on what changed')
    draft, draft_size = source(folder, item['draft'], max_edge)
    stats = []
    for key, size in [('draft', draft_size), ('after', current_size)]:
        file = folder / item[key]
        shot = json.loads(file.with_suffix('.json').read_bytes())
        if (shot['width'], shot['height']) != size or not math.isfinite(shot['aspect']):
            raise ValueError('Image does not match camera record ' + file.name)
        if abs(shot['aspect'] * size[1] / size[0] - 1) > .004:
            raise ValueError('Unexpected render aspect ' + file.name)
        stats.append(shot)
    old, new = stats
    if old['view'] != new['view'] or (folder / item['draft']).samefile(folder / item['after']):
        raise ValueError('Choose different captures of the same view')
    for key, threshold in [('eye', .0001), ('aim', .0001), ('lens', .0001), ('aspect', .000001)]:
        n = 3 if key in ('eye', 'aim') else 1
        a, b = ([shot[key]] if n == 1 else shot[key] for shot in stats)
        if (len(a) != n or len(b) != n or not all(math.isfinite(x) for x in a+b)
                or math.dist(a, b) > threshold):
            raise ValueError('The two renders differ in ' + key + ' for ' + new['view'])
    # Camera positions do not contain an optical roll. Match any extra
    # metadata, and require visual review for older reports without it.
    for key in ('roll_rad', 'shift', 'sensor_width'):
        if old.get(key) != new.get(key):
            raise ValueError('Review ' + key + ' for ' + new['view'])
    return dict(draft=draft, revision=item['revision'],
                old_size=f'{draft_size[0]} × {draft_size[1]}')


def prepare(folder, item, max_edge=0):
    row={k:item[k] for k in ('title','source','observe','limit','method','locked')}
    before,(wa,ha)=source(folder,item['before'],max_edge)
    after,(wb,hb)=source(folder,item['after'],max_edge)
    if not isinstance(row['locked'],bool):
        raise TypeError('Provide a boolean locked flag for each pair')
    if row['locked'] and abs(wa/ha*hb/wb-1.)>.004:
        raise ValueError('Aspect mismatch for a registered pair '+item['title'])
    url=item.get('url','')
    if url:
        link=urlsplit(url)
        if link.scheme not in ('http','https') or not link.netloc or link.username or link.password:
            raise ValueError('Expected a public source URL')
        row['url']=url
    row.update(a=item.get('a','实景'),b=item.get('b','模型'),ar=wa/ha,
               before=before,after=after,meta=f'{wa} × {ha}　/　{wb} × {hb}　'+item.get('label',''))
    if max_edge:
        row['meta']='原始尺寸 '+row['meta']+f' · 预览长边上限 {max_edge} px'
    if 'draft' in item:
        row.update(render_pair(folder, item, (wb, hb), max_edge))
        row['b'] = item.get('b', '复拍')
        row['meta'] += '　·　旧稿 ' + row['old_size']
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--max-edge',type=int,default=0,
                        help='Embed WebP previews, bounded by this many pixels along the long edge')
    opt=parser.parse_args()
    if opt.max_edge and not 512<=opt.max_edge<=6144:
        parser.error('Use a display edge of 512 to 6144 pixels or zero for originals')
    template=Path(__file__).with_suffix('.html').read_text('utf-8')
    rows=json.loads(opt.manifest.read_text('utf-8'))
    if not rows:
        raise ValueError('No comparison pairs')
    data=[prepare(opt.manifest.parent, item,opt.max_edge) for item in rows]
    text=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
    html=template.replace('/*PAIRS*/[]',text)
    if html==template or template.count('/*COUNT*/')!=1:
        raise ValueError('Comparison template is missing its data slot')
    html=html.replace('/*COUNT*/',str(len(data)),1)
    with opt.output.open('x',encoding='utf-8') as output:
        output.write(html)
    print(len(data),'views',sum(row['locked'] for row in data),'registered')


if __name__=='__main__':
    main()
