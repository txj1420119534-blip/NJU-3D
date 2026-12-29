# 鼓楼 06 · 宽银幕摄影记录

本组画面从鼓楼总装中求交生成，拍摄时固定北大楼的局部原点、室外地坪和既有门窗尺度。十一栋重点建筑使用各自可编辑的 Blender 库，镜头侧另有一份三角网格缓存。所有数值以米计。静帧用 64:27 画幅，电影采用每秒 24 帧。制作手册与交接范围见[建模记录](craft-06.md)和[测绘记录](survey-06.md)。

## 重新拍摄

在仓库根目录准备已完成的总装文件夹 ASSEMBLY 和一个新目录名 WORK。请使用项目锁定的 Blender 和 GIS Python。系统的 Embree 4 动态库可直接使用。EMBREE_INCLUDE 可指向含 embree4/rtcore.h 的头文件目录，NJU_MAP_ATLAS 可指向由第四稿 optics.py 生成并校验过的采样库。资源的署名、再分发限制和获取位置沿用[第四稿文件](../campus4/optics.py)。不要将原始下载件提交到 Git。

```bash
s=campuses/gulou/campus6
bash "$s/stock6.sh" "$ASSEMBLY" "$WORK"
.venv/bin/python -I "$s/travelling6.py" "$WORK" "$WORK/test"
"$WORK/negative_check" "$WORK/survey.geo" "$WORK/test/camera.txt" "$WORK/test/measures.csv"
.venv/bin/python -I "$s/negative_report.py" "$WORK" "$WORK/test" \
    "$WORK/test/measures.csv" "$WORK/test/clearance.json"
```

摄影与复查读取完全相同的 camera.txt。每行是眼点 XYZ、偏航角、仰角、按横宽 36 mm 标定的镜头焦距、合焦距离、光圈、曝光补偿、冷暖偏移、饱和度、时刻、雾量、太阳系数、室内灯系数和剪辑号。头三个坐标和合焦距离单位为米，焦距单位为毫米，角度单位为度，时刻单位为秒。角度以本地格网北为零，正偏航朝西。镜头朝向由独立注视曲线确定。变焦与焦点移动分开计算，调焦以屈光度过渡。

```bash
set -euo pipefail
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
take="$WORK/test"
mkdir "$take/stills"
cam=("$WORK/film6" "$WORK/survey.geo" "$WORK/maps.bin")
light=("$WORK/light.field" "$WORK/interior.light")
"${cam[@]}" "$take/proof.txt" 1280 540 6 "${light[@]}" \
    2>"$take/stills/render.log" | ffmpeg -nostdin -loglevel error -n \
    -f rawvideo -pixel_format rgb24 -video_size 1280x540 -i - \
    -threads 1 -compression_level 4 "$take/stills/%03d.png"
"${cam[@]}" "$take/camera.txt" 864 364 0 "${light[@]}" \
    2>"$take/preview.log" | ffmpeg -nostdin -loglevel error -n \
    -f rawvideo -pixel_format rgb24 -video_size 864x364 -r 24 -i - \
    -filter_threads 1 -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p \
    -colorspace bt709 -color_trc bt709 -color_primaries bt709 \
    -threads 1 -c:v libx264 -preset veryfast -g 24 -crf 13 -movflags faststart "$take/preview.mp4"
ffprobe -v error -count_frames -show_entries stream=nb_read_frames,duration "$take/preview.mp4"
```

静帧命令的 6 是每像素曝光次数，使用不同的像素内落点、入瞳位置和太阳圆盘采样。设为 0 时输出运动画面，每个时间点都重新计算三维射线和相交表面。运动模式的相邻帧间，可以沿投影追踪缓存的照明，深度、表面方向及局部范围不符的样本会降权或剔除。快门拖影由三维点的投影速度近似。剪辑切换清空历史。光照探针缓存 light.field 仅可在几何、采样库和计算代码均相同时共用。换版本或换场景要用新工作目录。阴影、透射、反射、空气和色彩还原均是美术近似。Blender 工程内直接用 Cycles 重渲，色调和玻璃表现会有差异。

## 第一次试映

试装草稿 A 的拍摄次序为藤蔓近景 72 帧、北大楼 96 帧和梧桐大道 72 帧。H.264 无声工作样整段复解为 240 帧、10 秒。该次摄影发生在近景叶面、天际线和六栋附楼继续修订之前。重建当前工程会拍到新版本。

每帧在镜头周围采 70 个方向，画幅内采 33 × 15 个方向，沿相邻帧镜头中心和左右肩宽走线查穿越，切镜时跳过跨段连线。步行镜头另查眼高和相邻地面变化。试拍三段的最近物体采样距离为 2.494、1.957、1.690 米。第三段眼高为 1.690 至 1.754 米。抽样未检出近裁面、穿越或肩部碰撞，结果仅适用于相应路径。窄栏杆和帧间小物体仍需通过画面复查。

检查运动时发现，低分辨率下细树枝、草坪亮部和深色门框仍有少量跳动。近焦的黄叶呈折纸状，左后方的高楼高度也偏低，分别进入几何复核。

## 第二次试映与运动取样

在第四次总装样稿上截取第一次试映轨迹的第 25 至 48、116 至 139、184 至 207 帧，序号从零起。剔除镜头间的跳转，旧摄影机 C 和新摄影机 D 都在相同场景、灯光和 864 × 364 画幅下曝光 72 帧。D 沿上一帧和本帧的风动量在同一三角面上插值，按实例线性变换还原位移。对于小于像素的枝叶同时限制高光频闪。放映端用 BT.709 还原亮度，另拍三幅每像素 12 次曝光的独立静帧作为参考。

| 镜头 | 单帧参考误差 C → D | 相邻帧差 C → D | 差值大于 25 的像素比例 C → D |
|---|---:|---:|---:|
| 叶脉 | 3.42 → 3.56 | 3.71 → 3.04 | 2.24% → 1.68% |
| 北大楼 | 7.44 → 6.10 | 10.14 → 7.21 | 10.92% → 6.70% |
| 梧桐大道 | 6.38 → 5.62 | 9.14 → 7.34 | 9.49% → 6.87% |

单帧参考取短样的第 10、37、63 帧，两边都做标准差 0.53 像素的低通。相邻帧差是每个镜头 22 对画面经 DIS 光流对齐后，忽略边缘 10 像素所得的平均绝对亮度差，范围 0 至 255。物体遮挡变化、光流误差和编码也会影响结果。该计算仅用于复核，从未用于生成补帧。相较远景，近摄叶片的局部边缘偏软，入选前另看两次原生曝光的 2048 × 864 样片。树干和细枝在高反差边缘仍有细小跳动。此试验早于中央草坪改铺。

在前述 test 轨迹目录旁，用下列命令重取三段轨迹。用 motion.txt 拍运动，用 contact.txt 拍单帧。先前保存的旧版本可在旧提交的单独导出目录编译，保留 06 的场景输入。

```bash
.venv/bin/python -I "$s/shutter6.py" "$WORK/test" "$WORK/short"
.venv/bin/python -I "$s/shutter6.py" "$WORK"/contact/00{1,2,3}.png \
    "$WORK/before.mp4" "$WORK/after.mp4" "$WORK/measure.json"
```

## 按镜头保存

以 2048 × 864 试拍叶面 24 帧和路上 18 帧。逐段写入 H.264 4:4:4 镜头文件，编码时显式设置色彩原色、传递曲线和矩阵为 BT.709。第一次 24 帧试拍缺少前两项，检查脚本拒收，重新标记后单独复解通过。第二次 18 帧试拍直接通过。两段各核对首、中、末画面。先画关键帧，使用随当前场景生成的 light.field。场景或光照版本不同时，不能沿用先前的场缓存。

```bash
if [[ ! -f "$WORK/front.light" ]]; then
    .venv/bin/python -I "$s/reflectors6.py" "$WORK/interior.light" "$WORK/front.light"
fi
.venv/bin/python -I "$s/develop6.py" "$WORK" "$WORK/test" "$WORK/clips" \
    --size 2048 864 --passes 2 --lights "$WORK/front.light"
```

每段单独记录场景、材质、摄影机程序、轨迹、灯光、原始 RGB 字节以及编码视频的 SHA-256。复解通过后才写入正式片段名。重新运行同一命令时核对文件及其来源，已完成的整段无需重渲。中途失败的临时文件以点开头，保留在输出目录。重拍可指定 `--only` 和镜头名，新设置要另开输出目录。二源壁用两处暖白反射光模拟有树荫时的补光，未作为实有路灯写入建筑库。

## 分镜与连续步行

第六稿先用 F 总装试排 50 个镜头，5556 帧，231.5 秒。合计轨道长度 408.97 米，切换处的距离没有计入。逐帧计算摄影机邻域、495 个画面采样点、地面、肩线和相邻眼点间的遮挡。在这版场景中未报阻断。此处记录的是轨迹验算。看片和成片检查另记。

北大楼长镜头占 708 帧。由主草坪南侧的小径起步，先经八级台阶到平台，再上七级进入门厅。按 2 厘米间隔采样的路面设置基线，步幅与台阶进深分别匹配。眼高用平滑过的地坪加 1.613 米，步态附加竖向位移 6.7 毫米、侧向位移 9.3 毫米。按实际求交结果，眼点离脚下表面 1.520 至 1.7004 米。最小邻域距离为 0.4955 米。靠近门洞逐步打开曝光。把这一段单独导出时改用 `--edit passage`，开头时刻会归零。

## 梧桐落叶

在两段树冠下向上探测 2541 个位置，选取 21 处树冠下缘。叶片由翘曲的三角面、叶柄和左右叶缘构成。按假定阵风和翻滚计算迎风面积、重力、阻力及侧向漂移，每秒积分 192 次。落点受道路三角网约束。投影、遮挡、影子和跨帧运动均使用世界坐标。叶片尺度和风速为表现性估计。

以 1216 × 512 画幅锁定光照和相机，在第 555、671、751、770、789、806 帧各曝光两遍，比较有无这组叶片。通道差大于 8 的像素依次为 38、42、128、169、187、157 个。另查局部放大图，叶片在枝隙和远景中占比小。首尾片段不加这组叶片。第一个用到它的镜头从帧 540 起，前一个时刻留给快门计算。改动前几段时长必须重新定时。

```bash
py=.venv/bin/python
take="$WORK/film"
"$py" -I "$s/travelling6.py" "$WORK" "$take" --edit film
"$WORK/negative_check" "$WORK/survey.geo" "$take/camera.txt" "$take/rays.csv"
"$py" -I "$s/negative_report.py" "$WORK" "$take" "$take/rays.csv" "$take/sweep.json"
"$py" -I "$s/fall6.py" "$WORK" "$take" "$WORK/autumn"
"$py" -I "$s/track_bike6.py" "$WORK" "$take" "$WORK/bike" --context
.venv-bpy/bin/python -I "$s/rider6.py" "$WORK/bike/route.json" "$WORK/bike/rider.bin"
# 仍需按前文预热光场。保持完整剪接时间轴，只选需要拍摄的镜头。
"$py" -I "$s/develop6.py" "$WORK" "$take" "$WORK/avenue" --size 2048 864 \
    --lights "$WORK/front.light" --leaves "$WORK/autumn/drop.txt" --passes 2 --crf 14 \
    --rider "$WORK/bike/rider.bin" --only arch canopy avenue
```

## 沿中大路骑行

先试了只有末段 132 帧的骑车背影。入校镜头已经能透过校门望见树下，故把同一辆车的运动向前延伸两个镜头。以胶片 0 起算，539 帧保存速度参考，540 至 869 帧出画。第一张从门外向北看，切到抬头镜头时学生逐渐离开下画缘，换成 41.16 毫米镜头时摄影机跟进。左侧道路消失点留给建筑。[门内外、侧面和正片试拍](../../../docs/evidence/campus-06/rider.jpg)。

路线取自 T17 道路曲线。按 1.07 米轴距求前后轮所在沥青三角面的高度，左右各扩 0.475 米复核路面类型。出画部分行程 47.883 米，车速 11.60 至 13.69 公里每小时，按轮半径 0.331 米和 20/39 传动比计算踩踏。按曲率和踏频小幅侧倾。纵坡拟合时两轮支点与采样点的最大分量差 0.146 毫米，数值不含胎面多边形、路面测绘和软组织形变误差。

21 件组件，29,468 个三角面。手握点随车把，踝关节随脚踏，腿部两节长 0.431 与 0.426 米。膝内角在 67 至 138 度间，肘内角在 102 至 108 度间。外套、头盔、书包和人物均为原创近似几何，面部只满足远处背侧视点。骑车经过和放映活动为叙事情境。车轮按实走长度旋转，交给同一束主光线计算车身、叶片和校园的遮挡，人物投影与跨帧速度使用三角形交点。各镜头有输入哈希，剪接时复核三段骑行动作及落叶序列相同。可用 `plates6.py "$take" "$WORK/bike" "$WORK/plates"` 生成一组独立剧照机位。

## 相邻像素的批量求交

把同一行的八条主光线分成一组，送入 Embree 4。只对首个不透明表面合并太阳阴影求交。玻璃后的二次求交、反射和落叶仍逐条处理。光圈、采样时刻、视锥和每条光线的深度范围保持一致。行末余数保持逐条计算。要全部逐条运行，可在编译 film6.cpp 时加 `-DNJU_SCALAR`。

在同一 F 总装、同一太阳和相位下，对九个 624 × 263 画面各跑三次。试验路径依次为逐条求交、只合并主光线、同时合并主光线和太阳阴影。单线程 CPU 用时合计 17.88、17.35、16.10 秒，主机同时有别的负载。某些林荫镜头第二种和第三种更慢。末种相对逐条计算的线性 RGB 差向量长度均值为 0.000071，1477008 个像素中 657 个大于 0.025，7 个深度差大于 1 厘米。极细边线附近仍可能选中不同的三角面。

```bash
# F 版的 sprig north aerial avenue lintel redmaple math threshold reading 各取 proof 中间位置。
# 后续分镜先按名称重查行号，保留完整时间轴。
awk 'NR==2||NR==8||NR==11||NR==23||NR==38||NR==71||NR==110||NR==137||NR==143' \
  "$take/proof.txt" > "$take/compare.txt"
g++ -std=c++17 -O3 -fopenmp -march=native -ffast-math -I"$WORK/includes/usr/include" \
  "$s/lensbench6.cpp" -l:libembree4.so.4 -o "$WORK/lensbench6"
OMP_NUM_THREADS=1 "$WORK/lensbench6" "$WORK/survey.geo" "$WORK/maps.bin" \
  "$take/compare.txt" "$WORK/light.field" "$WORK/front.light" 624
```

## 大礼堂的放映试验

由第五稿的空幕起拍。影片设想在礼堂里放映两张本校建筑近照。先从入口见到北大楼的幻灯，台口反打时切换底片，转回楼座看到「1919」。接下来切到北大楼西南角基石。放映机、影片内容、光束和活动均属情景设计，未考证礼堂设备的型号和历史使用方式。

![礼堂门厅、池座、台口和楼座的两轮照片](../../../docs/evidence/campus-06/screen.jpg)

屏幕为大礼堂模型里原有的两块三角面，有效宽 5.860 米，高 3.905 米。镜头中心在礼堂局部坐标 (9.83, 0, 5.61)，支架所在的平台高 3.90 米。先检查从镜头到幕面的 53 × 39 个位置，靠近上边界的三行有部分光线被卷轴截住。四周各留宽高的 2.25%，试射中间 33 行共 1749 条光线全部落到屏幕上。反打的 90 个机位到放映镜头前均无遮挡，沿视线继续延伸至少 1.83 米才遇到后方几何。图中上缘黑色缺口在修正的试拍里消失。颜色依幕面反射、边缘渐暗和体积散射做近似。光束积分按摄影机和前景模型间的一段有限长度计算。

将已拍好的两张横幅静帧路径填到 TOWER 与 STONE。命令不改动建筑或轨迹。验证用当前编辑中第 45 镜的台口反打。两张底片的缩放、时序和原图哈希保存在 projection.json。修改剪辑后重建幻灯与落叶。上图右下方使用第一轮勒石静帧。


```bash
"$py" -I "$s/projection6.py" "$WORK" "$take" "$TOWER" "$STONE" "$take/lamp" --lamp 9.83 0 5.61
"$py" -I "$s/beamcheck6.py" "$take/lamp" "$take/camera.txt" "$take/beam.txt"
"$WORK/negative_check" "$WORK/survey.geo" "$take/beam.txt" "$take/beam.csv"
"$py" -I "$s/beamcheck6.py" "$take/lamp" "$take/camera.txt" "$take/beam.csv"
"$py" -I "$s/develop6.py" "$WORK" "$take" "$WORK/hall" --size 2048 864 \
    --lights "$WORK/front.light" --passes 2 --projection "$take/lamp/slides.bin" \
    --only foyer stalls lectern balcony
```

## 第六稿 52 个镜头

H 总装加拍图书馆门前与自行车两镜，修正操场、门厅、楼座等机位。J 剪辑全长 239.25 秒，24 帧每秒，5742 帧，有效轨道长 413.0379 米。在实际场景里逐帧复查 2842290 个画幅采样点、401940 个邻域方向以及相邻眼点和双肩之间的路径，未触发设定的阻断阈值。轨迹的 SHA-256 为 `6c5811da7ac878824f39ac99fbb41a24bd21fd720ee1266f2c0486471de6c91b`。这类测量无法证明所有角度和任何路线都可通行。

原先西南角刻字的中间帧对焦在 2.387 米，刻字处距焦平面约半米。现按南墙网格四个凹刻数码的中心，把北大楼局部坐标 (−31.9485, −9.717, 0.809) 米投影到视轴。84 帧的光轴距离从 2.0075 米过渡到 1.7166 米，光圈 f/3.42。原有凹刻字侧壁、两处 9 的字心、圆线脚和 17 道凿痕均保留。石英斑、孔隙、雨痕与斜射遮蔽为摄影估计。纹理试验先细看左右侧面，初次颗粒过黑、侧面存在拉伸，复拍改用三维取样并减淡黑斑。H 和 J 仅第 47 镜的光圈、焦点和色调记录变化，几何测量 CSV 摘要一致。

记录的是轨迹和关键帧状态。在实际分段拍摄时，片头两镜沿用 F 总装，之后采用 H 总装。第 3 至 5 镜在 H 时间轴曝光。各片段保留实拍时的输入摘要，最终合成按 J 时间轴逐片段比对摄影机行及剪辑边界。

## 《梧桐深处》配乐与合成

钢琴的两个弦列分别做轻微失谐，泛音衰减比基频快。弦乐有独立的起音、相位和揉弦。风声、叶片、鸟鸣、车铃、放映机和脚步均由本项目合成。未引用校园实录或现成乐曲。长镜头进门的 55 次落脚以同一条步态曲线取时，在台阶和室内切换鞋底触地和反射参数。大礼堂一段保留放映画面与声音的情景设定。

第六稿正片 5742 帧，另有片尾底图 126 帧。带片尾总长 244.5 秒。双声道 FLAC 为每秒 48000 采样、24 位，每声道 11736000 个采样。单独测得 −18.1 LUFS，范围 5.1 LU，真峰值 −1.9 dBTP。该数值为编码 AAC 之前的测量。单独制作片头小样可在 score6.py 后加 --seconds 和所需秒数。若要试装含片尾的前三镜，用 --seconds 18.25，并在 edit6.py 后加 --count 3。正式片尾有独立的校园底图与地图署名。


```bash
# 继续使用前文的 WORK、take、py 和 s。输入目录内每镜均须有视频和同名记录。
mkdir "$WORK/master"
"$py" -I "$s/score6.py" "$take" "$WORK/master/soundtrack.flac" --endcard
"$py" -I "$s/credits6.py" "$WORK/metric.json" "$WORK/master/title.png"
"$py" -I "$s/edit6.py" "$take" "$WORK/master/soundtrack.flac" "$WORK/master/title.png" \
    "$WORK/master/gulou.mp4" "$WORK/clips" "$WORK/avenue" "$WORK/hall" --preset medium
```

试剪时发现，用 concat 拼接后直接传递时间戳，MP4 的最后一帧持续时间被记录成零。对照了六种写法，固定原来的 24 帧每秒并核查没有增删帧，逐帧检查输出显示时间、分章关键帧和全片音画采样数。前三镜加片尾试装复解出 438 帧、18.25 秒。每一镜按名称、起止位置和相机行摘要对齐，源剪辑和目标剪辑的其他镜头可以不同。发现缺片、重拍冲突、镜头行变化、声音版本不符或媒体文件变化时拒绝出片。

## Blender 摄影工程

使用 J 版轨迹、H 版装配、修订后的骑行文件和两张放映底片。整组解压到同一目录，先打开 Gulou-Film.blend。时间轴 1 至 5742 帧，每秒 24 帧。52 个切镜标记切换镜头。拖动某镜头的摄影机可以调构图，改动位置和光圈后要更新关键帧。灯光、风场、调色、玻璃和画面颗粒由电影程序独立求值。Blender 文件保留几何、材质节点、摄影机和动态道具，使用 Cycles 独立着色。声音与片尾卡另行合成。

首次试装时，后台的场景副本没有持久引用，重开后只剩原来的 13 个标记。用含一个立方体的测试库复现后，为本地电影场景添加保留标记，移除内存中的外部场景入口，保留外部物体和子集合。未改写任何建筑文件。另存、关闭并重开后，入口只有一个本地电影场景。其 2,978 个场景物体引用 11 个库文件。共检查 38 张已打包图像，包括两张银幕幻灯。放映机、车辆、人物和树叶分别在可编辑的集合内。

对 5,742 帧的机位、视线、焦距、合焦距离和光圈曲线逐轴检查，对所有剪辑点另用实际场景切换相机。最大位置差 0.0312 毫米，角度差小于 0.000007 度，合焦距离差 0.0153 毫米以内。又核对 21 片叶子的 5,209 个位置及旋转、21 个骑行组件的 6,951 组变换与出入画时间。骑行首末在 Blender 中为 541 和 870 帧。以上比较限于转换精度，未把美术推断计作测绘。

```bash
# ASSEMBLY 中已有 campus.blend 和十个库，WORK 中已准备摄影轨迹与数据。
bp=.venv-bpy/bin/python
FILE="$ASSEMBLY/Gulou-Film.blend"
"$bp" -I "$s/rig6.py" make "$FILE" "$take" "$WORK/autumn" "$take/lamp" --rider "$WORK/bike/rider.bin"
"$bp" -I "$s/rig6.py" audit "$FILE" "$take" "$WORK/autumn" "$take/lamp" --rider "$WORK/bike/rider.bin"
"$py" -I "$s/bundle6.py" "$FILE" "$take" "$WORK/autumn" "$take/lamp" "$WORK/master/Gulou-06-Blender.zip" \
    --head "$(git rev-parse HEAD)" --rider "$WORK/bike"
```

打包器校验库树和工程摘要，写入资产索引、机位、资料、说明和 SHA256SUMS.txt，再从包内分别回读每个条目。供引擎导入的[静态 GLB 单独生成及验证](exchange-06.md)。

## 从已交付的 Blender 包重拍

[北大楼、骑行、大礼堂、门阶和阅览室的五次重拍](../../../docs/evidence/campus-06/replay.jpg)采用包内摄影机、树叶、人物和幻灯，分别对应从零起算的第 246、795、4230、4575、5445 帧。这里的 F 编号比在 Blender 时间轴上小一。实测重拍分辨率 896 × 378，每像素四次采样。取景来自新解压的 47 个文件，布景、材质库、反光板和光场沿用 H 版工作区。重拍器核对清单、库的场景摘要、镜头、轨迹、动画和几何测量版本。它只接受随包的原始轨迹。编辑后的新机位需要另做测量。

在新机器上要先准备本项目的两个 Python 环境、所需头文件和有使用权的采样库。解压 Gulou-06-Blender.zip，将 ASSEMBLY 设为含 campus.blend 的目录。WORK 指向尚未创建的临时目录。stock6.sh 也接受解压包内的「数据」目录结构。已有匹配的工作区时，跳过第一条构建命令，按当前工作区路径传入 --exe、--maps 和 --field。首次生成光场需要额外时间和空间。

```bash
s=campuses/gulou/campus6
py=.venv/bin/python
bash "$s/stock6.sh" "$ASSEMBLY" "$WORK"
"$py" -I "$s/replay6.py" "$ASSEMBLY" "$WORK" "$WORK/check" --verify
"$py" -I "$s/replay6.py" "$ASSEMBLY" "$WORK" "$WORK/five" \
    --frames 246 795 4230 4575 5445 --width 896 --samples 4
```

### 自行车停放处的焦外高光

原片第 26 镜中，车把上方的梧桐树冠有亮点跳动。保留机位、焦距和 f/1.86 光圈，按面积把光瞳切成同心环，每像素分别错开环内半径。在镜头响应曲线之前，依据视轴深度与焦面距离，取焦后弥散半径超过 1.65 像素的部分，在 5 × 5 像素内综合相近焦外光。篮筐、车把和辐条需要保留原有的边缘。编译开关只供这一镜复拍使用。

```bash
headers=${EMBREE_INCLUDE:-"$WORK/includes/usr/include"}
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -I"$headers" \
    -DNJU_IRIS6 "$s/film6.cpp" -l:libembree4.so.4 -o "$WORK/iris"
"$py" -I "$s/replay6.py" "$ASSEMBLY" "$WORK" "$WORK/iris-test" \
    --exe "$WORK/iris" --only basket --samples 3 --width 2048 --crf 12
# ORIGINAL 指向原先的 26-basket.mp4，旁边需有同名 JSON。
"$py" -I "$s/rack6.py" "$ORIGINAL" "$WORK/iris-test/clips/26-basket.mp4" "$WORK/iris-test/check.json"
```

[左右对照图](../../../docs/evidence/campus-06/iris.png)截取两次试拍的相同区域，保留 2048 × 864 画面原始像素。前一版每像素两次采样，后一版三次。复解全部 84 帧，各取一半宽高，用两次试拍的平均灰阶图定位角点，比较两组素材在同一运动轨迹上的中心帧与前后平均灰度的绝对差。通过双向运动检查的轨迹点共 31,929 个。逐组三帧取 95 分位数，再取全镜中位数，原片为 8.26，新片为 5.58。第 2518 帧从 15.70 降至 5.20。第 2556 帧篮筐和辐条区域的高频残差均方根从 13.92 和 5.99 降至 10.29 和 4.71，部分细节也有软化。复看高光、车把、车篮和钢丝交错位置后选用复拍。取样数、积分方式同时变化，不能据此分别量化两者的贡献。
