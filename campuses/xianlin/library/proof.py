"""Write private evidence panels only after matching the camera and render setup.

No source photos are required to build a library or render its cameras. The
optional, separately requested download is only for a private comparison.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

PIN = {
    'lake': ('东南湖岸', 'DSCF0817.JPG', '5dd5417a0717ddfecdb54bcbc0a6cf1d301e9f01a652bd9ca56d94c505a63717'),
    'mezzanine': ('三层俯瞰总服务台', 'DSCF0795.JPG', '37885f17e87d59e524637b20ccb344d8118f13dd11860e497f5d986acc91725c'),
    'lending': ('二层服务大厅', 'P9020226.JPG', '77100226931c9fcc1f97d3e740568549c7386cebdb101f81acafaede15e95223'),
    'journals': ('二层现刊阅览区', 'DSC_9224.JPG', 'd99649af7a638977c6a1122f3acb3a11e8ade7c7a18516e070824b260b688de9'),
    'reference': ('二层工具书阅览区', 'DSC_9214.JPG', 'd5588388d4cb612b87060db04f1606b00d1dc418c6b779303a4cafb12b4ff506'),
    'commons': ('二层信息共享大厅', 'DSCF0787.JPG', 'fd9042fc892f57fade6e790b81debb4a8751307cb55022c37a1138f4949be2dd'),
    'archive': ('南门校友展旧景', 'DSC_9222.JPG', 'f2604ae6de098b5bdb65b6909232802c4f5ab055d4c268b06d8df1da0fba04d2'),
    'stack_k': ('三层中文图书阅览区', 'DSC_8006.JPG', 'cc0e60b14e4b3d919f53ab8569b7826a2c65508f5ad59ebaccc0370126b99abb'),
    'dusk-dusk': ('黄昏东南角', '1442210834742.jpg', 'eda21b2c20516f727556097db1e2b1d83afee418cdb5c6bd9c6935742704d6d6'),
}


VISITS = {'scroll': ('南入口与两层通高题壁',15),
          'studyline': ('北连廊自习窗',40),
          'seminar': ('研 B404 和 B405',55),
          'mahogany': ('木质书墙与低柜',185)}


def obtain(cache, key, fetch):
    _, file, digest = PIN[key]
    base = ('http://www.adinju.com/upload/201509/' if key=='dusk-dusk'
            else 'https://lib.nju.edu.cn/images/xianlin/')
    path=cache/file
    if fetch and not path.exists():
        cache.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            probe=Path(tmp)/file
            subprocess.run(['curl','--fail','--silent','--show-error','--location',
                            '--max-time','40','--retry','2','--output',str(probe),base+file],check=True)
            if sha256(probe.read_bytes()).hexdigest()!=digest:
                raise ValueError('Review new source for '+file)
            path.hardlink_to(probe)
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError('Unexpected source for '+file)
    return path,base+file


def compare(args,key):
    files=[folder/(key+'.png') for folder in (args.before,args.after)]
    old,new=[json.loads(p.with_suffix('.json').read_text()) for p in files]
    for field in ('EV','mood','width','samples','camera'):
        if old[field]!=new[field]:
            raise ValueError((key,field,'Setup changed between versions'))
    a,b=[Image.open(f).convert('RGB') for f in files]
    if a.size!=b.size or a.width!=old['width']:
        raise ValueError('Mismatched frames')
    if key in VISITS:
        import scroll
        import cv2
        import numpy as np
        title,second=VISITS[key]
        row=scroll.RANGES[second]
        url=scroll.PAGE+'#t='+str(second)
        digest=row[2]
        if args.fetch:
            args.photos.mkdir(parents=True,exist_ok=True)
        frame=scroll.decode(scroll.source(args.photos,scroll.MOOV,args.fetch),
                            scroll.source(args.photos,row,args.fetch))
        photo=Image.fromarray(np.ascontiguousarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)))
    else:
        path,url=obtain(args.photos,key,args.fetch)
        title,_,digest=PIN[key]
        photo=Image.open(path)
    if abs(a.width/a.height-photo.width/photo.height)>.01:
        raise ValueError(('Aspect ratio',key))
    w,h=a.size
    photo=photo.convert('RGB').resize((w,h),Image.Resampling.LANCZOS)
    out=Image.new('RGB',(3*w+80,h+160),'#eff1ed')
    pen=ImageDraw.Draw(out)
    font_root=Path('/usr/share/fonts/opentype/noto')
    def font(size,bold=False):
        style='Bold' if bold else 'Regular'
        return ImageFont.truetype(str(font_root/f'NotoSansCJK-{style}.ttc'),size)
    pen.text((20,9),'杜厦图书馆  /  '+title,font=font(25,True),fill='#162d30')
    credit='南京大学建筑规划设计研究院' if key=='dusk-dusk' else '南京大学图书馆 · 2009'
    labels=['增密版  /  ready2','实景复核版  /  ready3']
    if key in VISITS:
        labels=['实景复核版  /  ready3','入馆版  /  ready4']
        credit=f'南京大学实拍  /  {second} s'
    for j,(im,title) in enumerate(((a,labels[0]),(b,labels[1]),(photo,credit))):
        x=20+(w+20)*j
        pen.text((x,55),title,font=font(18),fill='#3e5b65')
        out.paste(im,(x,92))
    pen.text((20,h+102),f"Cycles  {w} × {h}    {old['samples']} spp    {old['mood']}    "
             f"{old['camera']['lens']:.2f} mm    |    照片仅供对照，勿公开分发",
             font=font(16),fill='#354e52')
    pen.text((20,h+131),url,font=font(13),fill='#465560')
    out.save(args.dest/(key+'.jpg'),quality=95,subsampling=0)
    return dict(source=url,sha256=digest,before_seconds=old['seconds'],after=new)


def main():
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','photos','dest'):
        p.add_argument(name,type=Path)
    p.add_argument('frames',nargs='*')
    p.add_argument('--fetch',action='store_true',help='Fetch missing private comparison photos')
    args=p.parse_args()
    args.dest.mkdir(parents=True,exist_ok=False)
    log={k:compare(args,k) for k in (args.frames or list(PIN))}
    (args.dest/'checks.json').write_text(json.dumps(log,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
