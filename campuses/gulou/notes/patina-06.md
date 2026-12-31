# 砖石与叶脉 · 鼓楼第六稿材质试片

在 [Blender 材质总装](atelier-06.md)中通过 14 个机位检查实景比例，并在原几何上切换和调节着色。

校门单独做了可交换的贴图和同位复拍。见[汉口路近景](plaster-06.md)。

[下载离线对照页](../../../docs/evidence/campus-06/Surface.html) · [逐张记录](../../../docs/evidence/campus-06/Surface.json) · [西大楼墙角原尺寸](../../../docs/evidence/campus-06/WestPier.jpg)

把 HTML 下载到本地后用浏览器打开。左边原版，右边新版。先选第 1、8、11 张，拖动竖线看叶脉、砖缝和刻有 1919 的石面。点击「看细部」会转到该幅的观察点。「1:1」按一个图像像素对应一个 CSS 像素显示。「2×」放大两倍。方向键换景。点击「全屏」后仍可换景、调节分界线和放大。

14 组、28 张。用全片的摄影机轨道取各镜中间帧，固定 H 版几何、场景时间、焦距、曝光、光照与采样，分别渲染原版和新表面。每幅 2048 × 864，每像素 10 次采样。校门使用同一基础现场，单独试验的漆线几何修订未放进这个对照。仓库为 1024 × 432 WebP 浏览版。构建区的 `Gulou-Surface.html` 内嵌 28 张原幅 JPEG，保存得到原字节。两版均在 Chromium 离线夹具中以 1440 × 900、390 × 844、320 × 694、667 × 375 实测触控或鼠标、同位缩放、键盘、全屏与换景。桌面端逐一核对 28 张下载的 SHA-256。本机浏览器管理策略禁止直接使用 `file://`，测试载入的是交付文件原字节。

[局部对照](../../../docs/evidence/campus-06/Petiole.jpg) · [四组外景](../../../docs/evidence/campus-06/Surface-Garden.jpg) · [室内返修](../../../docs/evidence/campus-06/Interiors-Revision.jpg) · [Blender 材质板](../../../docs/evidence/campus-06/Surface-12.jpg)

![左为原有表面，右为新着色。沿灰砖、红星、爬山虎和校门观察。](../../../docs/evidence/campus-06/Surface-Garden.jpg)

## 先看树叶，再看墙

最靠近摄影机的叶子暴露了一个问题。把每个面都当作独立叶片时，叶脉在面与面之间突然改变方向。沿一片叶子共享的顶点重新归组后，保留了原有锯齿轮廓，叶纹从同一个叶柄展开。五圈细叶与扇状简叶的叶柄位置不同，分别校准。对照图裁自同一镜头第 447 帧的同一矩形。左侧是第一次贴图，右侧是校正后的结果。影片相机在 9 个网格上识别出 85,064 个相连分区。细脉存在 8 种变化，远处逐渐滤去。梧桐和草在静止形态上采样，让风吹动的位置与色斑一起移动。

室内第一次试片的墙像淋过雨，西大楼尽头还有整片砖墙失去灰缝。通过 [surfaceid6.cpp](../campus6/surfaceid6.cpp) 核对可见三角形，发现 19 厘米的单砖和跨越 8 米多的底墙共用同一材质。独立砖保留几何分缝，直立底墙在长边超过 1.18 米时补上砖缝。门厅、教室、回廊等按所属网格减弱雨痕。图中的左右两列分别是修订前后的新材质。长边阈值和室内名录是本场景的经验判断，换网格后应重查。

路面保留潮湿斑块，低角度能看到一段一段的反射。成片里的骑手另外区分布料、鞋面、车架和橡胶。日景在近处给间接光增加短距离遮蔽。玻璃保留原先的反射追踪。远处天际线、教室摆设和雾量仍有艺术推定。光泽、色调及磨损没有现场仪器测量。用 [原来长片](../../../docs/evidence/campus-06/Gulou.mp4) 观看空间关系，基础工程和长片均保留原材质。

## 来源与数据

[来源、作者、尺寸、下载地址和 SHA-256](../campus6/patina6.json) 对应 6 组 [Poly Haven CC0 纹理](https://polyhaven.com/license)，使用 1024 像素的色图、OpenGL 法线、粗糙度和环境遮蔽图。原始扫描属于通用样本。只借用相对起伏和色差，着色以每个材料原有底色为基准。爬山虎叶脉、斑点和局部磨损另行生成。

| 样本 | 作者 | 一次平铺宽度 |
| --- | --- | ---: |
| [旧砖](https://polyhaven.com/a/brick_wall_08) | Amal Kumar | 1.9 m |
| [沥青](https://polyhaven.com/a/asphalt_07) | Charlotte Baglioni | 2.5 m |
| [悬铃木](https://polyhaven.com/a/bark_platanus) | Dimitrios Savva | 1.5 m |
| [细纹木](https://polyhaven.com/a/fine_grained_wood) | Rob Tuytel | 0.6 m |
| [混凝土](https://polyhaven.com/a/granular_concrete) | Dario Barresi、Michael Jenkins | 2.4 m |
| [抹灰](https://polyhaven.com/a/grey_plaster) | Rob Tuytel | 1 m |

24 份输入按字节数和 SHA-256 核对。色图转换到线性空间，其余图按数据读取。[patina6.py](../campus6/patina6.py) 输出 8 级预滤波数据。影片机读文件共 89,477,120 字节，SHA-256 为 `ee29e746ec104b440f7de8de74c5a5a89b07ce522a1183501247ff70c98475c1`。相机加载时检查长度、CRC、材质顺序和底色。来源图与二进制文件留在构建区。

[finishlist6.py](../campus6/finishlist6.py) 按 H 版总装的 1,235 个材质槽分类。631 个槽分到 15 种表面，604 个沿用原样。在十四个摄影机位置对每个位置发射 384 × 162 条针孔射线，跳过至多五层透明表面。822,576 次命中涉及 733 个槽，598,006 次命中落在已分类的 451 个槽上。这描述取景范围。远处的细节会按像素尺寸衰减，命中数量不能表明视觉效果或真实精度。

## 单独打开材质板

![石材、涂装、树皮和叶片等十二块样品](../../../docs/evidence/campus-06/Surface-12.jpg)

`Gulou-Finishes.blend` 可以独立打开。左上起依次是砌体、烧制单砖、沥青、树皮、漆木、釉面瓦、石材、抹灰、标线、爬山虎、红色珐琅、金属。选中样品后，在着色器编辑器的节点组上改底色、颗粒、凹凸、粗糙度、清漆和贴图比例。叶片使用名为 `Blade` 的 UV 层。保留此名称才能复用原节点。影片和 Cycles 共用来源，着色实现各自独立。

本轮用 Blender 4.5.16 LTS 重新打开，核查了 68 个对象、12 组着色节点、27 张内嵌图。材质板实渲使用 Cycles CPU、AgX、1568 × 1078、每像素 14 次采样。文件 21,281,371 字节，SHA-256 为 `7ba2137218b824681bb6f57c8e2c1bf0da75c204b2344c014518791bdc19d396`。重建产生的 Blender 文件因内部标识不同可能有不同散列。

## 复建

在仓库根目录执行，沿用现有环境。`SCANS` 放已授权的纹理。只在缺少文件时按来源表取回。`NEW` 要选新路径。只做独立材质板时第二个参数可填 `.`。

```bash
s=campuses/gulou/campus6
bash "$s/material6.sh" "$SCANS" . "$NEW" studio
```

要用真实总装，请先按[建模记录](campus-06.md)和[摄影说明](camera-06.md)准备 H 版场景与日景底片。`H` 内含 `survey.parts.json`、`survey.geo`、`film.bin`、`sight06H.field` 和 `front.light`。`ROLL` 为有 `edit.json` 与 `camera.txt` 的长片镜头目录，`MAPS` 指向原 `maps.bin`。Embree 4 头文件如来自第五稿，设置下列变量。路径均可用绝对路径。

```bash
export EMBREE_INCLUDE="$V5/work/includes/usr/include"
bash "$s/material6.sh" "$SCANS" "$H" "$ANOTHER_NEW" gallery "$MAPS" "$ROLL"
```

`film` 模式仅做到编译相机，不需要最后两个参数。调用新版相机时导出 `NJU_SURFACE6="$ANOTHER_NEW/stock/surface.bin"`。原版相机无需设置。`lane6EntryG` 用于修订过标线的第一镜，`lane6G` 用于其他六镜。镜头表见[中大路](lane-06.md)。本轮按步骤构建、试拍和复核，未在同一实例另行从空目录复制整套场景。

如安装了 Playwright 和 Chromium，用 `node "$s/twilightcheck6.cjs" "$ANOTHER_NEW/Gulou-Surface.html" "$CHECK_DIR"` 验证离线界面。浏览版改用 `Surface.html` 和另一个空的输出路径。两份 HTML 直接使用同目录相应的 JSON 做核验。日夜对照的七处机位也用同一套工具回归测试过。

校园底图 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL 1.0。
