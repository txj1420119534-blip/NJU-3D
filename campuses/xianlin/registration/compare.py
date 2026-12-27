"""Private research viewer for precomputed photograph and render pairs.

Run in GIS Python. Keep input images, book manifest and output outside
version control. Does not fetch, warp, resample or relight either image.
"""

import argparse
import base64
import json
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image


def source(folder, name):
    full=(folder/name).resolve(strict=True)
    with Image.open(full) as im:
        if im.format not in ('JPEG','PNG','WEBP'):
            raise ValueError('Use PNG, JPEG or WebP')
        if im.getexif().get(274,1)!=1:
            raise ValueError('Use positively oriented input images')
        size=im.size
        mime=Image.MIME[im.format]
    data=base64.b64encode(full.read_bytes()).decode('ascii')
    return f'data:{mime};base64,{data}',size


def prepare(folder, item):
    row={k:item[k] for k in ('title','source','observe','limit','method','locked')}
    before,(wa,ha)=source(folder,item['before'])
    after,(wb,hb)=source(folder,item['after'])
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
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('output',type=Path)
    opt=parser.parse_args()
    template=Path(__file__).with_suffix('.html').read_text('utf-8')
    rows=json.loads(opt.manifest.read_text('utf-8'))
    if not rows:
        raise ValueError('No comparison pairs')
    data=[prepare(opt.manifest.parent, item) for item in rows]
    text=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
    html=template.replace('/*PAIRS*/[]',text)
    if html==template:
        raise ValueError('Comparison template is missing its data slot')
    with opt.output.open('x',encoding='utf-8') as output:
        output.write(html)
    print(len(data),'views',sum(row['locked'] for row in data),'registered')


if __name__=='__main__':
    main()
