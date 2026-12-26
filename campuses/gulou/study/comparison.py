"""Typeset paired Cycles renders. Reference plates remain in ignored local storage."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

# key, title and observation. Camera names match render.py and viewpoints.py.
VIEWS = {
    'hero': ('东南全景', '对比两翼屋脊、中央塔楼与下层树冠。背景天际线与两侧建筑暂缺。'),
    'lawn': ('草坪中轴', '保留入口视线。两侧树冠密度、树位与穿行路径按照片推估。'),
    'archive': ('南面塔顶', '观察红星、檐角和顶层栏杆。第二稿仍能看见较多侧向坡面，藤蔓覆盖也有差异。'),
    'tower': ('塔楼正面', '深灰筒瓦与铜色格栅分层。脊饰轮廓和叶色按档案文字与照片推定。'),
    'crest': ('十字脊与宝顶', '脊端增加白色龙目、卷须与鳞片。龙首形态和宝顶剖面仍需近距离影像核对。'),
    'roundel': ('盘龙瓦当与滴水', '依次查看筒瓦搭接、凹面瓦当、浮雕与滴水。图案为推定，未逐件复原。'),
    'portal': ('入口与假阳台', '双扇门、放射扇窗、门柱与阶沿。照片未提供全部木作尺寸，门扇暂不可开启。'),
    'sash': ('推拉窗与青砖', '上下窗扇错层，玻璃反射分档。窗框采用共享网格，窗内未建室内。'),
    'tendril': ('叶脉与砖缝', '掌状叶片配有叶柄、叶脉和背光透射。青砖贴图的尺寸与风化程度为模拟。'),
    'return': ('东翼仰望', '观察塔角、出檐和爬藤遮挡。可见树冠、拍摄高度和季节差异。'),
    'cornerstone': ('西南角勒石', '观察凹刻数字内缘、圆线脚及右侧凿痕。两版均关闭景观，刻字比例仍待实测。'),
    'reverse': ('北面窗列', '两版均隐藏挡住视线的北侧大树。核心是比较墙面、窗列和塔冠，日景与夜景不可直接比色。'),
    'overview': ('楼前庭院', '检查草坪、十字步道、前阶与门厅的关系。草坪尺度未经测绘。'),
    'south': ('南立面', '正交投影，净空视图。中部开间 10.485 m 包含转折，塔身砖墙估宽 9.90 m。'),
    'east': ('东立面', '主楼进深由 19.20 m 改为 18.990 m。南阶前缘至北外墙为 24.085 m。'),
    'roof': ('屋顶平面', '观察主脊交接、翼角与塔根切口。局部北向朝上，尚未配准真北。'),
}
PHOTOS = {
    'archive':'tower.png', 'return':'image04.png',
    'cornerstone':'image03.png', 'reverse':'second/beida.jpg',
}
INK, RED, GREY, PAPER = '#192f34','#9a392d','#496162','#f7f5ef'


@lru_cache(None)
def font(size, serif=False):
    style = 'SerifCJK-Bold' if serif else 'SansCJK-Regular'
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/Noto'+style+'.ttc',size,index=2)


def plate(key, pictures, labels, number, note, credit):
    # Fit uncropped frames. Opposite elevations have identical scale in both columns.
    n = len(pictures)
    width, gutter, margin = 1000,24,64
    images = []
    for path in pictures:
        with Image.open(path) as im:
            rgba = im.convert('RGBA')
            bg = Image.new('RGB',im.size,'white')
            bg.paste(rgba,mask=rgba.getchannel('A'))
            images.append(ImageOps.contain(bg,(width,width),Image.Resampling.LANCZOS))
    if images[0].size!=images[1].size:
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
    label(margin+30,46,'南京大学鼓楼校区     /     北大楼      •      外观研究     02',28,RED)
    label(w-margin,48,'NJU–3D      /      GULOU      /      '+str(number).zfill(2),27,GREY,right=True)
    label(margin,104,VIEWS[key][0],58,serif=True)
    d.line((margin,191,w-margin,191),fill=GREY,width=2)
    for i,(im,caption) in enumerate(zip(images,labels)):
        x = margin+i*(width+gutter)
        label(x,211,caption,31,RED if i==1 else INK)
        page.paste(im,(x,265+(h-im.height)//2))
    label(margin,298+h,note,31)
    label(margin,354+h,credit,23,GREY)
    return page


def rendering(folder):
    return {row['camera']:row for row in map(json.loads,(folder/'render.jsonl').read_text().splitlines())}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('first',type=Path,help='First revision standard renders')
    ap.add_argument('extra',type=Path,help='First revision additional renders')
    ap.add_argument('second',type=Path,help='Second revision, both sets')
    ap.add_argument('--photos',type=Path,help='Optional locally held originals')
    args = ap.parse_args()
    target = args.second/('reference-private' if args.photos else 'comparison')
    if not target.resolve().is_relative_to(Path(__file__).resolve().parents[3]/'build'):
        ap.error('Keep plates inside the ignored build directory')
    poses = json.loads((args.second/'poses.json').read_text())
    if (poses['before']['id'],poses['after']['id'])!=('study-01','study-02'):
        raise ValueError('Use viewpoints.py to check the two revisions first')
    first_summary = args.first/'views.json'
    standard = ({row['camera']:row for row in json.loads(first_summary.read_text())}
                if first_summary.exists() else rendering(args.first))
    old, new = rendering(args.extra),rendering(args.second)
    for key in old:
        if old[key]['pose']!=poses['cameras'][key]['pose']:
            raise ValueError(key+' render does not match the saved camera')
        for prop in ('camera','pose','lens_mm','shift_y','pixels','samples','seed'):
            if old[key][prop]!=new[key][prop]:
                raise ValueError(f'{key} mismatched {prop}')
    for key in VIEWS.keys()-old.keys():
        for prop in ('pixels','samples'):
            if standard[key][prop]!=new[key][prop]:
                raise ValueError(f'{key} mismatched {prop}')
    target.mkdir(mode=0o700)
    pages = []
    for i,k in enumerate(PHOTOS if args.photos else VIEWS,1):
        name = k+'.png'
        before = args.extra if k in old else args.first
        files = [before/name,args.second/name]
        for file in files:
            with Image.open(file) as img:
                if list(img.size)!=new[k]['pixels']:
                    raise ValueError(k+' pixel dimensions')
        titles = ['01    第一稿    /    1b983e4','02    第二稿    /    修订模型']
        credit = f"Blender Cycles      /      {new[k]['samples']} samples      /      同一机位、画幅与日光      /      {k}"
        if args.photos:
            files.append(args.photos/PHOTOS[k])
            titles.append('03    实景照片    /    近似匹配')
            source = ('南京大学档案馆《筑言·鼓楼》    dawww.nju.edu.cn/info/1201/10711.htm'
                      if k!='reverse' else 'Yumeto    Wikimedia Commons    20231123 Beidalou, Gulou Xiaoqu, Nanjing Daxue    CC BY-SA 4.0    creativecommons.org/licenses/by-sa/4.0/')
            credit = '前两幅同机位    /    照片等比缩放，仅供内部核对    /    '+source
        page = plate(k,files,titles,i,VIEWS[k][1],credit)
        page.save(target/(k+'.jpg'),quality=91,subsampling=0)
        pages.append(page)
    if args.photos:
        pages.append(plate('reverse',[args.second/'night.png',args.photos/PHOTOS['reverse']],
                           ['02    第二稿    /    夜景补光试验','03    实景照片    /    2023.11.23'],5,
                           '沿用北面机位，灯位和色温为试验值。照片仅等比缩放，未对建筑做形变配准。',source))
    pages[0].save(target/'review.pdf',save_all=True,append_images=pages[1:],resolution=160,
                  quality=91,title='北大楼外观对照',author='NJU-3D')
    print(target)


if __name__=='__main__':
    main()
