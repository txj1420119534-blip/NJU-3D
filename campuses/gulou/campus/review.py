"""Publish render-only sheets. Pass a separate private directory for photographs."""
import argparse
from functools import lru_cache
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

W,H=1920,1260
PAPER,INK,RED,RULE,GREY='#f8f5ed','#183532','#9c412b','#c3c6b9','#566860'
CREDIT='地图数据 © OpenStreetMap contributors   ·   openstreetmap.org/copyright   ·   ODbL 1.0'
PAIRS=[
    ('autumn','草坪西南角','保留第三稿塔楼和翼角，调整一、二层窗后遮挡，打开南门。远景看两版轮廓应接近。'),
    ('portal','南门与石阶','移开入口前的景观灯柱。门扇绕各自铰链开启约 85°，透过门洞可见门厅地面和远侧墙体。'),
    ('lobby','从横廊望向南门','门厅接回同一栋建筑，窗外可见实建的石柱、草坪与林带。楼梯位置仍由平面推排。'),
    ('stairs','东侧木梯与平台','保留折梯尺寸，重做外墙一侧的窗洞和采光。墙裙、木作、吊灯均为推定陈设。'),
    ('east','东门正面','保留屋顶和山花相对位置。查看门扇五金、山花纹样、墙脚明暗和前景树冠。'),
    ('gate','入口山花与门环','对照砖面风化、石纹、山花盘长和檐口。题字与纹样均以简化曲线重画。'),
    ('tiles','瓦垄与侧屋面','观察主屋面、檐头和三座小山墙相接处。细小瓦饰在远景仍会丢失。'),
    ('stalls','从池座看台口','参考活动照片调暗台口，增加侧灯、机柜及可收起的银幕。投影内容选用项目自制北大楼夜景。'),
    ('balcony','楼座与观众席','调整过道、木饰面与帷幕。666 个座椅实例用于检验尺度，现场座位数待核。'),
]


@lru_cache(None)
def font(size,serif):
    face='Serif' if serif else 'Sans'
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/Noto'+face+'CJK-Regular.ttc',size,index=2)


class Sheet:
    def __init__(self,num,title,kicker,sub='',private=False):
        self.im=Image.new('RGB',(W,H),PAPER)
        self.draw=ImageDraw.Draw(self.im)
        self.draw.rectangle((70,45,82,69),fill=RED)
        self.txt(101,56,'NJU–3D     /     鼓楼校区     +     GULOU     /     01',23)
        self.txt(W-70,56,('本地参照   /   请勿公开分发' if private else 'BLENDER    /    CYCLES')+'          %02d'%num,22,RED,'rm')
        for y in (98,H-90):
            self.draw.line((70,y,W-70,y),fill=RULE,width=2)
        self.txt(67,165,title,54,serif=True)
        self.txt(W-70,174,kicker,23,RED,'rm')
        self.txt(70,H-48,sub or '建筑研究     /     比例、材质与室内陈设待现场核定',20,GREY)

    def txt(self,x,y,t,size=25,color=INK,anchor='lm',serif=False):
        bounds=self.draw.textbbox((x,y),t,font=font(size,serif),anchor=anchor)
        if bounds[0]<0 or bounds[2]>W:
            raise ValueError('Caption too long '+t)
        self.draw.text((x,y),t,font=font(size,serif),fill=color,anchor=anchor)

    def img(self,path,x,y,w,h,label=None):
        with Image.open(path) as raw:
            image=ImageOps.exif_transpose(raw).convert('RGBA')
        image=ImageOps.contain(image,(w,h),Image.Resampling.LANCZOS)
        self.im.paste(image,(x+(w-image.width)//2,y+(h-image.height)//2),image)
        if label:
            self.txt(x,y+h+34,label,22,GREY)

    def twin(self,left,right,labels,heading,note):
        for j,p in enumerate((left,right)):
            self.img(p,70+j*906,239,874,580,labels[j])
        self.txt(70,977,heading,36,RED,serif=True)
        self.txt(70,1066,note,26)


def save(dest,pages):
    with dest.open('xb') as out:
        pages[0].save(out,format='PDF',save_all=True,append_images=pages[1:],quality=91,
                      resolution=144,title='NJU-3D   /   Gulou   /   01',author='NJU-3D')


def public(new,old,study,court):
    pages=[]
    def sheet(title,kicker,sub=''):
        s=Sheet(len(pages)+1,title,kicker,sub)
        pages.append(s.im)
        return s
    def view(k):
        return new/'views'/(k+'.png')

    stats=json.loads((new/'campus.json').read_text())
    s=sheet('鼓楼校区','总装研究     /     斜轴测图',CREDIT)
    s.img(view('site'),40,221,1056,916)
    s.txt(1165,309,'%.2f  公顷'%(stats['area_m2']/1e4),53,RED,serif=True)
    for i,(cap,line) in enumerate([
        ('03    重点单体','北大楼、大礼堂、西大楼'),
        ('%d    概化建筑'%stats['buildings_in_context'],'按地图轮廓建立体量及示意立面'),
        ('%.2f km    道路与步道'%(stats['road_m']/1000),'按裁切线段计长，另有一处步行广场'),
        ('%s    株树木实例'%format(stats['trees'],','),'位置、树高、树种和秋色按场景推定')]):
        s.txt(1168,490+i*149,cap,34,serif=True)
        s.txt(1168,549+i*149,line,24,GREY)
    s.txt(1168,1100,'随附离线总图，可按楼名和编号检索。',24,RED)
    s=sheet('从东南看中央庭院','金陵大学旧址     /     三栋单体共用米制坐标',CREDIT)
    s.img(view('courts'),70,230,1385,865)
    for j,(name,line,detail) in enumerate([
            ('北大楼','正对中央草坪','南门连接一、二层'),
            ('西大楼','画面左侧，入口朝东','东高西低，尺度待核'),
            ('大礼堂','画面左下，入口朝东','东阶通向池座与楼座'),
            ('东大楼','画面右侧','依立面修正中脊轮廓')]):
        y=301+j*219
        s.txt(1510,y,name,34,RED,serif=True)
        s.txt(1510,y+61,line,23)
        s.txt(1510,y+106,detail,21,GREY)
    s=sheet('从操场到南园','校区分区     /     远景体量',CREDIT)
    s.img(view('track'),70,233,1142,714,'运动区   /   跑道、足球场与球场')
    s.img(view('library'),1242,233,608,380,'旧图书馆片区   /   校史博物馆一带')
    s.img(view('south'),1242,715,608,380,'南园   /   宿舍与教学楼')
    s.txt(70,1070,'标志性屋脊按资料调整，其余楼层、屋面设备和窗格多为推排。',26,RED)
    for title,kicker,hero,caption,other,heading,note in [
        ('北大楼  ·  穿过南门','01    /    NORTH BUILDING','passage','从门下向内看',
         [('threshold','从石阶外看南门'),('end_stairs','东端辅助折梯')],
         '室外地面   ±0.000 m      一层   +1.065 m      二层   +4.565 m',
         '门洞、门槛和大厅在同一建筑内。沿两层横廊分别抽测 55.80 米通视线。塔身上部仍为外壳。'),
        ('北大楼  ·  横廊与北间','01    /    NORTH BUILDING','lobby','从横廊穿过门厅看向室外草坪',
         [('seminar','北间示意教室'),('stairs','主楼梯侧面')],
         '四组楼梯合计 80 级，踏面中心最小抽检净高 2.432 米',
         '按旧平面布置两翼隔墙。室内门洞、折梯走向和桌椅均需实地复核。'),
        ('大礼堂  ·  从东门到舞台','02    /    DAY CHAPEL','balcony','从楼座看池座与西侧台口',
         [('gate','青砖、山花与入户格扇'),('stalls','投影开启，临时活动布置')],
         '东侧入口 6 级，两侧通往楼座的折梯各 24 级',
         '保留舞台范围，补入讲座场景。可隐藏 06 Lecture screen 集合，检查帷幕和台口。'),
        ('西大楼  ·  入口与庭院','03    /    WEST BUILDING','west_hero','自东侧看三段屋脊与青砖立面',
         [('west_detail','东门、雨披与局部门厅'),('west_lobby','从门厅望向九级石阶')],
         '按档案平面和建筑面积反推，主楼长 56.96 米、深 20.28 米',
         '地图轮廓南北长约 49.80 米，差约 7.16 米。缺少实测长边和阁楼计容信息，保留两套尺寸。'),
        ('西大楼  ·  坡地与屋面','03    /    WEST BUILDING','west_corner','檐头、秋藤与侧面的高差',
         [('west_above','高视角检查三段屋面'),('west_reverse','西立面正投影，隐藏庭院')],
         '东西地面推定高差 1.59 米',
         '连续前坡接入后侧突出部。西面下层和侧窗参考图纸，地坪转折、后侧材质和室内布置仍待核对。')]:
        s=sheet(title,kicker)
        s.img(view(hero),70,225,1160,725,caption)
        for j,(k,cap) in enumerate(other):
            s.img(view(k),1263,225+406*j,587,367,cap)
        s.txt(70,1057,heading,29,RED,serif=True)
        s.txt(70,1123,note,23)
    pages.append(ImageOps.pad(Image.open(new/'north-plans.png').convert('RGB'),(W,H),color=PAPER))
    for i in range(0,len(PAIRS),2):
        keys=PAIRS[i:i+2]
        if i==8:
            keys=keys+[('west_front','西大楼正投影','本轮首版与轮廓修正版。缩短脊饰端头的水平出挑，降低两侧屋脊，保留地面与墙宽。')]
        s=sheet('同机位复拍   /   %02d'%int(1+i/2),'左列    旧版或试稿          /          右列    本轮交付版')
        for row,(k,cap,note) in enumerate(keys):
            if k in ('autumn','portal'):
                prev,version=study,'北大楼外观第三稿'
            elif k in ('lobby','stairs'):
                prev,version=court,'北大楼独立门厅'
            elif k=='west_front':
                prev,version=old,'西大楼本轮试稿'
            else:
                prev,version=court,'大礼堂首稿'
            before=prev/(k+'.png')
            if Image.open(view(k)).size!=Image.open(before).size:
                raise ValueError(f'{k}: mismatched pixels')
            meta=json.loads(view(k).with_suffix('.json').read_text())
            y=215+row*478
            s.img(before,70,y,616,382)
            s.img(view(k),708,y,616,382)
            s.txt(1363,y+38,cap,31,RED,serif=True)
            s.txt(1363,y+103,version,23)
            s.txt(1363,y+154,'%d × %d px   /   %d spp'%(*meta['pixels'],meta['samples']),21,GREY)
            for n,j in enumerate(range(0,len(note),19)):
                s.txt(1363,y+224+42*n,note[j:j+19],23)
            if row==0:
                s.draw.line((70,641,W-70,641),fill=RULE,width=2)
    save(new/'Gulou.pdf',pages)


def private(new,root,dest):
    """Local supplied sources only. No archive photographs in the public book."""
    pages=[]
    def pair(name,kicker,file,k,lbl,what,note,credit='南京大学档案馆   /   筑言 · 鼓楼   /   建城青年     ·     相机位置与焦距未经完整标定'):
        s=Sheet(len(pages)+1,name,kicker,credit,True)
        s.twin(root/file,new/'views'/(k+'.png'),[lbl,'本轮实渲     /     '+k],what,note)
        pages.append(s.im)
    pair('草坪西南角','北大楼    /    西南立面','third/g0.jpg','autumn','2013 年 10 月 1 日    /    _初音没有来_',
         '沿用上一稿照片控制点估算的相机','位置与焦距通过手工点拟合。比较塔身、两翼屋脊、树带和南门开口。季节、光照与树位存在差异。',
         'Wikimedia Commons    /    2013年10月1日——南京大学北大楼 - panoramio.jpg    /    _初音没有来_    /    CC BY-SA 3.0    /    creativecommons.org/licenses/by-sa/3.0/')
    for f in ('door','plan'):
        pages.append(ImageOps.pad(Image.open(root/f'campus/north/north-{f}-private.png').convert('RGB'),(W,H),color=PAPER))
    pair('东门外的草坪','大礼堂    /    正面','campus/hall/h33.jpg','east','Tevatron~commonswiki    /    Wikimedia Commons',
         '中门开启，保留两侧门扇','比较山花与主脊关系及屋檐上下的色温。照片日照较强，模型的砖墙明度仍有差异。',
         'Wikimedia Commons    /    File:Nju.auditoria.jpg    /    Tevatron~commonswiki    /    Public domain')
    pair('檐下的砖石','大礼堂    /    近景','court/h07.png','gate','档案馆    /    山花近景','比较山花和檐口收边','二稿调整盘长纹和勒脚。照片为仰拍，模型视角稍偏向中轴，刻纹与题字仍为近似。')
    pair('东北侧屋面','大礼堂    /    高视角','court/h06.png','tiles','档案馆    /    东北望向主屋面','小山墙、瓦垄与屋脊','模型庭院树木和周边建筑未按本照片逐一复原。重点查看坡面交接与边沿。')
    pair('池座中轴','大礼堂    /    台口','court/h13.png','stalls','南京大学公众号    /    2021 年 7 月活动，档案馆转载','对照帷幕、吊顶、投影和观众席','摄影视角与舞台布置随活动而变。未复制人物、横幅或讲座内容，座席按现有模型尺度试排。')
    for k,file,title,heading,note in [
        ('west_hero','00','东侧全景','三段脊线与中央入口','资料照片中树冠较高，正面被大面积遮住。当前树高、密度、窗后遮挡和秋藤落叶量待进一步核对。'),
        ('west_detail','10','东门石作与雨披','比较门框、雨披与两侧常绿灌木','缺少可靠门洞测量值。「數學系」为字形示意，其他铭牌未转录。'),
        ('west_above','11','南北向主屋面','中段加高，向西延伸','两图拍摄方向不同，比较平面大势与起脊高差。单体中的门前道路和树位按构图设置。')]:
        pair(title,'西大楼    /    首轮细化','campus/west/a'+file+'.png',k,'档案馆    /    西大楼',heading,note)
    for k,title in [('west_front','东立面'),('west_reverse','西立面')]:
        pair(title+'与屋顶拟合','西大楼    /    正投影','campus/profiles-2/'+k+'-private.png',k,
             '档案立面    /    红线为模型投影上边界','按两端墙距等比配准，未做横向拉伸','图纸按推定墙长 56.96 米换算。红线对比可复核轮廓比例，无法独立验证建筑的实际长度。')
    pair('中央庭院','鼓楼校区    /    东大楼与北大楼','campus/r10671_00.png','courts','档案馆    /    东大楼专题航拍',
         '按图核对中央庭院围合关系','两图视点不同。校区总装使用独立的公共铺地和树群，东大楼与后方宿舍仍为概化层。',
         '南京大学档案馆    /    筑言 · 鼓楼   10671      ·      '+CREDIT)
    save(dest,pages)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('new',type=Path)
    parser.add_argument('trial_west',type=Path)
    parser.add_argument('study',type=Path)
    parser.add_argument('court',type=Path)
    parser.add_argument('--photos',type=Path)
    parser.add_argument('--private-output',type=Path)
    a=parser.parse_args()
    if a.photos:
        if not a.private_output or not a.private_output.resolve().is_relative_to(a.photos.resolve()):
            parser.error('Keep the photo comparison inside the private reference directory')
        private(a.new,a.photos,a.private_output)
    else:
        public(a.new,a.trial_west,a.study,a.court)
