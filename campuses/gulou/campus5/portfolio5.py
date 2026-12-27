"""A public review set, using only the project's own renders and mapped route."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from compare5 import groups
from review import Sheet,INK,RED,GREY,CREDIT,PAPER
from PIL import Image

class Page(Sheet):
    def __init__(self,n,title,section,sub='',kind='CYCLES',private=False):
        super().__init__(n,title,section,sub,private)
        self.draw.rectangle((92,12,1857,85),fill=PAPER)
        self.txt(101,56,'NJU–3D     /     南京大学      +      鼓楼校区     /     05',23)
        self.txt(1850,56,('个人研究     /     请勿转载' if private else kind)+'          %02d'%n,22,RED,'rm')

def save(dest,pages,title='NJU-3D   /   Gulou   /   05'):
    with dest.open('xb') as out:
        pages[0].save(out,format='PDF',save_all=True,append_images=pages[1:],quality=90,
                      resolution=144,title=title,author='NJU-3D')

def plates(first,second,third,fourth,fifth,dest):
    p=Page(5,'从庭院到门厅','第一稿至第五稿      /      固定镜头',CREDIT)
    for i,name in enumerate(('一','二','三','四','五')):
        p.txt(70+358*i,248,'0%d    /    第%s稿'%(i+1,name),27,RED,serif=True)
    for n,(_,name,_,files,_) in enumerate(list(groups(first,second,third,fourth,fifth))[:3]):
        for i,file in enumerate(files):
            p.img(file,70+358*i,290+276*n,346,236)
        p.txt(70,542+276*n,name,21,GREY)
    with (dest/'editions.jpg').open('xb') as f:
        p.im.save(f,format='JPEG',quality=91,subsampling=0,optimize=True)
    p=Page(5,'汉口路门    /    草坪    /    石阶','第四稿与第五稿      /      固定镜头',CREDIT)
    for j,(version,folder) in enumerate((('04     第四稿',fourth),('05     第五稿',fifth))):
        p.txt(70,239+467*j,version,28,RED,serif=True)
        for i,(key,title) in enumerate((('hankou','汉口路门'),('tower','中央庭院与北大楼'),('doorway','北大楼南门'))):
            p.img(folder/(key+'.png'),70+600*i,285+467*j,580,345,title)
    with (dest/'terrace.jpg').open('xb') as f:
        p.im.save(f,format='JPEG',quality=91,subsampling=0,optimize=True)


def make(first,second,third,fourth,folder,media,dest):
    v=folder/'views'
    pages=[]
    def page(*args):
        p=Page(len(pages)+1,*args)
        pages.append(p.im)
        return p
    def pic(k):return v/(k+'.png')
    def film(i):return media/'story'/('frame-%04d.jpg'%i)
    p=page('梧桐深处     /     鼓楼校区第五稿','汉口路门      —      中央庭院      —      北大楼',CREDIT)
    p.img(pic('tower'),70,215,1375,930)
    for j,(major,desc,detail) in enumerate([('06′11″','步行长镜头','沿两次转弯、两段台阶入楼'),
            ('19','组同机位对照','五次重建 · 九十五张画面'),('11','栋建筑','六个独立的建筑库')]):
        y=323+282*j
        p.txt(1500,y,major,75,RED,serif=True)
        p.txt(1500,y+90,desc,32,INK,serif=True)
        p.txt(1500,y+147,detail,22,GREY)
    p=page('步行    /    在林带里转两次弯','连续摄影机     ·     01',CREDIT,'EMBREE    /    CPU')
    p.img(folder/'course.png',68,222,528,923)
    for j,(i,name) in enumerate([(1,'汉口路'),(1040,'校门内'),(3841,'林荫路'),(6326,'回头看大礼堂')]):
        p.img(film(i),645+j%2*611,232+j//2*424,585,329,'%05d    '%i+name)
    p.txt(645,1118,'相机路径长 433.62 米。图上方为网格北。',24,RED)
    for title,items in [('入院    /    从东侧看向中轴',[(6982,'庭院南缘'),(7211,'东大楼方向'),(7541,'塔身与爬山虎'),(8024,'庭院石阶')]),
                        ('入楼    /    从天光到格井',[(8330,'门坪'),(8464,'穿过门槛'),(8571,'彩绘格井'),(8905,'回望庭院')])]:
        p=page(title,'连续摄影机     ·     %02d'%len(pages),'视频逐帧追踪三维场景，画面经过时域重建。脚步、风声与鸟鸣由程序合成。','EMBREE    /    CPU')
        for j,(i,name) in enumerate(items):
            p.img(film(i),70+j%2*907,217+j//2*470,871,411,'%05d     '%i+name)
    for key,title,note in [
        ('hankou','校门    /    正午以后','石铺地与石墙使用 Poly Haven 的 CC0 贴图。参考照片中可见的人流和交通设施仍待补全。'),
        ('lanterns','校门    /    暮色试光','同一座校门的独立布光试验。校名亮度、灯具位置和灯色为推定。'),
        ('across','庭院    /    东南角','对照东西大楼之间的地面高差、草坪北端的石墙和北大楼门坪。'),
        ('grass','北大楼    /    主楼与草坪','保留此前的紧构图。全塔构图另见封面。'),
        ('doorway','北大楼    /    站在抱鼓石前','相机从总装里看向室内。天花和台阶比例需要现场补测。')]:
        p=page(title,'总装     /     05',note)
        p.img(pic(key),70,218,1780,919)
    for k,title,note,files,rec in groups(first,second,third,fourth,v):
        p=page(title,'固定机位     /     01 — 05',CREDIT if k in ('courts','library','site','track','residence') else '对照图相机矩阵、镜头、分辨率、采样和随机种子不变。光照与布景随版本变化。')
        for j,img in enumerate(files[:4]):
            p.img(img,70+j%2*427,231+j//2*371,412,295,'%02d     /     第%s稿'%(j+1,'一二三四'[j]))
        p.img(files[4],954,225,896,668)
        p.txt(954,938,'05    /    第五稿',26,RED,serif=True)
        p.txt(1849,938,'%d × %d    ·    %d spp'%(*rec['pixels'],rec['samples']),21,GREY,'rm')
        p.draw.line((70,1000,1850,1000),fill='#c3c6b9',width=2)
        p.txt(70,1081,note,25)
    for key,sub in [('museum_hero','正立面'),('museum_detail','门牌与格扇')]:
        p=page('校史博物馆    /    '+sub,'同机位补光试验','两幅图使用不同的采样和曝光，独立于五稿固定参数对照。')
        p.twin(pic(key),folder/'stone-check'/(key+'.png'),('05   /   秋季侧光','05   /   反光板试验'),
               '为背光的北立面单独补光','增加柔光面光源，提亮檐口、石作和红窗。此机位用于检查造型，日照方位和现场照度尚待验证。')
    for title,k1,k2,heading,note in [
        ('东大楼','east_detail','east_inside','石门罩、柱面与走廊开口','门扇把手、压边和门框细化。内部格局按现有原型推定。'),
        ('校史博物馆','museum_detail','museum_inside','门牌石作与展廊柱面','平面可辅助判断侧翼和中厅深度。室内陈列与展柜布置仅为示意。'),
        ('西南楼','sw_hero','sw_attic','从门套到木构','门槛与滴水收边用于近看。屋架截面仍待图纸或实测验证。'),
        ('东南楼','se_above','se_lecture','两翼与庭院','外廊柱面与入口台阶补充材质变化。教室家具和座位排布属于推演。'),
        ('甲乙楼','jia_above','jia_inside','坡顶和内廊','沿窗台增加承托和线脚。历史宿舍的平面关系暂未按现状测量。'),
        ('丙丁楼','bing_hero','bing_room','砖墙与开间','对照首层入口、墙脚与窗台高度。室内尺度以后续实测为准。'),
        ('戊己楼','wu_hero','wu_inside','屋檐与木作','窗台承托和门口收边采用可单独撤回的附加网格。'),
        ('辛壬楼','xin_hero','xin_inside','历史平面与现状分开核查','现有模型保留较长的轮廓，年代与改扩建范围需要继续确认。')]:
        p=page(title,'单体     /     05')
        p.twin(pic(k1),pic(k2),('外部   /   '+k1,'室内   /   '+k2),heading,note)
    save(dest,pages)
    print('Pages',len(pages),flush=True)

if __name__=='__main__':make(*(Path(x)for x in sys.argv[1:]))
