"""Optional private tracing input for the south vestibule. GIS Python only.

Decode specific intra frames of the university film using FFmpeg. Only the
brushwork contours go on the 3D paper. Do not distribute the clip, recovered
ink, cache or derived models without permission.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np
import shapely as sh

PAGE = 'https://www.nju.edu.cn/info/3401/486971.htm'
URL = 'https://www.nju.edu.cn/__local/B/EF/34/1A050BDB4A1F0F703EA8F2C7BDF_25A5EDF3_114F275A.mp4?e=.mp4'
MOOV = 290140350,290400089,'dd6b00fc06660d3e5a176e4d47535bde60fc6d1c65098ba0e17e8dcab372cb85'
# Second, inclusive byte range and SHA-256. This edition has AVCC/H.264.
RANGES = {
    15: (18672046,18890141,'73d2708a25c1b99eba687ce125cf3132b7b9a4d5d1920bdea7f056ed3386bc2f'),
    40: (46986143,47176061,'f0eec24a34b82688591fbd90230042bb560b4dc7d542ef0ef5935abdfc5b698b'),
    55: (63958917,64154998,'1f04e744fa7fd3a0e8820252441c9996e2186817ce86081c1d1f16dcd989ad11'),
    185: (226218155,226452905,'57dab7dbeea17e45d28898a3f51452e2ce0e7f2ad8f66cd6aeb56a9e1be266e8'),
}


def source(folder, row, fetch):
    start,end,digest = row
    path = folder/f'{start}_{end}.dat'
    cached = path.is_file()
    if not cached and fetch:
        chunk = subprocess.check_output([
            'curl','--fail','--silent','--show-error','--location','--proto','=https',
            '--max-time','70','--retry','2','--max-filesize','600000',
            '--range',f'{start}-{end}',URL])
    else:
        chunk = path.read_bytes()
    if hashlib.sha256(chunk).hexdigest() != digest:
        raise ValueError(f'Review changed film or server range support at {path.name}')
    if not cached:
        with path.open('xb') as f:
            f.write(chunk)
    return chunk


def decode(header, sample):
    def read(data, i, n):
        size = int.from_bytes(data[i:i+n],'big')
        return b'\0\0\0\1'+data[i+n:i+n+size], i+n+size
    # avcC at offset 511 in the pinned moov atom. The stream uses one
    # parameter-set pair and 4-byte NAL sizes. Only decode the IDR sample.
    sps,k = read(header,511+14,2)
    pps,_ = read(header,k+1,2)
    annex = [sps,pps]
    k = 0
    while k < len(sample):
        nal,k = read(sample,k,4)
        annex.append(nal)
    raw = subprocess.run([
        'ffmpeg','-v','error','-f','h264','-threads','1','-i','pipe:0',
        '-frames:v','1','-threads','1','-f','image2pipe','-vcodec','png','pipe:1'],
        input=b''.join(annex),capture_output=True,check=True).stdout
    im = cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
    if im is None or im.shape != (1080,1920,3):
        raise ValueError('Frame dimensions changed')
    return im


def extract(im, folder):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
    from epigraphy import mask_geometry, polygons

    w,h = 512,1360
    source = np.float32([(1182,243),(1334,219),(1343,658),(1179,658)])
    dest = np.float32([(0,0),(w-1,0),(w-1,h-1),(0,h-1)])
    crop = cv2.warpPerspective(im,cv2.getPerspectiveTransform(source,dest),(w,h),flags=cv2.INTER_CUBIC)
    lum = cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY)
    # Adapt to the sunlit lower left part and reject the broad truss shadows.
    base = cv2.morphologyEx(lum,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(31,31)))
    ink = cv2.GaussianBlur(base-lum,(5,5),1.2)
    mask = ink > 32
    mask[:65] = mask[-59:] = False
    mask[:,:14] = mask[:,-11:] = False
    cv2.imwrite(str(folder/'sheet.jpg'),crop)
    cv2.imwrite(str(folder/'mask.png'),np.uint8(mask)*255)
    shape = mask_geometry(mask,11,tol=1.04)
    pieces = []
    for poly in polygons(sh.set_precision(shape,.1)):
        if poly.area<10:
            continue
        p = sh.orient_polygons(poly)
        pts = {}
        def ring(r):
            return [pts.setdefault(q,len(pts)) for q in list(r.coords)[:-1]]
        loops = [ring(r) for r in (p.exterior,*p.interiors)]
        triangles = sh.constrained_delaunay_triangles(p)
        faces = [ring(sh.orient_polygons(q).exterior) for q in triangles.geoms]
        if abs(sum(q.area for q in triangles.geoms)-p.area) > 1.e-5:
            raise ValueError('Triangulation failed')
        pieces.append(dict(points=[(x/w,1+y/h) for x,y in pts],loops=loops,faces=faces))
    if len(pieces)<60:
        raise ValueError('Insufficient stroke separation')
    out = dict(source=PAGE,time=15,sha256=RANGES[15][2],parts=pieces)
    with (folder/'ink.json').open('x') as f:
        json.dump(out,f,separators=(',',':'))
    print(len(pieces),'islands',sum(len(p['faces']) for p in pieces),'cap triangles')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('refs',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--fetch',action='store_true')
    cli.add_argument('--views',action='store_true',help='Also extract reading room study frames.')
    args = cli.parse_args()
    cv2.setNumThreads(1)
    if args.fetch:
        args.refs.mkdir(parents=True,exist_ok=True)
    header = source(args.refs,MOOV,args.fetch)
    args.out.mkdir(parents=True,exist_ok=False)
    for t,row in RANGES.items():
        if t!=15 and not args.views:
            continue
        im = decode(header,source(args.refs,row,args.fetch))
        if t==15:
            extract(im,args.out)
        if args.views:
            cv2.imwrite(str(args.out/f'frame{t}.jpg'),cv2.resize(im,(1600,900),interpolation=cv2.INTER_AREA))
    (args.out/'credits.txt').write_text(
        '南京大学《杜厦图书馆：书香深处，是人的温度。》\n'+PAGE+
        '\n15 秒处局部经透视校正、分割及轮廓简化。仅供内部重建核对，照片与题字未获公开分发授权。\n')


if __name__=='__main__':
    main()
