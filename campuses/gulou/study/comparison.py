"""Typeset three revisions of Cycles renders. Reference plates remain in ignored local storage."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

# key, title and observation. Camera names match render.py and viewpoints.py.
VIEWS = {
    'archive': ('南面塔顶', '对照脊座两端、檐角和花栏。按档案图 1080 像素原宽换算，三稿脊座跨度分别为 213、213、154 像素。'),
    'wing': ('东南翼角', '关闭景观，观察翼角曲率与斜脊收口。含脊帽的最高点三稿分别为 11.970、11.811、12.029 米。'),
    'axis': ('草坪中轴与路灯', '2013 年夏季照片机位。观察塔宽、灯距和门厅，实景藤蔓比秋季模型茂密。'),
    'winter': ('西南侧的塔身', '2012 年冬季照片机位。观察西侧格栅、塔身与屋脊关系，三版模型均保留秋季植被。'),
    'autumn': ('草坪西南角', '2013 年秋季照片机位。核对屋顶坡线、树冠和草坪尺度，边界与树位尚待测量。'),
    'hero': ('东南全景', '对比两翼屋脊、中央塔楼与下层树冠。背景天际线与两侧建筑暂缺。'),
    'lawn': ('草坪中轴', '保留入口视线。两侧树冠密度、树位与穿行路径按照片推估。'),
    'tower': ('塔楼正面', '观察栏板透孔、假阳台出挑与爬山虎覆盖。脊饰局部和叶色按照片推定。'),
    'crest': ('十字脊与宝顶', '脊端增加白色龙目、卷须与鳞片。龙首形态和宝顶剖面仍需近距离影像核对。'),
    'roundel': ('盘龙瓦当与滴水', '依次查看筒瓦搭接、凹面瓦当、浮雕与滴水。图案为推定，未逐件复原。'),
    'portal': ('入口与假阳台', '双扇门、放射扇窗、门柱与阶沿。照片未提供全部木作尺寸，门扇暂不可开启。'),
    'sash': ('推拉窗与青砖', '上下窗扇错层，玻璃反射分档。第三稿可见窗内帘布与暗衬，未建室内。'),
    'tendril': ('叶脉与砖缝', '掌状叶片配有叶柄、叶脉和背光透射。青砖贴图的尺寸与风化程度为模拟。'),
    'return': ('东翼仰望', '观察塔角、出檐和爬藤遮挡。可见树冠、拍摄高度和季节差异。'),
    'cornerstone': ('西南角勒石', '观察凹刻数字内缘、圆线脚及右侧凿痕。三版均关闭景观，刻字比例仍待实测。'),
    'reverse': ('北面窗列', '三版均隐藏挡住视线的北侧大树。核心是比较墙面、窗列和塔冠，日景与夜景不可直接比色。'),
    'overview': ('楼前庭院', '检查草坪、十字步道、前阶与门厅的关系。草坪尺度未经测绘。'),
    'south': ('南立面', '正交投影，净空视图。中部开间 10.485 m 包含转折，第三稿塔身砖墙估宽 10.02 m。'),
    'east': ('东立面', '主楼进深由 19.20 m 改为 18.990 m。南阶前缘至北外墙为 24.085 m。'),
    'roof': ('屋顶平面', '观察主脊交接、翼角与塔根切口。局部北向朝上，尚未配准真北。'),
}
PHOTOS = {
    'archive':'tower.png', 'axis':'third/g4.jpg',
    'winter':'third/g62.jpg', 'autumn':'third/g0.jpg', 'return':'image04.png',
    'cornerstone':'image03.png', 'reverse':'second/beida.jpg',
}
COMMONS = {
    'winter':('董辰兴     南京大学北大楼','BY-SA 4.0'),
    'autumn':('_初音没有来_     2013年10月1日——南京大学北大楼 - panoramio','BY-SA 3.0'),
    'axis':('Kevin Dooley     Nanjing uni overgrown','BY 2.0'),
    'reverse':('Yumeto     20231123 Beidalou, Gulou Xiaoqu, Nanjing Daxue','BY-SA 4.0'),
}
INK, RED, GREY, PAPER = '#192f34','#9a392d','#496162','#f7f5ef'


@lru_cache(None)
def font(size, serif=False):
    style = 'SerifCJK-Bold' if serif else 'SansCJK-Regular'
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/Noto'+style+'.ttc',size,index=2)


def credit_line(key):
    if key not in COMMONS:
        return '南京大学档案馆《筑言·鼓楼》    https://dawww.nju.edu.cn/info/1201/10711.htm'
    info,license_id = COMMONS[key]
    path = license_id.lower().replace(' ','/')
    return f'Wikimedia Commons    {info}    CC {license_id}    https://creativecommons.org/licenses/{path}/'


def plate(key, pictures, labels, number, note, credit, heading=None):
    # Fit uncropped frames. Opposite elevations have identical scale in all columns.
    n = len(pictures)
    width, gutter, margin = (660 if key=='axis' else 1000),24,64
    images = []
    for path in pictures:
        with Image.open(path) as im:
            rgba = im.convert('RGBA')
            bg = Image.new('RGB',im.size,'white')
            bg.paste(rgba,mask=rgba.getchannel('A'))
            images.append(ImageOps.contain(bg,(width,1000),Image.Resampling.LANCZOS))
    if not heading and len({im.size for im in images[:3]})!=1:
        raise ValueError(key+' aspect mismatch')
    w = 2*margin + n*width+(n-1)*gutter
    h = max(i.height for i in images)
    page = Image.new('RGB',(w,h+408),PAPER)
    d = ImageDraw.Draw(page)
    def label(x,y,text,size,color=INK,serif=False,right=False):
        f = font(size,serif)
        if d.textlength(text,font=f)>w-2*margin:
            raise ValueError('Caption too long '+text)
        d.text((x,y),text,color,font=f,anchor='rt' if right else 'lt')
    d.rectangle((margin,43,margin+11,77),fill=RED)
    label(margin+30,46,'南京大学鼓楼校区     /     北大楼      •      外观研究     03',28,RED)
    label(w-margin,48,'NJU–3D      /      GULOU      /      '+str(number).zfill(2),27,GREY,right=True)
    label(margin,104,heading or VIEWS[key][0],58,serif=True)
    d.line((margin,191,w-margin,191),fill=GREY,width=2)
    for i,(im,caption) in enumerate(zip(images,labels)):
        x = margin+i*(width+gutter)
        label(x,211,caption,31,RED if i==(1 if heading else 2) else INK)
        page.paste(im,(x+(width-im.width)//2,265+(h-im.height)//2))
    label(margin,298+h,note,31)
    label(margin,354+h,credit,23,GREY)
    return page


def rendering(folder):
    return {row['camera']:row for row in map(json.loads,(folder/'render.jsonl').read_text().splitlines())}


def matching_frames(args, poses):
    if [r['id'] for r in poses['revisions']] != ['study-01','study-02','study-03']:
        raise ValueError('Check the three source files with viewpoints.py first')
    first_summary = args.first/'views.json'
    # The first release logged image dimensions and samples, without per-shot matrices.
    standard = ({row['camera']:row for row in json.loads(first_summary.read_text())}
                if first_summary.exists() else rendering(args.first))
    logs = {d:rendering(d) for d in (args.extra,args.second,args.third,args.field01,args.field02)}
    logs[args.first] = standard
    frames = {}
    for key in VIEWS:
        first = args.extra if key in logs[args.extra] else args.first
        folders = ([args.field01,args.field02] if key in ('winter','autumn','axis','wing')
                   else [first,args.second]) + [args.third]
        files = []
        new = logs[args.third][key]
        cam = poses['cameras'][key]
        if (new['pose'],new['lens_mm'],new['shift_y']) != (cam['pose'],cam['lens_mm'],cam['shift'][1]):
            raise ValueError(key+' render does not match the saved camera')
        for folder in folders:
            row = logs[folder][key]
            fields = ['pixels','samples']
            if folder!=args.first or not first_summary.exists():
                fields.extend(('pose','lens_mm','shift_y','seed'))
            for prop in fields:
                if row[prop]!=new[prop]:
                    raise ValueError(f'{key} mismatched {prop} in {folder}')
            file = folder/(key+'.png')
            with Image.open(file) as img:
                if list(img.size)!=new['pixels']:
                    raise ValueError(key+' pixel dimensions')
            files.append(file)
        frames[key] = (files,new['samples'])
    return frames


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('first','extra','second','third','field01','field02'):
        ap.add_argument(name,type=Path)
    ap.add_argument('--photos',type=Path,help='Optional locally held originals')
    args = ap.parse_args()
    target = args.third/('reference-private' if args.photos else 'comparison')
    if not target.resolve().is_relative_to(Path(__file__).resolve().parents[3]/'build'):
        ap.error('Keep plates inside the ignored build directory')
    frames = matching_frames(args,json.loads((args.third/'poses.json').read_text()))
    target.mkdir(mode=0o700)
    pages = []
    for i,k in enumerate(PHOTOS if args.photos else VIEWS,1):
        files,samples = frames[k]
        titles = ['01    第一稿    /    1b983e4','02    第二稿    /    beedcf7','03    第三稿    /    本轮精修']
        credit = f"Blender Cycles      /      {samples} samples      /      同一机位、画幅与日光      /      {k}"
        if args.photos:
            files.append(args.photos/PHOTOS[k])
            titles.append('04    实景照片    /    近似匹配')
            credit = '前三幅同机位    /    照片等比缩放，仅供内部核对    /    '+credit_line(k)
        page = plate(k,files,titles,i,VIEWS[k][1],credit)
        page.save(target/(k+'.jpg'),quality=91,subsampling=0)
        pages.append(page)
    if args.photos and (args.third/'summer.png').exists():
        page = plate('axis',[args.third/'axis.png',args.third/'summer.png',args.photos/PHOTOS['axis']],
                     ['第三稿    /    秋季基准','第三稿    /    盛夏遮挡试验','实景    /    2013 年 6 月'],
                     len(pages)+1,'沿用中轴镜头，改变树冠、藤蔓和天空。比较塔顶栏板与门厅遮挡，不作同期复原。',
                     '照片等比缩放，仅供内部核对    /    '+credit_line('axis'),heading='中轴植被的季节差异')
        page.save(target/'summer.jpg',quality=91,subsampling=0)
        pages.append(page)
    pages[0].save(target/'review.pdf',save_all=True,append_images=pages[1:],resolution=160,
                  quality=91,title='北大楼外观对照',author='NJU-3D')
    if not args.photos:
        for page in pages:
            page.thumbnail((1680,1100),Image.Resampling.LANCZOS)
        pages[0].save(target/'pairs.pdf',save_all=True,append_images=pages[1:],resolution=120,
                      quality=83,title='三稿对照预览',author='NJU-3D')
    print(target)


if __name__ == '__main__':
    main()
