"""Typeset the browser screenshots without embedding any local file paths."""
import argparse
import json
from pathlib import Path
import sys
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'film'))
from stops import face,DARK,PAGE,WINE,MUTED


def sheet(before,after,out):
    if out.exists():raise FileExistsError(out)
    old=before/'guide'
    desktop=after/'guide'
    mobile=after/'guide-touch'
    reports=[json.loads((folder/'proof.json').read_text()) for folder in (old,desktop,mobile)]
    if reports[1]['sha256']!=reports[2]['sha256'] or any(
        r['issues'] or r['network'] or r['journey']['arrival']['selected']!=43 for r in reports):
        raise ValueError('Bad test or mixed output')
    title=face('Noto Serif CJK SC:style=Bold',39)
    caption=face('Noto Sans CJK SC:style=Bold',22)
    body=face('Noto Sans CJK SC',20)
    page=Image.new('RGB',(1832,1214),PAGE)
    g=ImageDraw.Draw(page)
    g.text((40,19),'勇园  ·  从沿街步道到快递网点',font=title,fill=DARK)
    g.text((1792,38),'24  →  43     /     苏州校区    01',anchor='ra',font=caption,fill=WINE)
    g.line((40,93,1792,93),WINE,width=2)
    for i,(folder,shot,text) in enumerate([
            (old,'arrived','早期试走    到站后仍朝着前进方向，店铺偏到右侧'),
            (desktop,'arrived','调整后    最后几米转向门面、取件柜和停车带')]):
        with Image.open(folder/(shot+'.png')) as im:
            if im.size!=(1152,720):raise ValueError(im.size)
            page.paste(im.convert('RGB').resize((740,463),Image.Resampling.LANCZOS),(40,114+i*523))
        g.text((40,586+i*523),text,font=body,fill=DARK)
    for i,(folder,shot,text) in enumerate([
            (mobile,'planner','两区行程预览'),(mobile,'arrived','到站后可自由步行')]):
        x=803+i*504
        with Image.open(folder/(shot+'.png')) as im:
            if im.size!=(390,813):raise ValueError(im.size)
            page.paste(im.convert('RGB').resize((485,1011),Image.Resampling.LANCZOS),(x,114))
        g.text((x,1136),text,font=caption,fill=WINE)
    g.line((40,1162,780,1162),'#d8d8d1',width=2)
    g.text((40,1170),'Chromium 软件 WebGL 2  /  左列同一落点，右列触屏仿真',font=body,fill=MUTED)
    g.text((1792,1170),'底图数据 © OpenStreetMap contributors · ODbL 1.0',font=body,anchor='ra',fill=MUTED)
    page.save(out,quality=91,subsampling=0)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('before',type=Path)
    p.add_argument('after',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    sheet(args.before,args.after,args.out)
