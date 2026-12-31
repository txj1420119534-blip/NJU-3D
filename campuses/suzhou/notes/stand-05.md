# 在南雍楼廊道看南北两个端头

2026-12-31 UTC。接[折面与石材](stand-04.md)和[两条楼上实走](../guide/high_walk.md)。在这里，原版指冻结的整校 N8，修订版指 N8 加上南侧八个部件及视窗调整。两者共用苏州校区米制坐标、照明、相机和室内行走位置。图中视线由实际三维追踪产生，未把照片贴在窗上。

![走到北端，沿长廊向南，分别从四五层看跑道](../evidence/South-Gallery.jpg)

## 室内要看得出去，室外要读得出折面

原版中向北看的整块深灰面像镜子，能看见身后走廊的反射，却看不见北侧院楼。先在沙盘中换成南端原有的清玻材质，再把这一处改动移到可编辑网格。南端新折面的可视区也遇到问题。直接沿用反光幕墙会挡住室内向南的视线。全部使用清玻又会丢失实景天空的映色。

[窗面修订](../survey/window_band.py)保留前一版折檐的顶点、分格、衬板和边框。北端一片改清玻，南端二至五层 16 片只在朝南外表面指定镀膜。合计 17 个玻璃实体，102 个面。外侧反射、室内透光在各渲染器中不完全相同。图中用[独立日景渲染器](../survey/reflectance.py)，只将朝外镀膜的反射辐亮度乘以线性基色。主影片使用的渲染器和帧未替换。

A15 实景取 8 个位置，各取 9×9 像素的通道中位数。在原文件的 1,080×769 网格上，中心为 (623,522)、(626,255)、(626,361)、(670,510)、(691,520)、(749,315)、(636,163)、(689,292)。相对实景 24 个通道数值的平均绝对差，原版 41.3，折面清玻试片 38.5，直接用高亮镀膜的试片 45.4，按基色衰减后的试片 28.8，最后用完整机位重拍 29.2。试片与全幅的随机采样及压缩略有差异。采样包含衬板和窗边，且照片的曝光、天气和白平衡未知。此处仅用于选取较接近的日景效果，玻璃性能未实测。

[同机位清单](../evidence/south-gallery.json)包括 9 对完整渲染的相机、文件散列、眼高和逐像素差异。已逐对查看。主变化包括窗的透视关系，靠近两端的阴影，还有此前[白天关闭的四组灯带](stand-03.md)。其中五层廊道的 170 段灯带均有几何，日间用非发光金属。窗带 16 片的分格、折面背后的衬板和灯带启用时间仍可修订。[来源与许可](../survey/NOTICE.txt)适用于这组工作。实景原件留在授权数据目录。

## 复建与复测

沿用[上一层](stand-04.md#复建)的目录，`z=campuses/suzhou`、`u="$z/survey"`、`n/site` 为 N8、`q/fold` 为折面增量。另设 `hi` 指向[楼上实走](../guide/high_walk.md)中含 `test` 与 `browser` 的输出根。使用仓库两套 Python 环境。变量 `inc` 指向带 `embree4/rtcore.h` 的头文件目录，新建输出均须为空。

```bash
set -euo pipefail
p=.venv/bin/python
b=.venv-bpy/bin/python
"$p" -I "$u/band_site.py" "$n/site" "$q/fold" "$q/day"
"$p" -I "$u/band_site.py" "$n/site" "$q/fold" "$q/day" --check
"$b" -I "$u/crown_site.py" build "$n/site" "$q/day"
"$b" -I "$u/crown_site.py" check "$n/site" "$q/day" --out "$q/day/readback.json"
"$p" -I "$u/reflectance.py" "$q/optics" "$inc"
inputs=("$n/site" "$q/day" "$q/optics/silver")
"$p" -I "$u/band_render.py" "${inputs[@]}" "$q/window-walk" --run "$hi/test" --browser "$hi/browser" --spp 4
"$p" -I "$u/fold_plate.py" "$q/window-walk" "$hi/test" "$hi/browser" "$q/walk-sheet"
"$p" -I "$u/band_render.py" "${inputs[@]}" "$q/window-front" --mode facade --spp 9
```

整校拼合流为 `bb3c56a7401ee4b59f7953d2f0bea7cea168c7dd8cd5a6837407cfeb8b1c3941`，198,894,840 字节。1,133 个网格，48,704 次放置，唯一三角面 9,101,610 个，放置展开 103,306,211 个。相对几何审查版，材质变更前后的几何散列同为 `d167c40bd1a6c0086dda4409a2c22bdb70a9df93b93ad76c46be44e777e5d7c6`，范围是 `ridge_high` 的点、面与实例位姿。

局部 Blender 工程 `Suzhou-Return.blend` 经 4.5.16 LTS 独立打开。60 个网格，188 次放置，76 种材质，11 台相机。文件 16,227,882 字节，SHA-256 为 `f84ce4a75762b89bf2e16da36668dcf6864a5be498a5daff2eb58fd2769895ce`。单独保留局部工程，整校总装工程另行回读。
