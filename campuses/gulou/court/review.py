"""Typeset the two Gulou studies. Only local comparisons include archive images."""
import argparse
from functools import lru_cache
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

PAPER, INK, RULE, RED = '#f6f3eb', '#1b332f', '#acb6a8', '#97402d'
W,H = 1728,1160
PAGES = [
    ('大礼堂', 'DAY CHAPEL', '东南庭院与歇山顶',
     'court', '东南方向  /  入口朝东，礼堂沿东西轴展开',
     [('east','从东侧草坪看正门'),('tiles','从东北侧看正脊与附属屋顶')],
     '保留现状屋顶轮廓与六处小硬山。南北两侧的树列、草坪和铺地用于观察尺度，周边建筑尚未复原。'),
    ('大礼堂', 'EAST ENTRANCE', '从石阶走进门厅',
     'gate', '入口细节  /  山花、青砖、石阶与格扇',
     [('foyer','从门厅向西望舞台'),('elevation','东立面正投影，隐藏景观')],
     '中间一对门扇按开启状态制作。砖雕与题字是据照片重画的近似轮廓。检查时发现踏步拼缝下方缺少基层，补齐后复验通过。'),
    ('大礼堂', 'AUDITORIUM', '舞台与观众席',
     'stalls','池座中轴  /  视点距主厅地面 1.54 米',
     [('balcony','楼座俯看池座与台口'),('lectern','讲台回望东侧楼座与入口')],
     '内景取色参考 2021 年活动照片。红帷幕、金色底幕与蓝灰软椅为场景常态设想，未复制临时标语、显示内容和现场人物。'),
    ('大礼堂', 'PLAN STUDY', '水平剖切与侧廊',
     'hall-section','室内地坪以上 2.20 米水平剖切  /  图左为西，陶红标示切面',
     [('flank','南立面正投影，侧廊与高窗'),('west','西立面正投影，舞台背墙')],
     '从东入口进入门厅后可直达中轴，两侧各有通往楼座的折梯。楼座在剖切面以上。椅位与楼梯均按空间关系推排，待现场核对。'),
    ('北大楼', 'NORTH BUILDING', '门厅与双侧折梯',
     'lobby','从一层横廊向南看  /  南门、侧窗与两侧木梯',
     [('stairs','东侧折梯的栏杆与梯下木饰面'),('gallery','二层平台与南侧高窗')],
     '根据一、二层平面及剖面建立独立门厅。门窗、墙裙、灯具和拼花地面尚缺同角度室内照片，画面用于评估比例和视线。'),
    ('北大楼', 'SECTION STUDY', '一层到二层',
     'north-section','沿中轴纵剖  /  保留东侧半幅，图右为南门',
     [('stairs','首段向东，转向南侧上行'),('lobby','西侧楼梯沿中轴镜像布置')],
     '楼梯由首层 +1.065 米到达二层 +4.565 米。每侧按 4 级与 16 级布置。双侧共 40 个踏步中心逐点核高，不能代替实测净空。'),
]
PAIRS = [
    ('h02','east','东侧全景','比较中央门扇、两侧山花和屋顶比例。照片中门扇关闭，模型打开中门。'),
    ('h06','tiles','东北侧屋面','注意瓦垄的反光、附属硬山与主屋顶交接。树冠和环境背景尚有差异。'),
    ('h07','gate','入口与山花','石雕盘长、檐下和题字仍有简化，拍摄方向与模型相机不同。'),
    ('h10','hall-section','大礼堂平面与水平剖切','旧图东侧在下，模型东侧在右。旧图为长凳布局，现状椅位数未核实。'),
    ('h13','stalls','舞台与池座','活动现场的临时陈设没有建入模型。照片中的台口较暗，幕布颜色和灯具布置有待校正。'),
    ('plan','north-section','北大楼入口和楼梯','左侧为首层平面，右侧为中轴纵剖。平面给出楼梯位置，装修和踏步分配仍属推定。'),
]


@lru_cache(None)
def face(size,serif):
    style = 'Serif' if serif else 'Sans'
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/Noto'+style+'CJK-Regular.ttc',size,index=2)


class Sheet:
    def __init__(self,num,kicker,en,title,private=False):
        self.img = Image.new('RGB',(W,H),PAPER)
        self.pen = ImageDraw.Draw(self.img)
        self.pen.rectangle((64,41,76,65),fill=RED)
        self.label(94,41,'NJU–3D     /     鼓楼校区     /     '+kicker,22)
        self.label(1664,41,en+'     •     %02d'%num,21,right=True)
        self.rule(87)
        self.label(63,119,title,55,serif=True)
        self.label(1664,149,'档案对照     /     仅供本地研究' if private else '空间研究     /     第一稿',23,RED,right=True)
        self.rule(1068)

    def rule(self,y):
        self.pen.line((64,y,1664,y),fill=RULE,width=2)

    def label(self,x,y,text,size=22,ink=INK,serif=False,right=False):
        f = face(size,serif)
        width = self.pen.textlength(text,font=f)
        if width>(x-60 if right else W-x-60):
            raise ValueError('Outside the page: '+text)
        self.pen.text((x,y),text,font=f,fill=ink,anchor='rt' if right else 'lt')

    def image(self,src,rect,caption):
        x,y,w,h = rect
        raw = Image.open(src).convert('RGBA')
        thumb = ImageOps.contain(raw,(w,h),Image.Resampling.LANCZOS)
        base = Image.new('RGB',(w,h),'#e8e6de')
        base.paste(thumb,((w-thumb.width)//2,(h-thumb.height)//2),thumb)
        self.img.paste(base,(x,y))
        self.label(x,y+h+15,caption,20)


def export(folder,pages,name):
    dest = folder/(name+'.pdf')
    if dest.exists():
        raise FileExistsError(dest)
    pages[0].save(dest,save_all=True,append_images=pages[1:],quality=89,
                  resolution=145,title='NJU-3D / Gulou / '+name,author='NJU-3D')


def public(folder):
    data = json.loads((folder/'inspection.json').read_text())
    hall, north = data['hall'], data['north']
    heads = [
        '主脊标高  +%.3f m   ·   按照片估算'%hall['roof_z_m'],
        '室外地面  −0.850 m     /     室内地坪  ±0.000 m',
        '模型内 %d 把联动座椅   ·   实际容量待核'%hall['seat_instances'],
        '底层布置   /   东门厅、两侧廊、池座和舞台',
        '独立室内切片   ·   尚未接入第三稿外墙',
        '推定级高  175 mm     /     样点最小净空  %.3f m'%min(north[k]['min_headroom_m'] for k in ('east','west')),
    ]
    pages = []
    for i,(name,en,title,main,caption,adj,note) in enumerate(PAGES):
        sheet = Sheet(i+1,name,en,title)
        sheet.image(folder/(main+'.png'),(64,219,1048,655),caption)
        for j,(key,line) in enumerate(adj):
            sheet.image(folder/(key+'.png'),(1144,219+374*j,520,325),line)
        sheet.label(64,960,heads[i],27,RED,True)
        sheet.label(64,1011,note,22)
        article = '10691' if i<4 else '10711'
        sheet.label(64,1093,'参考图纸与照片     南京大学档案馆《筑言·鼓楼》     dawww.nju.edu.cn/info/1201/'+article+'.htm',19)
        sheet.label(1664,1093,'BLENDER   /   CYCLES   ·   模型实渲',19,right=True)
        pages.append(sheet.img)
    export(folder,pages,'Gulou')


def comparisons(folder,archive):
    pages = []
    dest = folder/'reference-private'
    dest.mkdir(exist_ok=True)
    for i,(ref,key,title,caption) in enumerate(PAIRS):
        sheet = Sheet(i+1,'实景与图纸','REFERENCE',title,True)
        photo = archive/('court/'+ref+'.png' if ref.startswith('h') else 'plan.png')
        sheet.image(photo,(64,217,785,595),'01     南京大学档案馆原文配图')
        sheet.image(folder/(key+'.png'),(879,217,785,595),'02     Blender 实渲   /   '+key)
        sheet.label(64,906,'按原比例并排展示，未做像素配准',28,RED,True)
        sheet.label(64,971,caption,24)
        article = '10711' if ref=='plan' else '10691'
        sheet.label(64,1093,'来源     南京大学档案馆《筑言·鼓楼》     dawww.nju.edu.cn/info/1201/'+article+'.htm',19)
        sheet.label(1664,1093,'原图权利归原权利人所有     /     不随项目发布',19,right=True)
        pages.append(sheet.img)
    export(dest,pages,'References')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--references',type=Path)
    args = parser.parse_args()
    if args.references:
        comparisons(args.folder,args.references)
    else:
        public(args.folder)
