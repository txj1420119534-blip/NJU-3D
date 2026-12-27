"""Public screening book. Only reconstruction renders and original diagrams go here."""
import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from compare import groups,read
from review import Sheet, PAPER, INK, RED, GREY, CREDIT

def save(dest,pages):
    with dest.open('xb') as out:
        pages[0].save(out,format='PDF',save_all=True,append_images=pages[1:],quality=92,
                      resolution=144,title='NJU-3D   /   Gulou   /   03',author='NJU-3D')

class Page(Sheet):
    def __init__(self,n,title,kicker,sub='',private=False):
        super().__init__(n,title,kicker,sub,private)
        self.draw.rectangle((94,18,980,84),fill=PAPER)
        if not private and ('摄影机' in kicker or '航拍' in kicker):
            self.draw.rectangle((1440,18,1780,82),fill=PAPER)
            self.txt(1690,56,'EMBREE    /    CPU',22,RED,'rm')
        self.txt(101,56,'NJU–3D     /     南京大学      +      鼓楼校区     /     03',23)


def make(folder,old,media,dest):
    pages=[]
    v=folder/'views'
    def page(title,kicker,foot=''):
        s=Page(len(pages)+1,title,kicker,foot)
        pages.append(s.im)
        return s
    def pic(key):return v/(key+'.png')
    def strip(title,section,k1,k2,left,right,head,note):
        for k in (k1,k2):
            if not pic(k).is_file():raise FileNotFoundError(pic(k))
        p=page(title,section)
        p.twin(pic(k1),pic(k2),[left,right],head,note)
    def still(n):return media/'story'/('frame-%04d.jpg'%n)
    p=page('鼓楼校区   /   第三轮重建','十一栋建筑     ·     11    /    131',CREDIT)
    p.img(pic('courts'),70,227,1396,883)
    for i,(main,word,sub) in enumerate([('43.82','公顷','校区底图与相对地形'),('19','组三稿对照','逐组比对相机、分辨率和采样'),
                                        ('38','秒连续镜头','汉口路门至北大楼门厅')]):
        y=328+i*278
        p.txt(1537,y,main,72,RED,serif=True)
        p.txt(1537,y+84,word,32,INK,serif=True)
        p.txt(1537,y+146,sub,20,GREY)
    p=page('汉口路   /   从校外望去','01     ·     校门','根据 2011、2012 年两张实景重建，文字重排。门楣尺寸、铺装与周边树位含推定。')
    p.img(pic('hankou'),70,220,1780,920)
    p=page('雨后   /   汉口路门前','光照试验     ·     暖色斜光','仅本机位重设石材和路面湿度，增加几何落叶，使用 25 mm 镜头。现场时刻和雨后反光未经标定。')
    p.img(pic('hankou_after'),70,220,1780,920)
    p=page('一路向北   /   从街道到林冠','02     ·     航拍与推轨',CREDIT)
    p.img(folder/'course.png',69,229,525,902)
    for j,(i,cap) in enumerate([(1,'00″　汉口路'),(123,'05″　林荫路'),(217,'09″　越过树梢'),(346,'14″　望向庭院')]):
        x=650+j%2*610
        y=230+j//2*425
        p.img(still(i),x,y,585,329,cap)
    p.txt(650,1114,'全程约 395 米，最高相机 Z 为 44 米。箭头向上为网格北。',25,RED)
    p=page('从大草坪走入门厅','03     ·     同一台摄影机','视频预演以实际 Blender 网格和相机逐帧追踪，另用简化光照、材质与合成环境声。图册中的建筑大图为 Cycles 渲染。')
    for j,(i,cap) in enumerate([(480,'20″     草坪'),(601,'25″     靠近南门'),(646,'27″     跨越台阶'),
                              (682,'28″     门槛'),(751,'31″     楼梯间'),(912,'38″     转身回望')]):
        p.img(still(i),70+j%3*601,240+j//3*421,575,325,cap)
    p.txt(70,1100,'912 帧     /     24 fps     /     1280 × 720      ·      相机轨迹覆盖横廊和南门，未作全楼通行测试。',25,RED)
    for fname,title,section,foot in [
        ('terrain.png','北高南低   /   两稿相对地形','04     ·     地表','模型地坪按原型约束，大范围趋势仅采用 SRTM。多源对读差异不代表实地误差。'),
        ('west-bays.png','西大楼   /   由窗轴复核开间','05     ·     档案照片 2801','相对排布可用独立照片拟合，墙长仍按 51 m 计算。没有现场量尺。')]:
        p=page(title,section,foot)
        p.img(folder/fname,70,216,1780,940)
    p=page('北大楼   /   从中轴望向钟楼','近景     ·     草坪与秋藤','近侧树种和灌木疏密按秋季设定。塔楼采用大楼独立研究模型，离校方实测配准仍有距离。')
    p.img(pic('tower'),70,220,1780,920)
    strip('北大楼   /   从草坪到门槛','06     ·     空间连续','grass','doorway','北大楼与中轴','南门与楼梯',
          '总装中的真实入口','连通室内与室外。树篱、石阶、落叶和光照随总装出现，与独立摄影布景不同。')
    strip('北大楼   /   木饰面与灯具','07     ·     门厅','portal','lobby','南门与石柱','门厅内侧',
          '入口细节与通行净空','保留原门扇与转轴，补柱脚、天花、吊灯铜笼和地面嵌边。构件与灯具尺寸仍待近景测量。')
    strip('大礼堂   /   东门与观众席','08     ·     礼堂','gate','stalls','东侧外门','从池座看舞台',
          '砖石、台唇金属与照明收边','外门木板和门套石材新增随表面变化的粗糙度。666 个座椅实例沿用上稿，未核原厅实际数量。')
    strip('西大楼   /   入口与横廊','09     ·     裴义理楼','west_detail','west_gallery','东侧入口','首层侧廊',
          '保留主体尺度，调整近景材质','对照窗扇反射、青砖、百叶、门牌和公告板。横廊布置与家具为推定。')
    if (folder/'west-study/west_walk.png').exists():
        p=page('西大楼   /   门前石路','实景拟合     ·     布景试验','档案馆 10651 正门照存在石路和绿篱，照片未交代路的终点。保留两种假设，总装道路不变。')
        p.twin(pic('west_photo_entry'),folder/'west-study/west_walk.png',['03　原布景','03　入口试验'],
               '沿入口石板方向延伸铺装','沿用原相机、光照、采样，增加四列铺装和绿篱。路面宽度暂沿用门前石板总宽约 4.57 m。')
    strip('东大楼   /   从西侧进入','10     ·     科学馆','east_hero','east_inside','西侧正面','楼梯旁连廊',
          '49.430 × 24.355 m','尺寸依据重建后平面图。增加门框、设备箱百叶、管线及吊顶细节，地砖反射仍需实景校准。')
    strip('校史博物馆   /   北门与校训厅','11     ·     旧图书馆','museum_detail','museum_inside','北侧石门套','校训墙与展柜',
          '53.035 × 21.390 m','展柜中的纸张与屏风属于示意陈设。书法为字体排印，未使用原始展品图像。')
    strip('西南楼   /   入口及屋架','12     ·     教学楼','sw_hero','sw_attic','中段及主楼梯','屋面下方',
          '约 80 m 长墙、82.67 m 檐外长','新增竖向浅色壁柱与落水管。沿用上版的前庭台阶和屋架，结构材料与照片仍有差异。')
    strip('东南楼   /   侧翼与讲堂','13     ·     教学楼','se_above','se_lecture','两翼与屋顶','讲堂桌椅及黑板',
          '1956 年独立照片可见两翼开窗关系','外墙组织参考老照片。分区及层高沿用西南楼的类比推断，教室陈设按同类场景制作。')
    for i,(key,label,front,inside,head,note) in enumerate([
            ('jia','甲乙楼','above','inside','双单元，保留原楼梯和走道','屋面与山墙沿用原推定尺寸。补门牌、帘布和选定单元的陈设。'),
            ('bing','丙丁楼','hero','room','卧室尺度与家具','可见书桌、床品、软木板、窗帘和灯具。左侧靠近窗台处有阴影异常，另做局部核查。'),
            ('wu','戊己庚楼','hero','inside','工作区与半地下室','恢复办公隔屏、桌面设备和文具。主墙仍按 45 m，不同资料相差约 2.5 m。'),
            ('xin','辛壬楼','hero','inside','双单元的长度与进深仍有冲突','此页是总装所用主案。校方平面图与卫片均提示短于戊己庚楼，下一页提供独立备选。')]):
        strip(label+'   /   历史宿舍',str(i+14)+'     ·     生活空间',key+'_'+front,key+'_'+inside,'室外','室内',head,note)
    p=page('丙丁楼   /   窗台修正','室内复核     ·     原机位','两图沿用原石板标高，使用相同种子、原画幅与采样。左图是总装库，右图为独立修正候选。')
    p.twin(pic('bing_room'),folder/'sill/views/bing_room.png',['03　原片','03　窗台修正'],
           '左侧窗台的黑斑来自墙面和石板重合','在 50 处窗台为石板预留承托槽。重合面从 100 对降为零，窗台高度不变。')
    p=page('辛壬楼   /   端墙放在哪里','18     ·     两种长度','同一正交视宽。35 m 候选模型的门洞、十个开间和楼梯按新轴网重建，总装采用 45 m 主案。')
    p.twin(folder/'xin35/xin45_east.png',folder/'xin35/xin35_east.png',['总装　45 m　/　14 开间','备选　35 m　/　10 开间'],
           '长度比支持短楼，建筑面积仍有矛盾','按 35 × 12.48 m、三层估算，面积比档案少约 22%。需实测进深，并核对阁楼和地下层面积口径。')
    for k,label in [('se_lecture','东南楼讲堂'),('bing_room','丙丁楼寝室'),('museum_inside','校史馆内厅')]:
        p=page(label+'   /   同机位','室内对照     ·     02 — 03','这些内景从第二稿起有独立模型。首稿只提供外部体量。')
        p.twin(old/'views'/(k+'.png'),pic(k),['02　第二稿','03　第三稿'],'室内小构件、材质与光线','对比相同构图下的陈设和光线变化。室内用途、布置和色彩包含推定。')
    triplets=list(groups(old/'previous',old/'views',v))
    for j in range(0,len(triplets),2):
        p=page('三稿同机位   /   %02d'%(1+j//2),'01　第一稿              02　第二稿              03　第三稿',CREDIT)
        for n,(_,title,note,files,meta) in enumerate(triplets[j:j+2]):
            y=221+n*469
            for r,path in enumerate(files):p.img(path,70+r*599,y,582,353)
            p.txt(70,y+394,title,25,RED,serif=True)
            p.txt(498,y+394,note,21,GREY)
        if j==len(triplets)-1:
            p.img(pic('across'),70,682,777,442)
            p.txt(915,807,'第三稿   /   中央庭院近景',37,RED,serif=True)
            p.txt(915,887,'全景上方为网格北方向附近，正下方为南园。',25)
            p.txt(915,949,'三稿使用同一投影、镜头、采样和种子，光照有变化。',25)
    save(dest,pages)
    print(len(pages),'pages')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('folder','old','media','dest'):parser.add_argument(name,type=Path)
    make(**vars(parser.parse_args()))
