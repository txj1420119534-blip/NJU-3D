"""Render-only study book and measured same-camera comparisons. No external photos."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from review import Sheet, PAPER, INK, RED, GREY, CREDIT, viewer, save

MORE={'east_quad','west_quad','south_quad','residence','archive'}
MATCH=[
 ('west_hero','西大楼 · 东面','比较草坪上方的两端山墙、主脊高度与树冠遮挡。'),
 ('west_front','西大楼 · 东立面','正交视宽相同，南北墙长从第一稿的56.96 m 改为 51 m。'),
 ('west_reverse','西大楼 · 西立面','背侧地坪随主体比例修正，窗间花饰按档案细节重做。'),
 ('west_detail','西大楼 · 东门','比较花窗、砖雕、门牌、灌木与雨披。'),
 ('west_lobby','西大楼 · 楼梯','尺度改变后相机更接近门扇。横廊改成两侧分流。'),
 ('courts','中央庭院','东大楼从体量模型升级，联动树群与西大楼地坪。'),
 ('east_quad','东大楼 · 草坪向东','重建后建筑为三层加地下室，讲堂位于东侧凸部。'),
 ('archive','老图书馆 · 北面','校史馆的主屋面与两翼分开，后方保留图书馆体量。'),
 ('west_quad','西南楼 · 东面','观察中段向东的偏移、工字形两翼、主梯与屋檐。'),
 ('south_quad','东南楼 · 西面','采用西南楼旋转半周的假设，现状仍需独立图纸。'),
 ('residence','历史宿舍组团','两类进深和不同开间。西侧半地下层和操场之间有高差。'),
 ('track','运动场东沿','对照宿舍群与新地形，场地采用同一标高。'),
 ('library','图书馆片区','比较校史馆北门、屋顶和周边建筑。'),
 ('site','全校总览','北大楼地坪为零，南园向低处过渡。'),
 ('portal','北大楼 · 南门','更新门扇止口、铜件与格心下部。太阳角度也有变化。'),
 ('lobby','北大楼 · 门厅','新增柱饰、壁灯和暖色反射，位置和式样待核。'),
 ('gate','大礼堂 · 东门','查看勒脚、收边、落水管和上层窗框。'),
 ('stalls','大礼堂 · 池座','调低观众区照明，保留同一张自制投影画面。'),
 ('balcony','大礼堂 · 楼座','对照台唇、幕穗、顶灯格栅和照明分区。'),
]


def read(p):
    return json.loads(p.read_text())


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def write(path,data):
    with path.open('x') as f:
        json.dump(data,f,indent=2,ensure_ascii=False)
        f.write('\n')


class Page(Sheet):
    def __init__(self,n,title,kicker,sub='',private=False):
        super().__init__(n,title,kicker,sub,private)
        self.draw.rectangle((91,19,958,85),fill=PAPER)
        self.txt(101,56,'NJU–3D      /      南京大学      +      鼓楼校区      /      02',23)


def compare(folder,original,records):
    items=[]
    for k,cap,note in MATCH:
        before=(folder/'previous' if k in MORE else original/'views')/(k+'.png')
        after=folder/'views'/(k+'.png')
        old=read(before.with_suffix('.json'))
        record=records[k]
        for field in ('pose','pixels','samples','engine','seed'):
            if record[field]!=old[field]:
                raise ValueError(f'{k} {field} mismatch')
        with Image.open(before) as im:
            if list(im.size)!=record['pixels']:
                raise ValueError(k)
        record['baseline']=dict(sha256=digest(before),matched=True,additional=k in MORE)
        items.append((k,cap,note,'校区 01',before,after))
    return items


def verify(folder,original):
    data=read(folder/'campus.json')
    projects={p.name:dict(bytes=p.stat().st_size,sha256=digest(p)) for p in sorted(folder.glob('*.blend'))}
    if set(projects)!={'campus.blend',*(x[2:] for x in data['relative_libraries'])}:
        raise ValueError('Invalid project set')
    checks={k:read(folder/(k+'-qa.json')) for k in ('north','hall','west','quads')}
    em=read(folder/'east-museum-check.json')
    checks.update({k:em[k] for k in ('east','museum')})
    for k,c in checks.items():
        if 'sha256' in c and projects[k+'.blend']['sha256']!=c['sha256']:
            raise ValueError(k)
    links=data['linked']
    if sum(len(o['approach_local_xy_world_z']) for o in links.values())!=32 or sum(
            o['basement_clear_probes'] for o in links.values())!=189:
        raise ValueError('Incomplete site check')
    for k in ['east','west','museum','hall']:
        if links[k]['triangles']!=checks[k]['building']['triangles_instanced']:
            raise ValueError(('asset inventory',k))
    for k,item in checks['quads']['assets'].items():
        if links[k]['triangles']!=item['triangles']:
            raise ValueError(k)
    views={}
    for f in sorted((folder/'views').glob('*.png')):
        rec=read(f.with_suffix('.json'))
        with Image.open(f) as im:
            if list(im.size)!=rec['pixels'] or rec['camera']!=f.stem:
                raise ValueError(f)
            im.verify()
        views[f.stem]=dict(**rec,bytes=f.stat().st_size,sha256=digest(f))
    if len(views)!=42:
        raise ValueError(f'Expected 42 new renders, got {len(views)}')
    items=compare(folder,original,views)
    print('verified views',len(views),'matched',len(items),flush=True)
    return checks,dict(branch='dev/gulou/campus-02',parent='38481157072d18c82ade3bc85e601751388c2c85',
                       blender=data['blender'],attribution=data['attribution'],projects=projects,
                       views=views,matched=len(items)),items


def book(folder,items):
    pages=[]
    def page(title,section,sub=''):
        s=Page(len(pages)+1,title,section,sub)
        pages.append(s.im)
        return s
    def image(k):
        return folder/'views'/(k+'.png')
    def pair(title,section,a,b,labels,heading,note,footer=''):
        s=page(title,section,footer)
        s.twin(image(a),image(b),labels,heading,note)

    s=page('鼓楼校区   /   第二次重建研究','01     ·     南京大学     /     43.82 ha',CREDIT)
    s.img(image('courts'),70,225,1388,903)
    for j,(num,caption,line) in enumerate([
        ('11','重点建筑','六个外部库，按米制原位组合'),
        ('120','周边体量','位置按底图，高度与样式多为推定'),
        ('19','新旧同机位','变换、镜头、画幅与采样一致')]):
        y=340+j*279
        s.txt(1523,y,num,73,RED,serif=True)
        s.txt(1523,y+82,caption,32,INK,serif=True)
        s.txt(1523,y+144,line,19,GREY)
    s=page('从北大楼到南园','02     ·     地形假设',CREDIT)
    s.img(folder/'terrain.png',70,234,1060,900)
    s.img(image('site'),1148,226,695,610)
    s.txt(1162,883,'从标高出发，明确误差来源',31,RED,serif=True)
    for j,t in enumerate(['两种约 30 m 分辨率的地表模型独立归零。','建筑和树冠干扰仍大，暂不提供绝对高程。','32 个铺装落点和 189 个地下净空点已检查。','地形示意与单体布景分别使用，现场地面仍须联测。']):
        s.txt(1162,950+j*46,t,23)
    s=page('西大楼   /   四层记录与三层面积','03     ·     裴义理楼','图纸拟合使用 51 m 假定墙长。误差随比例尺变化，不能作为实地测绘误差。')
    s.img(image('west_front'),70,220,1158,725)
    s.txt(1280,315,'56.96 → 51.00 m',48,RED,serif=True)
    for j,txt in enumerate(['三层等面积的旧估计偏长。1933 年史料','记载四层。以模型屋顶作 42,804 次净空','采样，按阁楼计入比例反推墙长。','','折算中值           50.84 m','敏感性范围       50.24 – 51.47 m','影像估计           49.7 – 51.9 m','OSM 外接框      49.80 × 20.49 m']):
        s.txt(1284,426+56*j,txt,26)
    s.txt(70,1007,'按同一标尺复核屋脊',33,RED,serif=True)
    s.txt(70,1088,'东、西立面各取 1,001 点，轮廓平均绝对差约 0.12 m、0.14 m。两段屋脊交界仍有局部尖峰，最大约 3.36 m。',26)
    pair('西大楼   /   草坪与东门','04     ·     实景拟合机位','west_photo_east','west_photo_entry',
         ['东面三段屋面及前景树群','门套、秋藤、百叶与灌木'],
         '两张档案照片各选取十个控制点','按原图宽 1,080 px 计算，点位重投影均方根差约 6.64 px 和 2.08 px。门口拟合触及焦距和眼高上界，结果仅供比对。')
    pair('西大楼   /   穿过主入口','05     ·     入户路线','west_lobby','west_gallery',
         ['正面九级楼梯','两侧办公室与横廊'],
         '从门前进入，楼梯尽端向两侧分流','模型净宽约 1.61 m，净高约 2.55 m。门厅内饰、房间分隔与办公家具为推定，未完整制作楼上房间。')
    for a,b,title,section,heading,note in [
        ('east_hero','east_inside','东大楼   /   科学馆','06','49.430 × 24.355 m    ·    西向入口','以火灾后重建平面为准。东西进深含讲堂凸出部分，楼梯通至地下层，窗后房间与陈设有简化。'),
        ('museum_hero','museum_inside','校史博物馆   /   旧图书馆','07','53.035 × 21.390 m    ·    北向入口','北门、双侧楼梯及校训厅依据图纸和照片制作。展品与文字为示意，南侧书库改建部分仍归相邻图书馆。'),
        ('east_detail','museum_detail','两处石门套','08','檐下题字与窗棂','中文采用开源字体重新排印。石材风化、门狮及雕刻仍待近距离实景校准。'),
        ('sw_hero','se_above','西南楼与东南楼','09','约 48 × 80 m    ·    工字形平面','西南楼前庭与主梯合并表现，台阶画面高度占比偏大约 7.6 个百分点。东南楼采用旋转类比方案，缺少独立图纸。'),
        ('sw_attic','se_lecture','坡屋顶下的空间','10','桁架与教室','西南楼屋架按档案照片推定，教室家具用于尺度研究。东南楼教室仍需核对真实隔断、座位及层高。'),
        ('jia_above','jia_inside','甲乙楼','11','两层双单元    ·    31.56 × 11.96 m','按不含阁楼的 755 平方米面积及图纸长宽比推算主体，户门开度与室内陈设待核。'),
        ('bing_hero','bing_room','丙丁楼','12','南向入口与典型寝室','与甲乙楼采用同类开间，入口朝向和各年代使用状态待查。室内陈设取历史宿舍类型作为参考。'),
        ('wu_hero','wu_inside','戊己庚楼','13','半地下室与改造后的工作空间','底图与图纸比例推算的长边相差约 2.5 m。本轮保留 45 m 工作值，避免在未联测前穿过端头步道。'),
        ('xin_hero','xin_inside','辛壬楼','14','双单元    ·    45.00 × 12.48 m','采用同类楼房的分层与开间假设，西侧地面暂低 3.45 m。缺少独立测绘、内部改造记录和同角度现状照片。'),
        ('portal','lobby','北大楼   /   门内门外','15','保留贯通楼梯与横廊','增设门扇止口、柱面细木作和四盏壁灯。照明位置、灯罩和构件截面属于设计推定，门厅仍需现场取样。'),
        ('gate','stalls','大礼堂   /   山花与台口','16','入口排水、台唇收边、幕穗和分区照明','保持 666 把实例座椅和原投影内容。新增落水管、灯罩与舞台设备细节属于视觉推定。实际座位数量尚未核实。')]:
        pair(title,section+'     ·     室内外研究',a,b,['01      '+a,'02      '+b],heading,note)
    s=page('西大楼   /   雨后晨光','17     ·     视觉试验','30 mm    ·    f/2.35    ·    Cycles CPU    ·    12 spp    /    潮湿路面、落叶和日照均为摄影设定。此镜头不参与尺寸核验。')
    s.img(image('west_morning'),70,216,1780,932)
    for i in range(0,len(items),2):
        s=page('同机位对照   /   %02d'%(1+i//2),'左     01 版          /          右     02 版',CREDIT)
        for row,(k,cap,note,version,before,after) in enumerate(items[i:i+2]):
            y=222+row*464
            s.img(before,70,y,630,392)
            s.img(after,718,y,630,392)
            s.txt(1393,y+77,cap,28,RED,serif=True)
            for n,j in enumerate(range(0,len(note),16)):
                s.txt(1393,y+163+n*45,note[j:j+16],23)
            rec=read(after.with_suffix('.json'))
            s.txt(1393,y+333,'%d × %d     /     %d spp'%(*rec['pixels'],rec['samples']),20,GREY)
        if i+1==len(items):
            s.img(image('closed'),70,686,630,392)
            s.img(image('balcony'),718,686,630,392)
            s.txt(1393,776,'补充镜头',28,RED,serif=True)
            s.txt(1393,860,'北大楼关门及大礼堂楼座',23)
            s.txt(1393,914,'本行仅展示 02 版',23)
    return pages


def publish(folder,original,dest):
    checks,manifest,items=verify(folder,original)
    dest.mkdir(exist_ok=True,parents=True)
    write(dest/'checks.json',checks)
    write(dest/'manifest.json',manifest)
    viewer(dest/'compare.html',items)
    path=dest/'compare.html'
    page=path.read_text().replace('西大楼为本轮两次试拍。','校区 01 与 02 同机位。地图数据 © OpenStreetMap contributors · openstreetmap.org/copyright · ODbL 1.0。')
    page=page.replace('历史版本或试稿','校区第一版').replace("key==='portal'?96:102.4","key==='site'?74:102.4")
    path.write_text(page)
    save(dest/'Gulou.pdf',book(folder,items))
    for k in ('west_morning','courts','west_hero','west_detail','museum_inside','east_hero','sw_hero','lobby','stalls','site','wu_inside'):
        with Image.open(folder/'views'/(k+'.png')) as im:
            with (dest/(k+'.jpg')).open('xb') as f:
                im.convert('RGB').save(f,format='JPEG',quality=92,optimize=True)
    for name in ('campus.json','atlas.html','profiles.json','terrain.png','views/west-registration.json'):
        with (dest/Path(name).name).open('xb') as f:
            f.write((folder/name).read_bytes())


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('folder','original','dest'):
        ap.add_argument(key,type=Path)
    args=ap.parse_args()
    publish(args.folder,args.original,args.dest)
