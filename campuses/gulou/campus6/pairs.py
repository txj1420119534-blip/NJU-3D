"""Assemble registration proofs. Each panel comes from the complete Blender export."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys

LABELS=[
    '教学楼、大礼堂与操场','图书馆与蒙民伟楼','蒙民伟楼塔冠','逸夫楼架空层',
    '赛珍珠故居客厅','郑钢楼教室','天文学系圆顶','拉贝故居','南园八舍','南园内院'
]


def font(n):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',n)


def sheet(left,right,out):
    w=482
    h=284
    dst=Image.new('RGB',(34+w*2,153+(h+42)*len(LABELS)),'#f8f6f0')
    draw=ImageDraw.Draw(dst)
    def text(x,y,label,n,c='#223732'):
        draw.text((x,y),label,font=font(n),fill=c,anchor='ls')
    text(14,43,'鼓楼  /  同机位观察',30)
    text(661,41,'NJU    ·    GULOU    /    06    A',17,'#64776e')
    text(14,82,'第五稿    /    原场景',20)
    text(20+w,82,'第六稿    /    建筑与地形首轮合成',20)
    for i,label in enumerate(LABELS):
        y=88+i*(h+42)
        text(14,y+29,f'{i+1:02}     {label}',17,'#8e5331')
        for j,p in enumerate((left,right)):
            im=Image.open(p/f'{i+1:03}.jpg')
            dst.paste(im.resize((w,h),Image.Resampling.LANCZOS),(14+(w+6)*j,y+39))
    y=dst.height-34
    text(14,y,'视点、视场、日光和渲染器均相同。05 尚无上述室内，置于同坐标的镜头会拍到外壳内侧。',15)
    text(14,y+22,'© OpenStreetMap contributors    /    openstreetmap.org/copyright     ·     ODbL 1.0',13,'#64776e')
    with out.open('xb') as f:
        dst.save(f,format='JPEG',quality=88,optimize=True)


if __name__=='__main__':
    sheet(*map(Path,sys.argv[1:]))
