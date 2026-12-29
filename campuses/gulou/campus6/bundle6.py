"""Store Gulou VI's editable, linked Blender working files in a verified ZIP.

Do not substitute a flattened render cache for a source library. All entries
are new copies and their contents must read back byte-for-byte from the ZIP.
"""
from pathlib import Path
import argparse,json,hashlib,zipfile
from io import BytesIO


def sha(stream):
    h=hashlib.sha256()
    while data:=stream.read(1024*1024):h.update(data)
    return h.hexdigest()


def rd(src):return json.loads(src.read_text(encoding='utf8'))


def guide(head,entry):
    return f"""南京大学鼓楼校区  |  第六稿  |  梧桐深处
NJU-3D · Gulou campus · Blender 4.5.16 LTS

请将整个压缩包解压到同一目录，保留库文件相对位置。
先打开 {entry}，从时间轴第 1 帧开始预览。数字键盘 0 切换摄影机。
空格播放。整校网格较密，建议保持实体材质色显示，有需要再切到渲染视图。
若要改镜头位置或焦点，可在场景中编辑 01 摄影机集合及各自的数据动作。
02 是梧桐叶的空间轨迹，03 是大礼堂幻灯、银幕与机架。
04 是中大路上的自行车和学生，车轮、曲柄、踏板、衣着和各段肢体可分别修改。
画幅 2048 × 864，每秒 24 帧。影片正片 5742 帧。片尾图卡另行合成。
Blender 里帧号从 1 开始，轨迹文件的片段范围从 0 开始且不含 stop。
时间轴和片段的对应关系见 数据/edit.json。

建筑和景观分库
    campus.blend    场地总装与布局，摄影文件引用此库
    north.blend     北大楼及内部空间
    hall.blend      大礼堂
    museum.blend    校史博物馆
    west.blend      西大楼
    east.blend      东大楼
    quads.blend     东南楼、西南楼和四栋旧舍
    district.blend  其余 120 栋分级立面
    public.blend    公共空间和纪念物
    street.blend    林荫道与街具
    context.blend   外围楼群和植物

可直接打开对应库单独修改。建议另存整套工作副本再修改，保留首次下载的原件。
campus.blend 为继承场地，可能仍有上一稿的镜头标记。第六稿 52 镜的剪辑入口是 {entry}。
CPU 电影拍摄程序取实际三角面重新求交，室内照明、风动、玻璃、颗粒、光圈与调色独立计算。
Blender 的 Cycles 工程以重新编辑和布局为主，与影片逐像素有差异。
片中的放映活动、季节、骑车学生与日常物品属于情景设计。建筑层高、非公开区域和内装含推定。

场地单位米。X 向格网东，Y 向格网北，Z 向上。北大楼主楼中心附近地坪为原点。
平面参考 WGS 84 / UTM 50N (EPSG 32650)，垂向非测量高程。请勿用作施工或导航。
素材来源、测绘约束、复建方法见 数据/ 下的说明和源代码库。
分支 dev/gulou/campus-06
https://github.com/txj1420119534-blip/NJU-3D/tree/{head}/campuses/gulou
地图 © OpenStreetMap contributors • https://www.openstreetmap.org/copyright • ODbL 1.0
其中源于 OSM 的地图数据按 ODbL 1.0 提供。贴图表 maps.json 内为 Poly Haven 的 CC0 资源。
https://polyhaven.com/license
不含实景参考照片、下载档案、私人原始资料或运行虚拟环境。
SHA256SUMS.txt 是包内全部其他文件逐一读取的摘要。
"""


def bundle(opt):
    root=opt.file.parent
    audit=rd(opt.file.with_suffix('.audit.json'))
    parent=rd(root/'campus.json')
    expected={x[2:] for x in parent['libraries']}|{'campus.blend'}
    if not expected==set(audit['libraries']):raise ValueError('Dependency tree')
    if (audit['frames'],audit['switches'],audit['leaves'])!=(5742,52,21):
        raise ValueError('Timeline')
    if audit['rider']['sha256']!=rd(opt.rider/'rider.json')['rider']:
        raise ValueError('Bicycle route')
    with (opt.rider/'rider.bin').open('rb') as f:
        if sha(f)!=audit['rider']['sha256']:raise ValueError('Bicycle poses')
    with opt.file.open('rb') as f:
        if sha(f)!=audit['sha256']:raise ValueError('Edited after audit')
    if not opt.out.name.endswith('.zip') or not opt.out.parent.is_dir():raise ValueError('Output')
    source=Path(__file__).resolve().parent
    paths={name:root/name for name in sorted(expected|{opt.file.name})}
    for name in ('camera.txt','edit.json','sweep.json'):
        paths['数据/'+name]=opt.cut/name
    if (opt.cut/'check.txt').is_file():paths['数据/check.txt']=opt.cut/'check.txt'
    for name in ('campus.json','metric.json','district.json','rig.json','garden.json',
                 'siting.json','north-06.json','hall-06.json','museum-06.json','west-06.json',
                 'east-06.json','quads-06.json','library.json','stands.json','court.json'):
        if (root/name).is_file():paths['数据/'+name]=root/name
    if '数据/rig.json' not in paths:paths['数据/rig.json']=opt.cut.parent/'rig.json'
    for name in ('drop.txt','gust.json'):paths['数据/'+name]=opt.wind/name
    for name in ('rider.bin','rider.json','route.json'):paths['数据/'+name]=opt.rider/name
    for name in ('catalogue.csv','sources.csv'):paths['数据/'+name]=source/name
    paths['数据/maps.json']=source.parent/'campus4/maps.json'
    paths['数据/film.audit.json']=opt.file.with_suffix('.audit.json')
    paths['数据/projection.json']=opt.lamp/'projection.json'
    paths['数据/slides.bin']=opt.lamp/'slides.bin'
    for name in ('survey-06.md','craft-06.md','camera-06.md','exchange-06.md'):
        paths['数据/'+name]=source.parent/'notes'/name
    info=guide(opt.head,opt.file.name).encode('utf8')
    check={}
    with zipfile.ZipFile(opt.out,'x',allowZip64=True) as z:
        for name,path in paths.items():
            if path.is_symlink() or not path.is_file() or not path.stat().st_size:
                raise FileNotFoundError(path)
            with path.open('rb') as f:check[name]=sha(f)
            z.write(path,name,compress_type=zipfile.ZIP_STORED if name.endswith('.blend') else zipfile.ZIP_DEFLATED)
            print(name,path.stat().st_size,flush=True)
        z.writestr('打开说明.txt',info)
        check['打开说明.txt']=sha(BytesIO(info))
        record=''.join(f'{v}  {k}\n' for k,v in sorted(check.items()))
        z.writestr('SHA256SUMS.txt',record.encode('utf8'))
    with zipfile.ZipFile(opt.out,'r') as z:
        if len(z.namelist())!=len(check)+1 or z.read('SHA256SUMS.txt').decode()!=record:
            raise ValueError('Archive index')
        for name,h in check.items():
            with z.open(name) as f:
                if sha(f)!=h:raise ValueError(name)
    with opt.out.open('rb') as f:h=sha(f)
    with opt.out.with_suffix('.sha256').open('x') as f:f.write(f'{h}  {opt.out.name}\n')
    print('Verified',opt.out,len(check)+1,opt.out.stat().st_size,h)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('file','cut','wind','lamp','out'):p.add_argument(arg,type=Path)
    p.add_argument('--head',required=True,help='Pushed source revision')
    p.add_argument('--rider',type=Path,required=True)
    bundle(p.parse_args())
