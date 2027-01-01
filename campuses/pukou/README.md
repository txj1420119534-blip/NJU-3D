# 浦口校区 · 第一轮重建

**2027-01-01 UTC**　[本轮阶段小结、验收范围和复建入口](notes/P76-close.md)　·　[整校实渲](evidence/P76-campus.jpg)　·　[明湖西步道修正前后](evidence/P76-paths.jpg)

工作范围覆盖学府路南一门、中央大道、南京大学星、科学会堂、教学区、生活区、体育区和艺术区。坐标单位均为米。各节的数量和画面属于对应阶段，最新数量随总装记录更新。[空间控制与证据](survey/README.md)列明数据源、年代与误差。[授权与署名](survey/NOTICE.txt)随数据和构建结果保留。

| 位置或主题 | 实景核对和模型结果 |
| --- | --- |
| 学府路往北 | [教学楼到玉辉楼之间的路口](notes/aisle.md)记录梯段、落地视角和路中停车线。 |
| 大道西侧 | [文科综合楼](notes/humanities.md)可从南门上阶，经天井转到东门。[楼体](evidence/P74-humanities.jpg)、[庭院](evidence/P74-quad.jpg)、[四面与实走](evidence/P74-quad-web.jpg)和[修正南门遮挡](evidence/P74-approach.jpg)为三维重建图。 |
| 雕塑到会堂 | [南京大学星](notes/meridian.md)包含三道圆台的同机位实渲与两处高台检查。[两侧道路](notes/verge.md)记录路缘、铺装和数字铭牌能见度。 |
| 会堂至东北门 | [科学会堂](notes/crown.md)记录上盖、侧廊、后场和从前庭起步的绕行路线。[会堂东坡](notes/northeast.md)记录林缘弯道、兰山路、白墙与门内通行。 |
| 生活区 | [金陵大道](notes/rear.md)沿公寓背面走到校医院。[第十五食堂东廊](notes/service.md)包含北坡、退廊、五段台阶及南北两院。 |
| 校医院与竹径 | [北翼及庭院](notes/pergola.md)记录廊架、藤蔓和漫游接管。[竹山西坡](notes/trail.md)包含两段石阶、卵石弯道和 350 米环线。[林下视线](notes/glade.md)复核踏步、竹林与东墙题字。 |
| 行走体验 | [离线漫游](notes/visibility.md)记录同机位画质、连续步行耗时与整校交互测试。 |

## 复建

在仓库根目录使用本项目的两个现成 Python 环境。主任务共享的机器上，整校总装与渲染要与其他校区轮流使用计算资源。下列示例采用共享锁，单独机器可把锁放在自己的临时目录。

```bash
set -eu
p=campuses/pukou
mkdir -p build/pukou
run=$(mktemp -d build/pukou/pk01-XXXXXX)
lock=/workspace/scratch/nju-heavy.lock
.venv/bin/python -I "$p/survey/control.py" "$run/control"
.venv/bin/python -I "$p/campus.py" "$run/model" --layout campus --step 4
.venv/bin/python -I "$p/check.py" "$run/model" "$run/geometry.json"
flock "$lock" .venv-bpy/bin/python -I "$p/studio.py" build "$run/model" "$run/Pukou.blend" --sun 2026-09-24T09:38
flock "$lock" .venv-bpy/bin/python -I "$p/studio.py" render "$run/Pukou.blend" "$run/proof" Gate Axis Hall Inside Dorm Gym -w 640 -s 4
```

- 每次选择新目录，旧工程、图像和报告均受存在性检查保护。生成器使用 Noto Sans 和 Noto Serif CJK Bold 字体生成通用字形，没有复制学校书法或徽章。
- `--layout axis` 仅保留主轴建筑与完整地形。 `blocks` 加入宿舍、食堂、医院、服务区、体育设施和艺苑。默认的 `campus` 加入校界、园林、绿化、次入口、校外背景和生活物件。地表可选 4 米或 8 米网格，后者只用于快速试验。纵坡、整平与衔接同样是估算，见 [ground.py](models/ground.py)。
- [studio.py](studio.py) 使用 Blender 4.5.16 LTS 的 bpy、Cycles CPU、AgX、天空与方向光。场景按校区、楼群、构件组织，不同网格可以分开编辑。父物体在 UTM 局部格网，局部几何在中央大道工作轴。材质支持程序纹理，UV0 为米制分面投影，尚未展开独立光照 UV。
- [check.py](check.py) 检查三角面、编号、工作坐标往返误差、校内建筑中心和已登记的阻挡轮廓。道路检查在半宽减去 15 厘米后统计超过 3 平方米的相交面。不同建筑组的阻挡面重叠阈值为 2 平方米。校门与雕塑位于道路场地内部，按设计豁免。检查不覆盖每根栏杆、内部分隔和所有屋檐，不能代替画面复核或实地测量。

## 取舍

[科学会堂](https://www.nju.edu.cn/info/4051/421611.htm)和[南京大学星](https://www.nju.edu.cn/info/4051/421451.htm)设在同一视觉轴上。星座保留四道弧肋、3901 中柱与金属尖顶，采用近期照片中草坪和铺地。科学会堂外墙按石材分缝、偏西玻璃幕和两段台阶估建。其内部是供漫游和尺度检查使用的厅室方案，尚无施工图或室内测绘支撑。

教学楼大平台可穿行，玉辉楼有架空层和天井。宿舍和食堂参考校方全景的层数、转角、格栅与阳台，未逐个窗口现场核验。26 至 29 幢按 2024 年 9 月地图编号，北排西起为 29 幢和 28 幢，南排为 27 幢和 26 幢，必须复核现状与尺度。东侧科研新楼等在建项目暂未作为已建资产。2026 年改造情况和旧名称核对见[资料记录](survey/README.md)。

底图 © OpenStreetMap contributors，采用 ODbL 1.0。地形数据为改编的 Copernicus GLO-30，完整署名、适用许可与免责声明在 [NOTICE.txt](survey/NOTICE.txt)。

### 第一批实渲复核

2026-12-29 的三个试算版本分别查看 9、12、8 个视角。修正图书馆镜头落入坡面、门厅光线不足、玻璃与立面平板错误继承平滑法线，按校方俯瞰调整了露天看台和部分人行道。P03 的四米地表版本有 55 组资产、803,458 三角面和 72 条路线。图书馆两翼与场地高差、门前交通、校园种植、会堂内装和远景仍需继续校核。此处展示的是低采样中间结果。

![P02 与 P03 同机位 Cycles 试算](evidence/P02-P03.jpg)

### 生活、庭院与连续漫游

P04 新增中央大道两侧树列、竹山、荷塘、次入口、音乐台与两座亭子。15 个真实视角中可见广场路面边缘悬空、音乐台前看台遮挡和树冠过整。P05 增加路缘下折、变坡接头、枝梢叶片和层次照明，校正会堂与音乐台机位。再次查看 11 个机位。此次记录 69 个资产组、267 个网格原型和分件、4,340 个模型物件，展开约 422 万个三角面。2026 年 12 月 29 日数据，校外高层仅东北部分有 OSM 轮廓及层数支持，其他背景、行人、车辆和种植位置主要服务于视线、遮挡与尺度检查，可以分组关闭。

![中轴、宿舍与厅内迭代](evidence/First-P05.jpg)

[route.py](route.py) 在三维空间用分段三次样条配置摄影机，含双阶平滑升降、荷塘地面三角插值和厅内推定段。逐帧与已登记阻挡体做初检。镜头需要抽帧查看，不能单凭检测结果判定。运行 `.venv/bin/python -I "$p/route.py" "$run/model" "$run/shots.json"` 可取得每帧工作坐标、目标和等效焦距。

### P06 机位、影片和离线沙盘

当前版本默认启用[网格无损重排和回读检查](notes/packing.md)。

先用 P05 命令构建场景，再运行以下命令。浏览器版把场景和线路压入一个 HTML，读取时无需访问外站。需要支持 WebGL 2、解压流和现代 JavaScript 的浏览器，建议启用硬件加速。拖动旋转，右键平移，滚轮缩放，单击校区图跳转。按 G 切换步行，W A S D 前后左右，Shift 加速，空格切换播放与暂停，R 返回全校。主要建筑和水体的碰撞经过简化，小道、树、行人、栏杆与车辆可能穿透。

```bash
.venv/bin/python -I "$p/viewer/pack.py" "$run/model" "$run/shots.json" "$run/Pukou.html"
# 可选。此项需要系统的 Playwright 和 Chromium，只用自己生成的本地文件。
python "$p/viewer/smoke.py" "$run/Pukou.html" "$run/browser"
```

P06 的浏览器回归共四次。先后修正近地面闪烁、手机画幅、低帧率时按键松开还未移动。对构建后的文件用离线 Chromium 和 SwiftShader 从内存载入，截取桌面、竖屏和操作结果。全景、步行、转头、室内切换、暂停均可操作，星雕塑前实测向北移动约 4 m。未在真实手机、游戏引擎或 VR 头显上测试。

![离线沙盘的 Chromium 画面](evidence/P06-browser.jpg)

[摄影机渲染器](film/film.cpp) 将原始场景展开到 Embree 4 三角形加速结构，逐帧发射光线，计算阴影、雾和玻璃水面反射。色彩、材质和照明与 Cycles 版本有差异。需本机已有 C++17、Embree 4、FFmpeg、ffprobe 及 Noto Sans CJK。若系统仅有对应的 Debian 4.3.3 运行库，[编译脚本](film/compiler.sh) 会下载校验固定版本的开发包，将头文件解入指定的构建子目录，不更改系统或 Python 环境。命令行的缓存目录需为新目录。用同一配置、场景和编译产物恢复时在影片命令后加 `--resume`。

```bash
bash "$p/film/compiler.sh" "$run/cpu"
.venv/bin/python -I "$p/film/export.py" "$run/model" "$run/shots.json" "$run/scene.pk4"
.venv/bin/python -I "$p/film/proof.py" "$run/scene.pk4" "$run/shots.json" "$run/frames"
flock "$lock" "$run/cpu/pukou-film" "$run/frames/proof.pk4" 1280 720 2 2 0 45 24 |
  ffmpeg -loglevel error -n -f rawvideo -pixel_format rgb24 -video_size 1280x720 -framerate 24 -i pipe:0 -c:v png -threads 1 -start_number 0 "$run/frames/v%02d.png"
.venv/bin/python -I "$p/film/render.py" "$run/cpu/pukou-film" "$run/scene.pk4" "$run/shots.json" "$run/film" --lock "$lock"
```

首尾与中段共 45 帧用于逐镜检查。P06 调整了道路上行人和建筑格栅，减少穿人和细线闪烁。下图为各段中间帧。68.5 秒路线按 24 fps 设置 1,644 帧，镜头连续运动，场地、行人和车辆静止。会堂内部为推定布局。影片默认只输出画面、独立 WebVTT 字幕和署名说明。[实景机位](film/align.py) 定义 11 组校方全景立方图与三维模型对照视点，机位和角度含推定。校方摄影留作本地对读。

![P06 的 15 个三维镜头的实际试帧](evidence/P06-route.jpg)

### 独立资产与交换

保存统一工程时将路径改为 `"$run/model/Pukou.blend"` 便于交换工具读取。若已按本页首段示例在工作目录根保存，可先复制一次到该路径。导出、回读各自运行于独立 Blender 进程。

```bash
test -e "$run/model/Pukou.blend" || cp -n "$run/Pukou.blend" "$run/model/Pukou.blend"
flock "$lock" .venv-bpy/bin/python -I "$p/exchange.py" export "$run/model" "$run/exchange"
flock "$lock" .venv-bpy/bin/python -I "$p/exchange.py" verify "$run/exchange"
```

可以加 `--only hall star south` 只导出科学会堂、星和南一门试验包。P06 的三个独立 GLB 和三个 .blend 已实际回读，合并模型导入前后均有 58,262 个三角面和 41 个材质。最大包围盒分量误差约 0.008 毫米，仅说明文件传递精度。GLB 使用 Y 向上，局部平面 X 和 Y 对应 GLB 的 X 和负 Z，保持米制。独立文件保持相对高程，把水平组原点平移至零。交换方案保留基色、金属和粗糙度，玻璃转为不透明且未烘焙程序纹理。单独编辑的 Blender 资产保留原节点。科学会堂另有简化远景模型。碰撞框、局部变换与估计来源见导出目录的 manifest.json。

### 相机净空检查

构建影片数据后，可另行运行如下命令。检查结果与场景和轨迹摘要一起存储，便于定位重渲范围。

```bash
.venv/bin/python -I "$p/film/scan.py" "$run/cpu/pukou-film" "$run/scene.pk4" "$run/shots.json" "$run/clearance.json"
```

检查器展开实际网格，通过 Embree 求各帧镜心 3 m 内的最近三角面，检测同一段的相邻帧连线是否穿面，并对 16∶9 传感器做 33 × 19 的点阵检查。只把镜心小于 0.15 m、正前方小于 0.42 m、0.8 m 范围内遮挡超过四分之一点阵或相邻帧连线穿面的镜头标为需复核。距离上限并非实测远物距离。P06 和 P07 都无穿面警报，逐帧复核仍发现 P06 明湖段第 604 帧有树干短暂扫过画面中央。该镜头的最小中心深度为 0.96 m，P07 更新植被后为 4.61 m。门厅段镜心到上方金属横梁最小距离约 0.8 m。

### P07 至 P08 · 视角复核与错位修正

校名石远近两景、大平台与教学内院、思源图书馆与左涤江体育馆、第十五食堂与公寓的固定机位复渲如下。每两幅为一对，左侧为 P06，右侧为 P07。定位依据见[证据记录](survey/README.md)。校门石改向南约 13.5 m 后，近机位不再被遮挡。体育馆前有可见的绿岛，前方服务楼位置仍待实测。思源前廊的三根柱子、两侧墙体和后退的内部门窗需要共同复核。

![P06 和 P07 同机位对照](evidence/P06-P07.jpg)

P08a 从 42 个机位里选出全部 40 个透视站点做快速全校复看。大平台旗杆移向南侧花坛，竹山路面按坡度逐块铺石。亭子、角楼、田径看台、食堂格栅、公寓入口和室内尺度均接受其他机位检查。当前已发现思源东侧机位有树冠遮挡、会堂背面和附楼细节不足。P08b 对种植、车架、路灯及座椅做间距复查，校内最先发现的 17 处树干占路问题已消除。检查所用的建筑范围是有明确高度的简化阻挡框，道路为登记中心线按宽度缓冲的区域。校外背景不计校内精度，个别投影与屋檐穿插仍可能存在。

![P08a 中轴、教学、生活和体育区](evidence/P08-campus.jpg)

### 六条不剪切步行线路

在三维空间按平面弧长推进，逐帧插值场地网格高度并在两段上楼梯和观众席坡度处修正眼高。按 1.66 米人眼基准计算，路线速度约 1.29 至 1.83 m/s。在沙盘里用「导览」或斜杠键搜索地点，选择一条连续漫游路线。空格暂停或恢复，G 尝试在就近可行走位置接管。勾选框可关闭推定的校外建筑和部分背景植被。路径共 3,759 个采样点，每秒 8 个，显示时在采样点间插值，实际播放速度受设备帧率影响。

| 连续路线 | 估计长度 | 时长 |
| --- | ---: | ---: |
| 学府路经南一门、中央大道、星雕塑、会堂台阶、门厅至观众席 | 498.78 m | 272.63 s |
| 教学楼大平台至内院 | 94.25 m | 61.38 s |
| 思源图书馆三柱门廊 | 50.89 m | 34.25 s |
| 竹山石径 | 44.07 m | 34.25 s |
| 金陵大道至第十五食堂 | 35.64 m | 25.25 s |
| 体育馆前路与绿岛 | 68.54 m | 42.13 s |

初检在图书馆门前发现与两位行人冲突，移位后通过。几何射线复查又在体育馆南侧命中两棵错植在车道上的树。P08b 修正后，六条步行段均未发现相邻帧连线穿面，最近的网格到镜心约 0.80 米。该结果无法保证任意偏离路线的自由行走都不穿模。

```bash
.venv/bin/python -I "$p/walks.py" "$run/model" "$run/walks.json"
# P72C 起，复用上面导出的同版本影片几何和新编译的程序
.venv/bin/python -I "$p/film/scan.py" "$run/cpu/pukou-film" "$run/scene.pk4" "$run/walks.json" "$run/walks-check.json" --compact
.venv/bin/python -I "$p/viewer/pack.py" "$run/model" "$run/shots.json" "$run/Walk.html" --walks "$run/walks.json"
```

未指定 `--walks` 时打包工具会从模型重新计算步行路线。手工修改场地或行人后，请让电影、步行和沙盘使用同步重建的最新数据。

### P09 · 两种室内尺度

109 报告厅按六张校方立方面的可见特征搭建，科学会堂内部为供漫游测试的推定。二者均未取得施工图。报告厅设独立组，讲台、窗带、桌椅和天花可以拆开。实验大楼入口、会堂背面和屋顶、图书馆东附楼作为复核点新增。P09 构建得到 70 个资产组、5,001 个网格对象、51 个机位，实例展开后为 5,001,878 个三角形。

[对照程序](film/align.py)按 18 个固定和诊断机位生成方形透视图。拍摄位置、朝向和地坪标高都含估计，详见[读图记录](survey/README.md)。下列最后一步仅在已有合法本地图像参考时运行。输入以 1-01_f.jpg 等命名，全景摄影与带原片的拼图保留在 private 目录。

```bash
.venv/bin/python -I "$p/film/align.py" "$run/scene.pk4" "$run/compare"
flock "$lock" "$run/cpu/pukou-film" "$run/compare/rig.pk4" 544 544 2 2 0 18 24 |
  ffmpeg -loglevel error -n -f rawvideo -pixel_format rgb24 -video_size 544x544 -framerate 24 -i pipe:0 -c:v png -threads 1 -start_number 0 "$run/compare/v%02d.png"
.venv/bin/python -I "$p/film/align.py" "$run/scene.pk4" "$run/compare" --images "$raw/full" --sheet "private/pukou/$(basename "$run")"
```

P09 重新查看 20 个透视机位、18 组带参考机位、13 个离线 Chromium 操作结果。思源东侧、实验大楼入口的近景主视线较前清楚，附楼近看和科学会堂东侧仍落入树冠，实验大楼架空层中央有柱遮挡，思源后梁过厚，109 讲台与课桌距离有待按同一摄影点复核。浏览器用单核运行 SwiftShader，切换校外背景需重绘阴影，耗时较长。尚未测试真实移动终端或游戏引擎。

### P10 至 P12 · 视线、日照和连续镜头

同一套近似摄影站点复核了实验大楼铺地、入口柱网、109 报告厅的前后视野、思源附楼、宿舍空调与体育馆入口。增加细分的校外起伏、沿路行人、自习物件、落叶、座椅与林下细节。P12 记录 70 组资产、285 个网格分件和原型、5,071 个网格对象、61 个固定机位。实例展开共 5,928,420 个三角形，含校外背景。同一物件可按楼名、用途或独立网格修改，人员与车辆均为静态。

P06 留作对照的实片对应代码 `864b031a`。1,280 × 720，24 fps，15 段共 1,644 帧，68.5 秒。解码后逐段查看起点、中间和末帧共 45 帧。抽查发现开头的外围道路收尾突兀，荷塘段短暂接近树干，西区远景楼群的形体和层次单薄。复检总帧数与时间戳只说明文件完整。改用新代码复建得到的是更新后的模型。

第二条路线重用第一条步行路径，沿花带东侧走到南京大学星，从草坪外缘斜上，经会堂前横道折回台阶。从学府路到观众席连续推进约 524 米，不切镜头。用 [walkfilm.py](film/walkfilm.py) 输出 24 fps 的正常步行版，约 287.50 秒。用 [longtake.py](film/longtake.py) 生成变速版，最高速度约 11.67 米每秒，约 121.17 秒。P12 旧路线约 499 米，变速版 112.5 秒。P12 的 2,700 个镜心位置到网格的最短距离约 0.79 米，最短中心视线约 2.64 米。人物身高、入座和楼梯踏步过渡需继续结合实景复核。

下列命令接在建模、双环境复建、影片和六段步行命令之后。时间轴把 15 个摄影镜头、6 条步行和变速长镜头串在同一份可编辑工程内。导览和步行每三帧一个位置、四元数和焦距控制点，短镜头与长镜头逐帧记录。回读会检查控制点和每段开头、中间、末尾真正生效的相机。

```bash
.venv/bin/python -I "$p/film/checkvideo.py" "$run/film/Pukou-tour.mp4" "$run/shots.json" "$run/film-check"
.venv/bin/python -I "$p/film/sight.py" "$run/model" "$run/cpu/pukou-film" "$run/sight"
.venv/bin/python -I "$p/film/longtake.py" "$run/model" "$run/walks.json" "$run/arrival.json"
.venv/bin/python -I "$p/film/export.py" "$run/model" "$run/arrival.json" "$run/arrival.pk4"
.venv/bin/python -I "$p/film/scan.py" "$run/cpu/pukou-film" "$run/arrival.pk4" "$run/arrival.json" "$run/arrival-check.json"
flock "$lock" .venv-bpy/bin/python -I "$p/motion.py" build "$run/Pukou.blend" "$run/Tour.blend" "$run/shots.json" "$run/walks.json" "$run/arrival.json"
flock "$lock" .venv-bpy/bin/python -I "$p/motion.py" verify "$run/Tour.blend" "$run/tour-check.json" "$run/shots.json" "$run/walks.json" "$run/arrival.json"
.venv/bin/python -I "$p/film/render.py" "$run/cpu/pukou-film" "$run/arrival.pk4" "$run/arrival.json" "$run/arrival" --width 960 --height 540 --spp 2 --threads 2 --batch 72 --sun 2026-09-24T09:38
.venv/bin/python -I "$p/film/checkvideo.py" "$run/arrival/Pukou-tour.mp4" "$run/arrival.json" "$run/arrival-decode" --samples 54
```

沙盘的「导览」可切换同一天 08:24、09:38、15:45 三种近似太阳方向。软件 WebGL 渲染时，局部小件和校外建筑不参与阴影贴图。真实图像、对照底片和大型可交付文件保留在工程工作区，未收录到 Git。

### P13 · 从校园到周边

P12 生成的可编辑机位工程重新载入后，22 条轨迹的 8,103 个控制点全部核对，66 个帧点抽查了真正生效的摄影机，时间轴共 15,621 帧。南一门近景 Cycles 发现斑马线下方一块黑面，门前铺装和翠坪路使用了同一层高。P13 错开这两层，按校方照片调整科学会堂东侧平台与地形及星前铺地，加入外部地图，新增科学会堂和南京大学星的校方图片拟合机位。统一场景有 70 个资产组，288 个分件与原型，共 6,148,206 个展开三角形。校外范围、实测与估计的区别见[数据记录](survey/README.md)。

![浦口校园和邻里的三组固定机位前后对照](evidence/P09-P13.jpg)

复核了含西、北、南三侧道路的 20 张实渲。主机位的街路衔接已改善。仍可见近景铺地条带偏整、东北高楼雷同、远眺机位裁切。在共享 CPU 上，软件 WebGL 曾在全校画面截屏时超时，现按地块分区提交校外网格，并将地形底板分离，减少贴路时的坐标量化误差。

### P14 · 会堂、报告厅与沿线复核

P13 使用 Chromium 156 和 SwiftShader，15 项实操记录无异常。包括楼名查找、竹山步行接管、校外图层、下午日照、暂停、109 报告厅和 390 × 844 竖屏交互。P13 再看 Cycles 门塔机位，门前重叠导致的黑面已经消失。P14 在不同住宅区之间区分了屋顶、电梯机房、推定层数和楼组方向，保留有地图记录的外轮廓与高度。在北侧起伏处试加 280 株低精度树木。实际地界、房型、林相需另核。

全校 P14 有 70 个资产组、291 个分件或原型、5,044 个网格对象、70 个固定机位。实例展开后约 627 万个三角形。检查了 64 个透视机位、两套室内的 6 对机位、长镜头的 54 帧低采样实渲。15 段多机位、6 条步行和变速长镜头共 8,103 个镜心通过逐点与相邻帧之间的网格检查。变速长镜头最近处约 0.789 米，中心视线最短约 4.622 米，没发现相邻帧穿面。路灯从长镜头近前移开。艺术区内院仍需按全景复原，109 侧拍需要校准，西侧校外面貌与部分楼宇背面仍较简略。

![南一门、中央大道、科学会堂同机位对比](evidence/P12-P14.jpg)

`campus.py` 默认使用 `--lecture review` 近年候选。另起新目录使用 `--lecture vr` 保留旧全景布置，单独测试报告厅时可同时用 `--layout axis`。依据和未决问题见[两组证据](survey/README.md)。摄影机名称分别为 LectureFront、LectureSeats、LectureStage、LectureSide、LectureCross、LectureLight。

![报告厅旧景与近年候选的同机位比较](evidence/P14-interiors.jpg)

[engines.py](engines.py) 可在 GLB 生成后另行读出根节点，输出 Unity 和 UE5 的实例放置及碰撞框元数据。三件试包的 42 个盒子已做实际 GLB 根节点和八角顶点换算检查。工具不启动引擎，也不代替引擎端的材质、导航、采光或性能测试。

```bash
.venv/bin/python -I "$p/engines.py" "$run/exchange" "$run/engines"
```

只在读取原始 glTF 顶点时使用 `rawGltfToEngine`。若导入器已经把顶点和手性处理为约定轴向，只需按 `placement` 放置独立包。独立包保留朝向，不要再次旋转 1.35°。碰撞框尺寸是全长，中心是世界位置，旋转矩阵按行存储并左乘列向量。Unity 使用东、上、北三轴和米，UE5 使用北、东、上三轴和厘米。

### P15 · 艺术楼、深廊与铺地

[艺术楼](models/artcourt.py)的东庭、双层穿廊、月洞门、南门楼、沙龙、西院、陶艺工作室和配电附房按组建模。门廊的穿行路径从校内道路起步，经过南门楼后正前方为月洞门，向西进入穿廊。树木、庭石按全景大致摆放。西院和室内仍属低精度推定。全景相机和地图的两种连廊试配见[证据记录](survey/README.md)。

```bash
.venv/bin/python -I "$p/campus.py" "$run/art" --layout art --step 8
.venv/bin/python -I "$p/check.py" "$run/art" "$run/art-check.json"
.venv/bin/python -I "$p/walks.py" "$run/art" "$run/art-walk.json"
```

P15 全校有 70 个资产组、299 个分件或原型、5,122 个网格对象、76 个固定机位，实例展开后 6,649,084 个三角形。三柱图书馆增加第二排柱和后退的内墙，教学楼调整架空深度和上层连桥，科学会堂改为分块石材，体育馆转角和竹林入口相应补足灌木与石径。三套机位共 8,509 帧通过网格检查，七条步行路径占 4,165 帧。路径测试只针对镜心、镜心之间的连线和局部视野。艺苑第一版侧路偏宽、铺砖偏大，树群与实景有季相差异，需继续复核。P14 离线沙盘另有 15 个操作画面及脚本结果。

[glbcheck.py](glbcheck.py) 读交换包的二进制缓冲区、几何面索引、法线、第一组 UV、节点变换和展开边界。最初在旧版三组资产的小包上测试，共 5 个 GLB，最大边界差约 0.006 毫米。这个数值仅用于检查坐标传递。Unity 与 UE5 中的实际光照和材质还没有验证。

```bash
.venv/bin/python -I "$p/glbcheck.py" "$run/exchange" "$run/glb-check.json"
```

### P16 · 入口、转身、竹径和交换试验

[东庭与竹山](survey/README.md)相机不变，校正人字砖边长，沿路缘裁切，减少办公月洞门前的树冠遮挡。竹径调整西侧支路，保留右侧草地，增加真实竹节和细叶。CPU 试片以五个局部方向估算接地阴影，在近处补两束入射光线减轻树影硬边。沙盘用 WebGL 2 整数纹理保留 197 种材质的颜色及类别，材质 ID 在现有 8 位键内。

![艺术楼与竹山的同机位试片](evidence/P15-P16.jpg)

科学会堂的台口按净高差 1.20 米试排 8 级踏步，补齐台下基座、过道照明、后墙和放映窗。推定路线从观众席中间出发，登台转身回望，全长约 28.58 米。两次独立试片各查看 18 个画面，发现转身后的视线落在音箱上。抬高视线、放缓步伐和转头后，最大角速度从每秒 61.18° 降至 36.75°。这套室内设计供动线检验，仍没有现场测绘。全校共八条连续步行、十五段巡游和一条长镜头，累计 8,717 个控制点。含帧间插值的 24 fps 可编辑工程时间轴长 17,463 帧，人工查看片段与实际导出的影片长度另计。

```bash
.venv/bin/python -I "$p/film/kinematics.py" "$run/walks.json" "$run/walking-motion.json"
.venv-bpy/bin/python -I "$p/exchange.py" export "$run/model" "$run/exchange"
.venv-bpy/bin/python -I "$p/exchange.py" verify "$run/exchange" --all
.venv-bpy/bin/python -I "$p/fbx.py" "$run/exchange" "$run/fbx" star south hall
```

交换命令之前把上文 `studio.py build` 的输出设为 `"$run/model/Pukou.blend"`。每个导出 GLB 在写入后立即读取二进制流。验证时 `--all` 会在空场景逐件重新导入，同时检查每件带源工程的资产。FBX 只处理分面着色的建筑和装饰。旧版三件试包中，首次导入南京大学星时使用自定义分裂法线，个别角点偏差约 0.408°。改为导出面平滑标记、导入时按原三角形复算法线，三个试验模型共 58,262 个三角形，UV0 数值未变，最大角点位移约 0.004 毫米，最大法线偏差小于 0.000005°。所报误差为 Blender 回读结果，未实测 Unity 或 UE5。

### 全量交换与本地校验包

用 `exchange.py verify --all` 逐件重开完成后，再执行流检查、坐标转换和分区索引。下列示例约定同一次构建先得到 `$run/check.json`、`$run/NOTICE.txt`，以及各路线 JSON。完整步骤见 [Cloud 接续文件](CLOUD-HANDOFF.md)及[本轮数值与局限](notes/campus-01.md)。

```bash
.venv/bin/python -I "$p/glbcheck.py" "$run/exchange" "$run/streams.json"
.venv/bin/python -I "$p/engines.py" "$run/exchange" "$run/engines"
.venv/bin/python -I "$p/film/revisit.py" "$run/model" "$run/walks.json" "$run/revisit.json"
.venv/bin/python -I "$p/tiles.py" "$run/exchange" "$run/tiles.json" --routes "$run/walks.json" "$run/shots.json" "$run/arrival.json" "$run/revisit.json"
.venv-bpy/bin/python -I "$p/fbx.py" "$run/exchange" "$run/fbx" star south hall siyuan teaching yuhui gym atelier room109 home19
```

`tiles.py` 从整校 GLB 读取所有网格节点及其父级变换，用实际几何包围框判断所触及的 128 米格。跨过 64 格的大范围节点加入常驻清单。运行时按相机所在格取周围 3 × 3 格，逐段对查本格外扩 32 米的几何与碰撞包围盒，检查有没有漏项。索引在不同单元可引用同一网格，使用时要去重。远处可见集、切片、文件串流和显存占用有待真机检验。

`delivery.py` 在原检出中读取指定提交的浦口源码和一组明确列出的产物，在新路径创建本地 ZIP。必须给出能重建这次产物的真实提交号，工具不会凭渲染结果推断源码版本。它会检查交换清单、单件、回读记录和 SHA-256 的关联，写完后再读取压缩包中的每一项，旁边生成 `.verified.json`。可单独在新机器上验证已传输的 ZIP。

```bash
test -e "$run/NOTICE.txt" || cp -n "$run/model/NOTICE.txt" "$run/NOTICE.txt"
revision=$(git rev-parse HEAD)
.venv/bin/python -I "$p/delivery.py" build exchange "$run" "$run/Pukou-exchange.zip" --commit "$revision"
.venv/bin/python -I "$p/delivery.py" verify "$run/Pukou-exchange.zip"
```

这里的 `revision` 示例只适用于当前提交刚完成重建的情况。P06 对应 `864b031`，P14 变速长镜头对应 `c5f9374`，P16 交换及补拍对应 `dbd60e4`。`build movie` 读取同目录 `film/` 中完整的成片、字幕和解码抽样页。`build studio` 使用随首版产物保留的平铺目录布局，其中静态工程、带相机工程、导览、八条路线和重开记录在同一层。预设网页为 `Guide2.html`，实测记录目录为 `browser2/`，重测可另传 `--browser-run 2b` 指向 `browser2b/`。每个包直接收录已跟踪的该版校区源码与署名。合并前用所在提交的实际文件确认资料可分发。压缩和核验只在本地进行。
