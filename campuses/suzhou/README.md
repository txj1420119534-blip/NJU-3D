# 南京大学苏州校区 · 第一轮

目标为 2026 年底建成状态。苏州线使用 `dev/suzhou/campus-01`，共同基线 `6a90283e15735c5a9013f92e3f04af9fcc860e15`。只维护此校区。第一批包括两区 59 个编号的[定位、误差、图源和地理数据许可](survey/README.md)，以及东区教学行政综合体的剖面试装。设计依据以[中衡设计平剖面和竣工摄影](https://www.artsgroup.cn/zhonghengdongtai/rewenlianjie/2023-12-29/558.html)为主，另核读校方图册、260825 版校图与两组校方视频。2022 年的虚拟景观地图早于建成，未据此补足实景细节。

![南雍楼北门为投影原点](survey/control.png)

## 空间控制

2026-12-29 取证。WGS84 投影到 EPSG:32651，轴为格网东、格网北、上，米制。局部 `X=E−250848.295`，`Y=N−3471915.293`，即投影分量到场景 θ=0°。南雍楼北门门槛中心为原点。子午线收敛角约 −1.364°，真北约在 +Y 向东 1.364°。竖向 H₀ 为门槛顶本地 0 m，绝对海拔未实测。九处独立路网检核平面 RMS 18.83 m，另两处楼角检核 RMS 9.43 m。楼内局部 +Y 指向文正楼，转入总装时沿 +Z 逆时针转 31.847°。坐标、标高和背立面均有待实测，不用于测量与导航。

## 东区独立复建

在仓库根目录使用已有两个环境。GIS Python 生成确定性网格，Blender 4.5.16 LTS 保存带程序材质、米制 UV0、实例、灯光和分组的可编辑工程。输出需指向新目录。输入均在本校区，离线建模无需下载照片。

```bash
bash tools/storage.sh --list
mkdir -p build/suzhou
r=$(mktemp -d build/suzhou/run-XXXXXX)
s=campuses/suzhou/campus
.venv/bin/python -I "$s/build.py" "$r/east" --part east
.venv/bin/python -I "$s/check.py" "$r/east" --report "$r/probes.json"
.venv-bpy/bin/python -I "$s/blender.py" "$r/east" "$r/east.blend"
.venv-bpy/bin/python -I "$s/render.py" "$r/east.blend" "$r/proof" \
  Court Elevation EastAir EastOrtho Arcade Steps Roof Foyer Light Sunken -w 768 -s 8 -j 2
bash tools/storage.sh --list
```

[网格生成器](campus/geometry.py)按轴线构造，源数据为 [地理控制](survey/fit.json)、[组团与楼层](campus/nanyong.py)、[山脊高程断面](campus/ridge.py)与[庭院配置](campus/courts.py)。东区独立文件的 `00_study` 为双开口试装底板。删除该集合或使用总装可替换成连续地形。正式建模保留本地原点、朝向和对外入口，其他建筑无需沿该朝向旋转。

- 东门至运动场的近景检查范围 1–80 m。镜池、天枢楼双面折板幕墙、青砖柱廊、红窗、南雍楼架空交通、四道跨脊连桥、东阶梯桥、玻璃采光廊和屋脊绿坡均为有尺度的三维构件。庭院暂按西侧三院、东侧两院、北光庭、东阶庭分组，路径和边界待复核。屋顶种植、栏杆、部分家具、立面细部为照片估算与推定。
- 中衡文章明确五层、七院和 500 席。图纸按一层拟合和二层比例尺取 18 m 开间。楼板为 0、5.25、9.52、13.79、18.06、22.33 m，屋脊最隆起处约 14.4 m。均为本轮建模估值。下沉庭院 −4.91 m，报告厅底板 −5.60 m，席位排布为模型方案。剖面与坡顶可以调参重建。
- 源网格校验包括材质编号、变换与三角面积。对屋顶中心和左右 0.29 m 用 0.23 m 步距发垂线，实际踏面与设计剖面容差 ±0.26 m，头顶需留 2.10 m。仅核建筑，不代替含活动物件的全碰撞测试。视效另查反光、开口、遮挡与两侧退台。
- 可选[离线影片渲染器](film/preview.cpp)读取同一网格。需 GCC C++17、OpenMP、Embree 4 头文件与 `libembree4.so.4`，字体、照片或其他校区缓存均不参与渲染。独立预览命令如下。

```bash
m=campuses/suzhou/film
bash "$m/compile.sh" "$r/ray" /usr/include
.venv/bin/python -I "$m/frame.py" "$r/ray" "$r/east" "$r/film_proof" \
  Court WestRoad Steps Roof Garden Moon Sunken -w 640 -s 4 -j 1
```

## 初装记录

开工先在苏州独立检出运行 `bash tools/accept.sh`。本次共享同一 Cloud 主机的已有依赖，无额外安装。北大楼四机位和标准交换件通过，仅用于确认工具链。不能据此判定苏州复原精度。

首轮低采样试渲发现前景遮住镜池、坡顶第三道连桥过低、东侧阶梯止于竖玻璃、试装地坪遮住地下座席。第二版移近水边，第三桥提至 13.79 m，开放二次折梯并增加楼翼之间的横向连桥，地坪切孔。实际查看 448 × 252、4 采样 Cycles 的 Court、Arcade、Roof、Steps、Light、Foyer 和 Sunken，记录峰值 627 MiB。第三版再补运动场门架、屋面树池、行人及院落，检查独立 CPU 光追的 Court、Arcade、Bridge、Roof、Steps、CourtEast 与 Light。

第四次东区试装含 53 种网格、278 次放置、346036 个展开三角形。共 2088 处屋脊探测，最小模型净空 2.868 m，出现在里程 146.64 m 的体育场侧门架。还需总装核对运动场相对位置、各庭院出入口、景观接缝与西区天际线。未实机测试 Unity 或 UE。公用分发物保留 [NOTICE](survey/NOTICE.txt)，排除原始实景、标识描摹、个人图像和本机路径。

## 两区分区试装

![西区第五次、东区第四次及东南区第二次试装，均为重开 .blend 的 Cycles 实渲](evidence/district.jpg)

预览自左至右为东门镜池、南雍东阶、下沉庭院与中庭悬梯，行政楼、图书馆、大礼堂，以及文体中心、十八食堂、科创大厦。此版仅核对体量和建筑界面，底板尚未接入山体和水系。后续按源图检查的改动包括用斜向折面替代单面玻璃，运动场侧门架后缘离开东楼，元和楼弧廊西移，知园与跑道分开，西区社区中央改为低玻璃体量，行政楼机位退至全檐可见。最小屋脊净空随门架后缘移动改为 3.150 m，出现在里程 33.02 m。

将东区复建命令的 `--part east` 换为 `--part east_zone` 可独立生成东区门户、学院、生活、运动及东南科创组团。换为 `west` 可单独装配西校区。使用 `district` 可在同一米制系组装两区和五个校门、两站台。在 59 项编号中标记了 52 项，部分依附于主体。独立试装阶段暂缺 51–54、57–59 的地景。

- 西区第五次试装 64 种网格、254 次放置、511376 个三角形。核看 512 × 288 的 10 个 Cycles 机位，峰值约 688 MiB。图书馆参考校方图集草坪正视、空中后侧的采光井与两翼平台。行政楼参考三层双翼、青砖入口塔和深出檐。体育馆参考放射形红肋、金属屋顶与西运动场对侧的红色筛墙。大礼堂临水浮雕为独立色块方案。照片以外的布局、背墙和机电层均为估算。
- 东区含东南片第二次试装 79 种网格、383 次放置、768416 个三角形。核看 520 × 292 的 Roof、Garden、Light、Steps、EastField、Science、Forum、Innovation 与 SouthEast，峰值约 766 MiB。东南四院的位置由总图、卫星和照片交叉估读。食堂与宿舍以成排体量、窗带、出入口和屋顶为主，未逐间复刻。交叉检查出知园北栋与跑道、仁园南翼与球场相交，已分开。西北三期宿舍仍不建模。
- 两区合并试装出现 128 种网格、665 次放置、1301644 个三角形。运行 `check.py` 及 7 处真实射线预览，确认双坡顶社区、南草坪、体育设施和东区屋脊未在合并时丢失。两跑道采用 36.5 m 内缘半径、84.39 m 直段、1.22 m 道宽，测量线估算为 400.001 m。属于标准尺寸建模假设，不代表田径场通过认证。

## 整校地形与相机

不传 `--part` 时合装整校。使用 `--part dry` 检查地形、水边、铺地和道路，暂不布置路树、山林与摄影轨道。西区南门为 `SouthGate`，全校鸟瞰为 `All`，正射为 `Both`。`campus.json` 的 `meta` 内保存编号、里程线、经改动的 OSM 节点编号与偏移、地形峰顶、湖岸、两跑道轴向和摄影段落。脚本可在新输出目录复跑。

```bash
s=campuses/suzhou/campus
m=campuses/suzhou/film
mkdir -p build/suzhou
r=$(mktemp -d build/suzhou/run-XXXXXX)
.venv/bin/python -I "$s/build.py" "$r/site"
.venv/bin/python -I "$s/check.py" "$r/site" --report "$r/check.json"
.venv-bpy/bin/python -I "$s/blender.py" "$r/site" "$r/Campus.blend"
.venv-bpy/bin/python -I "$s/render.py" "$r/Campus.blend" "$r/views" \
  All Both Shore Library Office EastAir Court Steps Roof Stair -w 768 -s 6 -j 2
bash "$m/compile.sh" "$r/ray" /usr/include
.venv/bin/python -I "$m/probe.py" "$r/ray" "$r/site" "$r/probes"
.venv/bin/python -I "$m/frame.py" "$r/ray" "$r/site" "$r/stills" \
  $(cat "$r/probes/samples.txt") -w 480 -s 2 --motion
```

- 本阶段 `terrain.py` 用 GLO-30 采样，5 m 格点三角化仅为插值，主峰相对门槛约 50.82 m。山体边缘向建设场坪平滑收束，中央山路和树根按相同三角平面采高。水岸、亭址和相对水位为估读。场坪留出门厅天井、地下厅、湖与河的真实开口。
- 根据校图与地物补道路，并在 `transport.py` 单列环路局部改点，原始位置始终可从 `survey/roads.json` 取回。本阶段矢量化 54 条道路及步道折线，其中 OSM 派生段约 9658 m，最大节点调整 22.47 m。总量包括校外道路、桥梁与站台关联段，不能作为校园路网长度。车道、步道、桥栏、灯杆、岸线和林下穿行另看实景。
- 59 个编号均有对应的几何或组合体，不表示 59 栋独立精测建筑。第一遍总装检查发现地形外沿覆盖较低湖面、越岭路近景树冠堵镜和部分道路挤入运动场。按湖面挖空、树木避让和局部路幅调整后复查。19 段相机轨道覆盖 1980 帧、24 fps，片长 82.5 秒。`probe.py` 对每帧做 96 向邻近、35 视锥方向和上下探测，再实看各段首、中、尾帧。高空、低空、水面、室内高位和正常步行分别标明。首轮弧梯镜头被扶手挡住，已改用廊内高位。
- 第三次合装 212 种网格、11927 实例、4020880 展开三角形。使用 Embree 单线程测试 832 × 468 的 10 张帧，子进程工作集峰值约 475 MiB。此为工程中间检查。远景道路截断、居住区天际线、树冠与地表细节仍在修正。
