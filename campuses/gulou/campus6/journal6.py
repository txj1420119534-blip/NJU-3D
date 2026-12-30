"""Design the Gulou VI viewing booklet from the film's own proofs.

Run with Python, ReportLab, fontTools, Pillow and Noto CJK. Use --draft
to lay out the exposures that already exist. A final volume requires the
full camera edit, reviewed negatives, all printed plates and matched pairs.
"""
import argparse,csv,hashlib,io,json,math,re,sys
from pathlib import Path
from PIL import Image
from reportlab import rl_config
rl_config.useA85=0
from reportlab.pdfgen import canvas
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from letter6 import register
W,H=1024,576
SERIF='GulouSerifBold'
BODY='GulouSansRegular'
BOLD='GulouSansBold'
MONO='Courier'
ITALIC='Times-Italic'
PAPER='#F4F0E6'
LIGHT='#FCFAF4'
GREEN='#102D28'
DARK='#0B1D1C'
PINE='#23473C'
INK='#1C332C'
RUST='#97442B'
GOLD='#E5B578'
PALE='#BDCDC1'
DIM='#51675C'
RULE='#C7CFC0'
TEAL='#346E63'
WEB='https://github.com/txj1420119534-blip/NJU-3D/tree/dev/gulou/campus-06/campuses/gulou/'
OSM='https://www.openstreetmap.org/copyright'
LIC='https://opendatacommons.org/licenses/odbl/1-0/'


def read(item):
    return json.loads(item.read_text(encoding='utf8'))


def sha(f):
    h=hashlib.sha256()
    with f.open('rb') as fd:
        for b in iter(lambda:fd.read(1<<20),b''):h.update(b)
    return h.hexdigest()


def tc(i):
    return f'{i//1440:02d}:{i//24%60:02d}:{i%24:02d}'


def wrap(text,font,size,width):
    lines=[]
    n=0
    line=''
    # A character at a time is fine for Chinese body text. Keep decimal
    # values, time codes and Latin words intact, including a leading sign.
    for ch in re.findall(r'\n|[−+-]?\d+(?:[.:]\d+)*(?:%|°)?|[a-zA-Z]+|.',text):
        if ch=='\n':
            lines.append(line.rstrip())
            n=0
            line=''
            continue
        if not line and ch.isspace():continue
        w=stringWidth(ch,font,size)
        if n+w>width and line and ch not in '，。！？、）》」%]':
            lines.append(line.rstrip())
            line=''
            n=0
            if ch.isspace():continue
        n+=w
        line+=ch
    return lines+[line.rstrip()] if line else lines


def table(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))


class Volume:
    def __init__(self,o):
        self.o=o
        self.data=read(o.plan)
        self.edit=read(o.take/'edit.json')
        self.shots=self.edit['shots']
        self.art={row['name']:row for row in table(HERE/'stills6.csv')}
        self.words={row['name']:row for row in table(HERE/'platewords6.csv')}
        if list(self.art)!=list(self.words):raise ValueError('Captions out of order')
        self.info={row['name']:row for row in table(HERE/'pairnotes6.csv')}
        self.sources={row['ref']:row for row in table(HERE/'sources.csv')}
        if self.edit['hash']!=self.data['edition'] or sha(o.take/'camera.txt')!=self.data['edition']:
            raise ValueError('Different camera tables')
        self.plates={}
        self.pairs={}
        self.middle=[]
        self.photographs=[]
        specs=table(HERE/'photographs6.csv')
        if o.originals and o.site:
            angles=HERE/'siteangles6.csv'
            views=table(angles)
            if [v['ref'] for v in views]!=[s['ref'] for s in specs]:raise ValueError('Photo order')
            for kind,view in zip(specs,views):
                key=kind['ref']
                source=o.originals/(key.lower()+'.jpg')
                picture=o.site/(key+'.png')
                expected=key
                resection=None
                if key=='W47' and o.north_fit:
                    fitpath,folder,station=o.north_fit
                    fit=read(Path(fitpath))
                    if (fit['reference']!=kind['sha256'] or fit['scene']!=self.data['scene']
                            or station not in ('low','eye','high')):
                        raise ValueError('Camera check does not apply to this view')
                    trial,=[z for z in fit['solutions'] if z['id']==station]
                    expected='W47_'+station
                    picture=Path(folder)/(expected+'.png')
                    resection=sha(Path(fitpath))
                    view=dict(view,pose=trial['pose'],note=(
                        '用两翼脊端、塔顶和两个檐角估计机位。红星留作独立核对。'
                        f'假定镜头高 {trial["height"]:.2f} 米，五点均方根误差为 {trial["rmse_px"]:.1f} 像素。'
                        '树冠与左后方高楼仍有偏差。'))
                meta=read(picture.with_suffix('.json'))
                if (sha(source)!=kind['sha256'] or sha(picture)!=meta['sha256']
                        or meta['source']['angles']!=sha(angles) or meta['name']!=expected
                        or meta['source'].get('resection')!=resection
                        or meta['pose']!=view['pose'] or meta['source']['scene']!=self.data['scene']
                        or (meta['proof'] and not o.draft)):raise ValueError(('Mismatched photograph',key))
                self.photographs.append((kind,source,picture,view))
        if not o.draft and len(self.photographs)!=6:raise ValueError('Reference spreads incomplete')
        self.summer=None
        if o.summer:
            layer,image=o.summer
            stage=read(layer/'summer.json')
            light=read(image.with_suffix('.json'))
            summer=light['scene']
            ref,_,autumn,view=next(row for row in self.photographs if row[0]['ref']=='W47')
            if (not o.north_fit or stage['fit']!=sha(Path(o.north_fit[0])) or
                    stage['reference']!=ref['sha256'] or stage['source']!=self.data['scene'] or
                    stage['pose']!=view['pose'] or stage['pose'].split()[:8]!=light['view'].split()[:8] or
                    any(stage[k]!=summer[k] for k in ('layer','source','planting','index')) or
                    summer['inputs']!=sha(layer/'summer.json') or image.name!=light['file'] or
                    sha(image)!=light['sha256'] or light['photo']!='W47' or
                    (not o.draft and (light['proof'] or not stage['full'] or light['width']<2560))):
                raise ValueError('Two seasons at different stations')
            self.summer=(stage,light,autumn,image)
        self.dusk=[]
        if o.dusk:
            lighting=None
            for name in ['gate','film_librarydoor','steps','hall','museum','north']:
                file=o.dusk/(name+'.png')
                exposure=read(file.with_suffix('.json'))
                src=exposure['source']
                if lighting is None:lighting=(src['plan'],src['renderer'])
                if (lighting!=(src['plan'],src['renderer']) or src['scene']!=self.data['scene'] or
                        src['cameras']!=self.data['edition'] or src['plan']['source']!=self.data['scene'] or
                        exposure['sha256']!=sha(file) or file.name!=exposure['file'] or
                        exposure['name']!=name or exposure['width']*9!=exposure['height']*16 or
                        (not o.draft and (exposure['samples']<10 or exposure['width']<1920))):
                    raise ValueError(('Dusk exposure',name))
                self.dusk.append((file,exposure))
        for root in o.album:
            for name in root.glob('*.json'):
                r=read(name)
                if 'pixel_sha256' not in r:continue
                key=r['name']
                if key in self.plates:raise ValueError(('Ambiguous print',key))
                source=root/r['file']
                if (sha(source)!=r['sha256'] or r['source']['scene']!=self.data['scene']
                        or r['source']['cameras']!=self.data['edition'] or r['pose']!=self.art[key]['pose']):
                    raise ValueError(('Plate revision',key))
                if not o.draft and (r['proof'] or r['width']!=3840):raise ValueError('Proof in final album')
                self.plates[key]=(source,r)
        if o.pairs and (o.pairs/'pairs.json').is_file():
            pairs=read(o.pairs/'pairs.json')
            if pairs['VI']['scene']!=self.data['scene'] or pairs['cut']!=self.data['edition']:
                raise ValueError('Unrelated comparison')
            for t in pairs['plates']:
                pair=[]
                for key in ('V','VI'):
                    file=o.pairs/key/t[key]['file']
                    if sha(file)!=t[key]['sha256']:raise ValueError(('Pair',file))
                    pair.append(file)
                self.pairs[t['name']]=(pair,t)
        for i,shot in enumerate(self.shots,1):
            root=o.dailies/f"{i:02d}-{shot['name']}"
            log=root/'review.json'
            if not log.is_file() and o.draft:break
            record=read(log)
            file=root/'middle.jpg'
            if (sha(file)!=record['still'] or record['first']!=shot['first'] or record['title']!=shot['title']
                    or record['plate_frame']!=shot['first']+shot['frames']//2):
                raise ValueError(('Frame metadata',i))
            self.middle.append((file,record))
        if not o.draft and (set(self.plates)!=set(self.art) or len(self.middle)!=52 or len(self.pairs)!=31):
            raise ValueError('Incomplete book')
        text=Path(__file__).read_text(encoding='utf8')
        text+=''.join(t['title'] for t in self.shots)+''.join(t['title'] for t in self.art.values())
        text+=''.join(t['place']+t['look'] for t in self.info.values())
        text+=''.join(t['region']+t['body'] for t in self.words.values())
        text+=''.join(''.join(s.values()) for s in specs)
        text+=''.join(v['note'] for _,_,_,v in self.photographs)
        register(text)
        if o.output.exists():raise FileExistsError(o.output)
        o.output.parent.mkdir(exist_ok=True,parents=True)
        self.pdf=canvas.Canvas(str(o.output),pagesize=(W,H),pageCompression=1,
                               invariant=1,lang='zh-CN',initialFontName=BODY)
        self.pdf.setAuthor('NJU-3D')
        self.pdf.setTitle('梧桐深处 · 南京大学鼓楼校区第六稿')
        self.pdf.setSubject('三维重建、摄影记录与同机位对照')
        self.pdf.setCreator('NJU-3D / Gulou VI')
        self.page=0
        self.sections=[]
        self.photos={}
        self.coverage=set()

    def rect(self,x,y,w,h,c):
        self.pdf.setFillColor(HexColor(c))
        self.pdf.rect(x,H-y-h,w,h,fill=1,stroke=0)

    def path(self,pts,c,w=.7,fill=None,close=False):
        k=self.pdf
        p=k.beginPath()
        for j,(x,y) in enumerate(pts):(p.moveTo if j==0 else p.lineTo)(x,H-y)
        if close:p.close()
        k.setLineWidth(w)
        if c:k.setStrokeColor(HexColor(c))
        if fill:k.setFillColor(HexColor(fill))
        k.drawPath(p,fill=int(bool(fill)),stroke=int(bool(c)))

    def line(self,x,y,z,t,c,w=.65):
        self.path([(x,y),(z,t)],c,w)

    def circle(self,x,y,r,c,border=None,w=1):
        k=self.pdf
        k.setFillColor(HexColor(c))
        if border:
            k.setLineWidth(w)
            k.setStrokeColor(HexColor(border))
        k.circle(x,H-y,r,stroke=int(bool(border)),fill=1)

    def text(self,x,y,value,size=14,font=BODY,c=INK,align='left',limit=None,link=None):
        k=self.pdf
        length=stringWidth(value,font,size)
        if limit and length>limit+1.75:raise ValueError(('Text too wide',self.page,round(length,1),limit,value))
        at=x-({'center':.5,'right':1}.get(align,0))*length
        if at<-.5 or at+length>W+.5 or y>H-.5:raise ValueError(('Outside page',self.page,x,y,value))
        k.setFont(font,size)
        k.setFillColor(HexColor(c))
        k.drawString(at,H-y,value)
        if link:
            box=(at,H-y-size*.24,at+length,H-y+size*.93)
            if link.startswith('#'):k.linkRect('',link[1:],box,relative=0,thickness=0)
            else:k.linkURL(link,box,relative=0,thickness=0)
        return at+length

    def para(self,x,y,content,width,size=14,leading=23,color=DIM,font=BODY,maxlines=6):
        lines=wrap(content,font,size,width-size*.42)
        if len(lines)>maxlines:raise ValueError(('Too many lines',self.page,content,len(lines)))
        for j,s in enumerate(lines):self.text(x,y+j*leading,s,size,font,color,limit=width+size*.65)
        return y+len(lines)*leading

    def image(self,src,x,y,w,h,anchor=(.5,.5),scale=1.,fit=1760):
        if min(x,y)<-1.e-5 or x+w>W+.001 or y+h>H+.001:raise ValueError(('Image area',src))
        if self.o.pocket:fit=min(fit,1152 if w>550 else 848)
        key=(str(src),fit)
        if key not in self.photos:
            with Image.open(src) as p:
                p=p.convert('RGB')
                if p.width>fit:p=p.resize((fit,round(p.height*fit/p.width)),Image.Resampling.LANCZOS)
                buf=io.BytesIO()
                p.save(buf,'JPEG',quality=self.o.quality,optimize=True,subsampling=2 if self.o.pocket else 0)
                buf.seek(0)
                self.photos[key]=ImageReader(buf)
        img=self.photos[key]
        sw,sh=img.getSize()
        factor=max(w/sw,h/sh)*scale
        iw,ih=sw*factor,sh*factor
        ix=min(x,max(x+w-iw,x+.5*w-anchor[0]*iw))
        iy=min(y,max(y+h-ih,y+.5*h-anchor[1]*ih))
        k=self.pdf
        k.saveState()
        clip=k.beginPath()
        clip.rect(x,H-y-h,w,h)
        k.clipPath(clip,stroke=0,fill=0)
        k.drawImage(img,ix,H-iy-ih,width=iw,height=ih)
        k.restoreState()

    def start(self,section='',base=PAPER,anchor=None):
        if self.page:self.pdf.showPage()
        self.page+=1
        self.rect(0,0,W,H,base)
        if section:
            key=anchor or 'p'+str(self.page)
            self.pdf.bookmarkPage(key)
            self.pdf.addOutlineEntry(section,key,level=0,closed=False)
            self.sections.append((self.page,section,key))

    def page_no(self,night=False):
        c=PALE if night else DIM
        self.text(39,552,'NJU-3D    /    GULOU    06',10,MONO,c,link='#cover')
        self.text(985,552,f'{self.page:02d}',12,MONO,c,'right')

    def title(self,location,name,serial,night=False):
        tone=GOLD if night else RUST
        ink=PAPER if night else INK
        self.text(39,35,serial,12,MONO,tone)
        self.text(90,35,location,11,BOLD,tone)
        self.text(39,78,name,27,SERIF,ink,limit=875)
        self.line(39,95,985,95,RULE if not night else PINE)

    def cover(self):
        if 'north' not in self.plates and not self.o.draft:raise ValueError('Cover')
        src=self.plates['north'][0] if 'north' in self.plates else self.middle[2][0]
        self.start('梧桐深处',GREEN,'cover')
        self.image(src,318,0,706,H,(.505,.492),fit=2320)
        self.line(36,51,277,51,'#618075')
        self.text(36,36,'NJU–3D     /     GULOU',11,MONO,PALE)
        self.text(278,36,'VI',15,ITALIC,GOLD,'right')
        for i,glyph in enumerate('梧桐深处'):self.text(207,151+i*83,glyph,75,SERIF,PAPER,'center')
        for i,glyph in enumerate('南京大学鼓楼校区'):self.text(99,126+i*21,glyph,14,SERIF,GOLD,'center')
        for i,glyph in enumerate('三维重建第六稿'):self.text(71,126+i*21,glyph,14,SERIF,PALE,'center')
        self.line(98,316,98,421,'#668577')
        self.text(36,491,'Beneath the Plane Trees',19,ITALIC,PAPER)
        self.text(37,520,'Nanjing University     /     Gulou Campus',10,BODY,PALE,limit=258)
        self.line(36,539,277,539,'#618075')
        if self.o.draft:self.text(36,561,'布局样张',9,BOLD,GOLD)

    def sources_row(self,x,y,refs,night=False,limit=300):
        a=x
        for ref in refs.split():
            src=self.sources[ref]
            url=src['url']
            if ref.startswith('VR'):url='https://vr.nju.edu.cn/'
            if not url.startswith('https://'):raise ValueError(url)
            w=self.text(a,y,ref,11,MONO,GOLD if night else TEAL,link=url)
            self.line(a,y+2.5,w,y+2.5,PINE if night else RULE,.58)
            a=w+13
        if a-x-13>limit:raise ValueError(('Source line too wide',refs,limit))

    def link_box(self,x,y,w,h,key):
        self.pdf.linkRect('',key,(x,H-y-h,x+w,H-y),relative=0,thickness=0)

    def contents(self):
        self.start('从一片叶子开始',PAPER,'contents')
        self.text(39,45,'GULOU    /    06',12,MONO,RUST)
        self.text(39,107,'从一片叶子开始',36,SERIF)
        self.para(40,152,'从爬山虎的叶缘，到屋脊上的红星，再退到可以一眼看见整座校园的高度。影片从这三个尺度之间展开。',399,15,26,INK)
        self.para(40,259,'跟着一辆蓝色单车穿过梧桐树荫，去看老馆的木楼梯。绕道南园和运动场，走进东西大楼和大礼堂。最后，在北大楼门前放慢脚步。',399,15,26,DIM)
        if 'ivy' in self.plates:self.image(self.plates['ivy'][0],482,0,542,322,(.64,.48))
        self.rect(482,322,542,254,GREEN)
        self.text(518,357,'阅读顺序',12,BOLD,GOLD)
        self.text(980,357,'INDEX',11,MONO,PALE,'right')
        blocks=[('01','校园与摄影机','plan'),('02','三十幅静帧','prints'),
                ('03','实景与复原','field'),('04','相同视点下的两次重建','changes'),
                ('05','跨过门槛','motion'),('06','五十二个镜头','contacts'),('07','资料与边界','references')]
        if self.dusk or self.summer:blocks.insert(-1,('+','换一个季节，等一场雨','weather'))
        for i,(n,label,link) in enumerate(blocks):
            y=385+i*(24 if len(blocks)>7 else 27)
            self.text(519,y,n,11,MONO,GOLD)
            self.text(558,y,label,14,BODY,PAPER)
            self.line(799,y-5,966,y-5,'#547368')
            self.path([(961,y-9),(967,y-5),(961,y-1)],PALE,.9)
            self.link_box(512,y-18,466,23,link)
        self.line(40,416,429,416,RULE,.7)
        self.text(40,446,'画面与资料',12,BOLD,RUST)
        self.para(40,470,'第三章左侧为实景摄影，其余画面来自三维模型。点选资料编号，可回到校方网页、照片来源或校园全景入口。',389,12.8,21,DIM)
        self.text(40,549,'NANJING UNIVERSITY     /     GULOU CAMPUS',10,MONO,DIM,link='#cover')

    def draw_plan(self,x,y,w,h,bounds,pins=(),lines=(),paper=LIGHT,detail=1):
        k=self.pdf
        left,bottom,right,top=bounds
        scale=min(w/(right-left),h/(top-bottom))
        cx=x+w*.5-(left+right)*.5*scale
        cy=y+h*.5+(bottom+top)*.5*scale

        def pos(v):
            return cx+v[0]*scale,cy-v[1]*scale

        def shape(coords,fill,stroke=None,width=.32):
            p=k.beginPath()
            for ring in coords:
                for j,r in enumerate(ring):(p.moveTo if j==0 else p.lineTo)(*invert(pos(r)))
                p.close()
            k.setFillColor(HexColor(fill))
            if stroke:k.setStrokeColor(HexColor(stroke))
            k.setLineWidth(width)
            k.drawPath(p,stroke=int(bool(stroke)),fill=1,fillMode=0)

        def invert(pt):
            return pt[0],H-pt[1]

        self.rect(x,y,w,h,paper)
        k.saveState()
        clip=k.beginPath()
        clip.rect(x,H-y-h,w,h)
        k.clipPath(clip,stroke=0,fill=0)
        shape([self.data['outline']],'#E8E8D5','#8DAA90',.6)
        for key,color in [('lawn','#CCDCC3'),('walk','#F8F4E4'),('asphalt','#C7C8BB'),('pond','#89B7BE')]:
            for g in self.data['areas'][key]:shape(g,color)
        for pg in self.data['sports']:shape([pg],'#CBA487',PAPER)
        for b in self.data['buildings']:
            fill={'linked':GREEN,'A':'#466955','B':'#658671','C':'#93AFA3'}[b['tier']]
            shape([b['ring']],fill,paper,.37)
        shape_outline=[pos(a) for a in self.data['outline']]
        self.path(shape_outline,'#8FA898',.63,close=True)
        for row in lines:
            paths=list(map(pos,self.data['cameras'][row['first']:row['stop']:2]))
            if len(paths)<2:continue
            self.path(paths,LIGHT,3.1*detail)
            self.path(paths,'#B7532F',1.47*detail)
            self.circle(*paths[-1],2.35*detail,RUST,LIGHT,.68)
        for n,v in pins:
            a,b=pos(v)
            if min(a-x,x+w-a,b-y,y+h-b)<7.5:raise ValueError(('Pin clips',n,a,b))
            self.circle(a,b,8.5,RUST,LIGHT,1.15)
            self.text(a,b+2.9,f'{n:02d}',8.4,MONO,LIGHT,'center')
        k.restoreState()
        return scale,pos

    def plan(self):
        self.start('校园与摄影机',PAPER,'plan')
        self.text(550,47,'01',12,MONO,RUST)
        self.text(591,47,'校园与摄影机',12,BOLD,RUST)
        self.text(549,96,'校门两边',32,SERIF)
        self.para(550,137,'沿汉口路过街，北园与南园的地势逐渐拉开。图上的十一处取景地按观影顺序排列，点地名可跳到相应画面。',423,14,23,INK)
        places=[('北大楼','north',88778620),('汉口路校门','gate',(-41,-344)),
                ('钟亭与小礼拜堂','bell',187808012),('校史博物馆','museum',88778616),
                ('拉贝故居','rabe',156229064),('南园八舍','eight',99978657),
                ('苏浙运动场','stadium',(-211,-10)),('天文楼','observatory',156205227),
                ('郑钢楼','steps',88778622),('东大楼','east',88778615),('大礼堂','hall',88778619)]
        ids={b['id']:b['xy'] for b in self.data['buildings']}
        east=next(b['xy'] for b in self.data['buildings'] if b['hero']=='east')
        pins=[]
        for i,(name,key,v) in enumerate(places):
            if key=='east':v=east
            pins.append((i+1,ids[v] if isinstance(v,int) else v))
            x=550+(i//6)*221;y=234+(i%6)*29
            self.text(x,y,f'{i+1:02d}',11.5,MONO,RUST)
            self.text(x+30,y,name,14,BODY,INK,limit=181)
            self.link_box(x,y-17,203,24,'pic-'+key if key in self.plates else 'shot-'+key if any(
                s['name']==key for s in self.shots[:len(self.middle)]) else 'contacts')
        # Use the film position in the gate opening, not the street label.
        g=next(k for k in self.shots if k['name']=='arch')
        pins[1]=(2,self.data['cameras'][g['first']+g['frames']//2][:2])
        scale,pos=self.draw_plan(33,26,486,481,(-672,-796,284,238),pins)
        a=54;b=479
        self.line(a,b,a+scale*100,b,PINE,1.55)
        for q in (0,50,100):self.line(a+scale*q,b-3,a+scale*q,b+3,PINE,.74)
        self.text(a+100*scale+11,b+3,'100 m',10,MONO,PINE)
        self.text(62,59,'N',12,MONO,GREEN,'center')
        self.path([(62,67),(68,87),(62,83),(56,87)],None,fill=GREEN,close=True)
        self.line(550,407,985,407,RULE)
        for i,(c,label) in enumerate([(GREEN,'独立建筑库'),('#93AFA3','其余建筑'),('#CBA487','运动场地')]):
            x=550+i*147
            self.rect(x,426,10,10,c)
            self.text(x+17,436,label,11.5,BODY,DIM)
        self.para(550,465,'北大楼为相对原点，图上方为格网北。建筑轮廓来自模型底图，地坪参照历史等高线估读。示意图仅供看图定位。',426,12.5,20,DIM)
        self.text(37,524,'© OpenStreetMap contributors',10,BODY,TEAL,link=OSM)
        self.text(206,524,'ODbL 1.0',10,BODY,TEAL,link=LIC)
        self.text(515,524,'UTM 50N     /     EPSG 32650',10,MONO,DIM,'right')
        self.page_no()

    def print_pages(self):
        first=True
        for i,(key,sheet) in enumerate(self.art.items(),1):
            if key not in self.plates:continue
            src,t=self.plates[key]
            art=self.words[key]
            flat=sheet['gate']=='flat'
            self.start('三十幅静帧' if first else '',DARK if flat else PAPER,'prints')
            first=False
            self.pdf.bookmarkPage('pic-'+key)
            if i in (1,4,8,13,15,19,24,27):
                self.pdf.addOutlineEntry(f'{i:02d}  '+sheet['title'],'pic-'+key,level=1)
            self.coverage.add(key)
            mm,focal,f=map(float,sheet['pose'].split()[5:8])
            line=f'{mm:.1f} mm     f/{f:.1f}     {focal:.1f} m'
            heading=f'{i:02d}  /  {len(self.art):02d}'
            kind='另设机位' if t['frame'] is None else 'F'+f"{t['frame']:04d}"
            if self.o.draft and t['proof']:kind+='   样片'
            if not flat:
                self.image(src,0,0,W,432,fit=2080)
                self.text(39,467,heading,11,MONO,RUST,link='#plan')
                self.text(130,467,art['region'],11,BOLD,RUST)
                self.text(39,511,t['title'],26,SERIF,INK,limit=260)
                self.sources_row(40,550,art['refs'])
                self.line(304,458,304,549,RULE)
                self.para(332,471,art['body'],635,14.3,22,INK,maxlines=3)
                self.text(333,550,line,11.7,MONO,DIM)
                self.text(924,550,kind,10.8,BODY,DIM,'right')
                self.text(985,550,f'{self.page:02d}',12,MONO,DIM,'right',link='#contents')
            else:
                self.text(37,45,'02    /    STILL PHOTOGRAPHS',11,MONO,PALE,link='#contents')
                self.text(985,45,heading,11,MONO,GOLD,'right',link='#plan')
                self.image(src,37,76,724,407.25,fit=1896)
                x=789
                self.text(x,91,art['region'],11,BOLD,GOLD)
                size=min(24,195/len(t['title']))
                self.text(x,137,t['title'],size,SERIF,PAPER,limit=196)
                self.line(x,162,985,162,PINE)
                self.para(x,196,art['body'],195,13.4,22,PALE,maxlines=9)
                self.line(x,391,985,391,PINE)
                self.text(x,418,f'{mm:.1f} mm   /   f {f:.1f}',12.5,MONO,PAPER)
                self.text(x,441,f'Focus   {focal:.1f} m',11.2,MONO,PALE)
                self.sources_row(x,480,art['refs'],True,202)
                self.text(38,514,kind,11,BODY,PALE)
                self.page_no(True)

    def field_pages(self):
        if not self.photographs and self.o.draft:return
        self.start('实景与复原',PAPER,'field')
        for i,(ref,src,pic,view) in enumerate(self.photographs):
            if i:self.start()
            sept=ref['ref']=='W47' and self.summer is not None
            if sept:
                self.pdf.bookmarkPage('september')
                pic=self.summer[3]
            self.title('实景与复原',ref['place'],'03')
            self.text(985,73,ref['ref']+'     /     '+f'{i+1:02d} of 06',12,MONO,DIM,'right',link=ref['page'])
            for j,(label,path) in enumerate([('现场照片',src),('夏末复拍' if sept else '模型复拍',pic)]):
                x=39+481*j
                self.text(x,124,label,11.5,BOLD,RUST)
                if not j:
                    self.text(x+465,124,'日期'+('存疑' if ref['date']=='存疑' else '  '+ref['date']),
                              11,BODY,DIM,'right')
                else:
                    mm=float(view['pose'].split()[5])
                    self.text(x+465,124,f'{mm:.1f} mm   /   VI',11.5,MONO,DIM,'right')
                with Image.open(path) as im:
                    w,h=im.size
                scale=min(465/w,294/h)
                self.rect(x,136,465,294,'#E5E4D8')
                self.image(path,x+(465-w*scale)/2,136+(294-h*scale)/2,w*scale,h*scale,fit=1280)
                if not j:self.pdf.linkURL(ref['page'],(x,H-430,x+465,H-136),relative=0,thickness=0)
                elif sept:self.link_box(x,136,465,294,'weather')
            self.text(39,455,ref['title'],11,BOLD,INK,limit=465,link=ref['page'])
            by='© '+ref['creator'] if ref['rights']!='Public domain' else ref['creator']
            if ref['ref']=='W67':by+='   (Copyright 2011)'
            tip=self.text(39,477,by+'   /   Wikimedia Commons',11.5,BODY,DIM,limit=292,link=ref['page'])
            self.text(tip+19,477,ref['rights'],11.5,BOLD,TEAL,limit=139,link=ref['terms'])
            self.text(39,502,'原图按比例缩小并压缩。点照片查看来源，点许可名查看条款。',11,BODY,DIM,limit=468)
            self.para(520,457,view['note'],459,13.5,21,INK,maxlines=4)
            if sept:self.text(985,552,'点右图，比较同一机位的秋景与夏景',11.5,BOLD,TEAL,'right',link='#weather')
            else:self.text(985,552,'视点、光线与拍摄时节有差异',10.8,BODY,DIM,'right')
            self.text(39,552,'NJU-3D    /    GULOU    06',10,MONO,DIM,link='#contents')
            self.text(512,552,f'{self.page:02d}',12,MONO,DIM,'center')

    def pairs_pages(self):
        names=['aerial','sprig','star','lintel','librarydoor','eight','observatory','steps','math','balcony']
        self.start('相同视点下的两次重建',GREEN,'changes')
        self.title('第五稿与第六稿','站回原来的地方','04',True)
        self.para(40,141,'同一个三维坐标，同一副镜头。',500,19,30,PAPER,SERIF)
        self.para(40,180,'把第六稿影片的摄影机放回第五稿，再各拍一次。两张图共用焦距、太阳方向和材料图集，照明随各自的场景重新求解。两版的树木和楼板位置不同，个别旧机位会遇上树叶或栏杆。',402,14.3,24,PALE,maxlines=6)
        self.para(40,343,'右边是塔顶卷头的三图复测。读数取两处卷纹中心的横向间隔，每一行都按该张原图的像素计。',401,14.3,24,PALE,maxlines=4)
        self.text(41,481,'照片与取边记录',12,BOLD,GOLD,link=WEB+'notes/survey-06.md')
        self.sources_row(40,509,'A10711 N04 VR59',True)
        if 'star' in self.plates:self.image(self.plates['star'][0],496,118,489,206.3,fit=2080)
        data=[('参考图','照片读数','第五稿','第六稿'),
              ('档案航拍','130','154.63','142.72'),('校方秋景','110','111.95','103.33'),
              ('校方全景','313.75','317.20','292.77')]
        for i,row in enumerate(data):
            y=360+i*34
            for j,col in enumerate(row):
                self.text([497,720,847,978][j],y,col,12.5,BODY if not i or not j else MONO,
                          GOLD if not i else PAPER,'right' if j else 'left')
            self.line(497,y+11,985,y+11,PINE)
        self.text(497,499,'档案图投影更接近读数，另两张图的绝对偏差增大。',12,BODY,PALE,limit=485)
        self.page_no(True)
        for name in names:
            if name not in self.pairs:continue
            (a,b),t=self.pairs[name]
            i=list(self.info).index(name)+1
            notes=self.info[name]
            self.start()
            self.pdf.bookmarkPage('pair-'+name)
            self.title('同机位复拍',notes['place'],f'{i:02d}')
            self.text(985,75,'F'+f"{t['frame']:04d}    /    {t['view'][-1]:.1f} mm",12.5,MONO,DIM,'right')
            for j,(label,pic) in enumerate(zip(['第五稿','第六稿'],(a,b))):
                x=39+481*j
                self.text(x,132,f'0{5+j}',11.5,MONO,RUST)
                self.text(x+34,132,label,12,BOLD,INK)
                self.image(pic,x,147,465,465*27/64,fit=1168)
            self.line(40,375,985,375,RULE)
            self.text(39,411,'看图',12,BOLD,RUST)
            self.para(132,411,notes['look'],608,15,25,INK,maxlines=4)
            self.sources_row(132,510,notes['refs'])
            self.text(984,510,'返回对照说明',11,BODY,TEAL,'right',link='#changes')
            self.page_no()

    def motion(self):
        self.start('跨过门槛',PAPER,'motion')
        self.title('摄影与声音','跨过门槛','05')
        trace=self.o.take/'rays.csv'
        check=read(self.o.take/'sweep.json')
        if sha(trace)!=check['measurements_sha256'] or check['poses_sha256']!=self.data['edition'] or check['failures']:
            raise ValueError('Unverified walk')
        r=next(k for k in self.shots if k['name']=='threshold')
        a=r['first'];b=r['stop']
        rows=table(trace)[a:b]
        path=self.data['cameras'][a:b]
        if len(path)!=len(rows) or any(int(v['frame'])!=a+i for i,v in enumerate(rows)):
            raise ValueError('Eye sample timing')
        self.text(984,75,f'{tc(a)}    /    {r["frames"]} frames',12,MONO,DIM,'right')
        self.para(40,133,'从草坪南侧出发。先上八级，走过平台，再上七级。进到门厅，脚步声的余响变长了。',356,15,25,INK,maxlines=4)
        self.para(40,237,'逐帧从摄影机向下寻找地面。台阶的高度突变，视线随步幅平缓上移。横轴是影片时间，纵轴是相对高度。',356,13.5,21,DIM,maxlines=4)
        if 'threshold' in self.plates:self.image(self.plates['threshold'][0],436,112,549,231.6,fit=2080)
        self.text(40,327,'29.5 s   /   30.90 m   /   55 footfalls',12.4,MONO,RUST)
        self.line(40,365,985,365,RULE)
        self.text(40,392,'相对标高',11,BOLD,DIM)
        for i,(word,color) in enumerate([('摄影机',RUST),('脚下地面',GREEN)]):
            x=40;y=431+i*22
            self.line(x,y-4,x+19,y-4,color,1.85)
            self.text(x+26,y,word,11,BODY,DIM)
        def point(i,z):
            return 178+791*i/(b-a-1),487-19.6*(z+2)
        for v in (-2,0,2):
            y=point(0,v)[1]
            self.text(163,y+3,f'{v} m',10,MONO,DIM,'right')
            self.line(178,y,969,y,RULE,.6)
        for s in (0,5,10,15,20,25,29.5):
            x=point(min(s*24,b-a-1),0)[0]
            self.text(x,516,f'{s} s',10,MONO,DIM,'center')
            self.line(x,496,x,500,DIM)
        self.path([point(i,p[2]-float(rows[i]['floor'])) for i,p in enumerate(path)],GREEN,1.5)
        self.path([point(i,p[2]) for i,p in enumerate(path)],RUST,1.5)
        self.page_no()
        self.start(base=GREEN)
        self.title('摄影与声音','擦肩而过','05',True)
        for i,(name,cap) in enumerate([('track','顺着中大路前行'),('return','从树荫里回头看')]):
            x=40+i*479
            if name in self.plates:self.image(self.plates[name][0],x,119,466,262.125,fit=1896)
            self.text(x,414,cap,16,SERIF,PAPER)
        self.para(40,447,'单车沿起伏的路面前行约 48 米，前后轮的接地点决定车架俯仰。21 个可动组件分别记录手、脚和车把的位置。铃声与自行车一起从树下经过。',451,13,21,PALE,maxlines=4)
        self.para(519,447,'右图另设反向机位，沿用相同的骑行轨迹。近摄模型补做头盔、肩带和手指，单独保留在可编辑的摄影棚文件中。',451,13,21,PALE,maxlines=4)
        self.page_no(True)
        self.start()
        self.title('摄影与声音','从银幕回到基石','05')
        for i,(name,note) in enumerate([('stalls','池座看向舞台'),('balcony','楼座看向另一张幻灯')]):
            x=39+481*i
            if name in self.plates:self.image(self.plates[name][0],x,119,465,465*27/64,fit=2080)
            self.text(x,341,note,12,BOLD,INK)
        self.line(39,364,985,364,RULE)
        if 'date' in self.plates:self.image(self.plates['date'][0],40,386,249,140.06,fit=1896)
        self.text(325,410,'一九一九',18,SERIF,INK)
        self.para(325,446,'一束光从楼座后方打到约 5.86 米宽的幕上。两张幻灯交替出现，下一镜落到北大楼的基石。摄影机把焦点从两米外慢慢移到距镜头约 1.72 米的凹刻数字。',630,14.5,22,INK,maxlines=3)
        self.text(326,520,'放映活动属于情景设计，投影设备的型号未经考证。',11.5,BODY,DIM)
        self.page_no()

    def contacts(self):
        cut=self.shots[:len(self.middle)]
        for off in range(0,max(1,len(cut)),4):
            self.start('五十二个镜头' if off==0 else '',DARK,'contacts')
            self.text(38,33,'06',12,MONO,GOLD)
            self.text(85,33,'镜头索引',11.5,BOLD,GOLD,link='#contents')
            self.text(512,33,'入点时码按分、秒、帧排列。每秒 24 帧，配图取自各镜头中段。',11,BODY,PALE,'center')
            self.text(986,33,f'{off+1:02d} – {min(off+4,len(cut)):02d}',12,MONO,PAPER,'right')
            for i,s in enumerate(cut[off:off+4]):
                x=38+(i%2)*483
                y=59+(i//2)*243
                post,record=self.middle[off+i]
                key='shot-'+s['name']
                self.pdf.bookmarkPage(key)
                self.image(post,x,y,465,465*27/64,fit=950)
                self.text(x,y+221,f'{off+i+1:02d}',12,MONO,GOLD)
                self.text(x+34,y+221,s['title'],13,BOLD,PAPER,limit=223)
                self.text(x+465,y+221,f"{tc(s['first'])}   /  {s['seconds']:5.2f} s",11.5,MONO,PALE,'right')
                if s['name'] in self.plates:self.link_box(x,y,465,224,'pic-'+s['name'])
            self.page_no(True)

    def seasons(self):
        if not self.summer and not self.dusk:return
        self.start('换一个季节，等一场雨',DARK,'weather')
        if self.summer:
            stage,light,autumn,image=self.summer
            self.title('北大楼南草坪','同一个视点，两种季节','+',True)
            mm=float(stage['pose'].split()[5])
            self.text(807,73,'返回实景对照',12,BOLD,GOLD,'right',link='#september')
            self.text(985,73,'W47    /    '+f'{mm:.1f} mm',12,MONO,GOLD,'right',link='#september')
            for i,(pic,label) in enumerate([(autumn,'秋日  /  影片场景'),(image,'夏末  /  草坪试拍')]):
                x=39+481*i
                self.image(pic,x,111,465,348.75,fit=1672)
                self.text(x,485,label,12,BOLD,GOLD)
            self.para(39,507,'把摄影机放在按 2017 年照片推算的位置。保留影片中的梧桐和树下横路，可以看到树干挡住了两侧的屋檐。',461,12.3,18.8,PALE,maxlines=2)
            self.para(520,507,'换上松枝、草叶和沿路的行人。树位、路宽与阳光角度按照片推估。八位行人是为说明尺度而设计的虚构人物。',464,12.3,18.8,PALE,maxlines=2)
            self.page_no(True)
        # Each photograph occupies its whole 16:9 gate, including pavements.
        captions=[
            ('门下的倒影','汉口路校门','gate','金字下方的一小段亮边照到柱身。雨后路面的细小起伏，把门柱和灯光拉成长短不一的倒影。'),
            ('隔着树看窗','图书馆西门','library','站在广场上看门廊。入口灯光从树干后面透出来，穿过玻璃，落在石板的接缝上。'),
            ('登阶','郑钢楼','steps','门边的灯照亮两侧方柱。从台阶下望去，暗处的踏面衬出浅色的外墙。'),
            ('暮云','大礼堂','hall','向西望去，天空还保留着最后一点暖色。屋顶比天空先暗下来，檐角和旧树在暮色里互相遮掩。'),
            ('旧馆','校史博物馆','museum','视线升到树冠上方，老图书馆门廊的光和远处楼房里的灯在同一幅画中相遇。'),
            ('最后一盏灯','北大楼','north','回到北园。塔顶的星、窗内的灯和入口连成一线。立面的藤叶在受光处泛出暗金色。')]
        for i,((file,r),(title,location,ref,body)) in enumerate(zip(self.dusk,captions)):
            if i or self.summer:self.start(base=DARK)
            if not i:
                self.pdf.bookmarkPage('dusk')
                self.pdf.addOutlineEntry('雨歇','dusk',level=1,closed=False)
            self.text(39,49,'雨  歇',18,SERIF,GOLD,link='#weather')
            self.text(124,48,'AFTER THE RAIN   /   '+f'{i+1:02d} of 06',11,MONO,PALE)
            self.text(985,48,'鼓楼校区   /   暮色试光',11,BOLD,PALE,'right',link='#contents')
            self.image(file,39,78,748,420.75,fit=2072)
            x=812
            self.text(x,100,location,12,BOLD,GOLD)
            self.text(x,148,title,24,SERIF,PAPER,limit=172)
            self.line(x,177,985,177,PINE)
            self.para(x,213,body,171,13.3,23,PALE,maxlines=8)
            mm,foc,stop=map(float,r['pose'].split()[5:8])
            self.text(x,395,f'{mm:.1f} mm   /   f {stop:.1f}',11.6,MONO,PAPER)
            self.text(x,417,f'Focus   {foc:.1f} m',11.6,MONO,PALE)
            self.line(x,452,985,452,PINE)
            self.sources_row(x,490,self.words[ref]['refs'],True,173)
            self.text(39,541,'灯位、亮灯的房间和雨后天气均为情境设计。建筑资料见右侧编号。',11.2,BODY,PALE)
            self.text(985,541,f'{self.page:02d}',12,MONO,PALE,'right',link='#contents')

    def credits(self):
        self.start('资料与边界',PAPER,'references')
        self.title('资料与边界','照片能告诉我们什么','07')
        left=[
            ('校方全景','VR 后面的数字按鼓楼场景清单从零编排。进入全景后，可按地点名称寻找对应场景。方位与取景年月会影响画面。','VR34 VR25 VR35 VR57 VR59'),
            ('档案馆的图纸与照片','档案文章中包含历史平面、立面、剖面及修缮资料。建模时区分旧影和现状记录，保留不同时期的构件差异。','A10631 A10711 A10671 A10651 A10691'),
            ('底图与建筑定位','底图用于确定楼群的关系。保护规划中的现状卡用于复核楼层和楼梯。规划方案与建成实景分别记录。','T17 JJC3 JJC4 Map22')]
        for i,(title,words,refs) in enumerate(left):
            y=135+i*136
            self.text(40,y,title,17,SERIF,INK)
            self.para(40,y+30,words,425,13,20,DIM,maxlines=3)
            self.sources_row(40,y+97,refs,limit=430)
        self.rect(505,116,480,403,GREEN)
        self.text(533,157,'从外轮廓到室内',19,SERIF,PAPER)
        self.para(533,201,'模型涵盖 131 个建筑编号。11 栋以独立建筑库链接，其余 120 栋按资料深度分级。有些只有轮廓和同类建筑的照片，门窗、背面和屋顶设备仍是估计。',418,14,23,PALE,maxlines=4)
        self.para(533,320,'可以走入的室内只是其中一部分。课程、放映、骑行与秋日光色属于影片设计。地形和高差用于还原步行体验，不能用于现场导航、施工或测量。',418,14,23,PALE,maxlines=4)
        self.line(534,427,954,427,'#59766A')
        for i,(text,ref) in enumerate([('资料索引','campus6/sources.csv'),('测绘记录','notes/survey-06.md'),
                                      ('摄影记录','notes/camera-06.md'),('建筑表','campus6/catalogue.csv')]):
            self.text(534+i*109,471,text,12,BOLD,GOLD,link=WEB+ref)
        self.page_no()
        self.start(base=GREEN)
        self.text(38,52,'NJU-3D     /     GULOU     VI',12,MONO,GOLD,link='#cover')
        self.text(39,146,'梧桐深处',42,SERIF,PAPER)
        self.text(40,187,'南京大学鼓楼校区三维重建',15,BODY,PALE)
        self.line(40,222,490,222,'#64877A')
        self.para(40,265,'全片采用真实三维摄影机与逐帧射线求交。五十二个镜头内的移动合计约 413 米，切换机位之间的距离未计入。',431,14,24,PAPER,maxlines=4)
        self.para(40,364,'音乐、风声、车铃与脚步均由程序合成。电影版和独立 Blender 工程使用各自的光照与调色，画面会有差异。',431,13.5,23,PALE,maxlines=4)
        self.text(40,484,'底图与衍生数据',11.5,BODY,PALE)
        self.text(40,510,'© OpenStreetMap contributors',11.2,BODY,PAPER,link=OSM)
        self.text(222,510,'ODbL 1.0',11.2,BODY,PAPER,link=LIC)
        self.text(40,549,'回到目录',12,BOLD,GOLD,link='#contents')
        if 'depart' in self.plates:self.image(self.plates['depart'][0],533,0,491,576,(.5,.5),fit=2080)

    def save(self):
        self.cover()
        self.contents()
        self.plan()
        self.print_pages()
        self.field_pages()
        if not self.photographs:self.pdf.bookmarkPage('field')
        self.pairs_pages()
        self.motion()
        self.contacts()
        self.seasons()
        self.credits()
        if not self.o.draft and self.coverage!=set(self.art):raise ValueError('Missing plate')
        self.pdf.showOutline()
        self.pdf.save()
        print(self.page,'pages',self.sections,len(self.plates),'plates',len(self.pairs),'matches',
              len(self.middle),'shots',self.o.output.stat().st_size,sha(self.o.output))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('take','plan','dailies','output'):parser.add_argument(name,type=Path)
    parser.add_argument('--album',nargs='+',type=Path,required=True)
    parser.add_argument('--pairs',type=Path)
    parser.add_argument('--originals',type=Path)
    parser.add_argument('--site',type=Path)
    parser.add_argument('--summer',nargs=2,type=Path,metavar=('LAYER','PLATE'))
    parser.add_argument('--dusk',type=Path)
    parser.add_argument('--north-fit',nargs=3,metavar=('FIT_JSON','LIGHT_TABLE','HEIGHT'),
                        help='use a checked north-lawn resection instead of the first approximation')
    parser.add_argument('--draft',action='store_true')
    parser.add_argument('--quality',type=int,default=91)
    parser.add_argument('--pocket',action='store_true',help='reduce photographs for a portable reading copy')
    options=parser.parse_args()
    if not 55<=options.quality<=97:raise ValueError('JPEG quality')
    Volume(options).save()
