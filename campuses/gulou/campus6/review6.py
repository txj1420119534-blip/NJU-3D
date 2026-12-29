"""Typeset pairs of untouched frames using their native aspect ratios."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw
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


if __name__=='__main__':
    if sys.argv[1]=='interior':interior(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='crest':crest(*map(Path,sys.argv[2:]))
    else:leaves(*map(Path,sys.argv[1:]))
