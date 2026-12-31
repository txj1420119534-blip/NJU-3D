"""Verify West Garden camera limits and draw a side-by-side plate from our own renders."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from unittest.mock import patch

from PIL import Image,ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parent))
import garden_focus as garden
from garden_focus import need,sha
from stops import face,WINE,MUTED,DARK,PAGE


def test(root):
    folder=root/'qa/gardenfocus2'
    source=garden.inspect_frames(root,folder)
    doc=deepcopy(source)
    # Change one reported fact at a time. Use no writes to the render folder.
    changes=[
        (doc,'triangles',89012),(doc,'id','west_garden'),
        (doc,'model','0'*64),(doc,'scene','0'*64),(doc,'catalogue','0'*64),
        (doc,'renderer','0'*64),(doc,'adjacent_vertices',0),(doc,'height',720),
        (doc,'spp',4),(doc,'plate_sha256','a'*64),
        (doc['views']['Asset_Plan'],'ratio',1.),
        (doc['views']['Asset_Front']['camera'],'ortho',32),
        (doc['views']['Asset_Left'],'sha256','f'*64),
        (doc['views']['Asset_Back'],'margin',[0]*4),
    ]
    reader=Path.read_text
    def read_text(path,*a,**kw):
        if path==folder/'index.json':return json.dumps(doc)
        return reader(path,*a,**kw)
    # These are already checked on disk above. Keep the negative cases focused
    # on the index rather than hashing a large immutable mesh fourteen times.
    from functools import lru_cache
    cached=lru_cache(None)(sha)
    with patch.object(garden,'sha',cached),patch.object(Path,'read_text',read_text):
        for i,(obj,key,value) in enumerate(changes):
            old=obj[key]
            obj[key]=value
            try:garden.inspect_frames(root,folder)
            except ValueError:pass
            else:raise AssertionError(('not rejected',i,key))
            finally:obj[key]=old
        need(doc==garden.inspect_frames(root,folder)==source,'positive replay')
    print('accepted original and rejected',len(changes),'alterations')
    return source


def board(root,meta,output):
    raw=root/'plates/west_garden'
    zoom=root/'qa/gardenfocus2'
    keys=['Asset_Plan','Asset_Left']
    tile=608
    height=tile*9//16
    x0,x1=28,28+tile+16
    canvas=Image.new('RGB',(x1+tile+28,2*height+204),PAGE)
    draw=ImageDraw.Draw(canvas)
    title=face('Noto Serif CJK SC:style=Bold',28)
    normal=face('Noto Sans CJK SC',18)
    small=face('Noto Sans CJK SC',16)
    draw.text((x0,32),'55    西园    /    水榭与岸路',font=title,fill=DARK,anchor='lm')
    draw.text((x1+tile,34),'南京大学苏州校区     ·     分栋正交投影',font=normal,fill=MUTED,anchor='rm')
    draw.line((x0,60,x1+tile,60),fill=WINE,width=2)
    draw.text((x0,86),'原取景    /    包含西南接入铺地',font=normal,fill=DARK,anchor='lm')
    draw.text((x1,86),'近景    /    以池岸、桥与水榭取景',font=normal,fill=DARK,anchor='lm')
    for row,(key,name) in enumerate(zip(keys,['俯视','左侧'],strict=True)):
        y=108+row*(height+30)
        for x,folder,width in [(x0,raw,1280),(x1,zoom,1536)]:
            file=folder/(key+'.jpg')
            with Image.open(file) as frame:
                need(frame.size==(width,width*9//16) and frame.mode=='RGB',file)
                canvas.paste(frame.resize((tile,height),Image.Resampling.LANCZOS),(x,y))
        ratio=meta['views'][key]['ratio']
        draw.text((x0,y+height+13),name,font=small,fill=DARK,anchor='lm')
        draw.text((x1,y+height+13),f'{name}    /    同幅比例约为左图的 {ratio:.2f} 倍',
                  font=small,fill=DARK,anchor='lm')
    draw.line((x0,canvas.height-34,x1+tile,canvas.height-34),fill='#dad7d3')
    draw.text((x0,canvas.height-17),'两列含同一组 89,014 个三角面，池岸、水榭与铺地按校图推定。',font=small,fill=MUTED,anchor='lm')
    draw.text((x1+tile,canvas.height-17),'模型实渲    ·    © OpenStreetMap contributors  /  ODbL 1.0',
              font=small,fill=MUTED,anchor='rm')
    with output.open('xb') as f:
        canvas.save(f,'JPEG',quality=93,subsampling=0,optimize=True)
    print(output,sha(output))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path)
    ap.add_argument('--out',type=Path)
    a=ap.parse_args()
    before=test(a.root)
    if a.out:board(a.root,before,a.out)
