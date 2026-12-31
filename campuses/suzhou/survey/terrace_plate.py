"""Pair the six fixed gates of the south wing. Only use the renderer's stills."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from PIL import Image,ImageDraw
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'guide')]
from garden_review import REVISED,TRIAL,LIT,digest,write,require,fixed
from stair_replay import MODEL
from paired import read,text,plate,TEAL,WINE,PAGE,MUTED

SHOW=[('Over','俯看平台','侧池退开，中央通道两旁留出阶面'),
      ('F7100','上行  71.00 s','最下方的圆池、两株近树和右侧三条嵌草'),
      ('F7200','上行  72.00 s','沿灯列看向南连桥，左下可见圆池收边')]


def images(folder,info,shots):
    for f,label in info.items():
        require(digest(folder/f)==label,'changed frame data '+f)
    run=read(folder/'run.json')
    require(run['spp']==9 and (run['width'],run['height'])==(960,540) and
            (run['sun'],run['ambient'],run['exposure'])==LIT and
            run['stills']=='jpg' and not run['motion'],'different settings')
    lines=(folder/'camera.txt').read_text().splitlines()
    result={}
    for k,c in shots.items():
        i=run['frames'].index(k)
        row=[*c['eye'],*c['target'],c['lens'],0.]
        if c.get('roll'):
            row.extend([0.,0.,c['roll']])
        require(list(map(float,lines[i].split()))==row,k+' camera')
        with Image.open(folder/(k+'.jpg')) as im:
            require(im.mode=='RGB' and im.size==(960,540) and k+'.jpg' in info,'missing '+k)
            result[k]=im.copy()
    return result


def compose(old,new,proof,work,out):
    first=read(old/'proof.json')
    last=read(new/'review.json')
    source=read(new/'poses.json')
    expected=json.loads(json.dumps(fixed(),allow_nan=False))
    require(source==expected and expected=={k:first['poses'][k] for k in source},'camera pair')
    require(first['trial']==TRIAL and last['sha256']==REVISED and
            first['tool']==last['renderer'] and first['source']==MODEL,'versions')
    previous=first['views']['band']['F6900']
    a=images(old/'band'/'F6900',previous,source)
    b=images(new/'views',last['images'],source)
    data=read(work/'assembly.json')
    check=read(proof)
    delta=read(work/'campus.json')
    require(data['workset']==digest(work/'campus.json') and
            digest(work/'mesh.bin')==delta['mesh'] and delta['base']==TRIAL and
            data['mesh']==check['model']==REVISED and check['normal']==310,'geometry proof')
    bykey={}
    for k in a:
        d=np.max(abs(np.asarray(a[k],np.int16)-np.asarray(b[k],np.int16)),axis=2)
        bykey[k]=dict(before=previous[k+'.jpg'],after=last['images'][k+'.jpg'],
                      changed_gt12=int(np.count_nonzero(d>12)))
        require(bykey[k]['changed_gt12']>40,'identical gate')
    out.mkdir()
    w,h=640,360
    doc=Image.new('RGB',(1376,1470),PAGE)
    g=ImageDraw.Draw(doc)
    text(g,38,43,'南雍楼   /   宽梯与山脊花园',32,WINE,True)
    text(g,1338,47,'苏州校区     08  ·  33',22,MUTED,anchor='rm')
    text(g,38,104,'01     折檐工程',24,WINE,True)
    text(g,698,104,'02     花池、嵌草与灯列修订',24,TEAL,True)
    for i,(k,title,caption) in enumerate(SHOW):
        y=136+i*432
        for x,group in ((38,a),(698,b)):
            doc.paste(group[k].resize((w,h),Image.Resampling.LANCZOS),(x,y))
        text(g,38,y+h+31,title,21,TEAL,True,220)
        text(g,268,y+h+31,caption,21,max_width=1020)
    g.line((38,1422,1338,1422),fill='#c8c8be')
    text(g,38,1446,'整校三维光追    /    同一机位、焦距与光照    /    每图原幅 960 × 540    /    排字为影片中的临时布置',18,MUTED,max_width=1300)
    item=plate(doc,out/'Terrace.jpg')
    item['size']=list(item['size'])
    report=dict(base=TRIAL,revision=data,panels=bykey,cameras=source,settings=last['light'],
                renderer=last['renderer'],earlier=digest(old/'proof.json'),
                later=digest(new/'review.json'),probe=digest(proof),script=digest(Path(__file__)),
                rays={k:check[k] for k in ('normal','range_m','summary','foreground','searched','code')},
                sample_plate=item)
    write(out/'evidence.json',report)
    require(read(out/'evidence.json')==report,'readback')
    print(item,digest(out/'evidence.json'),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('old','new','proof','work','out'):cli.add_argument(k,type=Path)
    compose(**vars(cli.parse_args()))
