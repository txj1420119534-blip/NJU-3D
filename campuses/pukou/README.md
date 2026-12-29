# 浦口校区 · 第一轮重建

工作范围覆盖学府路南一门、中央大道、南京大学星、科学会堂、教学区、生活区、体育区和艺术区。[空间控制与证据](survey/README.md)列明各数据源、年代与误差。[授权和署名](survey/NOTICE.txt)随数据和构建结果保留。坐标单位均为米。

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
flock "$lock" .venv-bpy/bin/python -I "$p/studio.py" build "$run/model" "$run/Pukou.blend"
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
