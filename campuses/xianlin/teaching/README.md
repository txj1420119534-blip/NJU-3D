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

- [校方全景 3-05、3-06](https://vr.nju.edu.cn/) 显示北楼东向“思源楼”、双跑平台和南侧过街天桥。[教务通知](https://jw.nju.edu.cn/00/2b/c26263a852011/page.htm) 与 [早年命名报道](https://www.nju.edu.cn/info/3181/7681.htm) 对楼名、南北和分区的对应有出入。延续底图一区、二区组织，外墙按可辨实景排“思源楼”“思善堂”，北侧横书“教学楼”来自 P27 旧照，现状待查。三个字样均以 Noto Serif CJK Bold 重排，未复制专有书法。
- [校方两座朗读亭和教学楼中庭照片](https://www.nju.edu.cn/info/3341/340131.htm) 给出白色圆角隔音舱、透明门、弧角吊顶、球灯、木台、花箱及遮阳伞。参考 [考试巡视中的庭院](https://www.nju.edu.cn/info/1055/391351.htm) 和 [教室门口](https://www.nju.edu.cn/info/1055/490491.htm) 处理铺地、墙面终端和条栅吊顶。考试的三个考点不一定是同一栋。
- [仙林教学楼教师教学竞赛](https://www.nju.edu.cn/info/1055/426201.htm)、[往届比赛](https://www.nju.edu.cn/info/3181/90741.htm)、[仙Ⅱ-311 听课](https://www.nju.edu.cn/info/3181/19521.htm) 提供投影白板、录播设备、移动讲台、窗帘和教室类型。[智慧教室改造](https://www.nju.edu.cn/info/1055/459451.htm) 仅作课桌材料参考。当前模型的 56 座、三层北侧房间位置、隔音舱及中庭休息区落位属于推测，不冠以实际房号或认定为特定教室。未取得可公开使用的竣工平面图。照片只用于目视和量测。


## 合并两轮增量时

若从已带体育馆与同一批铭牌的上一版直接比较，同时加入[星云楼精修](../east/museum/README.md)，新命令改为 `build.py … --film --gym-survey --classroom --conference`，两端用同一批铭牌的相同工序。对应 `guard.py PRIOR.blend CURRENT.blend DELTA.json --conference` 要求变化恰好只有 xl_hero_teach1、xl_hero_teach2 和 xl_hero_conference。单验教学时不传该比较开关。

本次两个教学组独立回读有 1,043 个物体，45 个网格数据块，94,900 个独立顶点，146,764 个独立三角形，实例展开为 527,232 个三角形。两个组内的 3,070 个大玻璃面未发现共面冲突。走廊与教室路径的支撑距离为 1.430–1.616 m，峰值相机速度 1.283 m/s，转向峰值 18.431°/s。摄影模型复核最大差值约 0.0016 px。

## 东北转角

[思善堂](lantern/README.md)在楼群基线上替换转角塔身。设计院照片和跨三面的全景给出不同机高的近景复核，支持门洞转弯、北侧与东侧外阶和竖排题名检查。整校装配与淮安楼共用一次工程派生。
