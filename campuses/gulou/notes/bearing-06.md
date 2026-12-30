# 《骑过中大路》里的两只轮胎

![蓝车经过树下，画面下方左为原始接地，右为沿沥青表面重定位](../../../docs/evidence/campus-06/tread.jpg)

4K 移动摄影中发现车轮下缘被削平。沿着画面中的胎底看，左下有一段过长的平边。上图取自第 120 帧的 3840 × 1620 试拍，使用十次采样。下方为同一曝光时刻的局部对照，两侧各四次采样。右侧把车与随行相机升高 19.5 毫米，并细分轮胎。原[轴心和传动试验](lane-06.md)与《梧桐深处》正片保留，本文对应独立短片的新版本。

## 车轮落在哪一层

最初按地形支承，忽略了场景道路顶面。将建筑、道路和地形放回同一米制坐标，在每个轮心处相交地表及各层道路三角形，取最高点。两轮各有 331 个位置，含一个预备姿态。得到的都是 gulou_way_surface_asphalt，顶面比地形高 20.999659 至 21.000326 毫米。轮心前后 66 毫米及左右 21 毫米范围内再取 3,972 点确认位置。这里的厚度来自场景建模，不能反推中大路实际铺装厚度。

将 1.5 毫米作为轮胎受载时的压缩量。保留原有车速和转速，仅在四段有车的镜头同步更新高度。前后轮各有 240 个圆周采样和 74 点闭合断面，外半径 331 毫米，宽度名义值 42 毫米。胎冠中心连续，两肩各有两条排水槽与错开的斜纹，侧壁有一道窄反光带。轮毂、钢丝、挡泥板、脚踏和 100 节链条继续绕原来的各自转轴活动。骑手和整车共 229,179 个顶点、412,632 个三角面和 121 个活动件。

在 136 度快门内，独立重算旋转的最短弧和顶点的区间插值。每帧取五个几何时刻和四个区间中点，330 帧、两个轮子共 5,940 个样本。每次在实际三角面上求轮胎最低点与滚动中心线的两个交点。以下为几何检查，未求解胎压、接触力或侧壁弹性。

| 量值，毫米 | 旧位置 | 路面支承及细胎纹 |
| --- | ---: | ---: |
| 前后轮的相交深度范围 | 20.452–21.099 | 1.344–1.599 |
| 前轮接地弦长中位数 | 230.004 | 62.387 |
| 后轮接地弦长中位数 | 230.005 | 62.387 |
| 第 120 帧正中前轮接地弦长 | 229.567 | 62.447 |
| 第 120 帧正中后轮接地弦长 | 229.568 | 62.448 |

新轨迹有 576 帧，七段共 54.745 米。285,120 条画面探针及 40,320 条近身探针未报冲突，最近净距为第 84 帧的 0.2587 米。重放 199,650 个曝光姿态，三根转轴偏差上界 0.062 毫米，链条相邻销轴最大间隙小于 0.296 毫米。先看了七个镜头的首中尾 21 张实渲，再看第 84、120、155 帧的 4K 画面。背包、手指和五官仍为概括造型。

## 编辑和交换

先解压 Gulou-06-Blender.zip，再把 Gulou-Rolling.zip 解在同一层。打开 Gulou-Rolling.blend。链接 11 个库，灯板、七台相机、21 片落叶及骑手可调。Blender 的第 85 到 414 帧出现骑手。独立棚拍文件 Gulou-Rolling/Gulou-Lane-Cyclist.blend 用正片时钟，对应第 541 到 870 帧。新版交换文件和声音都在 Gulou-Rolling 子目录中。不要混用试制阶段同名的单体文件。

在 Blender 4.5.16 LTS 新进程中重开整校总装及单体，验证 40,051 组姿态。相机和车各自的 GLB 经 Khronos glTF Validator 2.0.0-dev.3.10 验证，错误、警告、信息和提示均为零。导回时七台相机的 576 个位置最大偏差 0.01531 毫米，1,237,896 个角点法线最大偏差小于 0.068 度。整校、棚拍及导回三次分帧检查中转轴最大偏差均小于 0.045 毫米。这些量描述交换和插值，和城市测量精度无关。

棚拍看了六幅 Cycles 实渲，GLB 导回后重拍并检查了其中四幅。后轮胎纹、手指、链条与整车在两组里均能辨认。引擎中需自行配置顶点色、机位切换、光圈、变焦和运动模糊。Unity 和 UE5 尚未实机测试。相机从 0 秒开始，骑手从 3.5 秒开始，17.25 秒隐藏。独立的 48 kHz 立体声 FLAC 从零秒开始，103 个合成声响事件，−18.3 LUFS、−4.6 dBTP，含三秒片尾。

Gulou-Rolling.zip 本次共 32 项、41,297,752 字节，SHA-256 为 `79481d6ba18bc2e4acd944efb1f1ca88969cb21454beb1b1ccaa5642f32cc7a4`。已逐项解码复算，并从基础压缩包直接比对 11 个链接文件，无文件名冲突。此包未提交 Git。基线 `6a90283`，上次检查点 `28fe489`。在 4 核 CPU 配额下，重建总装约 31 秒，重开约 47 秒，导回并重拍约 139 秒。

## 从新目录复建

沿用[原短片](lane-06.md)的 WORK、take、ASSEMBLY 和编译后的摄影程序。WORK 内需保留 survey.parts.json。ASSEMBLY 指向已解压的基础包，保留其中的 SHA256SUMS.txt。在仓库根目录执行。NODE_PATH 指向已有的 gltf-validator 所在的 node_modules。

~~~bash
s=campuses/gulou/campus6
py=.venv/bin/python
bp=.venv-bpy/bin/python
job="$WORK/rolling"
mkdir "$job"
cut="$job/edit"
route="$job/track/route.json"
person="$job/chain/rider.bin"
studio="$job/studio"
road="$ASSEMBLY/Gulou-Rolling.blend"
score="$job/Gulou-Lane-Stereo.flac"
"$py" -I "$s/track_bike6.py" "$WORK" "$take" "$job/track" --context --asphalt "$WORK"
"$bp" -I "$s/rider6.py" "$route" "$job/track/rider.bin"
"$py" -I "$s/fabrication6.py" "$job/track/rider.bin" "$job/face/rider.bin" --portrait --detail --step-through
"$py" -I "$s/drive6.py" "$job/face/rider.bin" "$route" "$person" --tread
"$py" -I "$s/tyrecheck6.py" "$WORK" "$route" "$person" "$job/contact.json"
pitch=$("$py" -I -c 'import sys,json;print(json.load(open(sys.argv[1]))["drive"]["pitch_mm"])' "$job/chain/rider.json")
NJU_RIDER="$person" "$WORK/shuttertest6" "$pitch"
"$py" -I "$s/lane6.py" "$WORK" "$take" "$route" "$person" "$WORK/autumn/drop.txt" "$cut"
"$WORK/negative_check" "$WORK/survey.geo" "$cut/camera.txt" "$cut/rays.csv"
"$py" -I "$s/negative_report.py" "$WORK" "$cut" "$cut/rays.csv" "$cut/sweep.json"
"$py" -I "$s/lanemix6.py" "$cut" "$route" "$person" "$score" --keys .79 --chain 1.63
"$py" -I "$s/laneprint6.py" "$cut" "$person" "$job/card.png" --card-only
for action in make check; do
  "$bp" -I "$s/lanerig6.py" "$action" "$cut" "$WORK/autumn" "$person" "$road"
done
"$bp" -I "$s/studio6.py" "$person" "$route" "$studio" --lane --width 1200 --samples 12 --threads 1
"$bp" -I "$s/shading6.py" "$studio/Gulou-Lane-Cyclist.blend" "$person" "$job/normals.npz"
"$py" -I "$s/motion6.py" "$cut" "$person" "$job/normals.npz" "$job/glb" --lane
for asset in Cameras Cyclist; do
  node "$s/validate6.cjs" "$job/glb/Gulou-Lane-$asset.glb" "$job/glb/$asset.json"
done
"$bp" -I "$s/motionread6.py" "$cut" "$person" "$route" "$job/glb" "$job/check" --lane --samples 9
"$py" -I "$s/rollingkit6.py" "$ASSEMBLY" "$cut" "$route" "$person" "$job/contact.json" \
  "$studio" "$job/glb" "$job/check" "$score" "$job/Gulou-Rolling.zip"
~~~

复做旧版对照时另选输出目录。用旧的 121 部件模型、原轨迹和 tyrecheck6.py 的 --control 选项。若修改道路、轮胎或摄影机，需重新生成与之相关的轨迹、碰撞报告、声音和影像，避免版本混用。

地图与衍生数据来自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，适用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。
