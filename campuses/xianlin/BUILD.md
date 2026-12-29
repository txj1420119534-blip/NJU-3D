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
- 需要水榭近景时加入 `--joinery`，重建六扇门和两侧窗格、屋脊与瓦口。该参数会写入续建记录。详见[松风水月榭](garden/README.md#松风水月榭的近景复核)。[南岸补充机位](registration/README.md#再到栈道看图书馆)另用 `--boardwalk` 检查栏杆与幕墙。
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

### 冬季门区分件

[四盏灯](registration/README.md#冬季投光灯与花境)用校名机位复算。用上文带校名的整校主文件，保持六个库的相对路径。GIS Python 按坐标和固定种子生成四类三色堇、斜照灯具、路灯附件和近处盆栽。需要还原临时电子屏时才给 `overhang.py` 加 `--caption 本地文件.txt`。该文件只含一行十九格的汉字或顿号，按 Noto Sans CJK 粗体转成 32 点阵，独立于永久书法题字。默认不写屏幕内容。

```bash
gate="$work/season"
mkdir "$gate"
scene="$out/campus/Xianlin.blend"
"$p" -I "$x/registration/uplights.py" "$gate/fit.json"
"$p" -I "$x/campus/overhang.py" "$gate/fit.json" "$gate/details"
"$b" -I "$x/campus/specimen.py" -- "$scene" "$gate/details" "$gate/studio" \
  --proof 1 2 3 4 5 --width 960 --samples 8
"$b" -I "$x/campus/render.py" "$scene" "$gate/site" Inscription GateDec \
  --uplights "$gate/details" --frame 578 -w 1280 -s 12
```

`studio/December.blend` 只保留南门和相关构件，便于逐件检查。在时间线选第 1 至 5 帧依次看四石、“學”、灯具、花境和电子屏。按 F12 拍摄。有字幕时，关闭 `xl_winter_Board` 的视口和渲染可见性即可清空屏幕。石面通过 [patina.py](campus/patina.py) 的顶点颜色控制不均匀的雨水痕迹，凿痕和字槽则保留原始网格。提取后重开校对金字顶点、角点顺序、世界变换、机位标记、着色属性和外部引用。完整背景与光照请查看 `site`。使用 `--december` 可重拍旧灯具的冬日版本。这两种试拍都在进程退出时丢弃临时修改，原始主文件不会被写回。另可加上[兼顾远景的相机](registration/README.md#门石后方的邵逸夫楼)复核邵逸夫楼、朱共山楼和中轴的轮廓。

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

[校门交换](inscription/gate/README.md)单独提取南门四石与西门内外题名，核对字槽的 UV、材质和角点法线。七个门区物体的局部原点及恢复步骤见[总装修订](humanities/records/README.md)。

### 拍摄宽银幕短片

保留上面 `prepare` 生成的整个 `$movie`，按[《仙林一日》的拍摄步骤](film/scope/README.md)另建剪辑目录。可以直接拍摄，省去长片的渲染和拼接。完整的 15 镜剪辑沿用了本地研究版的题字机位。公开样片改用未输入题字的校区和 [6 镜剪辑表](film/scope/brief.json)，将该文件路径追加在短片 `prepare` 命令末尾。只复核便携工程可跳到[本机出图](film/scope/README.md#本机出图)。

### 从成片剪出 104 秒导览

已有匹配同一剪辑表的 448 秒正片时，可跳过重渲。工作目录、成片和下方新建目录按顺序传入。

```bash
bash "$tool" digest "$movie" "$work/Xianlin.mp4" "$work/short"
```

输出 `short/Xianlin-104.mp4`，1280 × 720，24 帧每秒。按[时间表](film/travel.py)选取 26 段，共 2,496 帧。顺序保留地铁、南门石刻、杜厦内外、教学楼、体育馆、生活区、香雪海和夜景。原镜头分段出现时，章节时间从所取的第一段起算。位置字幕可开关，地图和地形署名写入影片元数据。根据所选镜头重新合成配乐、环境声和脚步。`digest.mp4` 是无声中间片，`playback` 记录逐帧检查和抽帧画面。先查看跳切、遮挡、曝光和动态，再分发允许公开的版本。原片使用的标识和照片限制继续适用。

### 单独看南门至杜厦的连续步行

这段从南门沿中轴经过二源广场，越过入口台阶和风斗，到二层大厅。全程 150 秒。相机、行人和车辆沿用正片第 1,033 至 4,632 帧。字幕在起步、28 秒、78 秒和 101 秒标出地点。声音按独立的时间线合成。

已有匹配的成片时，只需执行下面的命令。输出为 `axis-cut/Xianlin-Axis.mp4`，另有相机记录、章节和解码检查。

```bash
bash "$tool" axis "$movie" "$work/Xianlin.mp4" "$work/axis-cut"
```

只有 `prepare` 的产物时，可以独立渲染这一镜。下面的命令会将 3,600 帧的相机和角色变换抽出、写入新目录并逐帧回读。保留原工程目录及相对位置，场景和纹理仍从原目录链接。若只需试算，可在 `render` 末尾加 `--select 0`，确认画面后用相同参数去掉该选项续算。

```bash
axis="$work/axis"
"$p" -I "$x/film/minute.py" "$movie" "$axis" --axis
bash "$tool" render "$axis" --width 1280 --height 720 --spp 2 --crf 18
bash "$tool" sound "$axis"
bash "$tool" finish "$axis" "$work/Xianlin-Axis.mp4"
```

### 独立生成一分钟试片

公开试片和整校沙盘使用一份单独构建的无私有题字场景。在不带 `--private` 的新输出中先执行 `bash "$tool" prepare "$movie" "$out" "$maps"`。下面的剪辑直接取原来的相机、人车和喷泉时刻。只需准备缓存，可跳过 448 秒长片的渲染。

```bash
minute="$work/minute"
"$p" -I "$x/film/minute.py" "$movie" "$minute" --require-public "$out"
bash "$tool" render "$minute" --width 1280 --height 720 --spp 2 --crf 19 --chunk 144 --threads 2
bash "$tool" sound "$minute"
bash "$tool" finish "$minute" "$work/Minute.mp4"
```

`--require-public` 检查构建标记、源文件摘要、总装复核和已知内部字样。它帮助防止目录混用。改过的脚本、贴图与补充资产仍需另行审查权利和署名。在校区归档中保存对应版本的 `NOTICE.txt`。目录内的缓存引用准备阶段生成的文件，在成片验收前保持它们不动。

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

只想把锁定帧数和剪点的新摄影稿写回便携工程时，用 [retake.py](campus/retake.py)。下例的 `next` 是用相同演员、帧数与分镜剪点导出的另一个摄影表。旧表必须逐帧匹配当前工程。脚本对两份摄影表生成完整的相机、焦点、太阳、天空和曝光曲线，拒绝修改过的源动画和跨越灯具开关时刻的改动，写入全新目录并重开复核。原版和两份摄影表都应保留。

```bash
"$b" -I "$x/campus/retake.py" -- "$dest" "$edit" "$next" \
  "$work/revision/Xianlin-01" "$work/revision/check"
```

对早期星云楼西阶副本可另加 [`--recover-turf`](east/museum/court/README.md#星云西阶与其他广场共用一片草地时) 核查南门近景草叶。新装西阶会自动保留已有的分选标记。水榭的独立推镜、匾联与门窗检查见[雪中推镜与构件检查](garden/README.md#雪中推镜与构件检查)。

可选 ZIP 校验命令如下。输出目录只放已复核材料。脚本会写入内部清单、再次核对所有成员，拒绝外链和未列文件类型。许可审核仍由制作人负责。

```bash
"$p" -I "$x/archive.py" "$work/Xianlin-01.zip" --create "$dest"
"$p" -I "$x/archive.py" "$work/Xianlin-01.zip"
```

### 按便携版复拍

原始总装和后续整合版分别保留。要把后加的刻字、凹槽法线、立面和建筑入口带进运动镜头，在确认可移交的装配上使用下面的命令。请给出与便携版对应的地图、演员、轨道及摄影路径构建目录，另建影片工作目录。准备阶段会检查主文件、相邻六个库、预览场景和角色支撑。沿用同一组参数可加 `--resume` 复用完成的阶段。

```bash
late="$work/late"
bash "$tool" prepare "$late" "$out" "$maps" --portable "$dest"
bash "$tool" render "$late" "${args[@]}" --select 0
```

如需在 Blender 中检索机位和导出投影参数，请按[校区定位](edit/README.md)生成两个 CSV。导出时只读取 `NJU · Xianlin / 01` 主场景。另一个时间线场景保留用于剪辑。

### 在自己的电脑上续拍

参照[本机批量渲染](film/LOCAL.md)选择帧、连续区间或分镜名。脚本在后台打开原始便携工程，核对主文件和链接库，可逐帧续算及输出 16 位 PNG 或线性 EXR。已调过场景的本机版本请另存，在 Blender 内自行渲染。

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

如需同时看实景与两稿，给已配准的一项再加 `"draft":"earlier/L10.png"` 和 `"revision":"说明两稿的具体变化"`。在 `draft`、`after` 两幅图旁保留渲染脚本导出的同名 JSON。程序核对两幅图的尺寸、机位名、视点、目标点、焦距和画幅比例。旧记录没有移轴、片门或横滚字段时，请先对比相机本身，并目视检查静止轮廓。两稿可以有不同的日照、季节和采样设置，须在说明中标明，不能将差异全部解释为几何修正。页面里的“两稿”菜单可以改为实景和旧稿，或直接切换到两次渲染。双击查看笔画或构件，拖动同步平移，分隔线可独立滑动。

[仙林定位插件](edit/README.md)按建筑名、底图编号或镜头检索。生成配套索引时同时放入 `Places.csv` 与 `Views.csv`，再生成完整版图册即可查看同一批库和机位。插件为可选单文件组件，使用者从本仓库安装。

### 仙林 01 的分区相册

[相册清单](album.csv)按浏览顺序列出 85 个画面，包括不同天气的复拍。其中有[淮安楼门廊](humanities/records/README.md)和[思善堂](teaching/lantern/README.md)修订后的四幅补拍。未制作补拍时用 `--partial` 并省略对应实景链接。主图、缩略图和实景分别保存，源图不受缩略图压缩影响。以下例子用完整工程的六个试拍结果中的两张演示小规模验收。目标目录中应已有上文的便携场景与 `NOTICE.txt`。在完整图册中，先放好要链接的全景、沙盘、图纸和说明，再生成索引。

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

- `Gallery` 中的文件名按清单的 `key` 列填写，需有同名的 PNG 和相机 JSON。`Inscription_cool` 是冬季阴天的 `Inscription`，`L10_diffuse` 是常规光的 `L10`。去掉 `--partial` 会要求完整的 85 对文件。程序核对机位名、尺寸和方向，并创建 WebP 略图。生成器不会覆盖先前图册或已变化的略图。
- 这个预设用独立正片。也可在自定义清单中加入 `"companion":true` 和 `"film":"Xianlin.mp4"`。生成图册时应指定 `--cut`，正片稍后与网页放在一起，或在网页内选择文件。定位依赖同一版剪辑表，短片不能代替原片。可选的 `Guide.html`、`Sun.html` 和 `Stone.html` 分别对应清单里的 `guide`、`solar` 和 `stone`。
- 仅在私有交付树中使用 `--study`，并先放入与清单 `study` 列一一对应的 48 组 `Study.html`。每组从 1 开始，支持 `Study.html#5` 直接定位。第 31 至 33 组见[公教楼](teaching/README.md)，34 至 36 组见[敬文中心](east/README.md)，37 至 40 组见[星云楼与会议中心](east/museum/README.md)。41 和 42 为档案馆，43 和 44 为思善堂。第 34 组需将校方全景 xl-3 正面第三级的第 2 至 4 行、每行第 2 至 4 列按 512 像素格距拼合，再在整幅立方体面坐标取框。只取第 3 至 4 行会缺失 72 个像素高的顶部。自定义清单在每张图上指定 `album` 与 `observation` 即可。图册检查引用是否越界，实际配对和题字还需目视复核。
- 对照页生成器提供 `--max-edge 1920`，只为页面内嵌的展示图缩放并移除相机元数据。有些航拍 JPEG 实际是多图 MPO。此类文件必须指定该选项，程序仅读取首张主图用于展示，副图不会打包。原始尺寸和实景配准数据仍以本地资料为准。保持图册、展示副本、原资料各自的许可与署名。

### 独立阅读版地图

只想在本机查看地图、搜索建筑、量地形剖面与看相册，可单独构建一个 HTML。下面使用经过公开流程 `--through render` 输出并已检查过的两张试图。替换为其他机位时检查文件名、授权和内容。

```bash
page="$work/standalone"
mkdir -p "$page/Gallery"
cp -n "$x/survey/NOTICE.txt" "$page/NOTICE.txt"
for key in Axis du_studyline
do
  cp -n "$out/render/day/$key".{png,json} "$page/Gallery/"
done
"$p" -I "$x/album.py" "$page" "$work/map-only.json" --partial
"$p" -I "$x/atlas.py" "$out/inputs/map/vectors.json" "$out/buildings/library/library.json" \
  "$out/buildings/groups.json" "$out/landscape/grid" "$work/map-only.json" "$page" --single
```

打开 `$page/index.html`，复制单文件即可在其他机器阅读。脚本重新编码所选渲染图和缩略图，仅在这个 HTML 中使用，不影响原图。该模式拒绝实景对照、视频、沙盘和其他外接页面。仅凭格式检查无法判断有无私有题字或照片，发布前应独立使用公开总装并逐张核准。

从实渲图点“在地图看机位”，橙点为相机，朝向由相机与构图参考点的水平投影计算。部分镜头把参考点固定在视线前方 100 米，室内也可能投到墙外。虚线只指方向，不能用来测目标距离、可达范围或通视性。Z 为相机相对校区基准的高程，地表估值另显。机位编号是 PNG 文件名去掉后缀，点击编号可留下页内链接，例如 `index.html#camera-L10`。每个机位须有独立编号，同一机位的两种光照也分开编号。

私下查阅整校题字时可用另一目录放带字的 85 对文件，附原版内部 `NOTICE.txt`。第一条命令去掉 `--partial`，第二条用 `--single --internal`。此选项给独立阅读版添加题字说明和内部使用提示，仍不内嵌对照照片。

### 按北京时间比较日照

[三季日照](film/daylight/README.md)在南门、二源广场、藜照湖岸和体育馆对照太阳方位与投影。完成 `prepare` 即可预计算。将新生成的 `Sun.html` 放入完整图册目录后运行 `album.py`，入口会自动添加。也能用 `campus/render.py --sun-time 2026-12-22T15:30` 在 Blender 中单独试拍。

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

要在整校 Cycles 中重拍淳朴亭，可用同一站的眼位和开场视角。保留全部原树。下例先沿本地格网平移 (1.391, −0.066, 5.595) 米，再给 37 米内支持近景原型的树阵换用细叶模型。只改变内存中的相机和树叶，基础相机继续保留在原场景。

```bash
"$b" -I "$x/campus/render.py" "$scene" "$work/crown" Chunpu \
  --station --tree-radius 37 --ev .42 --frame 578 -w 1896 -s 18
```

`--station` 只接受 `stops.json` 中带位移的具名横幅机位。按长边视场角反算焦距并保持首次打开全景的观察方向。不要用这张图替换历史相机的同机位对照。


## 立体沙盘与 A2 图纸

二者均从通过 `tour.sh prepare` 的同一整校场景生成，不依赖成片。沿用上文的 `out`、`movie`、`work` 和 `dest`。生成过程使用新的输出目录。请核对所用场景版本和署名，含专用题字的浏览文件仍应留在私有空间。

### 浏览器沙盘

```bash
mini="$x/film/miniature"
glb="$work/Campus.glb"
"$p" -I "$mini/glb.py" "$movie" "$glb" --frame 580
"$b" -I "$mini/readback.py" "$glb" "$work/readback.json"
"$p" -I "$mini/trails.py" "$glb" "$out" "$work/walk.gz"
"$p" -I "$mini/guide/paths.py" "$out" "$work/walk.gz" "$work/paths.json"
node "$mini/guide/verify.cjs" "$work/walk.gz" "$work/paths.json"
"$p" -I "$mini/guide/library.py" "$glb" "$work/walk.gz" \
  "$out/buildings/library/library.json" "$work/inside.json"
node "$mini/guide/circuit.cjs" "$work/inside.json"
"$p" -I "$mini/webpack.py" "$glb" "$out" "$dest/NOTICE.txt" "$dest/Campus.html" \
  --locations "$dest/Locations.json" --field "$work/walk.gz" --paths "$work/paths.json" \
  --inside "$work/inside.json"
```

如制作公开版，给第一条 Python 命令补上 `--require-public "$out"`，与上面一分钟试片使用相同的独立构建。传给 `webpack.py` 的说明文件也须另备无私有信息的一版，保留[数据署名](survey/NOTICE.txt)与 CC0 来源。组装时使用同一提交的整个 `miniature/` 目录。中间的 `node` 校验使用 Node.js 18 及以上版本的内置模块，浏览时无需 Node。

- 页面封装对这个专用 GLB 的紧密排列缓冲区做可逆预处理。位置用浮点数的原始位模式作差。索引用原字长做差，带符号差值映射到无符号数，再按字节位置重排和 gzip 压缩。顶点颜色不变。网页反向还原后在允许 Web Crypto 的环境中核对整份文件的 SHA-256，导出时保留 GLB 原字节。这一步没有增加量化误差。
- [几何选取](film/miniature/form.py)保留校区定位和建筑层次，多数建筑简化小附件与室内陈设。杜厦单独保留图书、家具、题壁等网格和实例，顶点色近似本体颜色，贴图请使用[杜厦交换包](library/interchange/README.md)。以原树种的边界、局部原点和变换生成简化树冠，疏化远山树木。南门、西门等题字单独保留笔画、孔洞与侧壁。
- GLB 采用 glTF 2.0，米制。Blender 的 (X, Y, Z) 映射至 (X, Z, −Y)。共用对象用节点复用，少量含剪切或反射的实例烘焙到世界空间。几何快照只取指定的一帧，水面、玻璃和立面用不透明顶点色 `COLOR_0` 近似。没有借用整校的贴图、透明度和动画，不能替代独立的 PBR 资产或碰撞体。
- 同目录的 `Campus.json` 保存尺寸、节点和颜色核对依据。回读检查清空的 Blender 场景中的分组边界、世界变换、实例数、每一面角的位置和颜色。组边界上限为 1.5 mm，包含远山的浮点误差。此处只验证格式和坐标转换。
- 在支持 WebGL 2 和 DecompressionStream 的浏览器中打开 `Campus.html`。直接双击文件即可，不需要服务。左键旋转、按 Shift 拖动平移，双击投向当前目标高度的平面。截图可打开白模、俯视和相对高程剖切。日期与真太阳时控制光源，季节植被不随之更改。讲解或传递模型时可在页面上导出内嵌的 GLB。
- 将 `"miniature":"Campus.html","locations":"Locations.json"` 写入图册配置，图册验证每个建筑组能跳转到有效的三维视点。用户可把沙盘单独保存。无 WebGL 2 的设备请使用图册或全景。

### 在建筑原位看题字

带题字的本地复核版支持 21 个近看位置。先按[立体字牌](inscription/README.md)完成 11 幅牌名的交换，公教二区的两块见[教学区做法](teaching/README.md#公教二区的两面字牌)。将同一装配导出的 `reliefs.json` 路径传给上面 `webpack.py` 的 `--reliefs` 选项。使用新的输出文件。公开版不能传此参数。

点「看题字」，用 ‹ › 依次看南门四石的单字、西门内外、杜厦、11 幅建筑牌名及理科楼的三组横竖题名。也可从下拉框的「近看校园题字」直接选取。先绕近景转动，检查笔画与背板关系。切到步行时，视点回到附近可站立的地面并抬头看题字。脚下位置来自沙盘的通行格网。题字自身的尺寸、方向、背板和笔画用相应的构件模型复核。

「近看题字」链接只在地图读到对应的 `ink-` 站位时显示。例子有 `Campus.html#ink-stone4`、`Campus.html#ink-teaching` 和 `Campus.html#ink-chemistry_west`。进入近景时按屏幕尺寸和面板位置留出字幅。转动相机或改为步行后由使用者取景，树木和雨篷可能进入视线。近景落点与步行落点各自记录为沙盘机位，可在[同一光照下批量复拍](edit/README.md#批量复拍)。

也可按[题字双视点](inscription/README.md#同一处题名从近景退到地面)生成 `Ink.html`。在生成图册前放到 `Campus.html` 旁。图册通过位置文件的摘要检查两者是否来自同一组站位。有关联的照片可同时选「近看题字」进入三维沙盘或「地面对照」打开从站位复拍的 Cycles 画面。

### 从沙盘走到地面

[室外视点表](film/miniature/outside.csv)列出 96 个起点。朝向从格网北顺时针计，俯视取正。每站都以当前版本的地面字段重新找落脚点。调整楼宇和树位后需要再看起始画面，防止相机贴墙或正对近树。竖屏从更远处看校名石。

先选地点，点“步行”。拖动或用方向键环视，WASD 或按住屏幕的方向按钮移动。平速 1.42 m/s，按住 Shift 为 3.26 m/s。切到其他地点后仍在室外。视点在地面上方 1.64 m。步行时关闭剖切，退出后可继续分层检查。只做室外时省略 `library.py`、`circuit.cjs` 及 `--inside`。若不需要规划器，省略 `guide/` 的所有命令以及 `--paths` 和 `--inside`。仅需俯瞰时可再省略 `trails.py` 及 `--field`。

[地面计算](film/miniature/trails.py)需 C++17、NumPy、栅格工具和可加载动态库的临时目录。先用一个有斜面、水面、低槛、薄墙和雨篷的小场景检查单位及判交，再从 GLB 实例重新投影地形和指定桥面。全图步长 0.4 m。碰撞检测覆盖整个网格单元，四周另留 0.195 m 余量，竖向检查离地 0.30 至 2.02 m。两相邻单元高差超过 0.262 m 时，两侧均弃用。

室外只保留与主轴连通的地面。体育馆东侧额外检查 34 级踏面、平台、三条梯道和两道中间扶手，用连续坡面平顺相机。对角移动不能直接穿过封闭的墙角。高度按厘米取整，压缩后逐点反算检查。更换 GLB 或总装后必须联动重算。室外网格每个平面坐标只有一个支承高度，桥下与地下暂未开放。小附件、绿篱、临时设施等与精细版存在差别。这个功能用于试镜，不能用于现场导航或判断无障碍通行。

点「规划漫步」选择起终点，或在图上指定落点。点「进杜厦」可经南阶和门厅到二层总服务台。从地图右上角选择杜厦楼层，在该层浅绿色可走区点取终点。也可以在列表选 17 个预设地点。拖动高程滑块时地图跟随经过的楼层，另一层的路段用虚线表示。点「开始步行」跟随路线。可调到 2、4、8 倍速度，手动移动可接管。遇到合适的构图时暂停，用「保存机位」将相机带回 [Blender](edit/README.md#在沙盘选角度回到-blender-出图)。各站路程按模拟路径计算。

选角度用「保存机位」，选路线用「保存路线」。前者可交给 `campus/render.py --scout` 按画幅和光向出图，或在 Blender 中新增静态相机。后者把米制地面采样和端点传到主场景，按当前帧率生成可编辑的漫步相机。详见[仙林定位插件和验证方法](edit/README.md)。

- [规划器](film/miniature/guide/routing.js)在浏览器本地使用加权 A*。优先人行道，窄道、车道与草地的代价较高。直线间距超过 460 米时用 3.2 米格网引导，碰撞检查仍在 0.4 米格网上执行。折线简化时重新检查近墙距离与台阶。此过程不保证严格最短路径。
- [回归测试](film/miniature/guide/verify.cjs)核对地面摘要、可达掩码与模拟行进中的高度，默认将 96 个地点各自连到顺序后移 7 位的地点。末尾可再加数字如 `11`，改换目标。每一组都覆盖全部地点，未穷举所有配对。改变地面分层或总装后须同步重算路径代价。
- [室内网格](film/miniature/guide/library.py)把同一份沙盘 GLB 转回杜厦局部坐标，按 0.10 米间隔记录相对支承高度，分辨率 1 毫米，最多五层。家具、护栏和梁参与净空检查。入口两侧重复检查南阶下方的铺地，选两份数据误差不超过 8 毫米的同一位置拼接。地图库和室内外数据通过摘要绑定。这些数值用于数值一致性检查，不代表测绘精度。
- [跨楼层测试](film/miniature/guide/circuit.cjs)从连接位置走到每个站，再走到顺序后移五位的站，并检查各站返回入口的路线。格间移动必须经过可相邻的支承面，不能在重叠楼板之间瞬移。室内视高沿踏步邻域插值，碰撞和保存路线仍读原始高度。此版仅开放杜厦的部分室内，家具位置、开门状态与通行方向为演绎。
- 玻璃按杜厦源材质的名称识别。写出时校验颜色索引，浏览时按索引拆分三角面，在近处只合成最靠近相机的一层玻璃。透过风斗看向广场、从连廊望向书桌时，后景直接取自三维场景。玻璃缺少多重折射与散射，磨砂条、题字和框料继续按实体显示。这个效果只用于网页预览。导入实时引擎时需从材质规则重建透明通道。
- [近树](film/miniature/grove.js)、[湖面](film/miniature/lake.js)和[天光](film/miniature/weather.js)只参与实时显示。按视距展开枝叶，局部日影使用叶片裁切。近湖时以 −1.95 米平面镜像相机并裁掉水下物体，异高水面简化为天空反光。停稳后近景用相机深度近似接触阴影，晨雾与傍晚灯光用于看轮廓和构图。GLB 下载内容不随这些开关改变。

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
