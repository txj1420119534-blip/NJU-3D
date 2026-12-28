# 仙林图书馆单体 01

可进入的五层杜厦图书馆。基线 9f0061e，沿用[两图与地图试配](../du_xia_01/README.md)的米制轴线和南门参考点。主体适合校园远景、临湖与中庭中景，以及二层大厅和书库走查。落成、使用和公开全景分属不同年份，本版着重还原各期均可辨认的空间关系。中庭种植、内装和部分辅门采用推测方案。

[单体交接与五层平面](interchange/README.md)从同一版总装导出 GLB，逐面核对后可在网页或 Blender 打开。公共资产、需要授权的铭牌和原始参考各自保管。

本轮总装使用 `--visitors`。南入口风斗和上部开口经复核，五层楼板的投影面积合计 52,893.055 平方米，按 `slab_areas_m2` 的前五项累加。第六项为屋顶。下文保留早期定位版的面积对照。各版的轮廓面积都不能直接替代竣工建筑面积。

[早期湖岸与灯影](lamps/README.md)按旧照重新估计石岸、灯具及天光。在独立场景切换水位，不会改变整校的岸线和亲水平台。

## 构建

在仓库根目录使用两套既有 Python。第一段离线处理 GIS、拟合照片、裁切楼板和布置家具。第二段在 Blender 4.5.16 LTS 中构建、保存并重开，最后用 Cycles CPU 做选定镜头试拍。输出目录必须是新目录。

```bash
set -eu
mkdir -p build/xianlin
job=$(mktemp -d build/xianlin/library-XXXXXX)
d=campuses/xianlin/library
.venv/bin/python -I "$d/../du_xia_01/block.py" "$job/xyz.json"
.venv/bin/python -I "$d/plan.py" "$job/xyz.json" "$job/plates.json"
.venv-bpy/bin/python -I "$d/build.py" "$job/plates.json" "$job/ready"
.venv-bpy/bin/python -I "$d/render.py" "$job/ready/library.blend" "$job/xyz.json" \
  "$job/views" 520 3 lake front air approach counter desk upper books reading terrace @604 @959 @1272
```

- `library.blend` 含共享网格、原生程序化节点、几何细节与按功能分组的物体。贴图坐标 UV0 按各面主轴投影，1 单位对应 1 m，可重复平铺。独立展开、法线烘焙、低模、碰撞体和引擎导入另需制作。没有外部贴图、字体、参考照片、绝对路径或脚本加载依赖。
- `library.json` 含门槛、楼梯通行线、各镜头、复开统计、三组照片残差与二层闭合环。独立单体的地面和水面仅在试拍时临时加入。与总装衔接时按世界单位矩阵链接 `XL_Library`，另按需链接室内灯 `XL_Library_Lamps` 和机位 `XL_Library_Views`。各机位用 `xl_dx_` 前缀。另有 `XL_Library_Sun`，总装已有太阳时请省略。题字由总装制作。
- `walk.json` 给出 24 fps、53 秒、1,272 帧的位置、目标和焦距。36 mm 水平传感器，16∶9，Z 向上。帧号从 1 起，眼高含在 `eye`，`paths_at_floor` 另存地坪检查线。南阶行走经玻璃门、闸机、中庭东转，再沿总服务台前行。轨迹按阶高平滑，水平视角约 71° 至 82°。独立试拍使用 AgX Medium High Contrast，室内约 −0.34 EV。总装更换环境光后应重新测光。

## 量测依据

1. [校方仙林馆布局](https://lib.nju.edu.cn/gytsg/gzbj/xlg.htm)给出五层平面及功能分区。[开馆平面与标高读数](../du_xia_01/metric/README.md)和 [OpenStreetMap](https://www.openstreetmap.org/relation/14737621) 外圈约束三翼体量与曲面。建筑局部横轴从投影东逆时针转 9.88°，输出 XY 为 EPSG:32650 减节点 1985941955 投影坐标，Z=0 为暂定一层地坪。南入口定位点、高位主门、展厅下门分别记录。一至五层地坪 0、4.80、9.30、13.80、18.30 m，南阶平台 4.75 m，屋面 23.35 m，檐顶约 23.97 m。二层室内、四层、屋面和设备按照片与标高间距推测，均无绝对高程。
2. 二层投影与地图图书馆内外圈的交并比约 0.946，东侧中门对应 OSM 10132414869 的水平差约 0.027 m。两处基准均参与建模，数据反映与底图的一致程度。2009 湖岸照可辨南北两道侧门，门高和位置按照片估算。地图所示中间开口在旧照中不明确，暂保留为第三处通行口。二层南平台与一层展厅轮廓参考平面图，放大的南阶和东侧阶座参考 2021 航拍。
3. [南京大学图书馆高清图库](https://lib.nju.edu.cn/gytsg/xlxgjsgk/xlxgfm.htm)的 [2009 临湖实拍](https://lib.nju.edu.cn/images/xianlin/DSCF0817.JPG) 为 4000 × 2664，可辨东侧错列长窗、暖色窗框、外开扇、第四层平台和字位。[服务台俯视](https://lib.nju.edu.cn/images/xianlin/DSCF0795.JPG)、[服务台看入口](https://lib.nju.edu.cn/images/xianlin/P9020226.JPG)、[阅览室书架](https://lib.nju.edu.cn/images/xianlin/DSC_8006.JPG)、[沙发与走廊](https://lib.nju.edu.cn/images/xianlin/DSC_9224.JPG)用于核对栏板、双层通高、木墙、白色石柱、嵌条地面与照明。层数、290 座报告厅、书库和服务台所在区有文字依据，座席逐排位置、隔间、柱网、书架和吊顶模数仍是估计。
4. [2013 年主立面](https://commons.wikimedia.org/wiki/File:Du_Xia_Library_in_Nanjing_University_Xianlin_Campus_02_2013-05.JPG)、[近正面](https://commons.wikimedia.org/wiki/File:Du_Xia_Library_in_Nanjing_University_Xianlin_Campus_03_2013-05.JPG)、[南阶早期照片](https://commons.wikimedia.org/wiki/File:-_panoramio_-_史氏_(23).jpg)、[校方全景](https://vr.nju.edu.cn/)中杜厦场景 `xl-1-02` 辅助识别西翼斜收、竖梃节距、雨篷框架和东侧台阶。由局部窗格周期估计梳形遮阳片间距约 0.4 m。[东南岸照片](https://commons.wikimedia.org/wiki/File:Duxia_Library_in_NJU_Xianlin_Campus.jpg)可见喷泉及湖边植被。总装负责馆外湖岸。

### 三机位复核

[相机拟合](calibrate.py)只用手读图像坐标、名义轮廓和弱镜头先验。地面机位添加眼高约束。三组照片先按下表宽高缩放，不裁切。重新打开 Blender 后按实际视角投影相同三维点，最大分量差要求低于 0.05 px。原图读点和名义轮廓均有误差。保留点不参与相机拟合，建模时已参照相同影像，不能由此推断外业精度。

| 相机和图源 | 宽 × 高 | 控制点二维 RMS | 主要保留点的水平、竖直偏差，向右下为正 |
|---|---:|---:|---|
| [lake](https://lib.nju.edu.cn/images/xianlin/DSCF0817.JPG) | 1201 × 800 | 3.54 px | 北侧高门 −3.2、+2.1，题字中心 −1.8、−6.4 |
| [front](https://commons.wikimedia.org/wiki/File:杜厦图书馆_-_panoramio.jpg) | 960 × 720 | 3.10 px | 门中心 +10.7、−0.3，题字中心 +13.5、+3.1 |
| [air](https://commons.wikimedia.org/wiki/File:南大仙林校区航拍20211219_09.jpg) | 960 × 720 | 1.40 px | 西侧阶脚 +1.8、+0.2，东侧阶脚 +1.8、−1.2 |

前排南阶在俯视图较吻合，但南面图的门和题字仍有同向偏差。应增加实测南门轴线、南平台进深和檐口标高。顶面设备、朝北院墙和绿化可见性低。临湖机位使用现图湖岸时，近处地面比例超过旧照片，另设 `lakefront` 近镜头以检查栈岸接缝。

地图来源为 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供[筛选底图及衍生地理数据](../du_xia_01/metric/README.md)。校方图片和第三方照片仅供观测。公开源码不分发其像素。

### 单体试拍复查

早期试片暴露了入口展柜贴近行走线、灯名与机位重名造成阅览室空镜以及室内高光发白。已让开展柜，拆分命名并增加镜头视线检测，下调室内曝光。锁定版复看了书库、平台、湖岸、二层廊道、服务台和行走第 680、1,272 帧。透过幕墙可辨连桥和院墙，栏板下方能看见服务台，终点朝向书库。低分辨率下临湖密格栅仍有走样，近景栏杆在廊道机位压住部分下层。试片不含总装的馆名、滨岸绿化和环境倒影，不适合用作外业对照的地形依据。

## 增密版与黄昏复验

在相同 `job` 中使用另一个输出目录，首版保留。默认构建仍为三组拟合。增密版在相同的五层楼板、门洞、台阶与 1,272 帧路径上增加幕墙五金、磨砂标记、吊顶、曲线软座、桌面隔板、电脑、书架导览牌、借还设备和工作台细节。新增玻璃掠射反光和低幅粗糙度变化。地面、内装、镜头均为原生几何与材质，无照片嵌入。

```bash
.venv/bin/python -I "$d/plan.py" "$job/xyz.json" "$job/dense.json" --dense
.venv-bpy/bin/python -I "$d/build.py" "$job/dense.json" "$job/ready2"
.venv-bpy/bin/python -I "$d/render.py" "$job/ready2/library.blend" "$job/xyz.json" \
  "$job/feature" 600 6 dusk circulation folios gates entrance @596 @680 @1063
```

新增机位 `xl_dx_dusk`、`xl_dx_gates`、`xl_dx_folios` 和 `xl_dx_circulation`。前者为 1500×999 原图的透视拟合，36 mm 水平传感器，摄影参数见 `library.json` 的 cameras，保留 shift_x、shift_y 和 roll_rad。内置场景只挂日间太阳与灯。另有 42 盏灯保存在 `XL_Library_Dusk` 独立集合，通过 Fake User 保留，不挂入日间场景。黄昏下与日常的 `XL_Library_Lamps` 同时链接，均保持单位矩阵。如在总装中使用集合实例，给黄昏组单独的空物体，日间把该空物体的 hide_render、hide_viewport 均设为 True，黄昏都设为 False。独立试看用不同天光和曝光，不代替总装环境下的灯光校正。

[南京大学建筑规划设计研究院图书馆项目](http://www.adinju.com/projectpost.php?id=90)列明 2008 年设计，2009 年竣工，用地 54,817 平方米、建筑面积 51,224 平方米。五层候选楼板平面相加为 52,846.168 平方米，数值高出约 3.17%。推算未按竣工建筑面积规则计取雨棚、连桥、中庭和服务空间，不能据此整体缩放。设计院图集列出黄昏东南角、南正面、侧向连桥、台阶及幕墙节点，可校正百叶、灯具和入口视觉关系。查见的八幅索引未包含标尺平面图，尚缺竣工图、柱网和高程。西入口外墙倾角、内院双层玻璃与楼梯、门厅家具的精确做法仍待复核。

黄昏照片拟合将 10 个轮廓角点和 2 个较低权重的雨篷角点作为约束，另保留题字和入口。自由位姿靠近地面，且前景数米铺装遮住水面。最终机位用现状岸线约束**局部轴** Y 约 −61.15 m，允许画面平移。控制点二维 RMS 约 8.27 px，题字中心偏右 7.61、偏上 10.59 px，入口偏右 9.99、偏下 17.79 px。Blender 重开后的同点数学投影最大分量偏差低于 0.001 px。前者反映与照片读点的差，后者只验证相机参数转换。

增密版小样复看包括南门、闸机、二层、服务台、书架、黄昏和漫游帧 596、680。中轴净空与穿过闸机后接入中庭的连贯性可见，二层近柱和栏杆有明显前景遮挡。小图中百叶密处仍有摩尔纹、玻璃反射偏强，黄昏室内可见暖光层次。书架特写右端裁切，适合看局部做法。此处未挂总装题字、周围建筑或场地，不能以单体的天空、前景及室内外亮度代表最终影片。

## 实景复核版与连续长镜头

本轮增加 `--film`，包含增密阶段的适用细节。三种模式使用相同的局部坐标、楼层标高、南入口与东侧通行点。建议并排保存库，保留早期画面。下列命令从新的工作目录开始。图书馆建模、相机拟合与通行复核均离线完成。三维字牌使用系统 Noto Sans CJK Regular 和 Noto Serif CJK Bold 的 TTC 文件及[共用字形清理程序](../landmarks/lettering.py)，缺字体时保留底板，导出报告中可查 `transcriptions`。系统字体只用于转写，未描摹本册照片的字样。南面杜厦馆名仍由总装提供。

```bash
set -eu
mkdir -p build/xianlin
job=$(mktemp -d build/xianlin/library-XXXXXX)
d=campuses/xianlin/library
.venv/bin/python -I "$d/../du_xia_01/block.py" "$job/xyz.json"
.venv/bin/python -I "$d/plan.py" "$job/xyz.json" "$job/film.json" --film
.venv-bpy/bin/python -I "$d/build.py" "$job/film.json" "$job/ready3"
```

链接方式不变。总装以单位矩阵放置 `XL_Library` 和 `XL_Library_Lamps`。另一个仅含面光的集合 `XL_Library_Dusk` 用于日暮，对应窗边照明、入口和遮阳片内侧的吊顶补光。独立镜头与总装共用 [HDR 与太阳设置](../campus/light.py)。镜头可直接使用 `library.json` 中的 `cameras`，保留 `eye`、`aim`、`sensor`、`lens`、`roll_rad` 及可选的 `shift_x`、`shift_y`。应按 `size` 恢复原照片宽高比。总装中在名称前加 `du_`。

### 图纸与实景交叉核验

- 依据[校方五层分区说明](https://lib.nju.edu.cn/gytsg/gzbj/xlg.htm)与[2009 年图册](https://lib.nju.edu.cn/gytsg/xlxgjsgk/xlxgfm.htm)，把原来横向排布的总服务台改到二层 C 区东侧，柜台长轴沿建筑局部 Y。重做向东木饰墙、黑色回折台面和台后工作位。三层挑空对应大厅北缘，名义投影范围 X 3.61 至 43.95 m，Y 8.8 至 30.4 m。入口台阶、二层轮廓和原轨迹保持不变。五层板面积和为 52,956.166 ㎡，约比设计院给出的建筑面积高 3.38%，需按竣工图复核计量口径。
- 复测[东南湖岸原图](https://lib.nju.edu.cn/images/xianlin/DSCF0817.JPG)的东立面。用同一竖直面的四个角点校正透视，[逐层记录](lakeside.py)亮窗、窄缝、双扇、推开状态和退台。以 22 px/m 的工作尺度估算，开窗模数约 0.52 m。实景读数和地图入口相抵的中间一扇按通行口处理。五层 26、23、26、20、22 处窗洞含 81 扇外开扇。高位平台增设防护栏。历史照片的时点、遮挡和远端分辨率会影响实际读数。东侧中门的现状、消防净宽和窗扇实际开启状态仍待现场确认。
- 对照[设计院南阶照片](http://www.adinju.com/projectpost.php?id=90)补充阶面分板、防滑纹、花岗岩侧墙、扶手、铰链、闭门器、门槛斜面及雨篷背后金属桁架。楼外铺地、题字、湖岸、喷泉、桥和倒影环境归总装。中庭花木和铺地采用推测方案。
- 现刊室按图册的二层 2 区布置，工具书室与信息共享大厅按二层 3 区布置，校友展按南门 2 区的历史照片布置。校友展仅转写两行标题，未复刻肖像、展板正文、校徽和原作。信息共享大厅的屏幕和装饰画、报刊封面均为抽象示意。照片中的人不进入场景。这些房间复现开馆时期的室内构件和家具，无法推断今天仍保留相同布局。

### 屋面四角与地图的偏差

在上文的工作目录中可另行验算屋面四角。

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -I "$d/roof_check.py" "$job/roof.json"
```

[屋面复核](roof_check.py)沿用[十机位联合校准](../registration/README.md)的相机，在 01、02、05、08、09 重新读取四个檐角共 18 个像点。原图为西安兵马俑拍摄的 Wikimedia Commons 南大仙林校区航拍 20211219 系列。缩至 1200 × 900 的像点表依 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 署名分享，原图链接见联合校准说明。

| 檐角 | 视角数 | 交会点减模型 XYZ  / m | 最大闭合误差 / px | 留一预测最大偏差 / px |
|---|---:|---|---:|---:|
| 西南 | 5 | −3.05、+4.93、−0.31 | 3.62 | 7.40 |
| 西北 | 4 | −3.20、+3.87、−0.61 | 0.49 | 6.64 |
| 东北 | 5 | −6.54、+2.81、+0.26 | 6.55 | 13.59 |
| 东南 | 4 | −4.11、+7.81、−1.64 | 0.88 | 4.45 |

南宽和西深按交会点约 131.29、96.67 m，接近模型 131.80、97.70 m。含东北角的北宽和东深只有 128.34、93.27 m。该角的交会与留一预测都较差。东立面高层退台在局部 Y 10 至 34 m，照片和分区图均不足以支持东南外角整体后退。按统一平移 (−3.79, +6.03, −0.97) m、绕南门原点旋转 +0.419° 试配，像点 RMS 从 12.48 降至 3.63 px。相机与模型共用部分照片和地图约束，缺独立控制点。本版记下定位风险，保留原地坪、岸线接口和建筑坐标。

### 室内机位

[观测记录](observation.py)给出缩放图上的控制点、保留点、对应的模型参考坐标和机位初值。[拟合](calibrate.py)采用针孔相机和软约束，不做图像拉伸。下表按原图等比缩小后的像素计量。二维 RMS 是拟合控制点的重投影均方根值。表中保留点列为预测减读图，向右和向下为正。家具尺度和控制点均参考相同照片，彼此相关。近景对位不能代替楼层的实测定位。

| 原图与相机 | 工作尺寸 | 点数 | RMS | 保留点评估 |
|---|---:|---:|---:|---|
| [mezzanine](https://lib.nju.edu.cn/images/xianlin/DSCF0795.JPG) | 1000×750 | 8 | 6.89 | 展柜 −1.99、−6.40（原 +1.32、+5.18），廊缘柱 +25.46、−8.05 |
| [lending](https://lib.nju.edu.cn/images/xianlin/P9020226.JPG) | 1000×750 | 13 | 9.87 | 内转角 +0.90、+1.08，台端 −12.07、−32.12 |
| [commons](https://lib.nju.edu.cn/images/xianlin/DSCF0787.JPG) | 1000×750 | 14 | 10.86 | 桌屏上沿 +16.52、−3.50 |
| [journals](https://lib.nju.edu.cn/images/xianlin/DSC_9224.JPG) | 1000×669 | 12 | 1.78 | 第五列刊架左上 +1.97、+1.23，坐垫 −8.07、−3.96 |
| [reference](https://lib.nju.edu.cn/images/xianlin/DSC_9214.JPG) | 1000×669 | 9 | 5.79 | 椅背 −1.67、+0.64，远柱 +30.88、+6.67 |
| [stack_k](https://lib.nju.edu.cn/images/xianlin/DSC_8006.JPG) | 1000×669 | 12 | 2.08 | 第四列书架顶部 +7.94、−1.55，导览牌 −1.80、+3.38 |
| [archive](https://lib.nju.edu.cn/images/xianlin/DSC_9222.JPG) | 1000×669 | 6 | 9.27 | 标题左上 +0.30、−0.14，右下 +2.31、+2.34 |

### 大厅展柜及净空

按 2009 年 4,000 × 3,000 的中庭照片，固定上表 mezzanine 的机位和梁柱。[展柜求解](case_fit.py)使用两排顶缘的 18 个角点和柜脚 5 个角点，在 1,000 × 750 工作图上拟合。两排各三个，分别估计排首、进深位置和间距，两排共享外形。初估外廓约 0.947 × 0.939 × 1.211 米，中心距 2.356 和 2.357 米。底柜的宽和深各取玻璃外廓的 96%。玻璃拼缝、内衬、书和小标签由[几何脚本](cases.py)补形。

| 不参与展柜求解的点 | 原版偏差中位数 | 修订版偏差中位数 |
| --- | ---: | ---: |
| 后排中柜的 4 个玻璃顶角 | 12.42 px | 0.87 px |
| 其他 8 个柜脚 | 18.73 px | 1.47 px |

上表旧读数「展柜」在书架和反光之间，手读点 (761, 282) 与玻璃顶角推导的中心并不重合，纵向差值略有上升，故两项都保留。所有检查共用一张照片和同一机位，不能据此推断现场的毫米级精度。总装构建将结果写入 `buildings/library/cases.json`。也可以用 `.venv/bin/python -I campuses/xianlin/library/case_fit.py "$work/buildings/library/library.json"` 复算。

把这组柜子放回场景后，南入口检查线在局部 Y = 8 米处曾两次击中柜体。仅将检查线中段改为 Y = 6.96 米，保留入口、服务台和两条正式相机轨迹。重开工程后在局部 X = 19 至 38 米之间，以 5 个横向位置和离地 0.057、0.52、0.91、1.09、1.65、2.03 米的 6 档高度检查 1.12 米宽通道。30 条线均未命中，结果见 `library.json` 的 `case_aisle`。

### 轨迹与复验

旧版 `walk.json` 仍保留 53 秒、1,272 帧。新增 [service.json](service.py) 从室外广场进入二层，经过三段台阶、入口、闸机和中庭转角，最后靠近总服务台。时长 72 秒，24 fps，共 1,728 帧。传感器宽 36 mm，画幅 16∶9。按 3D 弧长重新计时，首尾各 2.4 秒做速度过渡。通行复验使用逐帧相机线段、前向净空和每四帧身体宽度检查。支撑面从第一道台阶开始，入口外的广场地面由总装提供。

以下命令在单体中逐帧加密检查两条轨迹。七条横线检查相机上下的通行宽度，九条视线检查视锥近端，三条下探线从第一道台阶起检查脚下支撑。复验器为每套共享网格建立一个包围体层次树，按实例的世界变换逐个求交。它适用于静态网格。每帧的有限条射线不能完全排除细小穿插，广场与入口接缝需在总装中再看。

```bash
.venv-bpy/bin/python -I "$d/sweep.py" "$job/ready3" "$job/clearance.json"
```

| 轨迹 | 内置检查射线 | 逐帧加密射线 | 视线最近轴向深度 | 支撑点与眼高差 |
|---|---:|---:|---|---|
| walk | 3,493 | 23,838 | 第 1,155 帧，左侧石柱 0.502 m | 1.474–1.701 m |
| service | 5,146 | 32,427 | 第 637 帧，前门五金 0.966 m | 1.478–1.685 m |

两组未发现净宽、支撑或距 45 mm 近裁切面过近的问题。另用 Blender 场景原生射线复核全部 3,000 帧，所得最近深度与本表方法相差低于 0.001 mm。这个差值只表示两种求交算法相符。正式漫游优先 `service`，最高速 1.317 m/s，最大转速约 6.44°/s，水平视角约 65.21° 至 87.45°。下方试拍命令中 `+` 表示从 1 开始的 service 帧号，`@` 则用于 walk。

单体与总装的 HDR 同源。下列命令以相同相机、天气、曝光和采样比较两库，场地仅使用地图平面替身。首次取用 CC0 HDR 缓存时增加 `--fetch`，已有总装缓存可直接复用。单体着色无需联网。更高的采样和分辨率有助于细格栅、防眩玻璃及小字判断。

```bash
maps="$job/maps"
.venv/bin/python -I "$d/../campus/cache.py" "$maps" --fetch
.venv/bin/python -I "$d/plan.py" "$job/xyz.json" "$job/dense.json" --dense
.venv-bpy/bin/python -I "$d/build.py" "$job/dense.json" "$job/ready2"
for version in ready2 ready3; do
  .venv-bpy/bin/python -I "$d/match.py" "$job/$version/library.blend" \
    "$job/film.json" "$job/xyz.json" "$maps" "$job/$version/views" 520 4 \
    lake dusk:dusk mezzanine lending journals reference commons archive stack_k
done
.venv-bpy/bin/python -I "$d/match.py" "$job/ready3/library.blend" \
  "$job/film.json" "$job/xyz.json" "$maps" "$job/stations" 520 4 \
  gold:foyer courtyard stair_west +239 +540 +790 +985 +1395 +1728
```

可选的[私有对照页](proof.py)检查两次渲染的元数据，遇到机位、天气、曝光、分辨率或采样不一致会停止。下列命令只在需要实景对照时使用，向南京大学图书馆和设计院取回九幅实景，逐张验证 SHA-256。已有按原文件名存储的本地参考可去掉 `--fetch`。请将原图与含图对照页留在私有工作区，不加入 Git 或公开素材包。

```bash
.venv/bin/python -I "$d/proof.py" "$job/ready2/views" "$job/ready3/views" \
  "$job/observations" "$job/private-comparisons" --fetch
```

### 复开与目视复验结果

本轮锁版在 Blender 4.5.16 LTS 单核构建、压缩保存并重开检查约 57.49 s，峰值 RSS 547.75 MiB。库中 2,410 个网格物体复用 115 套网格，独立 630,524 顶点、969,868 三角形，按实例全展开 6,774,788 三角形，共 97 种材质。几何检查覆盖 UV0、极小面、连续法向与闭合边。102 条通道、192 条楼梯射线及 30 个南阶踏面全部通过。117 个东侧洞口从外向内先见预定玻璃。11 个实景机位回读的最大数学投影分量差为 0.00136 px 以内。校友展早期机位受外墙遮挡，现已调整到展区内。七个室内实景机位复核九条视线，距镜头 0.95 m 内均无近遮挡。

增密版保留原库。两版按本轮相机逐一比较，18 张 Cycles 图宽 520 px，4 采样，日间 +0.31 EV 或黄昏 +0.67 EV。旧版的三层机位正对桌椅，服务台视角正对木墙。新版可见下层柜台、挑空的三列展柜与入口侧柱，仍有台面深度、背墙明暗和玻璃透射差异。现刊室橙色软座与斜刊架、工具书室的深色木墙及三层 H～K 导览牌接近开馆馆照。信息共享大厅和校友展的屏幕、图版与人流有明确差异。单体东侧和黄昏照可辨出窗洞排列变化，但幕墙反光与摩尔纹偏强，临湖前景被平面场地替身遮挡，水色、岸线和题字以总装复验为准。

另以宽 360 px、2 采样复看 `stair_west`、`gold:foyer`、`courtyard` 和 service 第 1、239、540、637、677、790、985、1128、1395、1555、1728 帧。门槛前后闸机和中庭连续可见，转入大厅时石柱经过近前景，终点柜台未见穿越。金色时段东门和庭院逆光面稍暗。抽帧可用于检查取景与走向，未验证完整序列的帧间闪烁。

## 入馆版与新实拍校核

`plan.py --visitors` 在 `--film` 基础上使用[南京大学《杜厦图书馆：书香深处，是人的温度。》](https://www.nju.edu.cn/info/3401/486971.htm)、[图书馆研修间说明](https://lib.nju.edu.cn/rmfw/sbfw/yxjyy.htm)、[开放与分区说明](https://lib.nju.edu.cn/gytsg/kfsj.htm)和前述公开分层图。原始、增密、实景复核三版入口仍保留。所有尺寸及机位仍在原局部基准下。若总装调整地理位置，整库、相机、灯、台阶、题字和轨迹需共用同一个偏移量。

- [校方全景](https://vr.nju.edu.cn/) `xl-1-02` 正面三级第 2 行 1–2 列显示门楣左侧“出口”、右侧“入口”。两组字以 Noto 转写。第 3、4 行第 2 列可参照浅色踏步、踏缘阴线和石缝。三段踏级标高和休息平台原位保留。主门上部以校方航拍及五层图更正，撤去原先推断的 5F 南侧封闭过街桥，保留四层顶板，补设浅灰石材墙和收边。未制作校庆临时装置。
- 15 秒镜头自二层主入口东侧向西。内层风斗深约 2.63 m、高约 2.78 m，中门敞开。补左侧接待台、固定窗、吊顶格片和两层高题壁，在三层楼板南缘退让约 3.73 m。闸机向内移 3 m，沿用中央通路。上方双行字从西端可见的“友善”至“公正”转写，其余为按通行顺序续排。风斗玻璃条带上的文字按馆名拟配。没有可靠高清图的字形不作书法认证。
- 40 秒为北连廊，窗框与高层宿舍的相对朝向支持临北看向东北。暂按 3F 放置自习桌、柔性阅读灯、网椅、电脑和随身物件。实际楼层待确认。独立试拍不含外部宿舍组团。55 秒可读“研B 404”“研B 405”，对应四层西南角过道北边的研 4204、4205。采用 2.241 m 门楣、3.104 m 吊顶，玻璃双带刻意保留透明细缝，隔壁采用高低不透明段。另两层西南组按同类房间类推。该局部没有覆盖全馆 45 间研修室的准确现状。
- 185 秒能分辨高书柜、木柱、壁灯及低架。以 8.5 m 柱距试拟 3.058 m 檐高和约 0.91 m 书橱模数。墙板、红绿装帧、挂灯、黄铜包边和灯具均由脚本构造。此段无可辨门牌，暂放 4F A。照明、表面粗糙度和使用痕迹为视觉推断。模型不包含视频中人物和可识别的私人物品。

### 再建与对照

在仓库根目录执行。以下默认离线生成素纸版。两次建库须用不同的新目录。

```bash
set -eu
s=campuses/xianlin/library
p=.venv/bin/python
b=.venv-bpy/bin/python
mkdir -p private/xianlin
job=$(mktemp -d private/xianlin/visit-XXXXXX)
"$p" -I "$s/../du_xia_01/block.py" "$job/xyz.json"
"$p" -I "$s/plan.py" "$job/xyz.json" "$job/visit.json" --visitors
"$b" -I "$s/build.py" "$job/visit.json" "$job/plain"
"$b" -I "$s/sweep.py" "$job/plain" "$job/plain/clearance.json"
```

仅在具备权限时执行下列私有对比流程。需要 curl、FFmpeg 和服务器支持分段读取。`scroll.py` 校验 moov 与指定 H.264 关键帧的 SHA-256，按四个时间点解码。需复用已核验缓存时保留 `ref` 路径并省略 `--fetch`。单做题壁可省略 `--views`。重新提取时，墨迹经平面校正、局部明度差分和带孔轮廓剖分，作为单独凸起网格安装在素纸上，不能保证细笔或落款完整。资料变化或取用失败时继续用素纸版。保留 `credits.txt`。视频帧、墨迹、派生网格、对照图和含原字迹的库只供私有工作区核对，不进公共仓库。

```bash
"$p" -I "$s/scroll.py" "$job/ref" "$job/ink" --fetch --views
"$b" -I "$s/build.py" "$job/visit.json" "$job/ready4" --ink "$job/ink/ink.json"
"$b" -I "$s/sweep.py" "$job/ready4" "$job/ready4/clearance.json"
"$p" -I "$s/plan.py" "$job/xyz.json" "$job/film.json" --film
"$b" -I "$s/build.py" "$job/film.json" "$job/ready3"
"$p" -I "$s/../campus/cache.py" "$job/maps" --fetch
for version in ready3 ready4; do
  "$b" -I "$s/match.py" "$job/$version/library.blend" "$job/visit.json" \
    "$job/xyz.json" "$job/maps" "$job/$version/views" 480 3 scroll studyline seminar mahogany
done
"$p" -I "$s/proof.py" "$job/ready3/views" "$job/ready4/views" "$job/ref" "$job/proofs" \
  scroll studyline seminar mahogany
```

四机位以 1600 × 900 读点，针孔投影、36 mm 水平传感器。下列检查量衡量局部形状和相机的一致性。留点没有用于相机最小二乘，但构建部件时参考了同张照片，不属于独立测绘。

| 相机 | 控制点 | 控制 RMS（px） | 参照位置的预测偏差（右、下，px） |
| --- | ---: | ---: | --- |
| scroll | 12 | 8.50 | 题框左上 −5.32、−6.07，右下 +1.05、−0.02 |
| studyline | 20 | 3.66 | 第一张桌前腿 +4.36、−3.03，第二张 +0.82、−5.39 |
| seminar | 20 | 3.74 | B404 +3.62、+2.89，B405 +12.80、−7.97 |
| mahogany | 16 | 3.46 | 第一架隔板 −0.83、+0.44，低柜角 +6.58、+0.11 |

私有题壁版实测 2,739 物体、180 网格、126 材质，独立 1,111,536 三角形，实例展开 6,942,984。题壁墨迹 161 个轮廓，单侧端面 3,209 三角形。复开后四镜头相机重投影最大差 0.002 px 以内，兼容旧版主入口、平台轮廓、二层全部边界、原相机、两组逐帧路径。首次踏级核验发现一条仿旧嵌带高出 4 mm，已降至 1 mm，未更改 2 mm 验收阈值。30 级复测最大偏差约 1 mm。两组 3,000 帧加密射线共 56,265 条，未检出净宽、近裁或支撑冲突。射线与闭合性检查不证明任意构件间绝对无穿插。

### 杜厦南门内侧题名复核

前次 `--visitors` 版的南门风斗东侧玻璃转写“南京大学杜厦图书馆”，使用系统 Noto，未移植校徽、描摹校名或录入磨砂带上的小字。校方影片第 15 秒、1600 × 900 的九个字心横坐标约为 273、297、321、345、369、394、418、441、466 px，中线约 y=582。可见字宽接近字高，中心距约 24 px。原版将整串压入 1.41 × 0.062 m，单字投影宽高比约 2.35。复核版将字带调至 1.065 × 0.057 m，以字距及行长拟合近方形单字，字带贴玻璃外侧，中央竖框和拉手在读字方向靠后。机位、通道、厅内题壁及馆外题名保持不变。

复开后按各版本各自的字形轮廓投影到 `scroll` 全画幅。九个字心对照实景的 RMS 由 29.75 px 降至 1.43 px，单字平均宽高比降至 1.006。对比上一轮私有题壁版，仅风斗和题名两项网格改变。两条路径文件逐字节一致，3,000 帧和 56,265 条射线重新核查通过。

九字读点用于调整排版，因此本项是同图拟合，不能验证实物尺寸。玻璃门宽、拉手朝向和两扇玻璃的接缝属于局部推测。[校方影像来源](https://www.nju.edu.cn/info/3401/486971.htm)只作内部核查，不随源码发布。


#### 玻璃印字近摄版

原始 1920 × 1080 关键帧中，玻璃上的字高约 13 px。分别采样 Noto Sans CJK SC 常规、粗体和 Noto Serif CJK SC 常规、粗体，与局部暗度的相关系数约为 0.854、0.857、0.842 和 0.810。差异很小。为保留小字的可读性，研究版选取简中黑体粗字重，不能据此认定原字库。

从同一机位把这个版面的九个字心回投到字膜。膜高取 99 mm，字距 125.745 mm，单字外框 53.61 × 57.27 mm，沿视线还有约 0.42 mm 的墨层。字心对最初读点的 1600 × 900 重投影 RMS 约 0.45 px。盾徽在影像上只有约 11 px 高，按[校方官网页脚](https://www.nju.edu.cn/images/footer_logo.svg)的白色反版还原为单色紫盾，取高 45.83 mm。磨砂带下面的细红条保留，模糊小字暂缺。

有使用许可且已备好相应版本的 SVG 时，在独立输入目录执行。依赖 Inkscape CLI 与系统 Noto CJK 字库。徽样、文字曲线、原始图像和成品仅供内部审看，请单独登记使用范围。省略 glass.json 保留普通排字版。

```bash
.venv/bin/python -I campuses/xianlin/library/glass.py "$authorised_svg" "$owner/glass.json"
```

总装用 `du_glass` 看整行，`du_shield` 看盾徽与首字。两机位写入单体的相机表，随整座馆的定位修订一起变换。单体内名称分别为 `xl_dx_glass` 和 `xl_dx_shield`。在无外部输入的版本中，第二机位只供核对起笔位置。
