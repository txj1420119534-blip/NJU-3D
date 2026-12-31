# 鼓楼六稿 · 骑过中大路

[新旧表面的动态比较](duet-06.md)沿用本片机位，在同一帧里对照两条独立渲染的底片，另列重放、检查和取图方法。

4K 近景请先看[路面支承修订及新版复建流程](bearing-06.md)。下文保留原有轴心、传动、灯光和镜头的试验，旧版骑手与新版短片的高度和胎纹有差别。

从汉口路进校，一辆蓝车在树下穿过。先贴近脚踏，切到迎面、越肩、远送三个角度，最后看爬山虎和塔上的红星。自行车、骑手、落叶和晨光均为场景设计。人物为原创虚构角色。场地与[《梧桐深处》](camera-06.md)共用，曝光、剪辑和配乐独立。

| 短片帧号，从 0 开始 | 时间范围，秒 | 构图 |
| --- | --- | --- |
| 0–83 | 0–3.5 | 汉口路校门 |
| 84–155 | 3.5–6.5 | 跟右侧脚踏，镜头高约 26–45 厘米 |
| 156–239 | 6.5–10 | 从前面看头盔掠过树影 |
| 240–311 | 10–13 | 从肩后看向阳光 |
| 312–413 | 13–17.25 | 车渐远，景别放开 |
| 414–479 | 17.25–20 | 叶片近景 |
| 480–575 | 20–24 | 越过草坪向塔楼升起 |
| 576–647 | 24–27 | 从传动侧网格投影的片名和署名 |

源片时钟比短片大 456 帧，速度为 24 帧每秒。Blender 从 1 开始计帧，骑手出现在第 85 到 414 帧。七个移动镜头累计约 54.745 米。骑手及自行车的顶点全部在摄影机前方至少 1.863 米。把同一校区的表面另作相交检查，285,120 条视线和 40,320 条近身探针均通过。最小净距为 0.2392 米，在低机位开始处。未按行人净高限制低位或升空机位。

## 从齿盘到车轴

[近景替身](portrait-06.md)保留在原位。本片用 drive6.py 另做一套传动装置，拆去四个简化零件，补齿、铆钉、两种交替链板、反光条、头盔尾灯、背包扣饰和鞋面。共 195,099 个顶点、344,472 个三角面。前齿盘 39 齿，后飞轮 20 齿，两轴相距 442.549 毫米。一圈 100 节沿上下公切线和两个圆弧移动。为闭合现有几何，按轴距反求节距约 12.601 毫米。这组数值用于动画。

最初对比关键帧没有发现轮轴晃动。原网格在车身坐标中定义，插值时若把车架原点当作轮子的局部原点，车轮在两帧之间会偏离轮轴。把两个轮子和曲柄的局部原点移到各自的轴心，并在 331 个姿态上修正平移分量。原有转角保持不变，原 21 个部件中其余 18 个的姿态仍逐字节相同。重选原点对既有帧中心世界坐标的影响上界为 0.030 毫米。

在 136 度快门内取五个几何时刻，逐帧检查 121 个部件。光线求交在这些时刻间插值。转动取最短弧，最后一帧的后半次曝光沿前一段速度外推。

| 复查项 | 量值 |
| --- | --- |
| 330 帧的几何时刻总姿态数 | 199,650 |
| 三个轴心与车架的最大分离，修正前 | 13.809 mm |
| 三个轴心与车架的最大分离，修正后 | 0.062 mm 以内 |
| 链节末端和下一根销轴的检查次数 | 165,000 |
| 闭环销轴最大缝隙，五个几何时刻 | 0.296 mm 以内 |
| 轮胎外圈在两个时刻正中的弦高检查 | 0.085 mm 以内 |

这些是运动几何一致性检查。建模时先检查双精度链路再落到场景单精度坐标，两个计算的末位会略有区别。没有求解轮胎弹性或链条张力。

## 曝光与声音

每条主光线用独立的快门时刻、入瞳位置与太阳采样。摄影机、车体、骑手、落叶和动态遮光使用同一时间。林间体积光网格与大树摆动在每帧中心求值。车侧的补光随摄影机在空间中运动，近处路面另算轮胎接触阴影。按曲面连接关系对车管的顶点法线做角度加权。以部件、切平面和法线限制半影采样，防止把指尖、车筐、头盔边沿的阴影混在一起。用同一帧在不同快门时刻的场景亮度估计方差，在高方差位置有限地合并近邻。曝光历史在每处剪辑点清空。

骑行声由鞋底与曲柄位置反求相位，依据镜头和传动装置的距离与左右位置分配强度和声像。风声、链响、铃声与音乐均为合成。48 kHz、双声道、24 位 FLAC，计 103 个事件，整段约 −18.3 LUFS，真峰值 −4.6 dBTP。更换轴心后重新生成，编码音频摘要与原先相同。

## 复建

从[正片场景和轨迹](camera-06.md)及[近景资产](portrait-06.md)开始，沿用 WORK、take、close、route。WORK 中要有同一总装导出的 survey.geo、rig.json、film.bin、front.light 和经核对的 maps.bin、light.field、autumn/drop.txt 与 gust.json。以下均在仓库根目录执行。

~~~bash
s=campuses/gulou/campus6
py=.venv/bin/python
bp=.venv-bpy/bin/python
headers=$(printenv EMBREE_INCLUDE || printf '%s' "$WORK/includes/usr/include")
if [[ ! -f "$headers/embree4/rtcore.h" ]]; then headers=/usr/include; fi
export OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=passive
for src in lane6 shuttertest6; do
  g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -Wall -Wextra \
    -I"$headers" "$s/$src.cpp" -l:libembree4.so.4 -o "$WORK/$src"
done
job="$WORK/lane"
mkdir "$job"
person="$job/rider.bin"
cut="$job/edit"
"$py" -I "$s/drive6.py" "$close" "$route" "$person"
pitch=$("$py" -I -c 'import sys,json;print(json.load(open(sys.argv[1]))["drive"]["pitch_mm"])' "$job/rider.json")
NJU_RIDER="$person" "$WORK/shuttertest6" "$pitch"
"$py" -I "$s/lane6.py" "$WORK" "$take" "$route" "$person" "$WORK/autumn/drop.txt" "$cut"
"$WORK/negative_check" "$WORK/survey.geo" "$cut/camera.txt" "$cut/rays.csv"
"$py" -I "$s/negative_report.py" "$WORK" "$cut" "$cut/rays.csv" "$cut/sweep.json"
gulou_cycle_expose() {
  "$py" -I "$s/laneexpose6.py" "$WORK" "$cut" "$route" "$person" \
      "$WORK/autumn/drop.txt" "$WORK/maps.bin" "$WORK/light.field" "$WORK/lane6" "$@"
}
gulou_cycle_expose "$job/preflight" --width 768 --probe --samples 4
gulou_cycle_expose "$job/detail" --width 3840 --probe --samples 4 --frames 120 198 276
"$py" -I "$s/lanemix6.py" "$cut" "$route" "$person" "$job/Gulou-Lane-Stereo.flac" --keys .79 --chain 1.63
"$py" -I "$s/laneprint6.py" "$cut" "$person" "$job/card.png" --card-only
~~~

分段重算时，--only 选取完整镜头，--schedule 仍列出全片七个镜头的采样数。每个机位有独立的输入摘要、输出摘要和帧计数。已登记的同版段落可跳过。场景或成像程序改变后应换新输出目录。

~~~bash
gulou_cycle_expose "$job/roll" --schedule 4 6 5 5 4 4 4
"$py" -I "$s/laneprint6.py" "$cut" "$person" "$job/card.png" --folders "$job/roll" \
  --score "$job/Gulou-Lane-Stereo.flac" --out "$job/Gulou-Lane.mp4" --threads 3
~~~

若只想复现旧轮轴问题，可给 drive6.py 另设空目录的输出名并加 --control，再用这个模型运行 shuttertest6 时，在节距后加 --control。该对照应以非零状态退出。旧轴心不允许进入正式摄影。

## 在 Blender 和其他软件中继续工作

Gulou-Road.blend 置于解压后的 campus.blend 同级，使用相对路径挂接建筑库。灯板、落叶、摄影机和人物动画分别可调。Cycles 重拍时光照、雾、运动模糊与摄影程序有差别。独立人物工程含检查地面和参考光，供单独调整。将骑手 GLB 的第零秒放在影片第 3.5 秒。相机 GLB 在零秒开始。不要将短片骑手与正片的普通骑手同时显示。引擎需要自行设置剪辑、焦距、可见性和终止帧。

~~~bash
road="$ASSEMBLY/Gulou-Road.blend"
for action in make check; do
  "$bp" -I "$s/lanerig6.py" "$action" "$cut" "$WORK/autumn" "$person" "$road"
done
"$bp" -I "$s/studio6.py" "$person" "$route" "$job/studio" --lane --width 864 --samples 7 --threads 1
"$bp" -I "$s/shading6.py" "$job/studio/Gulou-Lane-Cyclist.blend" "$person" "$job/normals.npz"
"$py" -I "$s/motion6.py" "$cut" "$person" "$job/normals.npz" "$job/exchange" --lane
"$bp" -I "$s/motionread6.py" "$cut" "$person" "$route" "$job/exchange" "$job/check" --lane --samples 5
~~~

底图与衍生资料来自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。

## 比对记录

两列用同一摄影机、同一快门和四次采样。图像均从 3840 × 1620 的实渲按原像素裁取。可放大检查后轮的六角轴帽、轮圈的细金线和挡泥板边缘。

![第 120 帧的轴心修正](../../../docs/evidence/campus-06/axles.png)

另比较了修正轴心之前的车漆法线和曝光积分。第 276 帧在头盔上截取横向 996–1112、纵向 321–365 的小片，取灰度与半径参数 1.1 的高斯平滑之差，均方根由 8.58 变为 2.66。它只描述这一处高频变化。下图要和边缘、色泽与反光片形状一起看。

![第 120、198 和 276 帧的漆面、衣料与反光片](../../../docs/evidence/campus-06/varnish.png)

将共享的曝光和剪辑代码用于原正片，复拍 F0246、F0795、F4230、F4575、F5445 五帧。896 × 378 四次采样结果与改动前逐像素相同。重新编码 438 帧的片头试映件，MP4 摘要与原试映件相同。试映件含 126 帧独立片名，不能代替全片验收。

### Blender 4.5.16 LTS 和 glTF 往返

用修正后的车轴重建场景，重新打开《车道》的全校总装，检查独立棚拍和 glTF 重新导入后的动画。各自在 329 个帧间隔取 987 个分帧时刻，对前轮、后轮和中轴合计取样 2,961 次。总装及棚拍中三个旋转中心的最大偏差均为 0.044482 毫米，导回后为 0.044483 毫米以内。这里计算的是运动约束误差，和现场测量精度无关。

前五张为独立工程的 Cycles 实渲，后三张为 GLB 导回后在 Blender 重设棚灯的实渲。逐一看过握把、链轮、整车、背包和面部。角色保留简化五官和衣物块面，适合随车中景。贴脸特写仍能看出造型概括和手指关节的折面。

![骑行者及往返实拍](../../../docs/evidence/campus-06/rack.jpg)

两件 GLB 通过 Khronos 校验，错误和警告均为零。检查 121 个活动件的 40,051 组变换、1,033,416 个三角形角点法线，最大方向差 0.06758 度。七台摄影机的 576 组姿态导回后最大位置差 0.015312 毫米。变焦、焦距与快门需按附加数据恢复，普通播放器对光学参数的支持有差异。独立角色保留原总片帧号，短片总装已换算成片内时间。
