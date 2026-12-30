"""Assemble a self-contained, extract-once viewing copy with frame links.

The compact clips carry the original AAC and chapters. This volume only
contains viewing copies. No raw photography, external fonts, telemetry,
master models or installation scripts are packaged.
"""
from pathlib import Path
import argparse,base64,hashlib,html,io,json,re,sys,zipfile
from html.parser import HTMLParser
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import rd,digest,CARD,FPS
from rotunda6 import catalogue

PRINTS=['gate','track','rabe','timber','bell','observatory','steps','hall','stalls','threshold','north','reading']
PAIRS=['gate','avenue','rabe','history',None,'observatory','steps','hall','balcony','north','corridor','reading']
ESC=html.escape
ATTRIBUTION='© OpenStreetMap contributors, https://www.openstreetmap.org/copyright, ODbL 1.0'


def stamp(frames):
    seconds,tick=divmod(frames,FPS)
    m,s=divmod(seconds,60)
    return f'{m:02d}:{s:02d}:{tick:02d}'


def clip(p):
    m=rd(p.with_suffix('.json'))
    if (p.name!=m['file'] or digest(p)!=m['sha256'] or m['frames']!=round(FPS*m['seconds'])
            or m['cadence']!={'drop_frames':0,'dup_frames':0} or p.stat().st_size!=m['bytes']
            or not re.fullmatch('[A-Za-z0-9_.-]+[.]mp4',p.name)):
        raise ValueError(('Film',p))
    return m


def picture(p,width,q=90):
    with Image.open(p) as im:
        im.draft('RGB',(width,width*9//16))
        im.thumbnail((width,width),Image.Resampling.LANCZOS)
        stream=io.BytesIO()
        im.convert('RGB').save(stream,format='JPEG',quality=q,subsampling=0,optimize=True)
    return 'data:image/jpeg;base64,'+base64.b64encode(stream.getvalue()).decode('ascii')


def payload(p,id):
    source=p.read_text('utf8')
    m=re.search(f'<script[^>]* id="{id}"[^>]*>',source)
    if not m:raise ValueError(('No data',p))
    return json.loads(source[m.end():source.index('</script>',m.end())])


class Check(HTMLParser):
    def __init__(self,files):
        super().__init__()
        self.files=files
        self.links=[]

    def handle_starttag(self,tag,attrs):
        if tag=='a':
            link=dict(attrs)['href']
            dest=link.partition('#')[0]
            if dest and dest not in self.files:raise ValueError(('Orphan link',link))
            self.links.append(link)
        if tag=='img' and not dict(attrs)['src'].startswith('data:image/jpeg;base64,'):
            raise ValueError('Not an embedded image')
        if tag in ['script','iframe','link']:raise ValueError(tag)


def landing(o):
    feature=clip(o.movie)
    rain=clip(o.rain) if o.rain else None
    screen=payload(o.screen,'data')
    image=payload(o.prints,'edition')
    config=rd(o.pan.with_suffix('.json'))
    index=o.atlas/'index.json'
    atlas=rd(index)
    take=rd(o.take/'edit.json')
    poses=take['hash']
    if o.linked:
        w=rd(o.walk.with_suffix('.json'))
        if (w['sha256']!=digest(o.walk) or w['camera']!=poses or w['safe']!=131 or
                w['placements']!=131 or w['sources']['glass']!='single-rear-v1'
                or w['closed_range']!=[3234,3414]):
            raise ValueError('Rebuild the linked 3D edition')
    # The comparison page has a subset of the film. Never invent a substitute
    # location for an unpaired camera. Confirm the hash links against its data.
    src=o.compare.read_text('utf8').partition('const DATA=')[2]
    compare,_=json.JSONDecoder().raw_decode(src)
    available={p['name'] for p in compare['plates']}
    if (compare['cut']!=poses or len(available)!=31
            or not {p for p in PAIRS if p}<=available):
        raise ValueError('Missing or unrelated comparison')
    if (poses!=feature['poses'] or poses!=screen['edition'] or screen['reduced']!=feature['sha256']
       or screen['file']!=o.movie.name or screen['duration']!=feature['frames']
       or 'id="reel"></script>' not in o.screen.read_text('utf8')):
        raise ValueError('Pack the matching non-embedded player and print')
    if (not image['embedded'] or not image.get('plan') or image['plan']['edition']!=poses or
            len(image['images'])!=30 or not set(PRINTS)<={p['code'] for p in image['images']}):
        raise ValueError('Missing native camera in album')
    if (config['sha256']!=digest(o.pan) or config['atlas']!=digest(index) or
            config['settings']!=atlas['settings'] or atlas['settings']['source']['cameras']!=poses or
            [n['node'] for n in atlas['nodes']]!=catalogue(o.take)):
        raise ValueError('Panoramas do not match')
    if not o.trial:
        if (feature['frames']!=5742+CARD or feature['end']!=5742 or feature['start']!=0 or
            not rain or rain['frames']!=864+CARD or len(rain['chapters'])!=10 or
            not o.guide or not o.guide.read_text('utf-8-sig').count('-->')==55 or
            image['proof'] or config['proof'] or not atlas['settings']['source'].get('courtyard')):
            raise ValueError('Incomplete release')
    cells=[]
    for plate,pair,unit in zip(PRINTS,PAIRS,atlas['nodes'],strict=True):
        n=unit['node']
        key=n['key']
        frame=n['frame']
        pic=o.atlas/(Path(unit['atlas']).stem+'-start.jpg')
        if digest(pic)!=unit['thumbnail']:raise ValueError(pic)
        cinema=''
        if feature['start']<=frame<feature['end']:
            cinema=(f'<a href="Screen.html#F{frame:04d}">正片'
                    f'<span class="mono">{stamp(frame)}</span></a>')
        comparison=f'<a href="Gulou-06-Compare.html#{pair}">对照</a>' if pair else ''
        if o.linked:comparison+=f'<a href="Gulou-06.html#F{frame:04d}">三维</a>'
        cells.append(f'''<article>
<a class="still" aria-label="环顾{ESC(n['title'])}" href="Gulou-360.html#{key}">
<img alt="" loading="lazy" src="{picture(pic,550,91)}"><span class="mono">360°　↗</span></a>
<div class="line"><span class="mono">{key:02d}</span><h3>{ESC(n['title'])}</h3></div>
<div class="hot">{cinema}<a href="Gulou-Prints.html#{plate}">图册</a>
{comparison}</div></article>''')
    page=Path(__file__).with_suffix('.html').read_text('utf8')
    if o.linked:
        page=page.replace('对照页与沙盘保留基础总装，影片及全景中的拉贝旧居另有修订。',
            '影片、全景和三维沙盘都已换用修订后的拉贝旧居。对照页保留较早的总装。'
            '放映时点机位图上的「进入三维」可停在同一帧。拖动转头，或点「步行」。'
            '重新进入跟拍后，时间轴右端的「正片」可回到对应镜头。')
    if rain is None:
        a,b=page.index('<section id="rain">'),page.index('<section id="places">')
        page=(page[:a]+page[b:]).replace('<a href="#rain" class="extra">雨歇</a>','')
    report='<div class="strip">试映 · 使用取景小样与已完成的片段</div>' if o.trial else ''
    cues='<a href="Gulou-06-Guide.zh.srt">正片地点字幕</a>　·　' if o.guide else ''
    for key,value in {
        'NODES':'\n'.join(cells),'COVER':picture(o.cover,1830,91),
        'MOVIE':o.movie.name,'RUNTIME':stamp(feature['frames']),'TEST':report,
        'RAIN':'Rain.mp4','DURATION':stamp(rain['frames']) if rain else '',
        'DUSK':picture(o.blue,968,92) if rain else '','SRT':cues}.items():
        page=page.replace('__'+key+'__',value)
    if re.search('__[A-Z]+__',page):raise ValueError('Missing field')
    return page


def pack(o):
    if o.out.suffix!='.zip' or o.out.with_suffix('.json').exists():raise ValueError(o.out)
    page=landing(o)
    assets={'index.html':page.encode(),'Screen.html':o.screen,o.movie.name:o.movie,
            'Gulou-06.html':o.walk,'Gulou-Prints.html':o.prints,'Gulou-360.html':o.pan,
            'Gulou-06-Compare.html':o.compare}
    if o.guide:assets['Gulou-06-Guide.zh.srt']=o.guide
    if o.rain:assets['Rain.mp4']=o.rain
    if o.linked:
        # Keep the separate film and walk fully independent. Only the
        # two files in this archive can rely on a neighbouring page.
        bridge=Path(__file__).with_name('bridge6.js').read_text('utf8')
        shot=clip(o.movie)
        body=(f'<script data-first="{shot["start"]}" data-last="{shot["end"]}">'+bridge+'</script>')
        for filename in ('Screen.html','Gulou-06.html'):
            source=assets[filename].read_text('utf8')
            if source.count('</body>')!=1 or 'id="crossing"' in source:
                raise ValueError('Not a standalone viewer')
            assets[filename]=source.replace('</body>',body+'</body>').encode('utf8')
    c=Check(set(assets)|{'SHA256SUMS.txt'})
    c.feed(page)
    if not o.trial and sum(p.startswith('Screen.html#F') for p in c.links)!=12:
        raise ValueError('Film entry links')
    if o.linked and sum(p.startswith('Gulou-06.html#F') for p in c.links)!=12:
        raise ValueError('3D entry links')
    items={}
    with zipfile.ZipFile(o.out,'x',allowZip64=True) as z:
        def store(name,data):
            entry=zipfile.ZipInfo(name)
            entry.external_attr=0o100644<<16
            if name.endswith('.mp4'):method=zipfile.ZIP_STORED
            else:method=zipfile.ZIP_DEFLATED
            z.writestr(entry,data,compress_type=method,compresslevel=3 if method else None)
            items[name]=dict(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))
        for name,file in assets.items():
            store(name,file if isinstance(file,bytes) else file.read_bytes())
        store('SHA256SUMS.txt',''.join(f'{r["sha256"]}  {k}\n' for k,r in items.items()).encode())
    with zipfile.ZipFile(o.out) as z:
        if sorted(z.namelist())!=sorted(items):raise ValueError('Different contents')
        for name,row in items.items():
            if hashlib.sha256(z.read(name)).hexdigest()!=row['sha256']:raise ValueError(name)
    meta=dict(file=o.out.name,bytes=o.out.stat().st_size,sha256=digest(o.out),assets=items,
              links=c.links,trial=o.trial,linked=o.linked,credit=ATTRIBUTION)
    with o.out.with_suffix('.json').open('x',encoding='utf8') as f:
        json.dump(meta,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(o.out,len(items),'files',len(c.links),'links',meta['bytes'],meta['sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['take','screen','movie','pan','atlas','prints','walk','compare','cover','blue','out']:
        p.add_argument(k,type=Path)
    p.add_argument('--trial',action='store_true')
    p.add_argument('--linked',action='store_true',help='allow frame links between the film and 3D walk')
    p.add_argument('--rain',type=Path)
    p.add_argument('--guide',type=Path)
    pack(p.parse_args())
