"""Millimetre layout with vector paths and embedded, searchable Noto CJK SC.

ReportLab writes the drawing primitives. PyMuPDF adds text and links. Keep
the original CFF glyph IDs in the embedded font subsets and verify both
rendering engines when changing the typeface.
"""
from collections import Counter
from io import BytesIO
from pathlib import Path
import os

import fitz
from fontTools import subset
from fontTools.ttLib import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm

W,H=420.,297.
PAPER='#fffefa'
INK='#132e3e'
BODY='#385463'
NOTE='#536c77'
TEAL='#126c66'
RED='#9b3b30'
GOLD='#a86317'
PALE='#e6edea'
LIGHT='#bacbc7'
WHITE='#ffffff'


def require(ok,what):
    if not ok:raise ValueError(what)


def rgb(s):
    return tuple(int(s[i:i+2],16)/255 for i in (1,3,5))


def cjk(text,bold):
    weight='Bold' if bold else 'Regular'
    folder=Path(os.environ.get('NJU_NOTO','/usr/share/fonts/opentype/noto'))
    t=TTFont(folder/f'NotoSansCJK-{weight}.ttc',fontNumber=2,recalcTimestamp=False)
    require('CJK SC' in t['name'].getDebugName(1),'select Simplified Chinese')
    missing={c for c in text if ord(c) not in t.getBestCmap()}
    require(not missing,('missing glyph',missing))
    options=subset.Options(retain_gids=True)
    sub=subset.Subsetter(options=options)
    sub.populate(text=text)
    sub.subset(t)
    out=BytesIO()
    t.save(out)
    return out.getvalue()


class Press:
    def __init__(self):
        self.tmp=BytesIO()
        self.pdf=Canvas(self.tmp,pagesize=(W*mm,H*mm),pageCompression=1,invariant=1)
        self.pages=[]

    def begin(self,code,title):
        self.current=dict(code=code,title=title,text=[],links=[])
        self.pages.append(self.current)
        self.pdf.setLineCap(1)
        self.pdf.setLineJoin(1)
        self.rect(0.,0.,W,H,PAPER)
        self.number=len(self.pages)

    def end(self):
        self.pdf.showPage()

    def line(self,x,y,X,Y,color=INK,width=.15,dash=None):
        self.lines([(x,y,X,Y)],color,width,dash)

    def lines(self,items,color,width,dash=None):
        if not len(items):return
        self.pdf.setStrokeColor(HexColor(color))
        self.pdf.setLineWidth(width*mm)
        if dash:self.pdf.setDash([v*mm for v in dash],0)
        for start in range(0,len(items),1800):
            p=self.pdf.beginPath()
            for x,y,X,Y in items[start:start+1800]:
                p.moveTo(x*mm,(H-y)*mm)
                p.lineTo(X*mm,(H-Y)*mm)
            self.pdf.drawPath(p,stroke=1,fill=0)
        if dash:self.pdf.setDash()

    def pen(self,fill,color,width):
        if fill:self.pdf.setFillColor(HexColor(fill))
        if color:
            self.pdf.setLineWidth(width*mm)
            self.pdf.setStrokeColor(HexColor(color))
        return dict(stroke=bool(color),fill=bool(fill))

    def rect(self,x,y,w,h,fill=PAPER,color=None,width=.15):
        self.pdf.rect(x*mm,(H-y-h)*mm,w*mm,h*mm,**self.pen(fill,color,width))

    def circle(self,x,y,r,fill=PAPER,color=None,width=.15):
        self.pdf.circle(x*mm,(H-y)*mm,r*mm,**self.pen(fill,color,width))

    def poly(self,points,fill=PAPER,color=None,width=.15):
        p=self.pdf.beginPath()
        for i,(x,y) in enumerate(points):
            (p.lineTo if i else p.moveTo)(x*mm,(H-y)*mm)
        p.close()
        self.pdf.drawPath(p,**self.pen(fill,color,width))

    def image(self,src,x,y,w,h):
        # Fit the complete camera gate. No retouching, recolouring or crop.
        self.pdf.drawImage(str(src),x*mm,(H-y-h)*mm,w*mm,h*mm,
                           preserveAspectRatio=True,anchor='c',mask='auto')

    def txt(self,x,y,string,pt=10,color=INK,bold=False,anchor='l',limit=None):
        self.current['text'].append((float(x),float(y),str(string),float(pt),color,bool(bold),
                                     anchor,limit))

    def link(self,box,key):
        self.current['links'].append((box,key))

    def save(self,target):
        require(not target.exists() and len(self.pages)>0,'new PDF path required')
        self.pdf.save()
        doc=fitz.open(stream=self.tmp.getvalue(),filetype='pdf')
        ids={p['code']:i for i,p in enumerate(self.pages)}
        require(len(ids)==len(self.pages)==len(doc),'page codes')
        for entry in self.pages:
            for i,(area,target_id) in enumerate(entry['links']):
                require(target_id in ids or target_id.startswith('https://'),
                        ('missing destination',entry['code'],target_id))
                for other,key in entry['links'][:i]:
                    require(not fitz.Rect(*area).intersects(fitz.Rect(*other)),
                            ('overlapping links',entry['code'],key,target_id))
        buffers={}
        fonts={}
        for bold in (False,True):
            letters=sorted({ch for p in self.pages for cmd in p['text'] if cmd[5]==bold
                            for ch in cmd[2]})
            buf=cjk(''.join(letters),bold)
            buffers[bold]=buf
            fonts[bold]=fitz.Font(fontbuffer=buf)
        toc=[]
        for page,row in zip(doc,self.pages,strict=True):
            for flag in (True,False):
                page.insert_font(fontname='NotoB' if flag else 'NotoR',fontbuffer=buffers[flag])
            title=row['title']
            toc.append([1,row['code']+'   '+title,page.number+1])
            block=page.new_shape()
            for x,y,txt,pt,color,bold,align,limit in row['text']:
                width=fonts[bold].text_length(txt,fontsize=pt)/mm
                a=x-width*dict(r=1,c=.5,l=0)[align]
                require(a>=3 and a+width<=W-3 and pt/mm<y<=H-3,
                        ('text margin',row['code'],txt,round(a,2),round(y,2)))
                require(limit is None or width<=limit,
                        ('text width',row['code'],txt,width,limit))
                block.insert_text((a*mm,y*mm),txt,fontsize=pt,color=rgb(color),
                                  fontname='NotoB' if bold else 'NotoR')
            block.commit(overlay=True)
            for (x,y,X,Y),key in row['links']:
                require(X>x and Y>y and 0<=x<X<W and 0<=y<Y<H,key)
                spec=dict(from_=fitz.Rect(x*mm,y*mm,X*mm,Y*mm))
                spec['from']=spec.pop('from_')
                if key.startswith('https://'):spec.update(kind=fitz.LINK_URI,uri=key)
                else:spec.update(kind=fitz.LINK_GOTO,page=ids[key],to=fitz.Point(0.,0.))
                page.insert_link(spec)
        doc.set_toc(toc)
        doc.set_metadata(dict(title='南京大学苏州校区 · 七院与山脊 | 模型平剖面',
                              author='NJU-3D / Suzhou 01',
                              subject='苏州校区整校模型 · 19 张平面与 16 道剖面'))
        doc.save(target,garbage=4,deflate=True,deflate_fonts=True,no_new_id=True)
        doc.close()
        result={}
        with fitz.open(target) as check:
            require(len(check)==len(self.pages) and len(check.get_toc())==len(ids),'document structure')
            for page,row in zip(check,self.pages,strict=True):
                links=page.get_links()
                require(len(links)==len(row['links']),('missing links',row['code']))
                require(abs(page.rect.width-W*mm)<.01 and abs(page.rect.height-H*mm)<.01,'A3')
                text=page.get_text()
                seen=Counter(c for c in text if not c.isspace())
                expected=Counter(c for cmd in row['text'] for c in cmd[2] if not c.isspace())
                require(not (expected-seen),('text missing',row['code'],expected-seen))
                result[row['code']]=dict(number=page.number+1,title=row['title'],
                                          links=len(links),characters=expected.total())
        return result
