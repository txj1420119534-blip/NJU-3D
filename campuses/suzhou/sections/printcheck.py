"""Verify A3 scale, navigation, text and both PDF renderers."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import fitz
import numpy as np
from PIL import Image,ImageFilter,ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parent))
from cuts import check,sha,put


def validate(folder,target,dpi):
    file=folder/'Suzhou-Sections.pdf'
    info=json.loads((folder/'plates.json').read_text(encoding='utf8'))
    check(info['sha256']==sha(file) and info['bytes']==file.stat().st_size,'PDF identity')
    target.mkdir(parents=True)
    subprocess.run(['pdftoppm','-r',str(dpi),'-png',file,target/'pop'],check=True)
    report=[]
    document=fitz.open(file)
    n=len(document)
    check(n==len(info['pages'])=={'SZ01-A3/1':33,'SZ01-A3/2':44}.get(info['version']),
          'wrong page count')
    delta=fitz.Matrix(dpi/72.,dpi/72.)
    pages=list(info['pages'])
    links={}
    thumbs=[]
    for page in document:
        i=page.number
        key=pages[i]
        item=info['pages'][key]
        page_links=page.get_links()
        check(len(page_links)==item['links'] and len(page_links)>0,'links '+key)
        nav=[]
        for j,link in enumerate(page_links):
            check(page.rect.contains(link['from']) and not link['from'].is_empty,'link target')
            check(not any(t['from'].intersects(link['from']) for t in page_links[:j]),
                  ('ambiguous link',key,link['from']))
            if link['kind']==fitz.LINK_URI:
                check(link['uri'].startswith('https://'),'external link')
                continue
            check(link['kind']==fitz.LINK_GOTO and 0<=link['page']<n,'page target')
            nav.append(pages[link['page']])
        links[key]=nav
        check(('01' if key=='00' else '00') in nav,('no return link',key))
        check(len(page.get_text().strip())>95,'empty page')
        check(all(abs(t-ideal)<.01 for t,ideal in zip((page.rect.width*25.4/72,
             page.rect.height*25.4/72),[420.,297.],strict=True)),'print size')
        # Independent display engines may anti-alias edges differently. At
        # this resolution allow a 2px registration interval on each side.
        prefix=f'{i+1:02}'
        pix=page.get_pixmap(matrix=delta,alpha=False)
        a=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
        a.save(target/('mupdf-'+prefix+'.png'))
        b=Image.open(target/('pop-'+prefix+'.png')).convert('RGB')
        check(abs(a.width-b.width)<=1 and abs(a.height-b.height)<=1,('raster size',key))
        box=(0,0,min(a.width,b.width),min(a.height,b.height))
        A,B=(im.crop(box).convert('L') for im in (a,b))
        lum=np.asarray(A)
        dark=int(np.count_nonzero(lum<180))
        check(dark>.002*lum.size,('blank raster',key))
        def outside(img,reference):
            dark=np.asarray(img)<130
            wall=np.asarray(reference.filter(ImageFilter.MinFilter(5)))>200
            return int(np.count_nonzero(dark&wall))
        mismatch=outside(A,B)+outside(B,A)
        ratio=mismatch/dark
        check(ratio<.14,('rendering discrepancy',key,ratio))
        report.append(dict(code=key,pixels=[a.width,a.height],links=len(page_links),
                           extracted=len(page.get_text()),dark=dark,unmatched=mismatch,ratio=ratio))
        b.thumbnail((493,350),Image.Resampling.LANCZOS)
        thumbs.append(b)
        print(prefix,key,len(page_links),dark,mismatch,round(ratio,5),flush=True)
    seen={'00'}
    while True:
        reached=seen|{dest for name in seen for dest in links[name]}
        if reached==seen:break
        seen=reached
    check(seen==set(pages),('unreachable pages',set(pages)-seen))
    for j in range(0,n,6):
        grid=Image.new('RGB',(2*506,3*368),'#c8d2d2')
        draw=ImageDraw.Draw(grid)
        for k,im in enumerate(thumbs[j:j+6]):
            x,y=506*(k%2),368*(k//2)
            grid.paste(im,(x+6,y+5))
            draw.text((x+10,y+353),f'{1+j+k:02}   '+pages[j+k],fill='#152e37')
        height=min(3,(len(thumbs[j:j+6])+1)//2)*368
        grid.crop((0,0,1012,height)).save(target/f'sheet-{1+j//6}.jpg',quality=92)
    put(target/'check.json',dict(document=sha(file),dpi=dpi,renderer=fitz.VersionBind,
        poppler=subprocess.run(['pdftoppm','-v'],capture_output=True,text=True,
                               check=True).stderr.splitlines()[0],
        count=n,internal=sum(map(len,links.values())),links=sum(t['links'] for t in report),
        reachable=len(seen),pages=report))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pdf_folder',type=Path)
    p.add_argument('target',type=Path)
    p.add_argument('--dpi',type=int,default=90)
    a=p.parse_args()
    validate(a.pdf_folder,a.target,a.dpi)
