# 汉口路校门的标线

外墙、门楣、文字和路面的新材质见[校门近景验证](plaster-06.md)。本篇先查几何，保留原始表面以便复验。

从[骑行镜头](lane-06.md)入口的 4K 试拍中，能看到斑马线下不该有的一截深色。把相机降到路桩下沿，白色的条带像一块块薄板，离开了路面。黄线也有同样的问题。下图左列为原高，右列为落到路面后的两处实渲。两种高度分别用 Blender 4.5.16 LTS 的 Cycles CPU、同一机位、同一盏日光拍摄，768 × 432，每像素 8 次采样，发布图只做缩小和拼接。

![汉口路，靠近伸缩门的白线和沿着路桩的黄线](../../../docs/evidence/campus-06/zebra.jpg)

## 检查依据

局部格网沿用[测绘记录](survey-06.md)。这里量的是模型表层间距。漆层厚度和门前坡度未做实地测量，暂留约 2 毫米的分离以避免共面闪烁。初查抽样后，改用全部路面三角形的平面交集。下方是门前湿石铺地，共 1,536 个三角形。把每一个标线三角形投影到 XY，求它与每一片承托面的交集。覆盖面积和并集缺口都要符合要求。两个平面沿着 Z 轴的差是一次函数，逐片检查交集顶点即可覆盖内点。统计中含有相邻片的公共边界。

| 漆层 | 面数 | 有面积的交集 | 顶点检查 | 原间距 mm | 移动量 mm | 新间距 mm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 13 道白线 | 84 | 406 | 1,919 | 30.990–33.533 | −30 | 0.990–3.533 |
| 2 道黄线 | 72 | 216 | 1,296 | 14.475–15.460 | −13 | 1.475–2.460 |

白线为单独的实例 9721，保持三角面与坡度。黄线与路桩的反光带共用门楼网格的第 939 号材质。只移动属于黄线的 144 个独立顶点。没有与路桩共用的点。两组标线投影之间还留有 71 毫米。旧的总装、成片和第一批 30 张剧照保持原样。

## 交换和重开

入口小件保留校区位置，枢轴在大门下方 (−30.35990, −342.85849, −9.30220) 米。GLB 为 (X, Z, −Y)，把 GLB 作为一个整体导入，无需再旋转或移动。首次提取漏掉了依附在门楼上的字与檐灯。重取后共 15 个网格，包含门楼、白线、匾额和柱上的十二个字、灯具与伸缩门硬件。门口延伸的道路和校园要在总装中查看。单件的背景为空，外部摄影灯不在 GLB 中。

用 Khronos glTF Validator 2.0.0-dev.3.10 检查，错误和警告均为零。把 GLB 导入空场景保存为 .blend，重新打开，在三角形重心沿 Z 轴向下检测。白线 84 个重心间距 0.992–3.426 毫米，黄线 72 个重心间距 1.871–2.130 毫米。已看过门前正面和四张贴地实渲。正面仍有简化的花盆、字面和石材。Unity 与 UE5 尚未实机验证。

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| Gulou-Gate.glb | 677428 | `123699586ea5ee99c16d601e0c639e605624902dfcff0ce2ef6bbeafb67a4912` |
| Gulou-Gate.blend | 956358 | `10fd04153d6f644392cea076c7eb5e4c20d1667f7393bd30b44fe4ac6965cbe3` |

## 从已发放的模型复拍

分支 `dev/gulou/campus-06`，基线 `6a90283`，前序 `c123ca3`。下列命令使用项目根目录，src 为第六稿完整版 GLB 的路径，out 为新的空目录。只生成 GLB 可以用普通 Python 3.11 及以上。程序检查原件摘要，以免错改不同版本的同名模型。请保留原文件以便对照。

~~~bash
s=campuses/gulou/campus6
py=.venv/bin/python
bpy=.venv-bpy/bin/python
"$py" -I "$s/crosskit6.py" "$src" "$out/Gulou-Gate.glb"
node "$s/validate6.cjs" "$out/Gulou-Gate.glb" "$out/Gulou-Gate.validator.json"
"$bpy" -I "$s/crossblender6.py" "$out/Gulou-Gate.glb" "$out/Gulou-Gate.blend" \
  --rush "$out/check" --width 768 --samples 8
~~~

第二步需要 Node 能找到 Khronos 的 gltf-validator 模块。可通过 NODE_PATH 指向已有的 node_modules。以上资料仅来自本项目的三维模型。道路底图来自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，适用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。

## 摄影机复验

按[剧照](stills-06.md)、[暮色](vesper-06.md)和[新车轮](bearing-06.md)复建摄影素材与目录。沿用 take、WORK、maps、field、light、headers 等变量。脚本重算支承面并核对几何与零部件清单的 SHA-256。摄影程序加载场景后独立修改对象，再把修改交给 Embree 重建加速结构。沿 84 个面心投射光线确认改动进入了实际场景。取景程序只允许在校门与骑行开场使用这一变体。夜景把这两组标线一起纳入湿地面反射计算。

~~~bash
export OMP_NUM_THREADS=1 OMP_WAIT_POLICY=passive GOMP_SPINCOUNT=0
plan="$out/gate.json"
"$py" -I "$s/stripe6.py" "$WORK" "$plan"
base=(-std=c++17 -O3 -march=native -ffast-math -fopenmp -Wall -Wextra -I"$headers" -DNJU_STRIPE6)
for unit in film6 lane6 eventide6; do
  extra=()
  if [ "$unit" = eventide6 ]; then
    extra=(-DNJU_DUSK_BATCH -DNJU_DUSK_LIGHTS -DNJU_WET_SILVER)
  fi
  g++ "${base[@]}" "${extra[@]}" "$s/$unit.cpp" -l:libembree4.so.4 -o "$out/$unit"
done
daygate=("$py" -I "$s/stills6.py" "$WORK" "$maps" "$field" "$take" "$out/film6")
nightgate=("$py" -I "$s/bluephoto6.py" "$WORK" "$maps" "$field" "$take" "$light" "$out/eventide6")
entrance=("$py" -I "$s/laneexpose6.py" "$WORK" "$cut" "$route" "$person"
          "$WORK/autumn/drop.txt" "$maps" "$field" "$out/lane6")
"${daygate[@]}" "$out/test-day" --only gate --paint "$plan" --proof --width 960 --passes 4
"${nightgate[@]}" "$out/test-wet" gate --paint "$plan" --width 960 --passes 4
"${entrance[@]}" "$out/test-motion" --paint "$plan" --only entrance --probe --width 896 --samples 4 --frames 0 42 83
~~~

白天、雨后两个 960 × 540 机位与 896 × 378 的骑行三帧已逐张查看。三组都在 84 个白线重心测得 0.992403 至 3.426011 毫米间距，确认黄线 72 面。明暗切换后还能区分路桩、斑马线边缘和伸缩门，近景花盆的重复仍然明显。三次单线程测试分别耗时 42、48、44 秒。测量结果与照片试片放在本轮工作区，源码和两组贴地视图在开发分支。

## 4K 同机位复拍

![汉口路校门，左列原高，右列修正。上为白天，下为雨后](../../../docs/evidence/campus-06/HankouStrip.jpg)

两排均用同一台 24.782 毫米摄影机。横向第 1510 至 2244、纵向第 1281 至 1618 个像素，左上角计为 (0, 0)。每格按原像素裁取，拼图压为 4∶4∶4 JPEG。上排两幅各采样 16 次，下排两幅各采样 20 次。两个雨景都使用[光源倒影修订](vesper-06.md)。没有在图上补线或修影。

逐对读取原始 3840 × 2160 PNG，先比对姿态记录，再比较像素。上排裁切区有 59,879 个像素变化，下排有 41,259 个。作为对照，横 1650–2399、纵 605–799 的门额区域在每对中均逐通道相等。两门柱的局部在白天有少数像素差一级，夜里相同。原先在脚下出现的深色长边已消失。雨景中地面反光穿过标线，伸缩门旁的路灯倒影和树上少量暖光得以保留。花盆重复和门内物件细节仍需要现场照片。单线程在并行拍片时，白天新版用时约 7 分 51 秒，雨后约 23 分 41 秒。

| 机位 | 先前 PNG SHA-256 | 修正 PNG SHA-256 |
| --- | --- | --- |
| 日 | `4f9d2050341afa22ed8620b06a4566b24e85d5e3a40c415ab8fc80cba5887dcf` | `2ebe130f38557f903c897bbd5397f2244bf9fb4e8c9e23ad0e5ee238ebab2390` |
| 雨 | `279ec40b1a99c8f85d7709a7fb6b5e789ed25f8886f7a229dbee8c817bff7d18` | `7e3081f54295a4949cc1050eab2c626810902aacad583a69d22666d7fff82808` |

~~~bash
"${daygate[@]}" "$out/day-gate" --only gate --paint "$plan"
"${nightgate[@]}" "$out/wet-gate" gate --paint "$plan" --width 3840 --passes 20 --against "$out/day-gate"
~~~

上述两版会在日夜对照中使用。先前的长片、《雨歇》和 30 张日景底片保留原有版本。
