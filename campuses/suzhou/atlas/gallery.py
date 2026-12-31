"""Render named stills from the reopened, checked Suzhou.blend.

A collection of camera gates, not a folder scan. Records tie each PNG and its
smaller viewing derivatives to a real Cycles run, an inspected camera, a Blender
readback and the SJ01 assembly. Runs never edit a source project.
"""
import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import subprocess
import sys

from PIL import Image,ImageStat

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from records import BASE,digest,read,require


@dataclass(frozen=True)
class Batch:
    subject:str
    frames:tuple
    width:int=1280
    height:int=720
    samples:int=10
    light:str='studio'
    exposure:float|None=None

    def names(self):
        return [k for k,_,_ in self.frames]

    def options(self):
        args=['-w',str(self.width),'--height',str(self.height),'-s',str(self.samples)]
        if self.light in ('road_dusk','field_dusk'):
            args.append('--'+self.light.replace('_','-'))
        elif self.light!='studio':
            require(self.light.startswith('summer_'),self.light)
            args.extend(['--summer-hour',self.light.split('_')[1]])
        if self.exposure is not None:args.extend(['--exposure',str(self.exposure)])
        return args


# The values in the photo batches are the source aspect ratios. Keep the
# horizontal field of view and optical offset, even for the portrait gates.
SETS={
    'air':Batch('校园鸟瞰',(
        ('All','两区与庄里山','由南向北看整校，西区在画面左侧，东区在右侧。山林通道连接两区。校外地块和远处住宅为概化体量。'),
        ('RidgeAbove','南雍楼的中央山脊','从坡脚上空向北看覆土、长采光带与两道横跨的连桥。'),
        ('MealSky','十七食堂临河双厅','桥下通道串起沿河两座餐厅。对照二层的转折、金属挑檐和一层步行尺度。'),
        ('SouthAir','西区科研组团','从南侧回望科研院落、图书馆和两侧生活组团。'),
        ('RenRoadUAV','沿濯缨大道转弯','从生活区路口斜看餐厅与仁园。对照校图标点与实际量体的区别。'),
        ('PuAir','朴园上空','宿舍的高低体量、院心和外围步道。外窗与阳台按重复模数组织。')
    ),1344,756),
    'courts':Batch('南雍楼七院',(
        ('Brook','01　西北院 · 砂石带','从踏石和砂带一侧望向廊下，树位与铺装为推定。此前放在这座院的水景已移到西南院入口。'),
        ('BambooShade','02　西中院 · 竹径','从步行高度看竹丛、玻璃与架空层。照片没有可识别的门牌，竹院位置为推定。'),
        ('WestThree','03　西南院','从院心向玻璃廊和两侧教室看。沿山一侧入口的石池见摄影复核 A16 左幅。'),
        ('Light','04　中央光廊','屋脊下的采光缝、悬梯、座阶与不同标高的平台。'),
        ('CourtEast','05　东北院','从地面回望教学翼，上层实体与架空廊道在此交接。'),
        ('EastMiddle','06　东中院','从东西向过街廊向东看。桥下仍保留贯穿两边的平层步道。'),
        ('CourtSouth','07　东南院','从院内望向教学翼和场边方向。七院行程从这里继续往南翼电梯。')
    )),
    'ridge':Batch('南雍楼内外',(
        ('SouthRise','从南端阶梯望向坡顶','阶梯穿过檐下，沿覆土屋面上行。参看平剖面中的室内外高度差。'),
        ('LinkTop','四层连桥','两道横桥均接四层。封闭部分、桥身断面和细部收口有推定。'),
        ('LinkPorch','北桥下方','自桥下向坡顶看，观察底板、覆土坡面和踏步间的净空。净高随横向位置变化。'),
        ('MoonAxis','月洞门向南','对照入口、月洞、木平台和后方玻璃隔断叠合的层次。'),
        ('ArcSeats','悬梯下的座阶','沿曲面边缘看座阶、灯带与反檐。局部铺装、灯光为重建。'),
        ('ParkCourt','下沉庭院','从下沉层向上望连桥。车库、庭院和报告厅地下部分采用不同的停靠高度。'),
        ('ReportRear','报告厅 · 由后排看舞台','斜坡、排座和舞台可分层检查。席位数量和层高是模型取值。'),
        ('LabBoard','共享机房 · 由讲台看排桌','检查桌间通道、屏幕与场边转角采光。家具按空间推定。')
    )),
    'link':Batch('摄影复核',(
        ('LinkA19','A19　沿坡向北看连桥','相机接近水平，移轴使主点落在图心下方。按竣工摄影拟合取景，复核四层桥身与竖梃。'),
    ),1014,796,13),
    'north':Batch('摄影复核',(
        ('LinkG08','G08　从生活区回看南雍楼','按约 50 mm 的较窄视角反向复核两道连桥。以桥身与窗梃为准，和北门细部的局部解算有差异。'),
    ),1070,713,12),
    'road':Batch('摄影复核',(
        ('RoadA12','A12　沿山路的转折','斜向观察低翼椭圆厅端墙、折面和遮阳屏。竖向主点偏移，暮光为近似布光。'),
    ),1080,742,14,'road_dusk'),
    'field':Batch('摄影复核',(
        ('FieldA13','A13　运动场回望阶梯与山墙','广角移轴模型。按两侧山墙与看台入口复核比例。傍晚天空和灯光为程序生成。'),
    ),1080,681,14,'field_dusk'),
    'runway':Batch('摄影复核',(
        ('FieldV127','V127　跑道斜望南雍楼','按校方影片的一帧拟合斜视机位，和正面摄影共同复核挑檐、山墙与看台。'),
    ),1920,1080,9),
    'lawn':Batch('摄影复核',(
        ('CourtA14','A14　广场向南雍楼北门','从较低机位看北门砖柱、廊下与铺地。人工照明和天光均为模拟。'),
    ),1080,729,14,'road_dusk'),
    'entry':Batch('摄影复核',(
        ('CourtG08','G08　北门高位斜视','依北门与前庭的各个控制点解算，实景与 G08 连桥视图同源。两套相机局部拟合不能合计成两次独立观测。'),
    ),1070,713,12),
    'square':Batch('摄影复核',(
        ('CourtG15','G15　北门横向展开','以宽画幅复核首层洞口、窗带和前庭两侧收边。门前铺地与植物按估计布置。'),
    ),1280,590,12),
    'pool':Batch('摄影复核',(
        ('PoolA16','A16 左幅　西南院石池','西立面的折屏遮住一段玻璃廊。以斜伸的红板、廊顶和远处窗列辨认山侧入口。'),
    ),527,563,18),
    'bamboo':Batch('摄影复核',(
        ('GroveA16','A16 右幅　竹林与门廊','按右半幅的门厅和外廊估计广角取景，靠近画框处形变较大。院落定位与种植仍可调整。'),
    ),546,563,18),
    'east':Batch('东区与沿河生活区',(
        ('At44','东门 · 题名石','从道路对侧看题名石、两侧岗亭和后方天枢楼。入口通行方式按模型假设处理。'),
        ('WestShift','天枢楼 · 西立面','从门前绿地看折面上部、通透首层与红色门洞。保留竖向移轴。'),
        ('ForumPhoto','元和楼 · 户外阶梯','从露天广场向南看弧幕墙、黑色墙面与对面的室外阶梯。'),
        ('RenPhoto','仁园 · 甲乙之间','斜向看院路、连廊与另一侧的窗格。各楼的窗列、阳台和树位为估算。'),
        ('At37','十七食堂 · 南厅','从南面过廊看入口与临河餐厅，门厅、取餐和餐桌空间按门窗与外壳估计。'),
        ('RenRoadBridge','十七食堂 · 桥下步道','从沿河一侧看架空的二层平台与通往餐厅的楼梯。沿道路看回两厅可辨认外檐的转折。'),
        ('TechCross','科创大厦 · 东西长廊','从连接两翼的通廊向另一侧看。首层与连廊的房间分隔仍有推定。')
    )),
    'west':Batch('西区教学与科研',(
        ('At47','西门 · 分流岛','从校外道路回望题名与抬杆。分流岛的位置结合斜视画面估算。'),
        ('LibraryPass','图书馆 · 南面广场','前景草地与周边楼群用于判断尺度。近处的楼体与远处的书塔在画面上相接。'),
        ('LibraryRead','图书馆 · 窗边阅览区','阅读桌、人物和室外采光。室内布置按空间推定，可在跨层行程中进入。'),
        ('TeachingBridge','教学楼 · 环廊','从廊内看两侧门洞与柱网的开合。走廊家具和灯具为示意。'),
        ('OfficeAir','行政楼 · 西南俯视','沿院前台阶看三面建筑与北侧塔楼。远处可见庄里山。'),
        ('ArchSpan','隔湖看大礼堂','从湖心亭向北望大礼堂。利用水面上的视线观察长檐、竖窗和基座。'),
        ('QuadFront','科研综合体一 · 南院','回看南面院内的折角与窗间墙。可与整栋的无遮挡立面一起查阅。'),
        ('ConfLobby','国际学术交流中心 · 大厅','从接待区朝天光顶内侧看，厅内隔断、灯具与细部按公开空间线索推定。')
    )),
    'community':Batch('生活与运动',(
        ('At26','朴园 · 石景水院','由院心朝宿舍前庭看，近处踏步和石景与上方住宅体量同框。'),
        ('At36','十六食堂 · 候餐区','沿弧形餐厅看取餐区与桌椅。室内隔断、桌位和灯具为示意。'),
        ('At31','大学生活动中心 · 南廊','从广场看连续的弧形外廊、红色竖片和两端塔体。'),
        ('At30','体育馆 · 主场端线','从场地端线检查篮架、看台和桁架的位置。看台尺寸与座数均为重建值。'),
        ('FieldWestPhoto','西区运动场 · 看台正面','从中线看红白相间的屏面、场边入口和两侧看台。远处网孔与细格可能被画幅采样合并。'),
        ('At29','游泳馆 · 池厅入口','透过隔断看泳道、对侧看台和屋架。可切换到玻璃背后的构件检查位置。')
    )),
    'park':Batch('山体与水系',(
        ('HillPath','庄里山 · 望湖亭','沿山脊步道望亭顶。踏面随山势分段，栏杆、细部和林冠按山体尺度估计。'),
        ('ArchTop','丽泽湖 · 湖心亭','从弧桥一侧看水面、岸线与对岸建筑。水面倒影由 Cycles 计算。'),
        ('At53','魁星湖南段 · 东岸栈桥','由陆侧入口沿木栈桥向西看山坡和水边植被。沿岸树位和水位有季节变化。'),
        ('KReveal','魁星湖 · 从湖面回望','从水面上方看木平台与芦滩，保留东岸树冠和山侧植被的遮挡。')
    )),
}


def verify_source(root):
    project=root/'blend/Suzhou.blend'
    site=root/'site'
    assembly=read(site/'campus.json')
    checks=read(root/'qa/blend_site/checks.json')
    [whole]=checks['items']
    require(checks['blender'].startswith('4.5.16') and whole['filename']==project.name and
            whole['sha256']==digest(project) and whole['triangles']==assembly['summary']['triangles']
            and whole['framing']['count']==len(assembly['cameras']) and not whole['missing'],
            'readback of the same Blender assembly is required')
    link=read(root/'qa/final-exchange.json')
    model=digest(site/'mesh.bin')
    scene=digest(site/'campus.json')
    require(link['scene']==scene and link['model']==model,'different export')
    names=[]
    gates=assembly['meta']['photo_gates']
    for batch in SETS.values():
        for name in batch.names():
            require(name in assembly['cameras'] and name not in names,name)
            if name in gates:
                require([batch.width,batch.height]==gates[name],(name,gates[name]))
            names.append(name)
    return assembly,dict(project=whole['sha256'],model=model,scene=scene,blender=checks['blender'])


def render(root,bpy,group,jobs):
    source,meta=verify_source(root)
    for which in group:
        batch=SETS[which]
        folder=root/'cycles'/which
        cli=[bpy,'-I',BASE/'campus/render.py',root/'blend/Suzhou.blend',folder,
             *batch.names(),*batch.options(),'-j',str(jobs)]
        print('Cycles group',which,*batch.names(),flush=True)
        subprocess.run(cli,check=True)
        # A render command opens the project read-only. Also verify on disk.
        require(digest(root/'blend/Suzhou.blend')==meta['project'],'project changed')
        series(root,which,source)


def series(root,which,source,subset=None,study=None,receipt=None,*,trial=None):
    batch=SETS[which]
    folder=root/'cycles'/which
    rows=[json.loads(s) for s in (folder/'renders.jsonl').read_text().splitlines()]
    tail={}
    continuation=trial or folder/'continued.json'
    if continuation.is_file():
        from continuation import verified
        extra,tail=verified(root,which,batch.names(),rows,continuation)
        rows+=extra
    if subset:
        rows=[s for s in rows if s['view'] in subset]
    fields=[f for f in batch.frames if not subset or f[0] in subset]
    require([s['view'] for s in rows]==[f[0] for f in fields],('incomplete',which))
    frames=[]
    for row,(name,title,note) in zip(rows,fields,strict=True):
        where=folder
        provenance={}
        if name in tail:
            where=folder/tail[name]
            provenance.update(continuation=tail[name],resumed=digest(continuation))
        if receipt and name in receipt['images']:
            correction=receipt['images'][name]
            require(row==correction['original'],'original capture changed')
            row=correction['capture']
            where=study/which
            require(row['view']==name and digest(where/(name+'.png'))==correction['after'],
                    'incorrect comparison')
            provenance.update(source_study=receipt['project'],original_png=correction['before'])
            note+=' 同高重叠面已在渲染副本裁切。量距对应原整校。'
        require((row['width'],row['height'],row['samples'])==
                (batch.width,batch.height,batch.samples) and row['denoise'] and row['seconds']>0,name)
        photo=where/(name+'.png')
        require(photo.stat().st_size==row['bytes'] and row['bytes']>10000,name)
        lighting=batch.light
        if lighting.startswith('summer_'):
            require(isinstance(row['solar'],list) and len(row['solar'])==3 and
                    abs(math.hypot(*row['solar'])-1)<.0001 and row['solar'][2]>0,name)
        else:
            require(row['solar']==(None if lighting=='studio' else lighting),name)
        exposure=batch.exposure
        if exposure is None:exposure=1.14 if lighting.endswith('_dusk') else .075
        require(abs(row['exposure']-exposure)<.001,(name,row['exposure']))
        with Image.open(photo) as png:
            require(png.format=='PNG' and png.size==(batch.width,batch.height),name)
            light=ImageStat.Stat(png.convert('L'))
            require(7<light.mean[0]<246 and light.stddev[0]>9,'inspect lighting '+name)
        view=source['cameras'][name]
        frames.append(dict(camera=name,category=batch.subject,title=title,note=note,
                           capture=row,lighting=lighting,batch=which,png_sha256=digest(photo),
                           luminance=round(light.mean[0],2),stddev=round(light.stddev[0],2),
                           pose=view,**provenance))
    return frames


def save(image,file,quality):
    with file.open('xb') as stream:image.save(stream,'JPEG',quality=quality,subsampling=0,optimize=True)
    with Image.open(file) as check:
        require(check.size==image.size and check.format=='JPEG',file)
        check.verify()
    return digest(file)


def assemble(root,out,subset=None,study=None):
    data,record=verify_source(root)
    receipt=None
    if study:
        from trimcheck import checked
        receipt=checked(root,study)
        record.update(study=dict(project=receipt['project'],capture=digest(study/'capture.json'),
                        source=receipt['source'],patch=receipt['patch']))
    frames=[f for group,batch in SETS.items() if not subset or set(batch.names())&set(subset)
            for f in series(root,group,data,subset,study,receipt)]
    require(len(frames)==len(subset) if subset else len(frames)>=20,'incomplete selection')
    out.mkdir()
    (out/'thumb').mkdir()
    for f in frames:
        name=f['camera']
        where=study if 'source_study' in f else root/'cycles'
        branch='' if 'source_study' in f else f.get('continuation','')
        photo=where/f['batch']/branch/(name+'.png')
        require(digest(photo)==f['png_sha256'] and not photo.is_symlink(),photo)
        with Image.open(photo) as png:im=png.convert('RGB')
        dst=name+'.jpg'
        f.update(file=dst,sha256=save(im,out/dst,96))
        im.thumbnail((384,256),Image.Resampling.LANCZOS)
        t='thumb/'+dst
        f.update(thumb=t,thumb_sha256=save(im,out/t,88))
    record.update(items=frames,engine='Cycles CPU',preview=bool(subset),
                  render_source=digest(BASE/'campus/render.py'))
    with (out/'index.json').open('x') as stream:
        json.dump(record,stream,ensure_ascii=False,indent=1,allow_nan=False)
        stream.write('\n')
    print('frames',len(frames),'gallery sha256',digest(out/'index.json'))


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('root',type=Path)
    a.add_argument('--bpy',type=Path,default=Path('.venv-bpy/bin/python'))
    a.add_argument('--jobs',type=int,default=2,choices=range(1,5))
    a.add_argument('--subset',nargs='+',help='Layout checks only. A subset will not pass release.')
    a.add_argument('--study',type=Path,help='Use approved same-camera renders from a Cycles copy.')
    action=a.add_mutually_exclusive_group(required=True)
    action.add_argument('--render',nargs='+',choices=SETS)
    action.add_argument('--assemble',type=Path)
    action.add_argument('--check',nargs='*',choices=SETS)
    args=a.parse_args()
    if args.study and not args.assemble:a.error('--study requires --assemble')
    if args.render:render(args.root,args.bpy,args.render,args.jobs)
    elif args.assemble:assemble(args.root,args.assemble,args.subset,args.study)
    else:
        source,record=verify_source(args.root)
        print(record)
        for k in args.check:
            for f in series(args.root,k,source):print(f['camera'],f['luminance'],f['stddev'])
