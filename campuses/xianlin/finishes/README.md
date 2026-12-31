# 仙林材质工作台

要看材质，先保留相机、光照、几何和显示变换。逐一看斜射高光的形状、阴影里的颜色、表面颗粒大小。影片中再检查风吹时叶脉是否跟着叶片、转焦时金线能否保持连续。

这里有两种用法。刚开始做资产时，可以只搭一个独立的 Blender 样板间。已有仙林镜头工程时，可以在共用的材料配置上继续制作电影画面。两条路线共用[来源清单](swatches.json)和[用途分类](recipes.py)。Cycles 节点和 CPU 摄影程序分别计算光线，画面有差异。

[查看两个场景的实渲和交换记录](../../../docs/evidence/xianlin-cinema-01/README.md#材质试样)

## 搭样板间

在仓库根目录操作。需要[项目环境](../../../README.md)中的 `.venv` 和 `.venv-bpy`。先做 1280 宽的双场景试光。每次创建新的输出目录，源图缓存可重复使用。

```bash
kit=campuses/xianlin/finishes
mkdir -p build/xianlin
run=$(mktemp -d build/xianlin/surface-XXXXXX)
maps=build/xianlin/scans
.venv/bin/python -I "$kit/layers.py" "$maps" --fetch
.venv-bpy/bin/python -I "$kit/studio.py" -- "$maps" "$run/Studio" \
  --width 1280 --samples 8 --threads 4
```

- 只有 `--fetch` 会下载缺图。已有文件逐项检查 SHA-256，校验失败时保留原文件。去掉该参数可离线核对。下载约 154 MB，另为每个打包的 Blender 文件留约 160 MB。
- 查看 `Surfaces.png`、`Architecture.png`，在 `Surfaces.blend` 切换两个场景。每件样板正面约 42 × 28 cm，右侧沿 59 mm 圆弧转折，可以观察同一种材料在不同入射角下的反光。出图使用 Cycles、AgX、16 位 RGB。提高到 `--width 2400 --samples 48` 可检查纤维和同一高光内的细微变化。只核对打包和节点时用 `--check-only`，此时没有图片和预览图标。
- 在资产浏览器选择表面，或从文件中追加材质。给接收网格建立名为 `XL · Metres` 的 UV 层，实际一米对应一个 UV 单位，木纹与拉丝沿 U 方向。缩放要计入 UV。保留原活动 UV、书脊参数、光照 UV 和形态键。不要把可重叠的米制坐标当作独占展开。
- 着色器编辑器中找到「仙林 ·」节点组。上游基色保留建筑的原有配色，Variation 控制色差，Relief 控制切线法线。粗糙度受扫描值影响。高度通过毫米级 Bump 表达，不改变建筑的测量尺寸。保留一份原工程，复制节点组后再做单体特例。

## 用同一套相机检查交换

```bash
.venv-bpy/bin/python -I "$kit/catalogue.py" -- "$run/Studio/Surfaces.blend" \
  "$run/Portable" --size 2048 --threads 4
.venv-bpy/bin/python -I "$kit/rehang.py" -- "$run/Portable" "$run/Reopened" \
  --width 1280 --samples 8 --threads 4
```

`catalogue.py` 分别烘焙颜色、两项表面参数和切线法线。导出 `Surfaces.glb` 后直接检查其中的图像字节、参数和切线属性，再从空场景导入并逐三角形核对绕向、位置、UV 和法线。保存 `Transfer.json`、`Textures/`、`Credits.txt`。如果只想快速检查一件材质，可用新目录和 `--size 256 --only Bronze`。重拍需要全套 22 件试样。

| 文件 | 解释 |
| --- | --- |
| `*_Base.png` | sRGB。保留细小缝隙对颜色的影响。避免再将同一张 AO 乘入两次。 |
| `*_MR.png` | 线性。红通道为 1，绿为粗糙度，蓝为金属度。 |
| `*_Normal.png` | 线性，切线空间 +Y。导入时按目标工具的法线格式处理绿通道。 |
| `slots.*.period_m` | 纹理在 U、V 两方向各覆盖多少米。把米制 UV 分别除以这两个数。 |

GLB 的基础层是 metallic-roughness。清漆、绒光和各向异性另用 glTF 扩展描述。支持程度、着色模型和高光强度取决于导入器。重新挂样时只平移导入的几何，使用相同相机与灯具。对照两套 PNG，尤其要检查窄高光和重复边界。通过此测试只说明样板可在 Blender 和 glTF 之间交换。它没有给校园自动展开光照 UV、制作 LOD 或验证 Unity 与 UE5。

两种分辨率用同一组灯具回读后，可在浏览器逐件比较。这里假定第一套烘焙与回读已经完成。仅检查一套时省去第二个 `--pair` 即可。

```bash
.venv-bpy/bin/python -I "$kit/catalogue.py" -- "$run/Studio/Surfaces.blend" \
  "$run/Small" --size 256 --threads 4
.venv-bpy/bin/python -I "$kit/rehang.py" -- "$run/Small" "$run/Second" \
  --width 1280 --samples 8 --threads 4
.venv/bin/python -I "$kit/loupe.py" "$run/Studio" "$run/CompareGLB.html" \
  --pair "$run/Portable" "$run/Reopened" --pair "$run/Small" "$run/Second"
```

用原 PNG，保留 Cycles 元数据。脚本核对样板库、GLB 与传输单之间的 SHA-256，检查画幅和采样数，按正面和转角分别输出 RGB 误差与亮度结构相似性。网页内嵌经核对的 8 位无损预览。请把各次传输与对应的回读目录成对传入，单靠像素无法验证渲染时使用的灯光、材质或色彩管理。

## 给摄影镜头换材质

使用[仙林摄影流程](../film/scope/README.md#从工程开始)里的漫游工程 `movie`，配合上文的 `kit`、`maps` 和 `run`。下面先建一个[《光落仙林》](../film/scope/README.md#光落仙林)的新剪辑。如果已完成同样的 prepare，直接从材质缓存开始。

```bash
fx=campuses/xianlin/film/scope
gold="$run/film-glint"
SCOPE_BOOKS=1 SCOPE_CRANE=1 SCOPE_DEW=1 SCOPE_CANOPY=1 \
  SCOPE_STREET=1 SCOPE_GARDEN=1 bash "$fx/run.sh" prepare "$movie" "$gold" "$fx/glint.json"
.venv/bin/python -I "$kit/layers.py" "$maps" \
  --stage "$movie/scene/cache/stage.json" --output "$run/finish.xl"
bash "$fx/silver.sh" "$movie" "$run/filter"
for pass in A B; do
    settings=()
    if [[ $pass == B ]]; then settings+=(--materials "$run/finish.xl"); fi
    .venv/bin/python -I "$fx/stills.py" "$movie" "$gold/edit" "$run/$pass" \
      --engine "$run/filter/silver" --geometry "$gold/close.xl" \
      --width 1280 --samples 12 --frames 30 90 150 210 336 "${settings[@]}"
done
.venv/bin/python -I "$kit/compare.py" "$run/Compare.html" --pair "$run/A" "$run/B"
```

- A 与 B 都用电影相机。原有的 `run.sh control` 使用漫游相机，保留给另一种对照。比较页会检验分镜、相机记录、几何、画幅、采样、渲染程序、灯光与定色资源和图片哈希。对照旧程序产生的档案时显式加上 `--historical`，页面会标明差异。多次给出 `--pair` 可合并不同镜头。每页只用一版材质。网页内嵌原像素尺寸的 8 位预览，16 位原图留在各输出目录。
- 材质缓存依赖当前剪辑使用的材质表。脚本先复现近景版的玻璃参数再绑定每个槽位。渲染器拒绝表项变化的缓存。默认边长 2048，13 组扫描的缓存约 555 MiB。试拍可选 `--edge 1024`。新剪辑或更换贴图后重新生成。不要混用带题字和无题字的工程。
- 石材沿实际构件计算雨痕与收边，尽量保留现有凿面和灰缝。木纹跟随板件长边。书背采用自身参数和烫金遮罩，莲叶与花瓣沿叶脉和瓣纹透光。铜绿、漆层磨损和玻璃轻微挠曲都是视觉估计，未经现场反射率或光谱测量。
- 影片先用新目录和小尺寸测试。把同一 `--materials "$run/finish.xl"` 传给 `bash "$fx/run.sh" render "$movie" "$gold"`。可选 `--adaptive` 用上一帧的亮度波动给下一次曝光分配采样，上限由 `--spp` 或 `--shot-spp` 决定。切镜后重新采样，不共用上一镜的画面。更换材质、分辨率或采样策略须独立建片，避免混剪。给连续帧、封装与网页留出空间，保留通过验收的母版。

在渲染长镜头前，可以用独立的小程序检查缓存错配保护、书脊两端的布面接缝、跨边采样、各级缩图与斜射方向。只读材质缓存，依赖同一套 Embree 4 头文件和运行库。不要加 `-ffast-math`，否则编译器可能移除有限值检查。

```bash
g++ -std=c++17 -O2 -Wall -fopenmp -I"$movie/compiler/bin/includes/usr/include" \
  "$kit/probe.cpp" -l:libembree4.so.4 -o "$run/probe"
"$run/probe" "$run/finish.xl"
```

### 三个日光机位

从校方视频中的建筑控制点估计南门、藜照湖畔、二源广场上空的相机。机位采用[南门配准和湖畔复核](../registration/README.md)的结果。把南门的测量机位与《光落仙林》里移动的电影机位分开保存。比较侧光下的材料时，不用挪动建筑。

按上文先准备好 `movie`、`gold/close.xl`、`finish.xl` 和本版的 `filter/silver`。可以使用无题字工程。复制旧工程时另建输出目录，保留原剪辑的镜头、二进制和照明缓存。

```bash
.venv/bin/python -I "$fx/program.py" "$movie/edit" "$movie/scene/cache" "$run/daylight" \
  --plan "$fx/outdoors.json"
for pass in A B; do
    settings=()
    if [[ $pass == B ]]; then settings+=(--materials "$run/finish.xl"); fi
    .venv/bin/python -I "$fx/stills.py" "$movie" "$run/daylight" "$run/day-$pass" \
      --engine "$run/filter/silver" --geometry "$gold/close.xl" --optical --framing 16:9 \
      --width 1280 --samples 12 --frames 2 5 8 "${settings[@]}"
done
.venv/bin/python -I "$kit/compare.py" "$run/Daylight.html" \
  --pair "$run/day-A" "$run/day-B"
```

[日光机位表](../film/scope/outdoors.json)每个机位占三帧，用正中的一帧取样。按机位表顺序核对南门金漆与凿面、湖畔翼片的反光带、入口明暗转折。采用横向 36 mm 画幅，`--framing 16:9` 保持水平方向和焦距，增加上下可见范围。宽度须为 16 的倍数。此选项仅影响静帧，电影画幅保持原值。

上例两次均开启 [光学低通](../film/scope/README.md#密集的窗格与翼片)，以免杜厦弧形立面远端的翼片产生大片假纹。像素下的细节会变柔，可用高分辨率近景确认瓦口、凿坑、铜羽和书脊压线。需要单测滤镜时用同一种材质分别拍摄两次。材质对照程序会拒绝只对一边开启滤镜的结果。

- `sky_model` 可选 `clear` 或 `overcast`。前者按太阳方位计算晴空亮度和太阳附近的散射光，后者采用阴天天顶与地平亮度 3 比 1 的分布。用于外景，`day` 在 0 到 1 之间，太阳高度大于 0 且至多 90 度。阴天可保留湿地面 `damp`。当前雨丝、室内光和黄昏预设仍用原环境。天空和镜面反射读取同一分布，漫反射利用原探针和估算的天光。角度、颜色与能量都是试光值，无法据此反推拍摄日期或实物反射率。
- `dormant` 模拟冬季草色和部分叶片失绿。相机两版使用相同季相。树形、枝叶数量和花坛布置保留原场景。
- `washed` 仅在启用材质缓存时处理南门石面与金漆。由[当前网格](../film/scope/rills.hpp)在内存中求每块石的独立刻槽遮罩，沿重力方向展开积垢和矿物痕迹。刻槽、笔画和凿坑的几何保持不变。没有金字时不会生成字形或笔画下方的流痕。随代码提供的单元试样只用一个三角形，检查槽内、槽上、两侧与相邻板无串色。
- 这些开关由 Scope 的 CPU 摄影程序读取。留空时沿用原布光。Blender 的节点、GLB 的金属粗糙度贴图和既有电影都不会自动改变。影像、书法轮廓与含题字的复核版仅用于内部审片。

### 焦点处的书脊

[弧面书册](../film/scope/bindery.py)用原来的 UV 指定册号、索书签和烫金位置。金线在靠近封面的折口处停止，织物则继续包裹两侧。摄影程序在渲染时量取实际变换后的板长和弧长，给布面单独计算米制坐标。这样放大到焦点处，不会把折口的一列颜色沿书封拉成长条。扫描布样的编织比书衣粗，当前按外观选用更细的比例采样纹理，斜射过滤用相同的比例。

这部分依赖每本 84 个顶点、160 个三角形的布局。若改动 `bindery.cover` 的段数或顶点顺序，同时检查 `stage.hpp` 中的读取校验、`finishes.hpp` 中的布面和 `probe.cpp` 中的接缝试样。应保留原烫金坐标和书签偏移。

### 并排看片与静帧

先拍上面的五组对照，再在同一剪辑目录完成动态渲染。大画幅需要较长时间。首次可用 1280 × 536 试片，正式版另开目录从 prepare 开始。

```bash
bash "$fx/run.sh" render "$movie" "$gold" --width 3200 --height 1340 \
  --chunk 64 --spp 8 --shot-spp Shelves=10 Crane=10 \
  --adaptive --materials "$run/finish.xl"
bash "$fx/run.sh" publish "$movie" "$gold"
.venv/bin/python -I "$kit/compare.py" "$run/Screen.html" \
  --pair "$run/A" "$run/B" \
  --screen "$gold/edit/cut.json" "$gold/picture" "$gold/publish"
```

打开网页，从短片切到同镜对照时会跳到该镜单独拍摄的静帧。静帧不使用前一帧的采样，分辨率和画面锐度也可以和影片不同。每镜需要一组对照。工具复核剪辑、场景和材质缓存，使用 FFmpeg 顺序读取所有片段和 10 位母版的 H.264 视频流并比较摘要，同时查验母版与播放版的文件和章节。网页内嵌播放版，文件较大。只看静帧时省略 `--screen` 及其三个参数。

在「同镜对照」中按 1 或点「原寸」，使一个图像像素对应一个屏幕像素。可拖动查看局部，按 A、B 切换同一位置的原版和新版，按 S 划动分界，按 0 恢复适应窗口。播放时选「同镜对照」可暂停并切到对应静帧。若在手机上已做手势页面缩放，先把页面恢复到默认缩放。

四卷联剪的《雨过仙林》可以用 `--feature "$feature/cut.json"` 代替 `--screen`。给每卷单独拍摄 A、B，重复传入四组 `--pair`。在每个剪辑区间内选一帧，使用源卷帧号。联剪页按剪辑的先后次序排列 31 组对照。工具核对每个源卷的剪辑摘要与对应帧的相机、光照参数，越界或缺镜会退出。两种模式分开使用，避免把旧片当成新材质拍出的影片。

### 查看运动中的细纹

对照页只显示每镜的一次曝光。长片中，窄金线、格栅和叶脉还可能在画面移动时忽明忽暗。用下面的命令从已经封存的 10 位摄影片段逐帧查找变化大的位置。若还在渲染，可在末尾加 `--only Shelves` 单看已经完成的书库。保留原有片段及同名 JSON。

```bash
.venv/bin/python -I "$kit/continuity.py" "$gold/edit/cut.json" \
  "$gold/picture" "$run/CheckMotion"
```

- [五镜的检查区域](continuity.py)固定在画幅中，宽约 17%，高约 26%。改动机位时同步检查选区。输入包括剪辑摘要、渲染计划、各段文件与其校验记录。跨段接缝照常检查，剪辑切点两侧各自计算。
- 对每个有前后帧的时刻，把两张相邻画面的亮度分别按双向光流对齐。排除八像素边缘、移出画幅的点和往返偏差达到一像素的点。取两帧预测的平均值，与当前帧比较。10 位视频范围的亮度除以 4，以便在 8 位码值尺度上看差异。
- `Continuity.json` 记录逐帧有效覆盖比例、平均绝对差及第 95 百分位差。`joins` 列出同一镜头跨过分段的帧。每镜另存平均绝对差最大处的连续三张灰度局部图，文件名为中间帧号，画面保持原坐标。焦点变化、镜面反光、遮挡和光流误配都会贡献差值。应回到该段彩色影片检查，不能据此判定全片无闪烁。

## 把表面装入 Blender 剪辑

按[本机出图](../film/scope/README.md#本机出图)准备保留相对链接的原始工程 `dest` 和[五镜剪辑](../film/scope/README.md#光落仙林)的 `Glint.blend`。下列步骤需要原工程中的 `libraries.json`、`Xianlin.blend`、`Libraries/` 和 `Glint.blend`，以及上文生成的独立样板库。

```bash
assembly="$run/Studio-Cut"
.venv-bpy/bin/python -I "$kit/atelier.py" -- link "$dest" \
  "$run/Studio/Surfaces.blend" "$assembly" --expected "$gold/edit/cut.json"
.venv-bpy/bin/python -I "$kit/atelier.py" -- check "$assembly/Glint.blend"
.venv-bpy/bin/python -I "$kit/atelier.py" -- check "$assembly/Glint.blend" \
  --frames 30 90 150 210 336 --output "$run/Cycles" \
  --width 896 --samples 12 --threads 4
```

1. `link` 在新目录内逐个复制并修改依赖，保留原件。在每个材料原有的输入和 Principled BSDF 之间插入节点组。只处理明确分类且只有一个主着色器的材料。运动中的湖面和叶片保留原有动态输入。原有 UV、形态键、时间线、相机和嵌入配乐会在保存前和重新打开后复查。
2. 一起移动整个目录。打开新 `Glint.blend` 查看剪辑和五个场景。进入 `Libraries` 中的单体库或总装调整基色。要在多栋建筑同步调整细部，打开工作副本的 `Surfaces.blend`，在同名材质组中编辑。保持贴图打包。请保留 `NOTICE.txt`、`Finishes.txt` 与校验记录。
3. `check` 用于复核未编辑的交付版。先不传帧号检查依赖、材质、相机、声音和原始几何，再按需渲染。帧号从 1 开始。可选 `--exr`、`--sequence` 或受支持的 `--device`。建议另复制一个目录供精修，手工改过的文件不再匹配交付时的哈希。

### 同一份工程的第二条剪辑

先按[本机出图](../film/scope/README.md#本机出图)生成原始 `Rainbreak.blend` 和四卷剪辑清单 `feature/cut.json`。如果已经装配上面的五镜工程，可以给同一份材质工作副本增加 31 镜的《雨过仙林》。

```bash
.venv-bpy/bin/python -I "$kit/atelier.py" -- add "$dest" \
  "$assembly/Glint.blend" --name Rainbreak.blend --expected "$feature/cut.json"
.venv-bpy/bin/python -I "$kit/atelier.py" -- check "$assembly/Rainbreak.blend"
```

`add` 要求新剪辑与五镜版都引用同一份未经修改的原始总装。先复核原交付版、外部依赖、剪辑和摄影机，再在工作副本内新增 `Rainbreak.blend`、`Rainbreak.json`。原有文件名已占用或两版依赖不一致时会退出。两条剪辑共用库，调整公用节点前复制一整套。把修改记录保存在复制的版本中。

### 缩放复验

一个建筑开间可能被不同尺度的物体复用。对这些网格，工作副本保留局部 UV，每个面多记两条投影轴，节点组 `XL · Instance metres` 用当前实例的变换算出 U、V 的长度。没有这两条轴的常规网格直接读取米制 UV。请在修改结构后重新检查轴向和单位。面投影的接缝、剪切变换和新的变形体仍需人工检查。

可单独复验这个问题，不需要校园数据。取 65 cm 的试样，在 X 方向拉长至 5.171 倍。用同一个灯架依次拍摄未修正的实例、修正后的实例和直接按尺寸生成的参考墙。脚本在画面内部比较 RGB 平均绝对误差，保留三张 PNG 和 `Gauge.json`。请指定最初的样板库，避免对已经带有校正的材质重复处理。

```bash
.venv-bpy/bin/python -I "$kit/gauge.py" -- "$run/Studio/Surfaces.blend" \
  "$run/Wall" --threads 2
```

## 来源

[Poly Haven](https://polyhaven.com/license) 的参考材质采用 CC0 1.0。清单逐项列出作者、原始链接、物理范围、通道、校验值和均值。色彩按 sRGB 解码，其余图为数据。参考扫描来自不同地点，不能据此认定现场使用了某一牌号的石材、金属或皮革。公开演示保留[底图与高程署名](../survey/NOTICE.txt)，原始贴图、外部照片、题字输入和含受限内容的工作副本留在本地。
