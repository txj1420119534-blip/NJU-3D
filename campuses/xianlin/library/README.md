# 仙林图书馆单体 01

可进入的五层杜厦图书馆。基线 9f0061e，沿用[两图与地图试配](../du_xia_01/README.md)的米制轴线和南门参考点。主体适合校园远景、临湖与中庭中景，以及二层大厅和书库走查。落成、使用和公开全景分属不同年份，本版着重还原各期均可辨认的空间关系。中庭种植、内装和部分辅门采用推测方案。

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
