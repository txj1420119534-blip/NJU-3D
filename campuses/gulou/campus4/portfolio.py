"""Study sheets from Cycles originals and decoded movie frames. No external photos."""
import argparse,json,sys
from pathlib import Path
from PIL import Image,ImageOps
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from compare4 import groups,read
from review import Sheet,INK,GREY,PAPER,CREDIT,RED

class Page(Sheet):
    def __init__(self,n,title,section,sub='',kind='CYCLES',private=False):
        super().__init__(n,title,section,sub,private)
        self.draw.rectangle((92,12,1857,85),fill=PAPER)
        self.txt(101,56,'NJU–3D      /      南京大学       +       鼓楼校区     /     04',23)
        self.txt(1850,56,('仅限本地研究     /     请勿转载' if private else kind)+'          %02d'%n,22,RED,'rm')

def save(dest,pages,title='NJU-3D    /    Gulou    /    04'):
    with dest.open('xb') as out:
        pages[0].save(out,format='PDF',save_all=True,append_images=pages[1:],quality=91,
                      resolution=144,title=title,author='NJU-3D')

def make(first,second,third,folder,media,dest):
    v=folder/'views'
    pages=[]
    def page(*a):
        p=Page(len(pages)+1,*a)
        pages.append(p.im)
        return p
    def pic(k):return v/(k+'.png')
    def still(n):return media/'story'/('frame-%04d.jpg'%n)
    p=page('秋雨初霁    /    鼓楼校区第四稿','汉口路门      —      中央庭院      —      北大楼',CREDIT)
    p.img(pic('tower'),70,226,1384,899)
    for i,(n,label,note) in enumerate([('38','秒连续镜头','穿门、越树梢、进楼、回望'),
                                       ('19','组四稿对照','同机位的七十六张实渲'),
                                       ('9.30','米相对高差','北大楼室外地坪至汉口路门')]):
        y=320+282*i
        p.txt(1504,y,n,78,RED,serif=True)
        p.txt(1504,y+90,label,32,INK,serif=True)
        p.txt(1504,y+152,note,22,GREY)
    p=page('入口   /   雨后的石材','汉口路门    ·    午后','照字灯和通道灯按夜景推断。石材及天空采用 Poly Haven 的 CC0 材质与环境光图。')
    p.img(pic('hankou'),70,220,1780,915)
    p=page('入夜   /   四盏照字灯','校门回望    ·    暮色试光','灯色和照度为布光试验，侧门灯位按对称布置。此画面是另一时刻的独立机位。')
    p.img(pic('lanterns'),70,220,1780,915)
    p=page('上升   /   汉口路到树梢','连续摄影机     ·     01',CREDIT,'EMBREE     /     CPU')
    p.img(folder/'course.png',68,222,528,923)
    for j,(i,text) in enumerate([(1,'汉口路'),(123,'林荫道'),(217,'校区南侧'),(346,'中央庭院')]):
        p.img(still(i),645+j%2*611,232+j//2*424,585,329,'%.1f s     '%((i-1)/24)+text)
    p.txt(645,1113,'轨迹长约 394 m，最高相机 Z 为 39.24 m。底图网格北向上。',24,RED)
    for title,items in [
        ('降落   /   中轴线',[(408,'庭院'),(480,'大草坪'),(539,'塔楼'),(601,'正门'),(646,'台阶'),(682,'门槛')]),
        ('仰望   /   门厅与回眸',[(691,'门扇'),(705,'楼梯'),(721,'格井'),(751,'匾额'),(819,'横廊'),(912,'回望')])]:
        p=page(title,'连续摄影机     ·     02' if title.startswith('降') else '连续摄影机     ·     03',
               '同一组 Blender 几何、三维轨迹与焦段。视频使用独立的 CPU 光追着色与合成声场，帧画面与 Cycles 存在差异。','EMBREE     /     CPU')
        for j,(n,text) in enumerate(items):
            p.img(still(n),70+j%3*601,240+j//3*428,575,324,'%.1f s     '%((n-1)/24)+text)
        p.txt(70,1108,'1920 × 1080      /      24 fps      /      912 帧      ·      飞越段含明显加速。',26,RED)
    p=page('从街道到台基   /   重估高程','规划大纲      ·      印刷页 9',
           '校方历史图纸与卫星地表结合。前院挡墙与踏级待测，局部高差仍有约 1.84 m 偏差。','FIELD NOTES')
    p.img(folder/'terrain.png',68,220,1784,928)
    for key,title,heading,note in [
        ('hankou','汉口路门','从路面纹理看反光，从门额看比例','相机跟随校门下移约 4.22 m，保留相对高度、横向位置和焦距。此组单列。'),
        ('across','庭院高差','东侧斜望北大楼','下调南侧路面和庭院草坪。远景为独立的城区体量示意，不能用于核对楼高。'),
        ('tower','塔楼','中央草坪尽端','同一机位、同一投影。保留塔楼主体与两翼，更新枝叶、近地植被、石材和窗玻璃。'),
        ('doorway','北大楼南门','看台阶两侧的抱鼓石与门内透景','参考影像重绘石作、朱漆木构和彩绘纹样，尚缺修缮后的门窗详图。')]:
        p=page(title,'03    /    04    ·    路线对读')
        p.twin(third/(key+'.png'),pic(key),['03　第三稿','04　第四稿'],heading,note)
    for j,(key,title,caption,paths,rec) in enumerate(groups(first,second,third,v)):
        w,h=rec['pixels']
        p=page(title,'四稿同机位     /     %02d     +     19'%(j+1),caption)
        for i,path in enumerate(paths):
            x=70+906*(i%2)
            y=219+453*(i//2)
            p.draw.rectangle((x,y,x+874,y+394),fill='#eeeae1')
            p.img(path,x,y,874,394)
            p.txt(x+4,y+418,'0%d　%s'%(i+1,('第一稿','第二稿','第三稿','第四稿')[i]),21,RED if i==3 else INK)
            if i==3:p.txt(x+874,y+418,'%d × %d     /     %d spp     ·     seed %d'%(w,h,rec['samples'],rec['seed']),20,GREY,'rm')
        if key in ('courts','lobby'):
            p.im.save(dest/(key+'.jpg'),quality=93,optimize=True)
    p=page('复核边界   /   下次回到现场','04     ·     NOTES',CREDIT,'FIELD NOTES')
    for i,(title,detail) in enumerate([
        ('地形与道路','校门、草坪中轴、前院挡墙与台基各测一条接续断面。规划图读数不能代替水准测量。'),
        ('建筑尺度','复核西大楼长边和辛壬楼的扩建年代。塔楼横脊在新照片中比模型宽约 33 像素。'),
        ('入口和室内','复核门厅净高、栏杆间距与走廊墙裙颜色，区分档案影像与现状。'),
        ('植物与光照','按同一季节记录树位、冠幅和树下照度。密植区和校外建筑仍为视觉推定。'),
        ('实景依据','南京大学基本建设处、档案馆、英文主页及 Wikimedia Commons。原图和视频只供本地研究。')]):
        y=282+i*174
        p.txt(72,y,'0%d     '%(i+1)+title,34,RED,serif=True)
        p.txt(72,y+67,detail,27)
    save(dest/'Gulou.pdf',pages)
    print('Pages',len(pages))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for arg in ('first','second','third','folder','media','dest'):ap.add_argument(arg,type=Path)
    make(**vars(ap.parse_args()))
