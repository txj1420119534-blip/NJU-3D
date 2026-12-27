# 鼓楼校区第三稿 · 从汉口路门到北大楼

以 [第二稿 8da0bea](https://github.com/txj1420119534-blip/NJU-3D/commit/8da0bea) 为输入。总装范围约 43.82 公顷，11 栋单体接回校区，120 栋保留背景体量。十一栋都做了可见的内外细部，室内集中在入口、横廊、观众厅和选定房间。未按现状逐间复刻，也未完成现场测绘、电影终片或实时引擎验收。

[图册](../../../docs/evidence/campus-03/Gulou.pdf) · [三稿对读](../../../docs/evidence/campus-03/compare.html) · [校区索引](../../../docs/evidence/campus-03/atlas.html) · [漫游预览](../../../docs/evidence/campus-03/Gulou.mp4) · [同步路线播放器](../../../docs/evidence/campus-03/Gulou.html) · [渲染与文件记录](../../../docs/evidence/campus-03/manifest.json)

下载 HTML 后本地打开。播放器需要同目录的同名 MP4，图册、三稿对照和总图可各自单独打开。播放器支持跳转校门、林冠、草坪、门槛、横廊等位置，同时显示三维行程、镜头参数、方向和相机 Z。Z 相对北大楼室外地坪，含离地高度。

## 四项工作和证据

1. [测量、地形和屋面](survey-03.md)。核对档案图纸、校方 2021 年导览图与 2025 年卫片。SRTM 地表以三种尺度重估，再约束建筑、地下层、运动场等边界。北大楼归零，汉口路门由 −9.34 调至 −5.08 m。校内 78 个节点对读 GLO-30 和 AW3D30 的中位绝对差分别由 3.60、7.00 m 降至 1.30、3.00 m。比较在建筑接地前进行，不能当作测量精度。最终地表长度超过 1 m 的网格边坡度 P95 由 8.98% 降至 4.53%。局部窄三角面和陡坡仍在。
2. [十一栋单体和材质](craft-03.md)。新增 256,556 个基础三角面，在六库中调整 252 个材质数据块。包括青砖与砂浆起伏、石材、木纹、玻璃、釉瓦、织物与铜饰。核对 90 台原相机。拍摄版十一栋共 1,183 个网格对象和 9,509,454 个基础三角面，计数见 [总装记录](../../../docs/evidence/campus-03/campus.json)。丙丁楼寝室近景发现窗台共面黑斑，切出 50 处承托槽，增加 2,040 个基础三角面。石板高度和相机不动，局部近黑像素从 1,545 降至 0。[原片与修正统计](../../../docs/evidence/campus-03/sill.json)。
3. [植被、路缘与门前空间](grove-03.md)。2,029 个树位中 283 株更新为枝叶网格，16 个示意树位调整到绿地。另补 8 株常绿树、53 组灌木、22,050 簇草和 2,551 片落叶。校门按 2011、2012 年照片重建，使用重排文字和模拟铺装。中间结构开口约 8.48 × 5.99 m，灯具下约 5.96 m，后排收拢的伸缩门间约 4.24 m。这些为模型读数。雨后摄影另加落叶、湿面反射和斜光，不改变总装天气。
4. [连续镜头](../campus3/path3.py)。同一台相机从汉口路升至树梢以上，越过庭院前缘后回落，沿大草坪走近台阶，约 28.4 秒穿过南门，转身看向草坪。全程 394.85 m，相机最高 Z 约 44 m，峰值速度约 32.39 m/s。前段为飞行运镜，入门段为接近人眼高度的移动。未模拟全程步行速度。

## 如何判断差异

- [19 组三稿](../../../docs/evidence/campus-03/matched.json)逐组校验图像尺寸、矩阵、镜头、移轴、投影、种子、采样和两版历史原片 SHA-256。独立单体场景与总装的配景不同。三稿对照保留各自照明。仅二稿已有的内景在图册另作两稿对照。
- 参考照片来自档案馆、Wikimedia Commons 等，许可及出处见以上三份记录。独立的 4,086 × 2,086 西大楼馆藏照片可核对 51 扇明窗相对位置。按组留出后两层窗轴水平 RMS 为 5.009、5.206 px，不能由此确定 51 m 墙长。另外两张实景各使用十点拟合，残差为 6.64、2.075 px，见[重投影报告](../../../docs/evidence/campus-03/west-registration.json)。其他照片按视向或构件配对，没有逐像素配准。
- 新证据提示辛壬楼可能比现案短约 10 m。[独立十开间候选](../../../docs/evidence/campus-03/xin35.json)重排窗、梯、走廊和门洞。35 × 12.48 m、三层的粗算面积仍比档案少 22.2%。总装暂用 45 m 十四开间版本。先核对南北端点、进深、半地下层与面积口径，再同步修改地形切口。
- 实景对读册留在受限工作目录。公开仓库不附校方原图、卫片、原始高程栅格、凭据或第三方贴图。底图 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，摘录和衍生地理数据库见 [ODbL 1.0 与获取方式](../campus/DATA.md)。SRTM data courtesy of the U.S. Geological Survey. Copernicus DEM、AW3D30 的数据来源与许可见[高程记录](survey-03.md)。

## 在仓库根目录复建

Blender 4.5.16 LTS · Cycles CPU，GIS、Pillow、SciPy 使用 .venv，Blender 脚本使用 .venv-bpy。图册用 Linux Noto Sans/Serif CJK。所有输出都写到新目录，保留旧库及人工编辑。先执行以下命令。

```bash
set -eu
bash tools/accept.sh
bash tools/storage.sh --list
mkdir -p private/gulou
job=$(mktemp -d private/gulou/edition03-XXXXXX)
s=campuses/gulou/campus3
out="$job/delivery"
py=.venv/bin/python
bp=.venv-bpy/bin/python
bash "$s/build.sh" "$out"
```

已持有二稿完整目录时，最后一行可换成 `bash "$s/build.sh" "$out" "$old"`，跳过二稿重建。总装按相对路径链接六个库。保留目录结构，直接打开 campus.blend，活动相机 Gulou_03_Travel，帧范围 1–912，24 fps。低成本复核可只运行首行。选做窗台修正时，先生成原始寝室近景，再生成单独的修正库和编辑入口，均不覆盖拍摄版。

```bash
"$bp" -I "$s/assemble3.py" "$out" --verify-only
for k in north hall west east museum quads campus; do
    "$bp" -I "$s/shoot3.py" "$out" "$k"
done
"$bp" -I "$s/../campus2/west_photos.py" "$out/west.blend" "$out/views"
"$bp" -I "$s/west_walk.py" "$out" "$out/west-study"
"$bp" -I "$s/light.py" "$out/campus.blend" "$out/views" 1260 8
"$bp" -I "$s/xin35.py" "$out/xin35" --reference "$out/quads.blend"
"$bp" -I "$s/sill.py" "$out/quads.blend" "$out/sill"
"$bp" -I "$s/sill.py" "$out" --link
"$bp" -I "$s/sill.py" "$out" --verify-link
```

## 漫游的制作和复验

视频逐帧追踪 Blender 求值网格。使用 Debian 13 amd64 的 Embree 4.3.3、g++、OpenMP 和 FFmpeg。无开发头文件时，仅在新缓存中下载指定 Debian 包，校验 SHA-256 后解包，不改系统安装。几何缓存仅用于本机受信的导出。预演出图每秒一张，必须先查看构图和通行，再决定是否启动全帧计算。两步之间不要改动相机、网格或外链。

```bash
bash "$s/movie.sh" "$out" "$job/cache" proof
# 目视检查 "$job/cache/proof" 后继续
bash "$s/movie.sh" "$out" "$job/cache" movie
"$py" -I "$s/screen.py" "$out" "$job/screen"
cp -n "$out/Gulou.html" "$job/screen/"
"$py" -I "$s/evidence.py" "$out" "$job/cache/movie.log" "$job/screen" "$job/manifest.json"
```

movie 写出无声工作片，screen 生成 720p 带声 MP4，合成风声、鸟鸣和远处车声，入室后衰减。公开仓库中的 540p 版本由带声片转码，完整帧数相同。全片使用逐帧光线求交、阴影、接触暗部、简化反射和材质，未求解 Cycles 全局光照。光泽、透光、颜色和植被效果应同时参考 Cycles 原图。相机轨迹采用同一组整数帧键值。拍摄文件的镜头焦距曲线在子帧间保留 Blender 默认插值，复建版和编辑入口改为线性，整数帧取值一致。

有二稿交付中的 previous 与 views 原片及对应 JSON 时，可重新生成三稿对比。公共库的 HTML 包含缩放预览，不替代原片校验。没有历史原片时直接使用发布的对照文件，三稿独立建模和视频均不依赖它们。

```bash
"$py" -I "$s/compare.py" "$old/previous" "$old/views" "$out/views" "$job/gallery"
"$py" -I "$s/book.py" "$out" "$old" "$job/screen" "$job/gallery/Gulou.pdf"
```

## 独立复跑和视觉复核

本次沿用同一个 Cloud 实例，四核 CPU 配额、32 GiB 内存，无可用于 Cycles 的 GPU。首次运行项目验收的六项均通过。又在新目录使用留存的第二稿执行 build.sh，15 阶段执行成功，总计 568.47 秒，单阶段峰值 RSS 约 2.16 GiB。其他渲染在同时运行。地表、树位、窗轴、镜头等 13 个文件逐字节相同，六库的加工报告除文件摘要外一致，总装报告只在文件大小字段不同。没有声称 Blender 二进制保存逐字节可复现。见[复跑记录](../../../docs/evidence/campus-03/rebuild.json)。

46 张主目录 Cycles 实渲中 40 张与上一版使用完全相同的拍摄参数。另加 6 张，分别为校门、雨后校门、草坪、塔楼广角、入口和庭院近景。3–16 spp，各机位渲染时间之和 4,892.80 秒，单进程峰值 RSS 5,813.89 MiB。并发渲染时间不能直接相加作为工期。逐组查看十一栋室内外、校门、全景和片区。校史馆入口在总装内背光偏暗，独立室内外镜头能辨认门套和内装。草坪近景略裁塔顶，补拍 27.5 mm 广角保留完整屋脊。雨后试片题字偏浅，第二次布光加深门楣。原西大楼长焦机位与实景的绿篱走向有差别，[铺路试验](../../../docs/evidence/campus-03/west_walk.png)沿门前约 4.57 m 总宽延长石路。档案照片未显示路径尽头，独立试验不改校区路网。独立寝室、铺路和两张辛壬楼正交立面不计入上述 46 张。

预演最初发现相机附近有树枝，随后移动推定树位。复查逐段中心线及每帧周围 26 个方向，0.21 m 阈值内无告警，最近采样约 0.601 m，发生于第 682 帧。该测试不覆盖镜头近裁平面的每个角点，也不证明整条路线可以步行。复导拍摄版的 665 个几何原型、3,424 个实例和 431 个材质条目，导出文件字节一致。相机对象与焦距在 Blender 4.5 共用一个 Action，早期校验器重复读了第一个动画槽，现已按槽核对全部 6,384 个键值和 9 帧场景求值。第一次编码因命令续行错误未生成有效文件，修正后从头生成。

带声工作片和仓库预览均实际解码得到 912 帧、24 fps、38 秒。视频渲染和初编码共 1,631.32 秒。检查工作片的时间间距、缩小灰度帧差、平均亮度、音频长度和峰值，复看 21 张抽帧，未检出空白帧或停帧。三稿比较页、总图、嵌入预览片的播放器使用 1,340 与 390 px 视口检查，逐组切换核对，测试跳至门厅后地图同步。36 页公开图册和另存的 31 页本地实景对照册分开交付。公开预览 960 × 540，工程包中的 1,280 × 720 文件摘要见 manifest.json。包内含 146 项，经解压、校验清单和两个 Blender 总装复开验证。发布文件校验值与各阶段运行记录见 [release.json](../../../docs/evidence/campus-03/release.json)。

## 下一轮

优先获取辛壬楼和西大楼端墙实测、校门至大草坪的水准点、东南楼平剖面、北大楼南门与横廊同焦距素材。再做树位清单、内装实测和磨损分区。校门外缺城市远景，远树仍有低面数轮廓，部分楼的型号和开间按同类建筑推定。高质量终片尚需更多采样、真实灯光、动态植被与运动模糊。Unity 或 UE5 还需独立完成 UV、贴图烘焙、LOD、碰撞、分区加载和实机走查。
