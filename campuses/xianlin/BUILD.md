# 仙林校区构建与复核

## 复建顺序

沿用仓库的两个锁定环境。新任务按 [AGENTS.md](../../AGENTS.md) 先保留初始状态并运行 `bash tools/accept.sh`。该脚本核查公共工具链，仙林另跑本页的全校流程。依赖确有缺失时按 [README](../../README.md) 执行 `bash tools/cloud_setup.sh`。这次在 Debian 13 x86-64 的 Blender 4.5.16 后台 Python 3.11 与 GIS Python 3.12 中验证。需要 `fonts-noto-cjk`。从仓库根运行。

```bash
set -euo pipefail
x=campuses/xianlin
p=.venv/bin/python
b=.venv-bpy/bin/python
mkdir -p build
work=$(mktemp -d build/xianlin-XXXXXX)
echo "$work"
out="$work/site"
maps="$work/cc0"
bash "$x/build.sh" "$out" --maps "$maps" --fetch
"$b" -I "$x/campus/render.py" "$out/campus/Xianlin.blend" "$work/test" \
  All Axis L23H Teach_lecture du_studyline -w 720 -s 4 --frame 266
```

- 已有本地[素材清单](campus/maps.json)对应缓存时将 `maps` 指向它并省略 `--fetch`。下载只涉及清单里的 CC0 材质与照明，按哈希复核。地形与矢量已经冻结。缺失或哈希变化时先复核来源。保留原缓存。
- 公开版可以独立建模。校方题字、书法、特定实景铭牌与列车标志有独立权利。公开构建留白或用可分发字体简化转写。请勿拿空白校名石作书法验收。内部版按下文另建目录。
- 产物依次为 `inputs/`、`buildings/`、`landscape/` 和 `campus/`。每个目录含 `output.log`。默认到整校重开复核。可用 `--through inputs` 等只做某几步，或 `--through render` 追加两组测试图。
- 中断后将 `work`、`out`、`maps` 设回原路径。用相同输入在原命令末尾加 `--resume`。建模代码或数据有变化则改用新工作目录。完成的步骤带 `.ok`，未完成目录会保留在带中断时间的旁路目录。增量整理前先核对磁盘余量。
- 模型在 `$out/campus/Xianlin.blend`，相对引用六个子库。不要移动单个主文件。看 `$out/campus/audit.json` 的错误、警告、缺 UV、外链、动画与相机探测，再打开图片逐张检查。正射与离地高度的推断条件参考[测绘](survey/README.md)和[摄影配准](registration/README.md)。
- 分工时先分别运行相应楼宇的独立构建。地坪、总装和路径共用一次坐标修正。不要在单体套用第二次 `campus/alignment.py`。地标、树木、摄影或交通改动之后要重新扫掠受影响的走廊。

## 题字与内部复核

已有可用授权缓存时，在全新私有目录运行。所有原图、曲线、衍生网格、贴题字的工程和相关片段均留在受控工作区。公开代码不包含校方字库或这份缓存。

```bash
umask 077
mkdir -p private/xianlin
work=$(mktemp -d private/xianlin/check-XXXXXX)
out="$work/site"
bash "$x/build.sh" "$out" --maps "$maps" --private "$owner"
```

`owner` 指向下列文件组成的本地输入目录。它与整校构建目录分开，构建脚本不会补抓照片。用 `--private` 时会检查所需的输入。若只做某一块，按相应的单体说明生成即可。

| 输入 | 用途及出处 |
| --- | --- |
| `inscriptions.json` | [题字转换](campus/epigraphy.py)读取校方横排矢量与本地匾额资料。采用带孔笔画，几何在南、西门按米重建。南门刻面由 [chisel.py](campus/chisel.py) 生成。 |
| `faculty.json`（选用） | [化学楼、环境学院](science/README.md)三处题字。使用 [faculty.py](inscription/faculty.py) 处理已获准的全景局部。 |
| `glass.json`（选用） | 由 [glass.py](library/glass.py) 生成杜厦入口玻璃上的盾徽和中文简体印字。与 scroll.json 同目录，并在 credits.txt 记录授权范围。 |
| `scroll.json` 与 `credits.txt` | [杜厦图书馆](library/README.md)的题壁及出处登记。将 scroll.py 生成的 ink.json 命名为 scroll.json。 |
| `six.json` 与 `shaw/{outlines.json,credits.txt}` | [六处建筑名](inscription/README.md)的 trace/outlines.json 在此改名为 six.json。另由 [shaw.py](inscription/shaw.py) 双视角校正邵逸夫楼。 |
| `jingwen/relief.json` 或 `jingwen/l4_r_09_06.jpg` 等六张 | [敬文中心](east/README.md#保留已核准的八字轮廓)仅需八个字的局部轮廓。也可从同一立方面第 9 至 11 行、第 6 至 7 列重建。两个版本不能在同一目录。 |
| `garden.json`、`notice.json`、`metro/flank.json` | [香雪海园](garden/README.md)的本地题刻轮廓、广场当期文字与[车侧标识](transit/INSIGNIA.md)。 |

制作西门双柱版本时，先在新目录按 [epigraphy.py](campus/epigraphy.py) 的来源表备好经许可的校名和题字材料，再执行 `"$p" -I "$x/campus/epigraphy.py" "$letters"`。用该目录新出的 `inscriptions.json` 配置一份新的 `owner`。早期单排柱的输入使用近似剪切，不能替代门楣平面的透视校正。重开后用 [内外双机位](registration/README.md#西门两面与柱列) 分别检查 `West2011` 和 `West2013`。

用内部缓存做校名复核时，输入两张校方 3840 × 2160 视频帧和一张正面 4864 × 4864 校方全景立方图。后者要含完整中带的原始四级瓦片，低级别补片或黑色缺块会破坏测量。不要把对比图本身当作输入。

```bash
reg="$x/registration"
"$p" -I "$reg/lettercheck.py" "$out/campus/gilding.npz" "$work/angled" "$oblique" "$high"
"$p" -I "$reg/entry_vr.py" "$work/frontal" --image "$cube" --triangles "$out/campus/gilding.npz"
"$p" -I "$reg/stone.py" "$out/campus/gilding.npz" "$work/Stone.html" "$oblique" "$high" "$cube"
"$b" -I "$x/campus/annual.py" "$out/campus/Xianlin.blend" "$work/earlier.png"
```

这里区分两种误差。网格回读对比经三角化的输入笔画，可发现字腔丢失、反转与刻面脱离。实景叠合还包含机位、估计尺寸、石面倾角及曝光误差。正视图只用石材角点定姿，字形对比单独报告。旧全景中红白花境与冬季紫花、灯具互斥，分别复核。以 `render.py --winter` 拍 `Inscription` 和 `GateDec` 可同时查看落叶、阴天和潮湿地表。

## 漫游与分段续算

[影片脚本](film/tour.sh)读取上述完整输出。使用 C++17、OpenMP、FFmpeg、libx264、Embree 4。若系统没有头文件，[compiler.sh](film/compiler.sh) 在匹配的 Debian 13 amd64 运行库上只将校验过的头文件包解压到工作目录。编译包含 `-march=native`，迁移处理器后重新编译并新建片段目录。

```bash
movie="$work/film"
tool="$x/film/tour.sh"
bash "$tool" prepare "$movie" "$out" "$maps"
args=(--width 1920 --height 1080 --spp 1 --chunk 96 --threads 4 --overlap 9 --crf 17
      --double JinDaWalk Inscription Gold2 AxisToLibrary=72 du_fins Gym Gym2025 Teach_S1 Teach_S3 du_mahogany Afterglow)
bash "$tool" render "$movie" "${args[@]}" --select 0
# 目视核准试片及分辨率后，在同一路径完整输出
bash "$tool" render "$movie" "${args[@]}"
bash "$tool" sound "$movie"
bash "$tool" finish "$movie" "$work/Xianlin.mp4"
```

`prepare` 检查静态场景、灯光、演员、全片镜头碰撞与行人落脚，见 `edit/bounds.json`、`edit/footing.json` 和 `edit/chapters/`。未完成的准备步骤可用 `prepare ... --resume`。此后不要在原地替换场景文件、贴图缓存或程序。片段会核对输入指纹、编码参数及完成片段的哈希，重新执行同一条完整 `render` 命令可以续算。场景或采样方案变化时新建工程目录。声音和最终合成在新目录或新文件名下各运行一次。影片使用同一模型求值后导出的 CPU 光追场景，照明探针、时间采样、反射和水雾算法与 Cycles 有差异。剪辑中的步行、升降及航拍速度不同。

## 带时间线的便携工程

```bash
dest="$work/edition/Xianlin-01"
edit="$movie/edit/cut.json"
"$b" -I "$x/campus/portable.py" "$out/campus/Xianlin.blend" "$dest" \
  --edit "$edit" --annual --foreground --camera Inscription
"$b" -I "$x/campus/review.py" "$dest/Xianlin.blend" "$work/portable.json" \
  --portable "$dest" --views SouthVR Inscription L23H Teach_lecture Gym2025 du_scroll
"$b" -I "$x/campus/playback.py" "$dest/Xianlin.blend" "$edit" "$work/led.json" \
  --image "$work/water.png" --frame 10325
```

第二个场景 `NJU · Xianlin / Journey` 以一帧为起点，单位为米，时间 24 fps。它与主场景共用建筑和动作。相机、日照、天空、曝光和水舞可见性独立。近拍选项仅影响交付工程和用它另拍的图。若要用说明文本，传入 `--memo FILE.txt`。请把 `Libraries` 与主文件一并复制。发布前把相应地图、材质、署名与处理说明写入 `NOTICE.txt` 并人工核对每项素材的分发权。

可选 ZIP 校验命令如下。输出目录只放已复核材料。脚本会写入内部清单、再次核对所有成员，拒绝外链和未列文件类型。许可审核仍由制作人负责。

```bash
"$p" -I "$x/archive.py" "$work/Xianlin-01.zip" --create "$dest"
"$p" -I "$x/archive.py" "$work/Xianlin-01.zip"
```

## 本地目录与相片复核

`atlas.py` 生成可离线打开的单个 `index.html`。影片、主文件、说明和画廊保留在同一交付树。画廊采用 `campus/render.py` 的同名 PNG 与 JSON，相机位置来自渲染记录，地图路线逐帧读取剪辑表。先将素材按下面的相对路径放好，另存选择清单 `catalogue.json`。最小示例只选一张图。

```json
{
  "model":"Xianlin.blend",
  "film":"Xianlin.mp4",
  "images":[{"file":"Gallery/L23H.png","title":"藜照湖岸","note":"岸线复核"}],
  "groups":{"library":{"shots":[0],"reel":["AxisToLibrary",2200]}},
  "places":[["藜照湖",[98,30]]],
  "picks":[0],
  "shortcuts":["r14737621"]
}
```

`shots` 与 `picks` 是从零开始的图像序号，`reel` 为镜头名和镜头内从零开始的帧偏移。建筑分组键见 `buildings/groups.json`。可用可选字段 `buildings` 按底图 ID 写入名称、说明或手选镜头。没有手选镜头时根据机位和目标点推荐附近画面，不能据此判断建筑是否可见。图册显示的是底图面内代表点和工作地表，台阶高度以场景几何为准。

```bash
"$p" -I "$x/atlas.py" "$out/inputs/map/vectors.json" "$out/buildings/library/library.json" \
  "$out/buildings/groups.json" "$out/landscape/grid" "$work/catalogue.json" "$dest" \
  --cut "$edit" "$movie/edit/chapters/chapters.json"
```

单独的 `registration/compare.py MANIFEST.json PRIVATE.html` 把有权使用的本地照片与渲染嵌入私有对照页。清单为对象数组，每项包含 `title`、`source`、`method`、`before`、`after`、`observe`、`limit` 与布尔值 `locked`。文件路径相对清单目录。可附 `url` 给出处。只在机位配准、投影与裁切对应时设为 true，以开放滑动和透明度复核。即使图片比例一致，视点不同也应设为 false。保留对照用到的原始高程和照片尺寸，不在公开分支保存内嵌资料。

### 仙林 01 的分区相册

[相册清单](album.csv)按浏览顺序列出 74 个画面，包括不同天气的复拍。主图、缩略图和实景分别保存，源图不受缩略图压缩影响。以下例子用完整工程的六个试拍结果中的两张演示小规模验收。目标目录中应已有上文的便携场景与 `NOTICE.txt`。在完整图册中，先放好要链接的全景、沙盘、图纸和说明，再生成索引。

```bash
mkdir "$dest/Gallery"
for view in Inscription RailAbove
do
  cp -n "$out/render/day/$view".{png,json} "$dest/Gallery/"
done
"$p" -I "$x/album.py" "$dest" "$work/select.json" --partial
"$p" -I "$x/atlas.py" "$out/inputs/map/vectors.json" "$out/buildings/library/library.json" \
  "$out/buildings/groups.json" "$out/landscape/grid" "$work/select.json" "$dest" \
  --cut "$edit" "$movie/edit/chapters/chapters.json"
```

- `Gallery` 中的文件名按清单的 `key` 列填写，需有同名的 PNG 和相机 JSON。`Inscription_cool` 是冬季阴天的 `Inscription`，`L10_diffuse` 是常规光的 `L10`。去掉 `--partial` 会要求完整的 74 对文件。程序核对机位名、尺寸和方向，并创建 WebP 略图。生成器不会覆盖先前图册或已变化的略图。
- 这个预设用独立正片。也可在自定义清单中加入 `"companion":true` 和 `"film":"Xianlin.mp4"`。生成图册时应指定 `--cut`，正片稍后与网页放在一起，或在网页内选择文件。定位依赖同一版剪辑表，短片不能代替原片。可选的 `Guide.html` 和 `Stone.html` 分别对应清单里的 `guide` 和 `stone`。
- 仅在私有交付树中使用 `--study`，并先放入与清单 `study` 列一一对应的 30 组 `Study.html`。每组从 1 开始，支持 `Study.html#5` 直接定位。自定义清单在每张图上指定 `album` 与 `observation` 即可。图册检查引用是否越界，实际配对和题字还需目视复核。
- 对照页生成器提供 `--max-edge 1920`，只为页面内嵌的展示图缩放并移除相机元数据。原始尺寸和实景配准数据仍以本地资料为准。保持图册、展示副本、原资料各自的许可与署名。

## 离线全景与地形剖面

`film/globe/stops.json` 用影片帧号（从 1 起）或总装机位名选站，地标与行走中的观察点共用同一个坐标系。采用经纬球投影向所有方向重新发射光线。正北为 0°，向东为正，接缝朝南。先在低分辨率检查地平线、两极、门槛与身后的遮挡，再输出高清版。沿用上面的 `movie`、`work`、`dest` 和 `out`。只需完成 `prepare`，无需等待影片编码。

```bash
gp="$x/film/globe"
g++ -std=c++17 -O3 -march=native -ffast-math -Wall -Wextra -Wno-unused-parameter \
  -fopenmp -I"$movie/compiler/bin/includes/usr/include" "$gp/sphere.cpp" \
  -l:libembree4.so.4 -o "$work/sphere"
"$p" -I "$gp/render.py" "$movie" "$work/look" --engine "$work/sphere" \
  --assembly "$out" --width 1536 --spp 1 --threads 2
"$p" -I "$gp/pack.py" "$work/look" "$out/inputs/map/vectors.json" \
  "$dest/NOTICE.txt" "$dest/Walk.html"
cp -n "$work/look/stations.json" "$dest/"
```

- 试拍可在渲染和封装两条命令同时加 `--select 4 9 16` 等。数值是站号，顺序沿用选站表。渲染器保留已校验的站，参数或场景变化时换新目录。正式图集可取宽 6144，采样 6 或 8。封装时可选 `--width 3072` 生成便携版。
- 按住画面拖动，滚轮缩放，点地图或站名跳转。`Walk.html#9` 直达第 9 站。网页内含图像，体积取决于尺寸和站数。WebGL 2 不可用时改用软件投影。
- 将 `"walk":"Walk.html","stations":"stations.json"` 和可选的 `"study":"Study.html"` 写入图册清单。在 `groups` 或 `buildings` 对应条目中加入 `"station":9` 便可从建筑打开指定全景。部分站版本必须用相应子集的站表。
- 图册点“剖面”后依次点取至多 128 个节点。显示的 X、Y 和距离为 UTM 50N 平面校区局部米值，Z 是相对地表。带高程的折线可保存为 CSV。只插值模型 4 m 网格，量化至 0.1 m。模型中地坪、场地找坡和道路约束改变了局部地形，不能据此估计测量精度或单级台阶高度。

全景现有 72 个站。插入室内与校园各站后站号有变化，旧版 52 站的收藏请按地点名称重新定位。首次取景检查优先看第 17 站的书架间距、第 35 站的内厅柱列、第 44、45 站西门内外文字的阅读方向、第 48 站的化学楼和第 71 站的淳朴亭。第 44 站改由校方全景的地面站向门楣看，保留了另拍的 West2013 照片机位。

站表最后一项允许给具名机位设置 `offset_m`，三项依次为东、北、上方向的米数。只移动这个全景的观察点，保持原来的瞄准点。西门上空和淳朴亭两站用此法避开近枝。全景图完整记录视点背后，需检查一周及两极。影片帧站直接复用对应的相机和运动状态，禁止对其设置偏移。改变站表时重建全景和图册的站点索引。

## 立体沙盘与 A2 图纸

二者均从通过 `tour.sh prepare` 的同一整校场景生成，不依赖成片。沿用上文的 `out`、`movie`、`work` 和 `dest`。生成过程使用新的输出目录。请核对所用场景版本和署名，含专用题字的浏览文件仍应留在私有空间。

### 浏览器沙盘

```bash
mini="$x/film/miniature"
glb="$work/Campus.glb"
"$p" -I "$mini/glb.py" "$movie" "$glb" --frame 580
"$b" -I "$mini/readback.py" "$glb" "$work/readback.json"
"$p" -I "$mini/trails.py" "$glb" "$out" "$work/walk.gz"
"$p" -I "$mini/webpack.py" "$glb" "$out" "$dest/NOTICE.txt" "$dest/Campus.html" \
  --locations "$dest/Locations.json" --field "$work/walk.gz"
```

- [几何选取](film/miniature/form.py)保留校区定位和建筑层次，去除大量微小附件和室内陈设。以原树种的边界、局部原点和变换生成简化树冠，疏化远山树木。南门、西门等题字单独保留笔画、孔洞与侧壁。
- GLB 采用 glTF 2.0，米制。Blender 的 (X, Y, Z) 映射至 (X, Z, −Y)。共用对象用节点复用，少量含剪切或反射的实例烘焙到世界空间。几何快照只取指定的一帧，水面、玻璃和立面用不透明顶点色 `COLOR_0` 近似。没有借用整校的贴图、透明度和动画，不能替代独立的 PBR 资产或碰撞体。
- 同目录的 `Campus.json` 保存尺寸、节点和颜色核对依据。回读检查清空的 Blender 场景中的分组边界、世界变换、实例数、每一面角的位置和颜色。组边界上限为 1.5 mm，包含远山的浮点误差。此处只验证格式和坐标转换。
- 在支持 WebGL 2 和 DecompressionStream 的浏览器中打开 `Campus.html`。直接双击文件即可，不需要服务。左键旋转、按 Shift 拖动平移，双击投向当前目标高度的平面。截图可打开白模、俯视和相对高程剖切。日期与真太阳时控制光源，季节植被不随之更改。讲解或传递模型时可在页面上导出内嵌的 GLB。
- 将 `"miniature":"Campus.html","locations":"Locations.json"` 写入图册配置，图册验证每个建筑组能跳转到有效的三维视点。用户可把沙盘单独保存。无 WebGL 2 的设备请使用图册或全景。

### 从沙盘走到地面

[室外视点表](film/miniature/outside.csv)列出 96 个起点。朝向从格网北顺时针计，俯视取正。每站都以当前版本的地面字段重新找落脚点。调整楼宇和树位后需要再看起始画面，防止相机贴墙或正对近树。竖屏从更远处看校名石。

先选地点，点“步行”。拖动或用方向键环视，WASD 或按住屏幕的方向按钮移动。平速 1.42 m/s，按住 Shift 为 3.26 m/s。切到其他地点后仍在室外。视点在地面上方 1.64 m。步行时关闭剖切，退出后可继续分层检查。若仅需俯瞰，省略 `trails.py` 及 `--field`。

[地面计算](film/miniature/trails.py)需 C++17、NumPy、栅格工具和可加载动态库的临时目录。先用一个有斜面、水面、低槛、薄墙和雨篷的小场景检查单位及判交，再从 GLB 实例重新投影地形和指定桥面。全图步长 0.4 m。碰撞检测覆盖整个网格单元，四周另留 0.195 m 余量，竖向检查离地 0.30 至 2.02 m。两相邻单元高差超过 0.262 m 时，两侧均弃用。

只保留与主轴连通的户外地面。对角移动不能直接穿过封闭的墙角。高度按厘米取整，压缩后逐点反算检查。更换 GLB 或总装后必须联动重算。图上一个平面坐标只有一个支承高度，桥下、地下和室内不在步行范围内。小附件、绿篱、临时设施等与精细版存在差别。这个功能用于试镜，不能用于现场导航或判断无障碍通行。

### 纸面校核

```bash
sheets="$work/sheets"
"$p" -I "$x/survey/section.py" "$out" "$movie" "$sheets"
for title in map sections
do
  inkscape "$sheets/$title.svg" --export-filename="$sheets/$title.pdf"
done
pdfunite "$sheets/map.pdf" "$sheets/sections.pdf" "$dest/Plan.pdf"
pdfinfo "$dest/Plan.pdf"
pdffonts "$dest/Plan.pdf"
```

矢量图输出需 Inkscape、Poppler 工具、DejaVu 与 Noto CJK 字体。请用原大 A2 打印，关闭适应纸面。总图 1∶4000，200 m 方格应为 50 mm。看图时将四条长剖面的水平和竖直比例分开读，A 至 C 的竖向放大 4 倍，D 放大 2 倍，E、F 为杜厦 1∶450 等比例切片。图册配置可加入 `"drawing":"Plan.pdf"`。

[剖面脚本](survey/section.py)先把平面与逐个实例的三角形相交，再按成图尺度简化。剔除移动物体、草丛、近景题字和远方街区。棕色虚线为粗格网地形趋势，绿色地表按总装后的工作地面绘制。交线数量、剖面端点、地形范围和最大整平变化保存在 `measurements.json`。这些剖面用于检查模型，现场标高需要实测。两图均应附带 [数据许可](survey/NOTICE.txt)。
