# 仙林公教楼一区、二区与思善堂

本轮为可选精修。两个教学组复用 landmarks 的底图、层级、材质管理和六个 OSM 占地 ID。仅 --classroom 开启时替换教学组，旧方案可原参数复建。相机、轨迹、天光和审片地面不写进资产库。

## 复建和复核

在仓库根目录运行。按 [landmarks](../landmarks/README.md) 准备本期 VECTORS、Blender 4.5 LTS、GIS Python 和系统字体 fonts-noto-cjk。校方照片、手写字模和网站资料都不是构建所需文件。下列命令在一个新目录内按原方案和新方案各构建一次，用同一套机位审图。

```sh
set -eu
mkdir -p private/xianlin
d=$(mktemp -d private/xianlin/teaching-XXXXXX)
l=campuses/xianlin/landmarks
s=campuses/xianlin/teaching
p=.venv/bin/python
b=.venv-bpy/bin/python
"$p" -I "$l/prepare.py" "${VECTORS:?请设定本期 vectors.json 路径}" "$d/plates.json" "$d/landmarks.json"
"$b" -I "$l/build.py" "$d/plates.json" "$d/previous.blend" --film --gym-survey
"$b" -I "$l/build.py" "$d/plates.json" "$d/landmarks.blend" --film --gym-survey --classroom
"$b" -I "$l/check.py" "$d/landmarks.blend" "$d/landmarks.json" "$d/validation.json"
"$p" -I "$l/windows.py" "$d/landmarks.blend" "$d/windows.json"
"$b" -I "$s/guard.py" "$d/previous.blend" "$d/landmarks.blend" "$d/delta.json"
"$p" -I "$s/fit.py" "$d/plates.json" "$d/lens.json"
"$b" -I "$s/verify.py" "$d/landmarks.blend" "$d/lens.json" "$d/clearance.json"
```

只做局部试片可在两次 build.py 后均加组名 teach1 teach2，同时跳过只适用于完整库的 check.py。guard.py 对各组的几何、UV0、材质名和槽位、变换、底图 ID 和文字作摘要，要求只改变两个教学组。两次应使用相同的其余选项与铭牌工序。若追加其他精修开关，需在前后两版同时启用。

以下两组命令分别复算高度假设及渲染。第一组用 [2021 航拍标定](../registration/README.md) 输出的原坐标 cameras.json。第二组需要 [总装](../campus/) 固定的三幅 2K HDR。首次读取会按总装清单核验摘要。单线程 Cycles 的太阳和 HDR 与总装共用，另加临时平地。只显示两个公教组，不含主场景道路、车辆、树木、远景或大气合成。

```sh
"$p" -I "$s/measure.py" "$d/plates.json" "${CAMERAS:?请设为原航测 cameras.json}" "$d/scale.json"
"$b" -I "$s/shot.py" "$d/previous.blend" "$d/lens.json" "${MAPS:?指向 HDR 目录}" "$d/old" 480 3 P27 S1 S3 east
"$b" -I "$s/shot.py" "$d/landmarks.blend" "$d/lens.json" "$MAPS" "$d/views" 480 3 P27 S1 S3 east court booths lecture lectern @1 @378 @574 @783 @878 @986 @1180 @1272
```

## 建筑、入口和轨迹

- XY 为 EPSG:32650 减 n1985941955 的 (684449.827971, 3554970.995897)，底图为 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。Z 由教学组地坪起算。两组须同地坪高度。总装对物体和机位只加一次地坪高差。图书馆自身的平移不能用于这里。
- 建筑主轴近似相同。一区 r2531860 参考中心 (−49.61144, −257.55156)，逆时针偏转 0.175835 rad。二区 r2531861 参考中心 (−102.57618, −178.17881)，偏转 0.174422 rad。层面为 0、3.80、7.60、11.50、15.40、19.30 m。两座主楼上口 21.30 m，屋面设备可更高。矩形化主轮廓、内庭孔和楼板服务于分窗与通行，安装前需复查地坪、护栏、接缝和道路。
- 二区北阶、一区至二区连桥、二区东侧引桥分别接 w672579640、w672579642 和 w1518303612。总装跳过三组通用桥几何。思善堂的入口阶梯 w1518303614 和 w1518303613 的抬升铺地由模型提供。保留地面路网，w1518303615 沿平台下方通行。未实测坡度净空，不能作无障碍或消防依据。
- lens.json 内 places 为主要落点，cameras 给出以水平 36 mm 为准的机位，shift、roll_rad 参见总装 studio.py。walk.frames 含 1,272 组 eye、aim、lens，24 fps、53 秒、16:9。镜头从二区北侧步道，经四跑 48 级外阶至三层入口，再右转入走廊，穿过敞开的后门进入教室中间走道。@1 为第一帧。建议抽查 @1、@378、@574、@783、@878、@986、@1180、@1272。这里交付的是路径和抽帧验证，未逐帧检查合成片。
- verify.py 在重开网格后检查每帧三处向下脚点、三层身体横向各四条射线、相机中心及四个视锥角、帧间线段，共 26,711 条。身体半径 0.32 m，近景检查至 0.142 m。台阶采用平滑眼高。检查结果不包含总装树木和动态人车，不能替代全场碰撞。另以 Blender 自身投影复查 32 个点的摄影约定，像差是 GIS 与 Blender 的数学一致性检查。
- 主墙为深窗洞、错缝陶色窗裙、窄灰石框与双层浅色基座。底层廊柱、朗读亭、声学吊片、投影白板、帘褶、双人课桌和台地均为几何。大窗、中侧廊、座椅和花池采用共享网格。使用两米一重复的局部投影 UV0、薄玻璃和程序化表面，需要贴图时应另做烘焙和独占 UV。其余室内主要服务透窗观看。Unity 和 UE5 未实机验收。

## 照片配准与尺寸分歧

| 机位 | 来源 | 拟合点及 RMS | 辅助点及 RMS |
| --- | --- | --- | --- |
| P27，北侧斜俯 | [KrUDSO4，南大仙林教学楼](https://commons.wikimedia.org/wiki/File:南大仙林教学楼.jpg)，3648 × 2736 | 7 点，5.18 px | 4 点，10.84 px |
| S1，南面通廊 | [南京大学建筑规划设计研究院，公教楼第 1 图](http://www.adinju.com/projectpost.php?id=86)，1500 × 1208 | 7 点，5.17 px | 3 点，8.71 px |
| S3，思善堂东北侧 | 同项目第 3 图，1500 × 1122 | 8 点，17.96 px | 3 点，15.37 px |

像素原点为原图左上。辅助点不参加该次姿态拟合，但使用同一张照片研究了分格和轮廓，因此不能当作独立测量。S1 与 S3 先假设建筑摄影经过竖直校正，允许纵向偏移。S3 两座主楼远角仍有约 25–41 px 的残差。east、court、lecture、booths 等均为解释设计的观察机位，不作摄影测量。

1. 二区用 P27 的 EXIF 和北面 18 跨、灰框顶底投影，控制外包框 77.01 × 61.61 m。放开檐口和灰框底标高重算得到 21.43 与 7.06 m。将平面假设改为 75 × 60 或 79 × 63 m，拟合檐口分别为 20.87、21.96 m。设计院南面照片横向模数约 90 px，垂直总高约 490 px，若按每跨 4 m 则约 21.8 m。模型两组暂用 21.30 m 及 6.85 m，北入口落台 7.60 m，首跑位置沿用底图，顶端中心向东微调约 0.65 m。
2. [航测留出点](../registration/README.md) teach1SW、teach2SW 相对采用的 −1.41 m 地坪仅有 18.90、19.46 m，与主楼模型矛盾。一区、二区均缺竣工标高，一区还借用二区模数。后续应优先实测地坪、檐高和桥面高程。本轮高度取值优先近景开间与层高，还不能作为场地绝对高度。
3. 思善堂位于一区和二区之间的连体裙房 w189263726。2021 年 XL_01、XL_08 四角交会支持约 12.4 × 21 m 的塔体，向南延伸至一区局部 Y 约 58–59 m，楼高约 18.6–18.8 m。模型按底图北沿 Y=81.22 及设计院侧影延至 Y=60 m，主体高 19.76 m、玻璃盒底 6.04 m，入口平台高 1.70 m。台阶与平台宽度需要现场复测。

## 内装和字样依据

- [校方全景 3-05、3-06](https://vr.nju.edu.cn/) 显示北楼东向“思源楼”、双跑平台和南侧过街天桥。[教务通知](https://jw.nju.edu.cn/00/2b/c26263a852011/page.htm) 与 [早年命名报道](https://www.nju.edu.cn/info/3181/7681.htm) 对楼名、南北和分区的对应有出入。延续底图一区、二区组织，外墙按可辨实景排“思源楼”“思善堂”，北侧横书“教学楼”来自 P27 旧照，现状待查。无额外输入时，三个字样以 Noto Serif CJK Bold 重排。本地研究版分别校核[思善堂](lantern/README.md)与另两组壁字。
- [校方两座朗读亭和教学楼中庭照片](https://www.nju.edu.cn/info/3341/340131.htm) 给出白色圆角隔音舱、透明门、弧角吊顶、球灯、木台、花箱及遮阳伞。参考 [考试巡视中的庭院](https://www.nju.edu.cn/info/1055/391351.htm) 和 [教室门口](https://www.nju.edu.cn/info/1055/490491.htm) 处理铺地、墙面终端和条栅吊顶。考试的三个考点不一定是同一栋。
- [仙林教学楼教师教学竞赛](https://www.nju.edu.cn/info/1055/426201.htm)、[往届比赛](https://www.nju.edu.cn/info/3181/90741.htm)、[仙Ⅱ-311 听课](https://www.nju.edu.cn/info/3181/19521.htm) 提供投影白板、录播设备、移动讲台、窗帘和教室类型。[智慧教室改造](https://www.nju.edu.cn/info/1055/459451.htm) 仅作课桌材料参考。当前模型的 56 座、三层北侧房间位置、隔音舱及中庭休息区落位属于推测，不冠以实际房号或认定为特定教室。未取得可公开使用的竣工平面图。照片只用于目视和量测。


## 合并两轮增量时

若从已带体育馆与同一批铭牌的上一版直接比较，同时加入[星云楼精修](../east/museum/README.md)，新命令改为 `build.py … --film --gym-survey --classroom --conference`，两端用同一批铭牌的相同工序。对应 `guard.py PRIOR.blend CURRENT.blend DELTA.json --conference` 要求变化恰好只有 xl_hero_teach1、xl_hero_teach2 和 xl_hero_conference。单验教学时不传该比较开关。

本次两个教学组独立回读有 1,043 个物体，45 个网格数据块，94,900 个独立顶点，146,764 个独立三角形，实例展开为 527,232 个三角形。两个组内的 3,070 个大玻璃面未发现共面冲突。走廊与教室路径的支撑距离为 1.430–1.616 m，峰值相机速度 1.283 m/s，转向峰值 18.431°/s。摄影模型复核最大差值约 0.0016 px。

## 东北转角

[思善堂](lantern/README.md)在楼群基线上替换转角塔身。设计院照片和跨三面的全景给出不同机高的近景复核，支持门洞转弯、北侧与东侧外阶和竖排题名检查。整校装配与淮安楼共用一次工程派生。

## 公教二区的两面字牌

两块牌都刻有“楼”字，笔法不同。北侧“教学楼”参考 [KrUDSO4 拍摄的 2010 年旧照](https://commons.wikimedia.org/wiki/File:南大仙林教学楼.jpg)，东侧“思源楼”参考[校方全景](https://vr.nju.edu.cn/)的 xl-3-05 右面。用各自的照片恢复字间距、笔锋、转折粗细与内孔。保留四个分离的金属网格，深度均暂取 36 mm。北侧横书宽约 7.450 m、高 1.185 m。东侧三字各宽约 0.900、0.877 和 1.015 m。这些尺寸按模型的窗格和梁顶推得。横书是否保留至今需要近照。

- 北侧 3648 × 2736 画面拟合用 7 点，重投影均方根误差 5.18 px，另 4 点为 10.84 px。东侧全景面按 2560 × 2560 计算，用 20 个窗角拟合，均方根误差 3.32 px。没有把右端墙角放进拟合。
- 同一个东面解在东北角的残差为 (+90.80, +16.32) px。反投到立面向右和向上分别约 −3.52、−0.35 m。局部空白墙段和窗格外推不一致。只在读字处使用该墙角基准，保留墙宽、挂载、窗列和所有其他立面。下一次先补齐侧面开间和翼端进深。
- 两幅实景按各自金属正面校正，每字读取 1.6 m 见方，按 400 × 400 网格记录。放大不会恢复笔锋的原始分辨率。逐笔记录中心及可变半径，再沿法线微调，以每字局部灰度中位数上方 12、18、24 级分别比较掩膜。旧字先居中并匹配新外框，尽量排除字宽和落位的影响。中档阈值下六字平均交并比从 0.316 升到 0.626。新字在三个阈值下的均值依次为 0.620、0.626、0.588。这是选用原照的拟合度。反光、阴影、暗笔与泛白的影响尤其大，不能直接和其他题名的拓印得分排序。

### 复建与换版

只在有权使用资料的本地工作区执行。北面旧照及由其衍生的透视校正、轮廓与相应立体部分沿用 [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)，注明上列出处和修改。东侧全景与转写另受资料权利限制。不要将输入或输出放进公共仓库。

从已经完成原来九处换字的便携工程继续，设 `PORTABLE` 为旧版文件夹，`PADS` 为对应的 `landscape/grid/pads.json`。先在另一目录准备 `draft.json`，其中 `glyphs` 为依次排列的六个 `[文字, 笔画数组]`。每笔平铺 `u,v,半径` 三元组，原点为左上，单位为工作像素。命令假设有 p27.jpg、全景的两个原始瓦片和手写草稿。若已取得便携包的 `Teaching/Ink.json`，可将该文件传给 outline.py，略过读取影像和调整笔迹。此时也可略过基于原照的 proof.py。

```bash
set -euo pipefail
s=campuses/xianlin/teaching/plaques
p=.venv/bin/python
b=.venv-bpy/bin/python
mkdir -p private/xianlin
out=$(mktemp -d private/xianlin/plate-XXXXXX)
"$p" -I "$s/sign_planes.py" "$P27" "$VR_TILES" "$out/planes"
"$p" -I "$s/adjust.py" "$DRAFT" "$out/planes" "$out/Ink.json"
"$p" -I "$s/outline.py" "$out/Ink.json" "$out/pattern.json"
"$b" -I "$s/install.py" -- "$PORTABLE" "$out/pattern.json" "$out/edition" "$out/read"
"$p" -I "$s/proof.py" "$out/planes" "$out/read" "$out/proof"
"$b" -I "$s/sight.py" -- "$PORTABLE" "$out/edition" "$out/read" "$out/mount" --size 1680 --samples 20
m=campuses/xianlin/inscription/metal
"$b" -I "$m/relief.py" "$out/edition/Libraries" "$PADS" "$out/exchange" --teaching
"$b" -I "$m/imported.py" "$out/exchange" --campus "$out/edition/Xianlin.blend"
"$p" -I "$m/gallery.py" "$out/exchange" "$out/Letters.html" --teaching "$out/proof" "$out/mount"
```

要对照之前的字牌，再给 gallery.py 添加原有的 `--scores` 和 `--cycles` 两组参数。便携包的新版主文件与十一组查看器配套。先前导出的电影、实时沙盘、全景及公开样片可能仍显示转写字。原件哈希、笔迹文件摘要、另 436 个网格与 6,170 个对象的回读比对保留在换版记录中。集体 GLB 和十一份单组 GLB 均用 Blender 重新导入，并逐个用 Khronos glTF Validator 校核。共 15 个网格，33,328 个三角形，整组挂载回读最大偏差约 0.0144 mm。未在目标引擎中验证。

要查看同机位的早期植被推演，使用 `campus/render.py` 的 Teach_P27 相机和 `--teaching-2010`，旧照对应区域仅按分段距离调整树冠和树高，树根保留。该项不重建每株树的历史树龄。

## 在同一个机位复拍 2010 年的楼顶和楼前自行车

[KrUDSO4，南大仙林教学楼，CC BY-SA 3.0](https://commons.wikimedia.org/wiki/File:南大仙林教学楼.jpg) 是年代明确的北向旧照。这里保留 3,648 × 2,736 的原始画幅坐标。标注、尺寸推演和相应造型按 [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) 保留出处和修改说明。后续摄影请另核实屋顶设施、树龄与停放方式。此项只在指定机位复拍时加载。

[旧照测量与建模](roofline.py)沿用 P27 定姿。用 8 个椭圆的中心、长径、短长轴比与方向估算碟形天线。先给定口缘中心高度，将像素射线交至这一水平面，再用主视线和椭圆朝向确定近似法线，最后把圆周投回原图调整直径。3 面大碟的估计直径为 4.33 至 4.43 米。重新投影时，8 个口缘包围盒中心与输入点的差值均小于 0.32 像素。这一数值只验证造型按指定方式放回图中。单张照片不能唯一确定实际口径、支架高度或方位。

在同一局部坐标里补屋顶内侧浅色收边、细栏与设备外机。北面削减部分近树的树高和冠幅，保持原树根。自行车停放范围按照片带状布局估计，在现有道路外，保留楼梯出口和树池空当。临时铺地裁到已有地表三角形，按前后轮接地点求车架俯仰。本轮放置 42 辆车，车款和数量只表示密度。光照方向按两面墙与路面的相对亮度调试。可先看无增设构件的 `--teaching-2010`，再对照下列输出。

```bash
# out 和 work 对应整校构建目录及新建的工作目录。
x=campuses/xianlin
.venv/bin/python -I "$x/teaching/roofline.py" "$out" "$work/p27-layers"
.venv-bpy/bin/python -I "$x/campus/render.py" "$out/campus/Xianlin.blend" \
  "$work/p27-period" Teach_P27 --teaching-set "$work/p27-layers" \
  -w 2112 -s 20 --frame 578
```

不带这两个选项时，保留原来的总装年景。要观察新版“教学楼”字形，将渲染命令中的工程换成已完成换字的便携版，在本地授权范围内复核。测量说明仅适用于旧照这个方向，远山、周围住宅、车流和路面现状没有按 2010 年复原。
