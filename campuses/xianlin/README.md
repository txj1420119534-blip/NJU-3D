# 仙林校区 · 沿中轴，走进校园

从地铁站向北，过仙林大道，先看到四座题名石，后方是教学楼和林荫道。中轴穿过花带、二源广场，沿桥抵达藜照湖边的杜厦图书馆。从馆内连廊望向宿舍和南雍山，可以把入馆前后的空间接起来。

工程基于 `9f0061e` 的[杜厦定位研究](du_xia_01/README.md)。本轮按同一个校区场景建设，重点覆盖 2025 至 2026 年可辨认的空间关系。西门、早期馆舍等局部同时参考历史照片。植被、各栋内装及照明取自不同时期的资料和设计推断，不能据此断定某一天的校内状态。

[交互地图、沙盘与短片](../../docs/evidence/xianlin-campus-01/README.md) · [总装记录](notes/campus-01.md) · [构建与续算](BUILD.md) · [建筑与机位定位](edit/README.md) · [摄影测量](registration/README.md) · [地理底图](survey/README.md) · [署名与数据许可](survey/NOTICE.txt)

**[《仙林一日》](film/scope/README.md)** 使用同一个校园，以 15 个镜头从清晨的地铁拍到湖畔夜色。可单独回读短片的 Blender 时间线，或用原漫游的镜头位置对照布光、材质与景深。[《雨过仙林》](film/scope/README.md#雨过仙林)将四组镜头剪成 90 秒，提供四卷合片、声景和色彩校验流程。

[仙林材质工作台](finishes/README.md)可以离开场景单独试光。先对照 22 件弧面样板的反光和纹理，再把材质带回资产。提供 Blender 节点、米制 UV 和带贴图的 GLB 往返检查。

[两镜有声试片](../../docs/evidence/xianlin-cinema-01/Study.mp4) · [日光试拍和翼片抗锯齿](../../docs/evidence/xianlin-cinema-01/README.md#三个日光机位) · [材质版时间线交接](../../docs/evidence/xianlin-cinema-01/README.md#交接范围)

## 打开工程

从仓库根目录执行。先按[环境交接](../../docs/workflow.md)验证依赖，已完成初始验收的任务可从建模步骤开始。下列命令用独立目录生成公开版、重开检查并输出六张测试图。已有素材缓存时按构建说明离线复用。

```bash
mkdir -p build
work=$(mktemp -d build/xianlin-XXXXXX)
bash campuses/xianlin/build.sh "$work/site" --maps "$work/cc0" --fetch --through render
```

- 打开 `site/campus/Xianlin.blend` 时保留相邻目录。需跨机复制时先按[便携工程步骤](BUILD.md#带时间线的便携工程)打包主文件和六个链接库。
- 在大纲中搜索 `xl_view_`。相机 `Inscription` 对准南门，`L5` 可看中轴与杜厦，`L23H` 看水面，`du_scroll` 看二层入口，`Gym2025` 看体育馆，`CubeGround` 看西门。相机的源画幅各异，批量拍摄请用 [render.py](campus/render.py)。
- 公开构建保留程序、空间数据和标牌安装位置。特定题字、校徽、照片及相应资产仅在具备使用权限的本地目录生成。没有相关输入时，部分位置留白或采用通用字体转写。详见[题字复核](BUILD.md#题字与内部复核)。

## 四条路线如何汇合

| 范围 | 工作入口 | 目前的区分 |
| --- | --- | --- |
| 校区测绘与地形 | [测图](survey/README.md)、[正射图与高度核查](survey/overhead/README.md)、[多视角定姿](registration/README.md)、[北区控制](registration/north/README.md)、[远景](skyline/README.md) | 底图含 160 个建筑轮廓、453 段道路与步行线、22 座桥、4 处隧道及 6 处水面。建筑轮廓、模型组和实物栋数须分别统计。 |
| 杜厦图书馆 | [五层与馆内走查](library/README.md)、[单体 GLB 与五张切片](library/interchange/README.md)、[单体平面研究](du_xia_01/metric/README.md) | 重点复核弧形幕墙、台阶、平台、两内院及风斗。书架、研修室、连廊和阅览家具用于视线验证，缺少完整的室内施工图。 |
| 标志建筑及日常空间 | [南门一带](approaches/README.md)、[学院与西门](science/README.md)、[公教楼](teaching/README.md)、[运动场馆](sport/README.md)、[生活区](residence/README.md)、[人文建筑](humanities/README.md)、[敬文和星云楼](east/README.md)、[美术馆](east/museum/README.md)、[山地建筑](upland/README.md) | 77 个建筑组关联 144 个底图编号，其余另行识别或保留轮廓体量。细节集中在可见立面、重点室内及沿线接点。 |
| 自然环境与运动 | [藜照湖水岸](campus/hydraulics.py)、[香雪海园](garden/README.md)、[林荫道路](avenue/README.md)、[行人](people/README.md)、[列车](transit/README.md)、[摄影机](film/director.py) | 同一时间轴驱动行人、车辆、列车、波面与喷泉。花期、树位、灯色、车次和喷泉时序含艺术安排。 |

## 坐标与校核

所有坐标以米计。地理源点保留不动，建筑修订写成可复核的局部变换。

| 项目 | 数值与含义 |
| --- | --- |
| 水平零点 | [OSM n1985941955](https://www.openstreetmap.org/node/1985941955)，经度 118.9550730°，纬度 32.1160364°。底图于 2026-12-27 归档。 |
| 投影 | WGS84 经、纬 → EPSG:32650。X 为东坐标减 684449.8279712782，Y 为北坐标减 3554970.995896871。+Z 向上。 |
| 方向 | +Y 指向格网北。原点真北在俯视图中从 +Y 向 −X 旋转 1.03968°。沿真北 100 米的投影位移约为 (−1.815, 99.985)。 |
| 相对零高 | 杜厦底层参考楼面为 Z = 0。地形在同一底图点归零，原点的滤波模型高约 16.149 米，未接入现场高程控制网。湖面暂定 −1.95 米，亲水平台 −1.50 米。 |
| 杜厦变换 | 单体平面先在 XY 平面逆时针转 9.88°。总装另做一次局部 (−2, +7) 米的平移，换为格网约 (−3.171435, +6.553015) 米。导入总装不要再叠加一次。 |
| 校界 | [w89910837](https://www.openstreetmap.org/way/89910837) 约 145.06 公顷。山脊、周边建筑和轨道交通延伸到校界外。 |

1. 校方导览图有绘图取舍。2022 年图上独立保留的 27 个点与底图对应位置的偏差中位数为 9.60 米，最大 22.28 米。因而只用它核验区位，不以拉伸建筑消除偏差。
2. 校园地形采用 Copernicus GLO-30 过滤后的 20 米格网趋势，另做建筑整平、道路坡面和岸线。SRTM、AW3D30 与其在校内的相对高差绝对值中位数分别为 2.03 米、1.65 米。西北生活区偏差更大。模型的细分间距和剖面采样步长无法提高原始数据精度。
3. 杜厦南宽和西深的交会估计约 131.29 × 96.67 米，模型取 131.8 × 97.7 米。东北角、湖区水位、体育馆内部、公教二区屋顶及宿舍区地坪需要现场控制点。照片中的像素残差、格式读回的毫米差和实际建筑的测量误差要分别报告。

## 题字与署名

同一校名按安装位置区分字样、朝向、反光和背板。[校门题名](inscription/gate/README.md)可以逐字看侧光和刻槽。南门四块石和西门外侧用校方横排轮廓，西门内侧按实景从右向左读“國立中央大學”。杜厦玻璃上的简体印字、[九处建筑题名](inscription/README.md)和[公教二区两幅题字](teaching/README.md#公教二区的两面字牌)、理科楼的屋面金属字和题壁分别复核。低分辨率影像中无法确定原字体的地方在各单体记录中注明。

底图及派生数据库按 [© OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)和 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。高程、校方资料、作者摄影及标识适用各自条件。复用前核对[测图许可](survey/NOTICE.txt)、[纹理清单](campus/maps.json)和各单体的来源说明。请勿将私有资料、构建缓存和未获公开分发许可的成品加入公开提交。

## 初次定位与外部参考

[南京大学图书馆的仙林馆布局](https://lib.nju.edu.cn/gytsg/gzbj/xlg.htm)可辅助核对平面关系，外观要结合[校方 VR](https://vr.nju.edu.cn/)和近期实景。首先确定水岸线、入口标高、主体轮廓和相机站位。先看从水边望过去的倒影和立面比例，再细化玻璃和格栅。

[super-xinz 的仙林校园展示工程](https://github.com/super-xinz/nju-xianlin-campus-3d/releases/tag/v5.2)已有一版 Blender 场景、38 秒影片和高清图，可对照构图。作者在[说明](https://github.com/super-xinz/nju-xianlin-campus-3d)中标明近似建模，公开脚本用于拍摄成品场景。没有对全部作品统一授予开源许可。本包没有使用该工程的模型或贴图。如要复用，先确认相关使用范围。

### 杜厦图书馆早期定位

先看[一层图与校园总图的配准结果](du_xia_01/README.md)。三个保留点的均方根偏差为 5.72 校图像素，西侧两翼误差较大。本轮保留这套数据用于历史对照。当前尺度另见[图书馆单体校核](library/README.md)。

[校方建设概况](https://lib.nju.edu.cn/gytsg/xlxgjsgk/xlxggk.htm)记载总建筑面积 51,223.8 平方米，可用于体量复核。本轮继续使用临湖立面、南门进深和中庭三组对照。

[临湖空间校核模型](../../docs/evidence/xianlin-01/study.jpg)将同一圈地图外墙叠至五层参考高度，仅供校核中庭、入口和湖岸的相对位置。[米制估测与误差](du_xia_01/metric/README.md)包含来源、演算方法和未定项目。
