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
.venv/bin/python -I "$s/reflectors6.py" "$WORK/interior.light" "$WORK/front.light"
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
# 仍需按前文预热光场。保持完整剪接时间轴，只选需要拍摄的镜头。
"$py" -I "$s/develop6.py" "$WORK" "$take" "$WORK/avenue" --size 2048 864 \
    --lights "$WORK/front.light" --leaves "$WORK/autumn/drop.txt" --only arch canopy avenue
```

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
