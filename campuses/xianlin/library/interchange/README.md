# 杜厦图书馆 · 五层单体交接

仙林 01 的两套 GLB 适用距离不同。整校[沙盘](../../BUILD.md#浏览器沙盘)按建筑群尺度保留顶点色和实例，提供室外步行。这里从该次总装的图书馆源库提取室内外静态网格、材质和分组，用于近景检查、材质调整与后续引擎导入测试。高精度源始终保留在 Blender 库中。

## 已有单体包时

解压后把 `Rooms.html`、`DuXia.glb`、`Floors.pdf` 和 `NOTICE.txt` 保持在一起。先从二层平面找入口和服务台，点序号查看机位名称，再选择三维。浏览器要求选择模型时，指向同目录原始 GLB。读入前在本机核对 SHA-256。网页禁止联网获取资源，没有文件写入权限，也不执行模型脚本。若刷新或更改贴图预览精度，需重新选择文件。

- 平面支持楼层切换、拖动、双指或滚轮缩放。从 `Rooms.html#du_scroll`、`#du_mezzanine`、`#du_studyline` 等地址可以定位至有记录的机位。第五层按楼梯井中心复核。
- 在三维视窗围绕整栋旋转，切到机位后原地环顾。桌面按 1 至 5 切楼层。可按层剖开、恢复全馆、切换两种光向及调整曝光。带室内步行的版本还可从南侧台阶进入五层空间。室外地形和环境声另见整校工程。玻璃叠加、阴影、环境光及反射做了实时预览近似。截图光照与 Cycles 不同。
- 不支持 WebGL 2 及本地摘要校验的浏览器，仍可查看二维切片和图纸。打开 Blender 4.5 LTS 的空白场景，使用“文件 → 导入 → glTF 2.0”，保留默认单位和坐标转换，检查 `XL_DuXia` 层级。没有放置灯光和相机，建议用材质预览或自行布光。原版内置灯光、机位和程序化节点留在主工程。
- 模型只反映本次研究的空间假设。楼板轮廓由馆方平面、校园资料与影像推演。综合了不同年份的布置。现场尺度与室内陈设仍需复核。请勿用于施工、消防、无障碍审核或导航。保留许可与来源文件。带特定建筑标志、题名、校徽、馆内印字的版本仅供授权范围内使用。

## 从本校区的独立总装重建

在仓库根目录按[整校构建](../../BUILD.md)生成新的 `$out`。下例不包含东立面的金属题字。源库如包含经授权的内门印字或其他标志，导出件同样含这些几何。要做公开展示，应先使用公开流程重建并核查内容。命令行全部使用新输出目录，避免混入旧版。

```bash
set -euo pipefail
p=.venv/bin/python
bl=.venv-bpy/bin/python
dx=campuses/xianlin/library/interchange
job=$(mktemp -d build/duxia-XXXXXX)
mkdir "$job/result"
export OPENBLAS_NUM_THREADS=1
"$bl" -I "$dx/dye.py" "$out/buildings/library/library.blend" "$job/maps" --edge 256 --samples 4
"$bl" -I "$dx/handoff.py" "$out" "$job/maps" "$job/glb"
glb="$job/glb/DuXia.glb"
"$bl" -I "$dx/verify.py" "$out" "$job/maps" "$job/glb" "$job/result/readback.json"
```

针对已获授权的本地带题字总装，可在 `handoff.py` 命令末尾另加 `--sign`，从同一版的 `landscape/gates` 取东立面金属字，将校区坐标还原成单体局部位置再挂接。无此输入时不要使用该选项。单独留存私有版本。

[取样脚本](dye.py)先在 Cycles 中分别读取程序化基础色和凹凸高度，以线性浮点 EXR 过渡。通过平面样片近似空间噪声，沿边界做余弦交接，保留石板分缝的米制周期。Base Color 保持 sRGB，切线空间法线及粗糙金属通道保持非颜色数据。MR 的 G 通道为粗糙度，B 为金属度，R 固定为 1，未烘焙 AO。法线强度来自原材质凹凸输入。粗糙度的细微变化按纹理推演。透明玻璃使用源库预览透明度，无法重现原有的视角混合。

`--edge 64 --samples 1` 用于验证几何，近看可改为 `--edge 512 --samples 8`。木纹和石材采用更高密度，上限为 1024。每次只烘焙一批样片。输出包含每张图的像素尺寸和哈希，只有与源库哈希匹配时才能做下一步。

[导出](handoff.py)以原网格为依据，只将五边及以上的多边形按 Blender 的剖分顺序拆解，保留三角形、四边形和原实例引用。依据各材质样片的实际米制周期换算 UV0，再合成材质和切线。若建模路径改变并出现新修改器、平滑法线、残缺 UV、动画或层级，构建会停下来要求重新核对。导出件不提供独立的光照 UV1、LOD 或碰撞体。后续准备实时运行版时另建派生分支，勿在这份核对件上焊接或减面。

### 保留硬边和切线

书柜、木饰面和幕墙竖梃的棱线应在掠射光下保持笔直。在 Blender 4.5，直接用 `polygons.add` 填充的新面可能全部按平滑面求值。旧版只在三角化后开始校对，源件的变化会漏过检查。现在从原始面角记录法线，显式保留硬边。非平整截面有需要时将原始分离法线带到新面角。导出前先检查，重新导入时再逐角点追溯到最初的面。每次法线分量的最大差须小于 0.001。

极细的三角形会影响 MikkTSpace 切线计算。全剖分试验中，Khronos 指出 60 个零切线。保留四边形后只剩研讨桌面上的 4 个。这些顶点仅归属于一个三角形。[切线处理](tangents.py)在新建的临时 GLB 中用双精度求 U 方向偏导，投影到切平面。只有其余两个角的方向与结果一致、手性一致才写入，保留原有 W 分量。共享顶点、退化 UV 或方向不一致应中止。位置、面、UV、法线和已有有效切线保持原值。处理次数按网格写入 `source.json` 的 `tangent_derivatives`。重新执行下面的官方验证及回读检查。

### 文件与画面对照

```bash
# 已备好固定版本的官方验证器时，直接复用该模块所在的 node_modules
npm install --prefix "$job/npm" --ignore-scripts --no-audit --no-fund --save-exact gltf-validator@2.0.0-dev.3.10
NODE_PATH="$job/npm/node_modules" node "$dx/validate.cjs" "$glb" "$job/result/validator.json"

# 使用同一个机位和灯光系统，各在独立的 Blender 进程拍摄
views=(air fins scroll studyline mahogany mezzanine)
"$bl" -I "$dx/contact.py" "$out" "$job/source" "${views[@]}" --width 960 --samples 8
"$bl" -I "$dx/contact.py" "$out" "$job/import" "${views[@]}" --width 960 --samples 8 --glb "$glb"
```

如果导出时使用 `--sign`，请在以上两条摄影命令末尾都追加 `--sign`。东立面金属馆名由总装单列。这个选项将同一字牌放回 Blender 单体试拍，并要求回读件也含同名金属字。配对比较前核对两边相机记录的 `title_faces`。若源侧遗漏该选项，仅凭单体库的两张截图可能把追加的题字误认成导入差异。

1. [GLB 解析与重开](verify.py)检查所有内嵌贴图的原始字节、UV 通道、颜色空间、法线与切线方向、透明和发光参数、分组、共享网格及实例变换。每个原型按面角对比，只容许三角形循环移位，不能翻转顶点。包围盒误差量的是相同局部空间几何经过导出和重开后的变换差，不能据此推测建筑实测精度。
2. [Khronos 验证器](validate.cjs)对待交付文件执行标准格式验证。信息级提示可能包括纯色材质保留的 UV 和切线，以便以后接贴图。报告中的 SHA-256 随实际输入生成。
3. [灯光检查](contact.py)在相同地坪与天空下试拍。导入版本只从 Blender 库追加灯光、相机与世界，不追加原建筑网格。原库版包括建筑原有网格。金属题字是按需单独补入的安装件，只会出现在加了 `--sign` 的版本中。检查玻璃透明度、文字、书柜、木色和照明变化，留意场景外部不再有校园建筑与树木。

### 五层剖切及离线查看

GIS Python 使用 NumPy、SciPy、Pillow 与 C++17。编译的动态库只在新建临时目录内加载。转印 PDF 需 Inkscape、Poppler、Noto Serif CJK SC 和 Noto Sans CJK SC。

```bash
proof="$job/result/readback.json"
"$p" -I "$dx/plates.py" "$out" "$glb" "$proof" "$job/pages" --ppm 32
for n in 1 2 3 4 5
do
  inkscape "$job/pages/DX-$n.svg" --export-filename="$job/pages/DX-$n.pdf"
done
pdfunite "$job"/pages/DX-{1..5}.pdf "$job/result/Floors.pdf"
pdfinfo "$job/result/Floors.pdf"
pdffonts "$job/result/Floors.pdf"
"$p" -I "$dx/rooms.py" "$out" "$glb" "$proof" "$job/pages" "$job/result/Rooms.html" --walk
```

[切片计算](plates.py)通过 GLB 的完整层级读取每一处实例，对照库内原始平面控制和相机。每层在楼面上方 1.30 米向下投影，最深至本层下方 0.41 米。[栅格程序](plan.cpp)沿垂向对上部穿越点计有向绕数，并取切面下方最近的可见三角面，用小立方体验证对角线和跨层判别。先看 `measurements.json` 的 `inverted` 与图面，确认没有异常填充。图面颜色是阅读图例。A3 原大 1∶500，20 米的图示比例尺应长 40 毫米。检查机位和标高时以纸面及 JSON 为准。

### 从南阶走到五层

在查看器顶部点“步行”，选择同一份 `DuXia.glb`。起点是室外南阶的第一级，默认目的地为二层玻璃风斗。可以切换 17 个地点。选择“带我走过去”会从当前位置找连续的路线。“直接定位”跳到选中的地点。相机靠实际建模的楼梯换层。用 WASD 或屏幕方向键接管移动，拖动改变朝向，Shift 加速，空格暂停带路。在移动端，目的地选择器在视窗下方。右下的缩略图与楼层图同向，按临近楼面显示。

- [地面生成](footways.py)按完整 GLB 读出各实例的楼板、坡口、台阶和庭院。桌面、书架及天花板不能当作地面。复用[三角形判交](../../film/miniature/clearance.cpp)，用全部物体检查每个 0.10 米网格上方 0.30 到 2.02 米的相机活动范围，水平方向另加 0.195 米。眼高为 1.64 米。用前后左右相邻格的支撑面缩进临空边缘。
- 五个高度槽分别容纳同一平面点上的不同地面。以毫米记录高度。只在水平相邻、支承面相差至多 198 毫米处建立连通关系。没有垂直穿过楼板的边。沿[建筑楼梯控制](../plan.py)检查南阶、风斗至大厅和四处折返梯全部 16 段层间连接，只保留与起点连通的区域。
- [行走](aisles.js)沿连通网格找路，再逐段检查视线可达的捷径。自由移动和带路检查同一组边，穿过格角要求两侧均可绕过。[视窗](walk.js)将脚下位置沿建筑轴线旋转 9.88°，加一次校区偏移，最后转为 glTF 坐标。保留上楼时的平滑过渡，眼点相对当前支撑面仅允许上下浮动 108 毫米。
- 这里检查模型中相机的活动范围，忽略部分低矮物体。没有电梯、门扇动画或人体物理模拟。未连通的小房间、室外地形和馆外远景未开放。近墙转身、薄玻璃排序和狭窄过道仍需人工复核。演示路线只供模型研究，不可用作现场导览、消防或通行判定。

需要验证路线时可用 Node 22 或更新版运行以下命令。脚本直接读取刚生成的 `Rooms.html` 数据，依次走过 17 处再回到南阶，复查前后移动、落点和最大单级高差。按键、曝光和三维画面另在浏览器中检查。若只需查看图纸和固定机位，生成命令省略 `--walk`，无需执行路线检查。

```bash
node "$dx/walk_check.cjs" "$job/result/Rooms.html"
```

## 轴向与交付范围

以校区 EPSG:32650 的局部原点为准，Blender 坐标 X 东、Y 北、Z 上，单位米。GLB 坐标为 (东、上、南)，单位米。地理锚点见[坐标说明](../../README.md)。建筑平面轴相对格网逆时针 9.88°，图书馆根对象已含装配偏移约 (−3.171435, +6.553015, 0) 米。请勿给根对象再加一次平移。按目标引擎导入器的轴向处理执行一次单位和手性转换。未在 Unity 或 UE5 运行验证，后续须单独复核尺寸、玻璃排序、法线方向、碰撞和光照贴图。

将 `DuXia.glb`、`source.json`、`measurements.json`、`Rooms.html`、`Floors.pdf`、`readback.json` 及 `validator.json` 放到结果目录，补入 `Preview.jpg`、`Library.md` 和 `NOTICE.txt`。按 [打包器](../../archive.py) 的 `LIBRARY_FILES` 清单核准来源后，运行 `"$p" -I campuses/xianlin/archive.py "$job/Library.zip" --create "$job/result" --library`。该命令核对模型哈希、楼层、回读结果和验证器，归档后再次流式逐文件验算。勿把任何内部版加入公开提交。

## 与基线同机位比较

[早期研究](../../du_xia_01/README.md)的脚本、地面、控制针和相机完整保留。下面两步在当前工程中重新渲染初始体块，再只替换三道标记带和三块拉伸体量。相机矩阵、正交跨度和五个探测点的归一化投影逐项核对。保留旧地面有助于比较轮廓，高程应另看新总装。

```bash
"$bl" -I "$dx/../../du_xia_01/block.py" "$out/inputs/library-frame.json" "$job/baseline" 1458 9
"$bl" -I "$dx/datum.py" "$job/baseline" "$out" "$job/positioned"
```

比较两个目录的 `site.png` 和 `lake.png`。二者采用历史参考面的相对水位 −0.38 米，整校工作水面为 −1.95 米。两支定位针留在原始底图坐标上。楼体按总装平移，定位针不会随之平移。
