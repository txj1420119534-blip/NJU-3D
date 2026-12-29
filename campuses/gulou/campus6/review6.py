"""Typeset pairs of untouched frames using their native aspect ratios."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pairs import font


def comparisons(out,topic,code,columns,rows,note,width=540):
    margin,gap=18,7
    W=margin*2+width*2+gap
    items=[]
    y=104
    for label,left,right in rows:
        group=[]
        for src in (left,right):
            a=Image.open(src)
            h=round(width*a.height/a.width)
            group.append(a.convert('RGB').resize((width,h),Image.Resampling.LANCZOS))
        y+=38
        items.append((label,y,group))
        y+=max(r.height for r in group)
    dst=Image.new('RGB',(W,y+72),'#f8f6f0')
    draw=ImageDraw.Draw(dst)
    def text(x,y,line,size,colour='#203d38',anchor='ls',maxwidth=None):
        while draw.textlength(line,font=font(size))>(maxwidth or W-2*margin):
            size-=1
        draw.text((x,y),line,font=font(size),anchor=anchor,fill=colour)
    text(margin,47,topic,31,maxwidth=W-260)
    text(W-margin,47,'NJU    /    06    ·    '+code,18,'#526e69','rs')
    draw.line((margin,64,W-margin,64),fill='#bcc1ba')
    for j,title in enumerate(columns):text(margin+(width+gap)*j,96,title,20,maxwidth=width)
    for label,pos,group in items:
        text(margin,pos-10,label,17,'#934d2d')
        for j,a in enumerate(group):dst.paste(a,(margin+(width+gap)*j,pos))
    text(margin,dst.height-40,note,16)
    text(margin,dst.height-15,'© OpenStreetMap contributors    /    openstreetmap.org/copyright     ·     ODbL 1.0',14,'#526e69')
    with out.open('xb') as f:dst.save(f,'JPEG',quality=90,optimize=True,subsampling=0)


def leaves(d,out):
    cols=['第一轮    /    原树冠与新梧桐混用','第二轮    /    同机位复查']
    rows=[(name,d/'roadU1'/f'{a:03}.jpg',d/'roadU2'/f'{b:03}.jpg') for name,a,b in (
        ('01    汉口路校门    /    横道上的路缘石',1,1),
        ('02    二源壁    /    主干与匾额的关系',19,13),
        ('03    南大鼎    /    范纹与广场铺地的反射',21,15),
        ('04    郑钢楼    /    门廊前的树冠',36,26))]
    comparisons(out,'鼓楼  /  路上所见','B',cols,rows,
        '来自两次独立总装。视点和镜头参数固定，成片长宽比相差约千分之二。右列仍需复核题刻背光。')


def crest(tests,final,out):
    cols=['卷头和脊座的候选形状','同机位试验及模型细部']
    rows=[('01    第五稿    /    缓收卷头 117 mm',tests/'prior.png',tests/'broad.png'),
          ('02    收进 164 mm    /    收进 222 mm（选用）',tests/'seated.png',tests/'inset.png'),
          ('03    复核后正面    /    横脊镂空与端座',final/'front.png',final/'carving.png'),
          ('04    肩部和交脊    /    红星与瓦当',final/'high.png',final/'metal.png')]
    comparisons(out,'北大楼  /  脊上卷头','C',cols,rows,
        '上两排保持同一长焦镜头，以毫米记录卷头局部最大修正量。下两排为增加花孔和釉面后的不同机位。')


def interior(a,b,c,d,out):
    cols=['近看构件与陈设','换向复查空间与遮挡']
    rows=[('01    北大楼    /    南立面上层与藤叶',a/'north-archive.png',a/'north-tendril.png'),
          ('02    研讨室与走廊    /    新增家具、灯具与墙面陈列',b/'north-seminar.png',b/'north-corridor.png'),
          ('03    大礼堂典礼状态    /    幕布上的悬空饰条移回楼座前后',c/'hall-stalls+event.png',d/'hall-stalls+event.png'),
          ('04    日常状态    /    池座与台口反打',d/'hall-stalls.png',d/'hall-lectern.png'),
          ('05    主入口与门厅    /    东阶至台口的视线',c/'hall-gate.png',d/'hall-foyer.png'),
          ('06    补充检查    /    修正前可见横线的池座与修正后的楼座视角',c/'hall-stalls.png',d/'hall-balcony.png')]
    comparisons(out,'北大楼与大礼堂  /  从门外到室内','D',cols,rows,
        'Cycles  ·  第六稿分库样张。蓝椅与典礼椅套参考不同年份，双状态只供比较。室内陈设和灯具为推断。')


def salon(v,inside,m,stairs,gallery,guards,out):
    cols=['第五稿    /    原始空间','第六稿    /    同机位复查']
    rows=[('01    门前    /    VR34 的中央透视视点、门灯、门狮与檐角',v/'museum-vr34.png',m/'museum-vr34.png'),
          ('02    转角    /    楼板、栏杆、楼梯井与回身空间',inside/'museum-stair.png',stairs/'museum-stair.png'),
          ('03    反向    /    从二层望向中间平台',inside/'museum-turn.png',gallery/'museum-turn.png'),
          ('04    展室    /    正反向通行与照明',inside/'museum-museum_inside.png',gallery/'museum-museum_inside.png'),
          ('05    陈列    /    展柜、玻璃和展签',inside/'museum-museum_gallery.png',gallery/'museum-museum_gallery.png'),
          ('06    六稿补拍    /    门前石雕的侧面与背面',guards/'side.png',guards/'back.png'),
          ('07    六稿补拍    /    门楼上方与二层楼梯口',m/'museum-carving.png',gallery/'museum-upper.png')]
    comparisons(out,'校史博物馆  /  从南门到楼上','E',cols,rows,
        '前五行按原机位复拍。踏步节数、石雕与陈设按图像推定。展板采用原创示意图。')


def teaching(a,b,c,d,e,f,out):
    cols=['试拍    /    材质、窗洞与照明','复查    /    前三行保留相同视点']
    rows=[('01    西大楼    /    调整照明，处理共面墙皮',e/'west-below.png',f/'west-below.png'),
          ('02    二层走廊    /    空楼板与打通两侧房间后的视线',e/'west-mid.png',f/'west-mid.png'),
          ('03    东大楼    /    走廊的地面材质与分缝',a/'east-east_inside.png',b/'east-east_inside.png'),
          ('04    东大楼    /    自入口到阶梯教室的细节',c/'east-east_detail.png',b/'east-east_theatre.png'),
          ('05    西大楼高厅    /    后排和讲台，家具参照数学学院两次专题报告',d/'west-raised.png',d/'west-board.png'),
          ('06    首层小教室    /    从课桌后看板书，右图为楼梯向走廊反打',d/'west-teaching.png',f/'west-return.png')]
    comparisons(out,'东西大楼  /  换课之间','F',cols,rows,
        '均为六稿单体 Cycles 实渲。室内对照为制作时不同阶段，房间位置和座次按空间推定。')


def residences(a,b,out):
    cols=['第五稿    /    原有陈设','第六稿    /    沿用原机位，教学楼门厅补光']
    rows=[(label,a/('quads-'+tag+'.png'),b/('quads-'+tag+'.png')) for label,tag in [
        ('01    西南楼    /    侧墙铭牌、公告、消防箱与顶梁','sw_inside'),
        ('02    小阶梯教室    /    课桌上的杯子、笔记和笔','sw_lecture'),
        ('03    甲乙楼    /    示意旧舍的床头、茶杯和热水瓶','jia_room'),
        ('04    戊己庚楼    /    改造后的办公空间、屏幕与桌面用品','wu_room')]]
    comparisons(out,'教学楼与旧宿舍  /  桌边','G',cols,rows,
        '独立库 Cycles 试拍。甲乙楼旧舍和个人用品为场景设计。后楼和窗外景观请见总装。')


def frames(early,mid,latest,out):
    cols=['前两行    /    改叶片和檐高前，后三行    /    校外补景前','第六稿    /    同机位，总装复拍']
    rows=[(label,p/f'{k:03}.png',latest/f'{k:03}.png') for label,p,k in [
        ('01    藤蔓近景    /    叶齿、弯曲的叶脉和卷须',early,1),
        ('02    北大楼正面    /    左后方高楼的檐口',early,2),
        ('03    鼓楼上空    /    运动场两侧街区与路上的树冠',mid,5),
        ('04    草坪西南侧    /    塔楼与城市天际线的关系',mid,12),
        ('05    抬高摄影机    /    建筑背面的设备房和远景',mid,14)]]
    comparisons(out,'鼓楼  /  从叶尖到城市','H',cols,rows,
        '静帧样片缩印，各次取样数和调色略有差别。城市檐口为照片估算，屋面设备和校外绿化为推测，均待现场复核。',620)


def court(trial,retake,out):
    cols=['前庭首拍    /    路缘与低垂的枝叶','修正后    /    相同相机、曝光和时间']
    rows=[(title,trial/f'{x:03}.png',retake/f'{y:03}.png') for title,x,y in (
        ('01    抬高镜头    /    北大楼的主入口与塔楼',8,8),
        ('02    草坪    /    留意旧路缘横穿步道的位置',14,29),
        ('03    两盏灯之间    /    视线从树下穿过',17,32),
        ('04    台阶前    /    低枝与石栏',21,36),
        ('05    走过树荫    /    台上远望门额',27,42))]
    comparisons(out,'北大楼  /  从草地到台阶','I',cols,rows,
        '两次完整总装，均为 784 × 330 的取景样片。前四组检查遮挡，第五组检查修剪后对立面的影响。树高和冠幅为推定。',612)


def library(street,square,out):
    cols=['中大路初拍','复核 VR35 后重拍']
    rows=[('01    对面车道    /    检查中心视线、树位和过道',street/'009.png',square/'007.png'),
          ('02    路边仰视    /    雨篷与馆名的间距',street/'010.png',square/'008.png'),
          ('03    南边斜看    /    树干遮挡仍然存在',street/'011.png',square/'009.png'),
          ('04    修正后    /    正面门廊和字牌',square/'012.png',square/'013.png'),
          ('05    修正后    /    对照全景取向和门扇近看',square/'010.png',square/'014.png')]
    comparisons(out,'图书馆  /  穿过中大路','L',cols,rows,
        '前三组逐一固定机位。末两组均为二次试拍。尺寸根据全景和入口间距估算。树位、季节和门扇开度为情景设定。',608)


def bicycle(object_test,street,out):
    cols=['零件、轮廓与摆放间距','中大路实景机位估计']
    rows=[('01    网篮、挡泥板和车灯    /    郑钢楼一带',object_test/'001.png',street/'005.png'),
          ('02    曲柄和轮组    /    路面与白色树干',object_test/'002.png',street/'002.png'),
          ('03    座椅与分类箱    /    树荫下的休息点',object_test/'003.png',street/'006.png'),
          ('04    视野向南    /    转向图书馆南侧看台阶',street/'003.png',street/'008.png')]
    comparisons(out,'中大路  /  树下停一会儿','K',cols,rows,
        '左列前三张为 Cycles 部件试拍，其余来自第六稿增补街具后的总装。车辆款式、数量及色彩按日常使用情景设定。',600)


def auditorium(blank,show,out):
    cols=['第一次试拍    /    空幕','复拍    /    楼座放映']
    rows=[('01    从门厅望进池座',blank/'068.png',show/'001.png'),
          ('02    舞台上的北大楼',blank/'071.png',show/'002.png'),
          ('03    反打楼座与放映机',blank/'074.png',show/'003.png'),
          ('04    从楼座看西南角勒石',blank/'077.png',show/'004.png')]
    comparisons(out,'大礼堂  /  放映前后','M',cols,rows,
        '两张幻灯取自本工程的北大楼渲染。放映活动为影片设想，楼座视向、光源和曝光做过调整。',600)


def portrait(before,after,loaded,out):
    cols=['Blender    /    检查机位','同一机位    /    复拍']
    rows=[('01    传动侧    /    改管前与改管后，仔细看护板到前轮的空隙',before/'chain.png',after/'chain.png'),
          ('02    迎面    /    独立工程与导入 GLB',after/'road.png',loaded/'road.png'),
          ('03    握把    /    独立工程与导入 GLB',after/'grip.png',loaded/'grip.png'),
          ('04    补充角度    /    头盔与背包，两图均为独立工程',after/'face.png',after/'back.png')]
    comparisons(out,'中大路  /  近景车架及服装','P',cols,rows,
        '前两种模型使用同一组运动曲线。导回版本单独计算灯光，8 位顶点色会带来细微差异。人物为虚构。',624)


def rider(a,out):
    cols=['正片机位    /    向北','动作复核    /    侧面与前侧']
    rows=[('01    门洞外侧与车把高度',a/'006.png',a/'003.png'),
          ('02    路中初见，右后方    /    第 738 帧',a/'001.png',a/'002.png'),
          ('03    进入树荫    /    第 804 帧',a/'004.png',a/'010.png'),
          ('04    朝图书馆骑远    /    第 869 帧',a/'005.png',a/'012.png')]
    comparisons(out,'中大路  /  骑过梧桐树下','N',cols,rows,
        '同一组 21 个部件和同一条路面轨迹。后三行按时刻对应。车、衣物、人物和路径为本片原创情景，未取用行人照片。',584)


if __name__=='__main__':
    if sys.argv[1]=='bicycle':bicycle(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='portrait':portrait(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='rider':rider(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='auditorium':auditorium(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='library':library(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='interior':interior(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='crest':crest(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='salon':salon(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='teaching':teaching(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='residences':residences(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='frames':frames(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='court':court(*map(Path,sys.argv[2:]))
    else:leaves(*map(Path,sys.argv[1:]))
