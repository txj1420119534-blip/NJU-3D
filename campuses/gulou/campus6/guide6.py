"""Optional, time-aligned location titles for Gulou VI. No burn-in."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import digest

LOCATIONS=[
('sprig','北大楼 · 爬山虎'),
('star','北大楼 · 屋脊'),
('north','北大楼南立面'),
('aerial','鼓楼校区 · 北园'),
('gate','汉口路校门'),
('arch','入校'),
('canopy','中大路 · 树冠'),
('avenue','梧桐大道'),
('lineage','二源壁'),
('bell','钟亭与小礼拜堂'),
('museum','校史博物馆'),
('lion','校史博物馆 · 石狮'),
('lintel','校史博物馆 · 门额'),
('history','校史博物馆 · 展厅入口'),
('timber','校史博物馆 · 木楼梯'),
('archive','校史博物馆 · 展陈示意'),
('meng','蒙民伟楼'),
('library','汉口路 · 南望'),
('librarydoor','鼓楼校区图书馆'),
('rabe','拉贝故居'),
('eight','南园八舍'),
('tao','陶园'),
('stadium','运动场'),
('observatory','天文楼 · 圆顶'),
('redmaple','天文楼前'),
('basket','林下单车'),
('dorm','甲乙楼'),
('bottle','甲乙楼 · 旧舍情景'),
('office','戊己庚楼 · 办公空间'),
('bronze','百年大鼎'),
('steps','郑钢楼'),
('sunlight','郑钢楼 · 教室'),
('chalk','西南楼'),
('east','东大楼'),
('inscription','东大楼 · 门额'),
('lecture','东大楼 · 阶梯教室'),
('west','西大楼'),
('tiles','西大楼 · 回廊'),
('math','西大楼 · 高厅'),
('memorial','南京大学革命烈士纪念碑'),
('memory','纪念碑 · 石阶'),
('hall','大礼堂'),
('foyer','大礼堂 · 门厅'),
('stalls','大礼堂 · 池座'),
('lectern','大礼堂 · 从讲台回望'),
('balcony','大礼堂 · 楼座'),
('date','北大楼 · 一九一九'),
('threshold','北大楼 · 从树下走向南门'),
('corridor','北大楼 · 走廊'),
('reading','北大楼 · 读书情景'),
('frominside','北大楼 · 从门厅回望'),
('depart','北大楼与城市天际线'),
]


def stamp(frame):
    s,ms=divmod(round(frame*1000/24),1000)
    return f'{s//3600:02d}:{s//60%60:02d}:{s%60:02d},{ms:03d}'


def make(cut,dest):
    edit=json.loads((cut/'edit.json').read_text())
    if edit['hash']!=digest(cut/'camera.txt') or edit['fps']!=24:
        raise ValueError('Unknown shot list')
    lines=[]
    for shot,(name,caption) in zip(edit['shots'],LOCATIONS,strict=True):
        if name!=shot['name']:raise ValueError('Recheck location labels')
        a,b=shot['first'],shot['stop']
        lines.append((a+4,min(b-5,a+69),caption))
        if name=='threshold':
            if b-a!=708:raise ValueError('Stair timing')
            lines.extend([(a+170,a+238,'第一段石阶'),(a+404,a+473,'第二段石阶'),
                          (a+571,a+659,'北大楼 · 门厅')])
    out=[]
    end=-1
    for i,(a,b,title) in enumerate(lines,1):
        if not end<a<b<=edit['frames']:raise ValueError('Time order')
        out.append(f'{i}\n{stamp(a)} --> {stamp(b)}\n{title}\n\n')
        end=b
    with dest.open('x',encoding='utf-8-sig') as fd:fd.write(''.join(out))
    print(len(lines),'titles,',dest,digest(dest))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('cut','output'):p.add_argument(k,type=Path)
    opt=p.parse_args()
    make(opt.cut,opt.output)
