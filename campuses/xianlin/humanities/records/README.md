# 淮安楼 · 从檐口到台阶

最早的[人文楼群](../README.md)采用一个居中的突出门廊。正面照里，门廊右边到楼角只有四个标准开间。低机位能看到天花在立面内延伸，门在阴影的尽头。两张航片又都显示屋顶后部向内凹。这里保留整楼在校区的落位，重建整栋围护、南侧入口、屋面和门前广场。通往库房的内部空间仍是近门布景。

## 量纲和假设

底图为 [OSM w99814421](https://www.openstreetmap.org/way/99814421)。以平面数据的南缘为 X 轴，向东为正，Y 朝楼内。长约 59.763 米，深约 25.866 米，后侧缺口约宽 7.73 米、深 8.60 米。按整跨数、立柱和屋顶分格，暂取 28 跨加一根端柱，柱宽为开间的 0.27 倍。西段有树冠遮挡，完整柱网仍需平面图或现场复核。

| 参数 | 楼群初版 | 入口修订 |
|---|---:|---:|
| 入口中心偏离南缘西端 / m | 38.85 | 46.79 |
| 柱间净宽 / m | 10.50 | 7.89 |
| 入口顶盖 | 向前挑出 | 南墙以内，门额退约 4.65 m |
| 台阶 | 示意 | 从上往下 3、4、5 级 |
| 题名 | 转写 | 可选按两张独立实物牌面重建 |

新入口局部原点在外墙轴线与门槛等高处，对应校区 Blender 坐标约 (−45.771, 125.300, 3.629) m。建筑地坪相对高程 1.979 m，加原门槛高 1.65 m。最外一级距楼 11.34 m，地面比地坪低约 0.38–0.44 m，故最下平台采用 −0.419 m。台阶分组、侧坡和铺装存在遮挡，坡度与宽度仅作摄影布景。落位时将原先压在踏步上的三株行道树和近处地被挪出，保留实例总数。栽植位置随构图调整。

## 交叉复核

像点见 [measure.py](measure.py)。控制点和未参加拟合的窗洞检查都从图上读取，结果不能作为施工测量。像素误差只在各自工作图内成立。

- A 取自[南大档案馆](https://dawww.nju.edu.cn/images/default/26ad370b5eaf47bda12553c5deb5d7b.jpg)。4032 × 2268 图像裁取左上角 (1500, 0) 起的 2000 × 2240 区域，缩为 1000 × 1120。14 个门廊、上下窗带及檐口点的圆整后均方根误差为 2.00 px。
- F 取自[南京大学全景](https://vr.nju.edu.cn/) xl-1-03 正面第三级，边长 2560。取 (0, 161) 起的 1510 × 1267 区域，缩为 823 × 691。12 点的对应误差为 2.64 px。两图各取三个窗洞的窗台和窗头作留出检查，最大高差约 0.13 m。
- 同一全景系统中，xl-7 左面边长 4224，在 (874, 2846) 起宽 1216、高 1204 的裁片上缩放至宽 851。xl-7-16 背面边长 4352，从 (2411, 3781) 起取图，底边越界部分使用下面的相邻立方面射线补齐。各有八个屋面控制点，误差分别为 3.43、2.59 px。根据东墙两列风口位置反推竖向模数分别为 3.54、3.45 m 与 3.45、3.60 m。采用约 3.5 m，不能据此判断室内夹层。
- 门额和檐上楼名是相互独立的物体。先做[三处逐字校形](../../inscription/README.md)，再按新旧净宽比例移动和缩放。近门题名宽约 4.48 m，檐上楼名约 3.83 m。檐上支座数量和背面结构为推断。未做校形可保留初版转写。

## 复跑

输入目录须为一个已整理、带相机时间线和六个相对路径库的完整工程。脚本拒绝覆盖目标。校准和装配不读取实景原图。如需同时整合[思善堂](../../teaching/lantern/README.md)，生成第二份标定文件后传入 `--sishan`。单做淮安楼时省去第二个标定命令和该选项。

```bash
set -eu
: "${PORTABLE:?请指定输入的 Xianlin-01 目录}"
x=campuses/xianlin
s="$x/humanities/records"
mkdir -p build/xianlin
job=$(mktemp -d build/xianlin/revise-XXXXXX)
OPENBLAS_NUM_THREADS=1 .venv/bin/python -I "$s/measure.py" "$job/entry.json"
OPENBLAS_NUM_THREADS=1 .venv/bin/python -I "$x/teaching/lantern/rays.py" "$job/rays.json"
.venv-bpy/bin/python -I "$s/revise.py" "$PORTABLE" "$job/Xianlin-01" \
  "$job/review" "$job/entry.json" --sishan "$job/rays.json"
.venv-bpy/bin/python -I "$s/pairs.py" "$PORTABLE" "$job/Xianlin-01" \
  "$job/entry.json" "$job/same-camera" --edge 1380 --samples 12 --ev -.205
.venv-bpy/bin/python -I "$x/campus/review.py" "$job/Xianlin-01/Xianlin.blend" \
  "$job/reopened.json" --portable "$job/Xianlin-01" --views HuaianEntry HuaianWalk Sishan SishanWalk
```

`review/audit.json` 对照链接库摘要、五个档案馆物体、其余网格与变换、重开的新相机、种植点及时间线标记。校样在独立建筑里看无遮挡轮廓，另用 `campus/render.py` 在全校树冠和道路中复拍。所有测量中间件、照片和含字形的成品按项目约定留在私有工作区。

新建版本时可追加 `--museum` 和[星云楼入口](../../east/museum/court/README.md)的铺地目录。三处可以共用一次保存和重开检查，路边的植物与外阶在两个场景中同时调整。展板和红毯只在指定冬展的单帧或单栋场景里显示。

若便携总装已经带南门四石、西门正反面题名，可同时给 `revise.py` 追加 `--letter-normals`。该选项将[七个门区网格的原点移到各自校门附近](../../inscription/gate/README.md)，按有向三角形恢复角点法线。仅在未做过这项处理的总装副本上使用。重开时核对世界空间顶点、法线和材质坐标。公开留白版不加该选项。
