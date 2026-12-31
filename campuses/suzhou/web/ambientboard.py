"""Publish four equal-scale WebGL pairs and three matched micrographs."""
import argparse
from functools import lru_cache
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image,ImageDraw,ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
from ambientcheck import audit,digest,require

CROPS=[
    ('WenzhengHall','文正楼首层  ·  门框与墙脚',66,184),
    ('TianshuRead','天枢楼  ·  桌脚与玻璃底边',0,255),
    ('ArcSeats','南雍楼  ·  悬梯下的木座阶',180,264),
    ('BambooShade','西中院  ·  竹径与坐凳',15,263)]


def run(html,suite,out,font):
    r=audit(html,suite)
    out.mkdir(parents=True)
    ink='#153c40'
    red='#923730'
    paper='#f6f4ef'
    page=Image.new('RGB',(1380,2228),paper)
    d=ImageDraw.Draw(page)
    @lru_cache(None)
    def style(size):return ImageFont.truetype(font,size,index=2)
    def label(x,y,text,size,colour=ink,anchor='lt'):
        d.text((x,y),text,font=style(size),fill=colour,anchor=anchor)
    def rule(y):d.line((26,y,1354,y),fill='#999b91',width=2)
    label(26,26,'苏州校区   /   接触阴影',35)
    label(1354,38,'沙盘静止视图    ·    同机位，等比例裁切    /    WebGL 2',21,red,'rt')
    rule(90)
    label(26,108,'关闭',22)
    label(696,108,'开启',22,red)
    frames={row['name']:row for row in r['ambient']['ambient']['rows'] if row['covered']}
    pairs=[]
    for i,(key,title,x,y) in enumerate(CROPS):
        Y=157+i*392
        label(26,Y,f'{i+1:02}    '+title,21)
        label(1354,Y,key,18,red,'rt')
        values=[]
        for j,item in enumerate(frames[key]['images']):
            path=suite/'ambient/buffers'/item['file']
            require(digest(path)==item['sha256'],path)
            with Image.open(path) as im:
                require(im.size==(962,601) and 0<=x<=302 and 0<=y<=271,path)
                pic=im.convert('RGB').crop((x,y,x+660,y+330))
            page.paste(pic,(26+668*j,Y+34))
            values.append(np.asarray(pic,dtype=float))
        delta=values[0]-values[1]
        require(delta.min()>=0. and delta.max()>=5,key)
        pairs.append(dict(camera=key,roi=[x,y,660,330],mean=float(delta.mean()),
                          dark=int((delta.mean(2)>=3.).sum())))
    rule(1734)
    label(26,1755,'东门前场   /   减轻铺地锯齿',28)
    label(1354,1760,'触屏尺寸    ·    读回原始颜色缓冲区    /    62 × 34 像素',19,red,'rt')
    trial=r['paving']
    src=suite/'paving-touch'
    w,h=trial['roi'][2:]
    images=[]
    for k in trial['rows']:
        f=src/('paving-'+str(k['n'])+'.rgba')
        require(digest(f)==k['input'],f)
        images.append(np.fromfile(f,dtype=np.uint8).reshape(h,w,4)[::-1,:,:3])
    with Image.open(src/'reference.png') as im:
        images.append(np.rint(np.asarray(im.convert('RGB')).reshape(h,8,w,8,3)
                              .mean((1,3))).astype(np.uint8))
    for i,(pixels,caption) in enumerate(zip(images,('单采样','4 倍多重采样','独立重渲  ·  每像素 8 × 8'),strict=True)):
        x=26+i*447
        label(x,1819,caption,20,red if i==1 else ink)
        page.paste(Image.fromarray(pixels).resize((w*7,h*7),Image.Resampling.NEAREST),(x,1852))
        if i==2:note='缩回原像素后，三图均放大 7 倍'
        else:
            a=trial['rows'][i]['errors']
            note=f"RGB 均方根差 {a['rms']:.2f}     ·     强偏差像素 {a['spikes']}"
        label(x,2106,note,19,ink)
    rule(2153)
    label(26,2175,'强偏差指三通道均值相差超过 60 级。接触阴影只反映屏幕上能看到的几何。',18)
    label(1354,2175,'Chromium   /   SwiftShader',17,red,'rt')
    file=out/'contact.jpg'
    with file.open('xb') as f:page.save(f,quality=94,optimize=True,subsampling=0)
    r.update(board=digest(file),crops=pairs)
    with (out/'contact.json').open('x') as f:
        json.dump(r,f,indent=1,allow_nan=False)
        f.write('\n')
    print(r['near'],file.stat().st_size,r['board'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('html','suite','out'):ap.add_argument(k,type=Path)
    ap.add_argument('--font',type=Path,default=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'))
    run(**vars(ap.parse_args()))
