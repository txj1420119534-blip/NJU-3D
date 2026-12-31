# 仙林一日

在已有的仙林校区上重新布光、设机位和做声音。《仙林一日》全片 55 秒，15 镜，1,320 帧。默认横向 36 毫米片门、2048 × 858、每秒 24 帧。另有[18 秒的《光落仙林》](#光落仙林)、[90 秒的《雨过仙林》](#雨过仙林)、28 秒的《下课以后》、18 秒的《太阳雨》、8 秒的《最后一束光》和 15 秒的公开样片。影片在不同时间地点间切换，不能据此计算步行时间。

只检查材质受光时，可用[三个日光机位](../../finishes/README.md#三个日光机位)拍摄 16∶9 的南门、藜照湖畔及二源广场，逐机位复核晴天反光、阴天石材和季节草色。

## 从工程开始

如果手头有便携版的 `Scope.blend`、`Studio.blend` 或 `Light.blend`，先看下文的[本机出图](#本机出图)。要重建短片，在仓库根目录按[构建说明](../../BUILD.md#漫游与分段续算)先完成 `tour.sh prepare`，无需先渲染长片。保留完整的 `$movie` 目录，其中有 Blender 求值后的网格、贴图、光照缓存、相机和演员动作。首选用同一套代码生成整套工程。

```bash
fx=campuses/xianlin/film/scope
cut="$work/film-day"
export OMP_NUM_THREADS=4
bash "$fx/run.sh" prepare "$movie" "$cut"
bash "$fx/run.sh" stills  "$movie" "$cut" --width 1536 --samples 12
bash "$fx/run.sh" control "$movie" "$cut" --width 1536 --samples 12
bash "$fx/run.sh" album   "$movie" "$cut" "$cut/Review.html"
```

在本机浏览器打开 `Review.html`。先看清晨的逆光、杜厦入口的透光和荷花对焦。移动分界线检查静帧的投影位置。查看完整分镜时两次静帧命令都不指定帧号。只需检查某几帧时两边都加上相同的 `--frames 137 531 871 1047`。每次生成静帧均使用新目录。为同一剪辑另拍高采样照片可直接运行下节的 `stills.py`。

点「细看」或按 Z 打开局部。用滚轮或双指缩放，拖动画面检查字沿、窗格和水面。按 1 看原像素，按 0 适应屏幕。空格在两次渲染之间切换，保持同一观察位置。左右键换镜头，Esc 退出。放映时点下方缩略图可转到该镜头的起点。带影片打包时，请将 `publish/release.json` 与 MP4 放在一起，便于检查等长影片是否串版。

- `prepare` 只写新建的剪辑目录。它从 [sequence.json](sequence.json) 或指定的镜头表生成相机与每帧变换，扫查视线、相机净空、运动区间，另外写入高细节网格和原创立体声。各帧使用源时间线的动作时刻，保留时钟、喷泉、列车和行人间的对应关系。相机净空只能检出采样射线碰到的障碍。
- 如果旧漫游缺少短片渲染器，或编译配方、读取网格的 C++ 代码发生变化，`prepare` 会在剪辑目录中重新编译。新花瓣带有运动类型和独立纹理坐标，早期读取器会报 `Missing macro UVs`。保留旧漫游，用新版代码准备一个新的剪辑目录即可。原编译器下载过的头文件包可以离线复用，或通过 `EMBREE_HEADERS_DEB` 给出本地路径。仍会检查包的 SHA-256。需要匹配的 Debian 13 amd64 Embree 4 运行库，或已安装的 Embree 4 开发头文件。更换 CPU 指令集后重新编译。
- 公开项目用未启用题字输入的独立底图构建。题名石、匾额和标志的形态会与带题字的本地研究版不同。生成物和实景参考按[总装约定](../../BUILD.md#题字与内部复核)分别保管。影片内嵌了[地图与地形署名](../../survey/NOTICE.txt)，转发时保留来源与使用限制。

## 渲染、续算和输出

```bash
# 先拍第 0 镜。检查薄雾、列车位置和节奏，保留缓存继续。
bash "$fx/run.sh" render "$movie" "$cut" --select 0
bash "$fx/run.sh" render "$movie" "$cut"
bash "$fx/run.sh" publish "$movie" "$cut"
bash "$fx/run.sh" album "$movie" "$cut" "$cut/Xianlin.html" --film "$cut/publish/Scope.mp4"

# 直接出 4096 宽的 16 位 RGB 近景，另用新目录
.venv/bin/python -I "$fx/stills.py" "$movie" "$cut/edit" "$cut/Large" \
  --engine "$movie/compiler/bin/print" --geometry "$cut/close.xl" \
  --width 4096 --samples 28 --frames 137 531 871 1047
```

旧漫游自动补编时，上例的打印程序换成 `$cut/compiler/print`。独立图沿用该时刻的镜头和光圈，不读前一帧，不做运镜模糊。漫游对照图用原渲染器和旧照明重新计算。两边用相同的传感器位姿、视野、动画采样时刻、人物姿势、像素尺寸与采样数。光圈、焦点、材质、光线、荷花细分和输出处理可变。相册验证输入、相机和姿势的摘要后才接受一对图。网页使用 JPEG 阅读副本。

默认影片每像素采样 4 次。金字、竖梃和荷花提高至 8 次，镜头第一帧至少 12 次。每段单独起算。中断后用完全相同的设置重跑 `render`，已有片段逐个核对哈希，未完片段从该段起点重新拍。只有不加 `--select` 的完整命令才会合并全片。切换剪辑、修改输入或采样设置时换新目录。留出数 GiB 可用存储，CPU 渲染完整短片要按小时安排。剪辑工作区可与原漫游共用输入，避免另存整份贴图。

| 位置 | 用途 |
| --- | --- |
| `edit/bounds.json`、`edit/rays.csv` | 每镜与逐帧的净空和视线检查 |
| `track/music.flac` | 48 kHz、24 位立体声。钢琴、拨弦、弓弦、列车、脚步、翻页和湖岸声由代码合成 |
| `publish/Scope-10.mp4` | 10 位 H.264，保留原始画面数据包。需要支持 High 10 的播放器 |
| `publish/Scope.mp4` | 8 位 H.264，误差扩散量化，浏览器与手机优先用这一份 |
| `publish/Xianlin.srt`、`Xianlin.vtt` | 可选中文镜头名。两份视频另有内嵌章节，不烧字 |
| `publish/release.json`、`screen/` | 帧数、时间戳、音画包哈希、转码记录、曝光与跳变筛查及联系表。需要结合画面复核 |

负片在内存中以线性光计算，经 AgX 显示变换和镜头调色后输出全范围 RGB48，再转为有限范围 BT.709。成片是 SDR。10 位文件还经过 4:2:0 采样和有损编码。要深入调色，建议另出原生 Cycles 的线性 EXR。

### 密集的窗格与翼片

从湖对岸拍杜厦时，弧形幕墙的一列金属翼片可能比一个像素还窄。可以在 Scope 的 `stills` 或 `render` 命令末尾加 `--optical`。先试[三个日光机位](../../finishes/README.md#三个日光机位)。影片可同时使用 `--adaptive`。沿用旧漫游工程时，用新目录重新执行 `prepare`，让它单独编译摄影程序。

- [传感器](sensor.hpp)按每条光线在像素内的落点，将线性亮度分配到相邻的 3 × 3 格。采用二次 B 样条，先按发出光线的像素采样数归一，再校正接收权重。图像边缘不会因缺少邻格而变暗。分三批处理交错的行，保持多线程求和顺序固定。
- 这个过程发生在降噪、色调映射和胶片颗粒之前。高频反差会下降。先看原尺寸，再检查播放版，缩放预览本身也能产生波纹。若要保留刻痕的最大锐度，可提高分辨率或关闭此项。
- 不传参数沿用原取样方式。续算时不能改变滤镜，静帧材质对照的两边必须使用相同设置。此项只作用于 Scope 摄影程序，Blender 出图沿用各自的重建滤镜。

### 留一套线性底片

[stills.py](stills.py) 的 `--linear` 会同时保存同一次曝光的两种结果。用新版的 `print` 或 `silver`，无需更换镜头表或重建校区。两种文件使用相同的光线样本。建议先用三张图检查室内、日落和夜景。

```bash
# 如果漫游的编译器早于此功能，换成相应剪辑目录下新编的 print
engine="$movie/compiler/bin/print"
.venv/bin/python -I "$fx/stills.py" "$movie" "$cut/edit" "$cut/Negative" \
  --engine "$engine" --geometry "$cut/close.xl" --width 2048 --samples 24 \
  --frames 530 1050 1152 --linear
.venv/bin/python -I "$fx/stock.py" "$engine" "$cut/LUT"
.venv/bin/python -I "$fx/timing.py" "$movie/resources/look.xl" \
  "$cut/LUT" "$cut/Color.html" "$cut/Negative"
```

- EXR 为 ZIP16 无损压缩的半精度 RGB，Linear Rec.709。包含镜头曝光、薄雾、渐晕、辉光和接触阴影，保留超过 1 的高光。开启 `silver` 时也已降噪。半精度量化在写文件前做，FFmpeg 解码后核对全部通道。只允许对独立静帧使用此选项。
- PNG 为 16 位显示副本。先经 Blender AgX、Medium High Contrast、sRGB，再施加电影配色、局部重建和颗粒。将 EXR 作为线性素材调曝光和白平衡。将已调色的 PNG 直接作为效果参照。
- [stock.py](stock.py) 调用摄影渲染器的同一个配色函数，生成 `Day.cube` 和 `Night.cube` 两个 65³ 的 LUT。**输入为经过上述 AgX 变换的全范围 sRGB**。若直接套用在线性 EXR 上，亮部会丢失。在两表之间按 `clamp(day - 2, 0, 1)` 混合，主要改变高光颜色。LUT 不包含镜头效应、AgX、锐化或颗粒。运动视频和成片 PNG 已有配色，不要叠加第二遍。
- [调色室](timing.py) 可追加其他 `--linear` 目录，使用同一份 `look.xl`，每页最多 16 帧、合计 2,400 万像素。大图会占用浏览器内存。建议先用 2048 × 858，在支持 WebGL 2 的浏览器打开 HTML，选择剧照，调曝光，点击“对照”。按“存参数”导出 JSON，重新打开本页后按“读参数”继续调整。页面根据底片和两个 LUT 的摘要匹配镜头。图像只在本机处理。
- 调色室以半精度纹理做三线性插值，可导出 16 位 sRGB PNG。不支持 Compression Streams 的浏览器回退到 8 位。直方图按屏幕 8 位亮度估计。导出只包含当前调色后的全画幅。页面不加入锐化和颗粒，和最终影片的像素会有差别。

### 保存每镜的定色

在上面的调色页里逐张选定曝光、冷暖和饱和度，用「存参数」将每张照片对应的 JSON 放进同一个目录，保留原文件名。给 `timing.py` 增加 `--trims`，可以把这组调整放进新的独立页面。底片、显示变换、两张配色表和镜号需要全部对应。例如上述三张照片可这样打包。

```bash
.venv/bin/python -I "$fx/timing.py" "$movie/resources/look.xl" \
  "$cut/LUT" "$cut/Selected.html" "$cut/Negative" --trims "$cut/Trims"
```

首次打开时显示「定色」。点「影片」查看默认配色，点「定色」回到每张照片的调整。页面只用这些已核验的数值。对照分界线左侧仍是未经手动调整的 AgX 结果。照片之间独立切换，导出文件时打开对照也能得到完整画面。

### 检查播放版的转码损失

```bash
.venv/bin/python -I "$fx/fidelity.py" "$cut/edit/cut.json" "$cut/publish" "$cut/fidelity.json"
```

脚本核对剪辑表、两份成片和 `release.json` 中的摘要，在 BT.709 有限范围下将播放版解码后的样值映射到 10 位，与 10 位成片逐帧比较。报告按镜头列出亮度 SSIM、PSNR 和最差帧号，从 1 开始计数。先看这些帧的树叶、栏杆、笔画和天空渐变，再决定是否调高编码质量。PSNR 以 10 位全码值 1023 为峰值。当 FFmpeg 把均方误差舍入成零时该项留空。这些数值只衡量压制损失，场景和实景仍需分别目检。

### 可选的高采样照片

CPU 静帧可以使用 Blender Python 包里的 Open Image Denoise 2。脚本只在指定的新目录准备 2.3.3 版头文件，核对 SHA-256 后链接已有的运行库。离线时把 `OIDN_HEADERS` 指到含有原版 `oidn.h` 与 `config.h.in` 的目录。其他 Python 路径可以指定 `OIDN_LIB`，该目录下应有 `libOpenImageDenoise.so.2` 和对应的 CPU 设备库。

```bash
bash "$fx/silver.sh" "$movie" "$cut/filter"
.venv/bin/python -I "$fx/stills.py" "$movie" "$cut/edit" "$cut/Prints" \
  --engine "$cut/filter/silver" --geometry "$cut/close.xl" \
  --width 4096 --samples 24 --frames 136 206 280 530 870 1050 1152
```

这一步在光晕和显示变换前处理线性亮度。混合权重受景深、深度边缘和采样方差控制，重点平滑焦外高光与暗部。玻璃后面的物体经常与第一次相交的表面相距很远，所以没有用第一层法线引导。放大检查细窗格、草叶和笔画，保留有颗粒的原版用于比较。影片依然按运动对齐连续帧，逐帧独立降噪可能带来闪烁，`silver` 拒绝时间累积模式。

把照片加入同机位对照页。可多次指定 `--prints`，每个帧号只能出现一次。只有高分辨率照片覆盖的镜头会在「细看」中多出一档。相册核对原始场景、剪辑、演员姿势、焦距、焦点和光照等参数。高分辨率照片只用于看细节，滑块两侧始终采用相同尺寸和采样数的基础剧照。离线页包含 JPEG 副本，调色、存档请保留 16 位 PNG。

```bash
bash "$fx/run.sh" album "$movie" "$cut" "$cut/Detail.html" --prints "$cut/Prints"
```

加上 `--film "$cut/publish/Scope.mp4"` 后，放映页也能独立播放。先浏览剧照，点击「播放短片」后再把页面里的分段数据拼成原始播放文件。点击下方镜头可定位，按「字幕」开关中文地名。字幕默认关闭。影片由浏览器在本机读取，页面无外部字体、媒体或脚本依赖。

用 15 秒、6 镜的样片复核过相册。浏览器首次播放时拼合了 45 段，重新计算 SHA-256 与输入 MP4 一致，六条字幕与 VTT 的时间和内容逐条相符。检查了首镜播放和跳转至末镜，以及 320 像素窄屏下的字幕位置。测试使用离线 Chromium 的本地响应，未验证移动设备硬解或各浏览器的本地文件策略。

### 金大路近摄与补拍

金大路的第 136 帧能同时看到轮圈、车座、树干和路边草。需要这一层时，在新剪辑的 `prepare` 前设 `SCOPE_STREET=1`。[commute.py](commute.py) 保留原车架控制点、漆色和停车位。它按原来的轮心和半径重建轮组、挡泥板和座面。[verge.py](verge.py) 将两处车位之间的草叶根部投到原有草坪三角面，避开铺砖区。[street.hpp](street.hpp) 处理树干涂白的剥蚀、砖面起伏和车漆反光。这一步仅改变派生的摄影网格和着色。便携 Blender 场景仍然链接原有街景。

```bash
road="$work/film-road"
SCOPE_STREET=1 bash "$fx/run.sh" prepare "$movie" "$road"
bash "$fx/run.sh" stills "$movie" "$road" --width 1536 --samples 12 --frames 136
bash "$fx/run.sh" album "$movie" "$cut" "$cut/Pickup.html" --pickup "$road/stills"
# 全片采用新版街景，给第 2 镜也加倍采样
bash "$fx/run.sh" render "$movie" "$road" --double Stroke Steel Canal Morning
```

这里的 `$cut` 是原先按 1536 宽、12 次采样做完两套静帧的《仙林一日》。相册的 `--pickup` 允许只换其中若干张新版剧照，旧版对照不动。相机、剪辑、姿势、分辨率和采样必须匹配。放大的 `--prints` 要和对应剧照使用同一版几何。两种命令都能追加多组目录，各组的帧号不能重复。影片续算仍要求整套输入不变。

### 书库和松风水月榭

两处特写可分别启用，也能与街景和荷花水珠同时拍摄。下面的第 610 帧适合检查压金反光，第 774 帧看松枝投到粉墙上的影子。换一组开关时请新建剪辑目录。将四层一起启用会让它们在别的机位也参与遮挡和反射，和只补拍局部的版本可能有细小差异。

```bash
close="$work/film-close"
SCOPE_STREET=1 SCOPE_GARDEN=1 SCOPE_BOOKS=1 SCOPE_DEW=1 \
  bash "$fx/run.sh" prepare "$movie" "$close"
bash "$fx/run.sh" stills "$movie" "$close" --width 1536 --samples 12 --frames 136 610 774 870
bash "$fx/run.sh" render "$movie" "$close" --double Stroke Steel Canal Morning Shelves Song
```

- `SCOPE_BOOKS=1` 只替换杜厦图书馆近处的 108 册书。[书脊和封面](bindery.py)保留原来各册的位置和宽度，按弧长分配纹理，书页与封皮分开着色。[布纹、压金和旧标签](linen.hpp)随视角及像素足迹变化。绛红、紫红和青绿色成组出现的配色可参考[校方影片](https://www.nju.edu.cn/info/3401/486971.htm)约 3 分 05 秒处。图案是装帧示意，不推测书名或馆藏顺序。
- `SCOPE_GARDEN=1` 在[原有的两处根位](topiary.py)长出各 41,040 枚松针。弯曲量随高度变化，树脚固定，墙边其他植株和地面保持原位。[榭内外的涂层](lacquer.hpp)分别表现门窗漆面反射、玻璃起伏、灰瓦和墙根水迹。风速、松枝形状和材料磨损程度是画面设计。
- 这些近景层保存在 `close.xl` 和摄影渲染器里。它们不改写 Blender 原件。每层默认关闭，便于复核早期版本。

### 《最后一束光》

在藜照湖南岸沿 1.72 米的短轨道移动。8 秒内日光从建筑左缘退到屋顶后面，幕墙和水面先后变蓝。[镜头表](sunset.json)把光线变化压缩到 192 帧。太阳方位和时间由摄影设计控制。日照时刻不能用于校址分析。

```bash
sunset="$work/film-sunset"
SCOPE_CANOPY=1 bash "$fx/run.sh" prepare "$movie" "$sunset" "$fx/sunset.json"
bash "$fx/run.sh" stills "$movie" "$sunset" --width 1536 --samples 12 --frames 1 47 96 192
bash "$fx/run.sh" render "$movie" "$sunset" --width 4096 --height 1716 --chunk 192 --spp 8
bash "$fx/run.sh" publish "$movie" "$sunset"
```

- [laurel.py](laurel.py) 以南岸第一株香樟的枝条为起点，把临湖一侧的大叶片改成三叶交错的细梢。每片有短叶柄、弯曲中脉和渐尖的叶缘。近景加密范围固定，保留树的摆动相位。其他 239 处共享该香樟原型的实例仍然用原网格。
- 重新出图时检查第 1 帧的透光、第 47 帧的逆光叶缘、第 96 帧的湖面高光和第 192 帧的暗部。想先看运镜，在另一套新建的剪辑目录中将最后的渲染改为 `--width 512 --height 214 --chunk 192 --spp 3`。
- 保持整镜一段可让运动历史连续。如果需要更频繁地续拍，先把 `--chunk` 调小。分段重算沿用前面八帧，在暗部和焦外轮廓处可能有细小差异。

## 在同一机位试材质

[仙林材质工作台](../../finishes/README.md#给摄影镜头换材质)给出一组开关材质、保持镜头和光照不变的命令。先用曲面样板看掠射高光，再看完整场景的石墙、书脊、鹤羽、荷叶与幕墙。默认保留原有画面。选择新版时，静帧和影片都需要指定同一份 `--materials` 缓存。

## 光落仙林

[18 秒的五镜剪辑](glint.json)从雨中南门开始。金色依次出现在积水、书脊、鹤羽和荷叶上，最后用八秒钟让眼睛从一朵荷花回到整座图书馆。可单独听[三拍的键音和笛声](music.py)，开头的雨声在书库里收住，最后一句留给水面。

| 帧号 | 位置 | 画面检查 |
| --- | --- | --- |
| 1–60 | 南门 | 靠近积水，建筑顶线留在画内。带题字的工作版需检查四块石刻和水中的倒影。公开构建保留空白石面。 |
| 61–120 | 杜厦图书馆书库 | 镜头从 65.1 毫米变到 68.7 毫米，焦点从 3.979 米拉到 5.741 米。先看左侧绛红布面，再看中段标签与压金。 |
| 121–180 | 香雪海园东亭 | 用 52 毫米左右的镜头带上水巷。光从铜鹤的颈部扫到叠羽，背后的屋脊应该留在焦外。 |
| 181–240 | 藜照湖 | 从 1.482 米跟到 1.435 米，光圈约 f/3.86。相机向右走，花冠移向左侧，让出水面反光。 |
| 241–432 | 图书馆临湖面 | 承接《最后一束光》的动画时刻、机位与太阳轨迹。先看香樟轮廓，再看玻璃渐暗与灯光出现。 |

```bash
gold="$work/film-glint"
SCOPE_BOOKS=1 SCOPE_CRANE=1 SCOPE_DEW=1 SCOPE_CANOPY=1 \
  bash "$fx/run.sh" prepare "$movie" "$gold" "$fx/glint.json"
bash "$fx/run.sh" stills  "$movie" "$gold" --width 1536 --samples 12 --frames 18 82 149 212 331
bash "$fx/run.sh" control "$movie" "$gold" --width 1536 --samples 12 --frames 18 82 149 212 331
bash "$fx/run.sh" render "$movie" "$gold" --width 4096 --height 1716 --chunk 192 \
  --spp 8 --shot-spp Canal=12 --crf 14
bash "$fx/run.sh" publish "$movie" "$gold"
bash "$fx/run.sh" album "$movie" "$gold" "$gold/Glint.html" --film "$gold/publish/Scope.mp4"
```

- 4K 渲染耗时长。可在另一套剪辑目录里先试 `--width 768 --height 322 --spp 4 --shot-spp Canal=6`。按镜续拍选 `--chunk 192 --select 0 1`，复用时保留此前的全部画质参数。合片时去掉 `--select`。
- `--shot-spp` 按镜头名给出采样次数，范围 1 到 256。单镜即使分块也沿用相同设置。与 `--double` 指向同一镜会报错。电影渲染器在切口首帧至少采样 12 次。对比近景时，另按[高采样照片](#可选的高采样照片)复查第 82、149、212 帧。
- 焦点按物体在光轴方向的距离估算。复核转焦时可用[弥散斑半径](iris.hpp)判断哪个深度范围处于清晰区。镜面或水面反光的虚像宜直接检查成片。
- 上面的方法在一份场景里装配四个近景层。开发版按镜头分别加载对应的近景层，片尾直接沿用第一版 4K 暮色镜头。二者的光照遮挡和反射细节可能略有差别。

## 先做短样片

[观看 15 秒公开样片和六组静帧对照](../../../../docs/evidence/xianlin-cinema-01/README.md)。若想对照同一帧，先保留原漫游的相机、动画和场景缓存。

```bash
brief="$work/film-brief"
bash "$fx/run.sh" prepare "$movie" "$brief" "$fx/brief.json"
bash "$fx/run.sh" render "$movie" "$brief" --width 1536 --height 644 --spp 2 --crf 16
bash "$fx/run.sh" publish "$movie" "$brief"
```

镜头源由 `from` 和 `first` 共同指定，源帧与成片帧均从 1 起。每个片段须处于同一个源镜头内。镜头名唯一。相机可沿用原轨迹或设置局部滑轨，`track` 以相机中线的右、前、上为轴，单位米。`pan`、`tilt` 用度，`lens` 用毫米，`focus` 用米，`stop` 用光圈值。朝向、焦距和焦点可填首末值数组。更改镜头表时重新做净空和构图检查。同步维护 [album.py](album.py) 的中文镜头名及 [music.py](music.py) 的音效提示。

### 同机位动态对照

想看运镜中玻璃高光、拉焦和树影的变化，在发布样片后运行以下命令。需要带 `drawtext` 的 FFmpeg 与中文字体，测试使用 Noto Sans CJK SC。

```bash
pair="$work/split"
.venv/bin/python -I "$fx/split.py" "$movie" "$brief" "$pair" --prepare-only
.venv/bin/python -I "$fx/split.py" "$movie" "$brief" "$pair" --threads 2
```

第一行 Python 命令逐帧核对相机、演员变换、输入摘要和分镜采样数，写入对照时间线。第二行包含相同检查，然后用原漫游的渲染器、几何和光照重新拍摄。若已有部分对照片段，可用相同参数续算。保留原场景与剪辑目录，途中不要重建或替换缓存。

打开 `Compare.mp4`。上方为漫游版，下方为电影版，两幅全宽画面同步播放。保留播放版音轨和章节，叠放时有一次视频重编码。用 `check.json` 追溯图像源和时间线。两种渲染之间有景深、几何、材质和照明等多处变化，单看影片无法归因于某一个参数。

## 下课以后

[第二组分镜](after.json)沿用原场景和动画时钟，为公教楼、思善堂、敬文剧场、方肇周体育馆、香雪海园和生活区重设镜头。全片 15 镜、672 帧。黑板前的焦点从后排桌面移向讲台。走过体育馆的红色竖片后，回头从树下看墙面的颜色如何改变。香舟的方窗先对焦窗框，再看清约 46 米外的水榭。蓝调时分回到诚园，结尾在同一组列车的连续动作中从站台切到高架外侧。配乐从 B 小调进入，以钢琴和拨弦回应主片。

```bash
after="$work/film-after"
SCOPE_CRANE=1 bash "$fx/run.sh" prepare "$movie" "$after" "$fx/after.json"
bash "$fx/run.sh" control "$movie" "$after" --width 1536 --samples 12
bash "$fx/run.sh" stills "$movie" "$after" --width 1536 --samples 12
bash "$fx/run.sh" render "$movie" "$after" --width 2048 --height 858 --spp 4 --double Crane Window --crf 14
bash "$fx/run.sh" publish "$movie" "$after"
bash "$fx/run.sh" album "$movie" "$after" "$after/After.html" --film "$after/publish/Scope.mp4"
```

第 363 至 405 帧拍香雪海园东亭。开启 `SCOPE_CRANE` 后，[铜鹤近景](../../garden/README.md#东亭的铜鹤)通过六个安装点对齐原有亭尖。只替换后缀中可分离的座与鹤。其余屋面、物体变换和演员数据保持不变。[铜色](bronze.hpp)随锤痕尺度、铜锈和照明变化，高光比匾额金箔更宽。初次复核建议取 363、384、405 三帧。省略此开关可看较早的远景模型。

`series` 在镜头表第一行指定片名，`cover` 指定相册打开时先看的镜头。采用自定义 `camera` 的镜头只从原片取动作时刻，地点取决于新坐标。各片的生成文件使用相同的默认文件名，存放在独立目录中。交付时可将本片的播放版和字幕另存为 `After.mp4` 和 `After.srt`。

## 太阳雨

[雨景分镜](rain.json)共 18 秒、432 帧。站台、南门、金大路和香雪海园模仿突然下起的小雨。后半段转到藜照湖，从俯拍荷叶间的水纹降到水面，再抬头看杜厦图书馆。相邻镜头的太阳角度、云量和曝光有意改变。光照反映镜头设计，无法反推拍摄日期或气象记录。

```bash
wet="$work/film-rain"
SCOPE_STREET=1 SCOPE_DEW=1 bash "$fx/run.sh" prepare "$movie" "$wet" "$fx/rain.json"
bash "$fx/run.sh" stills "$movie" "$wet" --width 1536 --samples 12
bash "$fx/run.sh" control "$movie" "$wet" --width 1536 --samples 12
bash "$fx/run.sh" render "$movie" "$wet" --width 2048 --height 858 --spp 4 --crf 14
bash "$fx/run.sh" publish "$movie" "$wet"
bash "$fx/run.sh" album "$movie" "$wet" "$wet/Rain.html" --film "$wet/publish/Scope.mp4"
```

另拍荷花特写可保留第一组分镜，只在新目录的 `prepare` 步骤指定 `SCOPE_DEW=1`，然后取第 870 帧。叶面水珠和空中降雨是两个可分别控制的选项。

- 在镜头表中写入 `"rain": true` 会同时启用湿地面，适合焦距 16 到 120 毫米的室外镜头。[雨丝与水纹](rain.hpp)共用米制三维轨迹，竖向落速 5.18 米每秒，叠加侧风。根据雨滴所在的空间位置、景深、快门、光照和遮挡，在调色前累积亮度。水面与路面的法线随落点和时刻变化。顶棚遮挡会减弱地面反光。
- 雨丝只算近处 20 米。远处靠湿空气的消光和色温体现雨幕。水纹在局部水平面传播，不模拟积水深度、分流、排水或撞击后的二次飞沫。
- [荷塘近景](shore.hpp)按实际水面和叶梗位置投射太阳及反射方向的短程遮挡射线。水下折射使用 1.333 的折射率和近似浑浊度。接触处以 2.7 毫米为特征长度调整水面法线，效果从距相机 8 米处开始减弱，16 米外沿用远景。第 320 帧逆光下可以检查荷梗、水线和倒影能否接上。此处不抬高水体，也不移动植株。
- `SCOPE_DEW=1` 重新生成[荷花原型](pearls.py)，保留花根、叶柄与实例位置，按花瓣剩余宽度收拢两侧。水珠是有表面法线的闭合几何，附着在花瓣和叶片上，随原植株变形。[水珠着色](dew.hpp)用 1.333 的折射率跟踪入射、出射和至多一次内部反射，近距离读取下方的花瓣或叶片。焦散使用近似值，水珠不滚落、不聚并。
- 全部镜头都标记降雨时使用[单独的配乐和声景](shower.py)。玻璃敲击、钢琴、弦乐、列车和雨声均由程序合成。湖边近处的细响与相同的落点时钟对应，按镜头中段的收音位置估计传播时间和左右声道。收音模型不对每一片叶子做声学遮挡。
- 这些特效用于摄影渲染器。原生 Blender 工程可重用场景和摄影机，不能直接还原这套降雨、折射和降噪。重新准备漫游或短片时保持源工程只读，避免用早期渲染器误读新几何。

## 雨过仙林

[90 秒剪辑](feature.py)从列车进站开始。香舟窗框里的远景变清楚时先听见雨，再看南门题字的水中倒影。荷塘雨停之后留出完整的 8 秒，拍杜厦的灯光如何接过夕阳。列车掠过画面，镜头回到二源广场上空。天气、列车运行时刻和片中活动均为艺术设计。

四卷都用同一次校园构建。按上文依次准备全长的《仙林一日》《下课以后》《太阳雨》《最后一束光》。第一卷也可以用带近景的 `$close`。各卷都要完成 `publish`，留存 `edit/cut.json`、`publish/Scope-10.mp4` 和 `publish/release.json`。每卷至少 2048 像素宽，可以混用 2048 和 4096 的成片。按下列顺序传入四卷。

```bash
# 只验证本机 FFmpeg 和运动处理，几秒钟的测试信号，无需校园模型
.venv/bin/python -I "$fx/calibrate.py"

# 第一步也可在四卷渲染期间先做，试听后再合片
feature="$work/after-the-rain"
rolls=("$cut" "$after" "$wet" "$sunset")
.venv/bin/python -I "$fx/feature.py" prepare "$feature" "${rolls[@]}"
.venv/bin/python -I "$fx/feature.py" print   "$feature" "${rolls[@]}"
```

- `prepare` 按 31 镜生成 2,160 帧剪辑表。四个源文件的帧号、拍摄时刻和相机参数保留在表内。[配乐](overture.py)的三音动机在湖畔放慢重现。弓弦、钢琴、气鸣声和环境音重新合成，五个雨景依据实际取用的镜头时刻触发水滴声。可先听 `music.flac`。
- `print` 校验输入摘要、章节及音画时钟，将大尺寸镜头用 Spline36 缩至 2048 × 858。每一帧都有对应的三维渲染。[相邻帧校正](kinetic.py)在镜头内部作双向光流匹配，在遮挡、亮度跳变或颜色不一致处降低权重。每个像素的亮度最多改变 13 个 10 位码值，色度最多改变 8 个。雨丝、喷泉、末段列车和 8 秒长镜头保留原运动。
- 输入与输出均为 BT.709 有限范围，合片会重新编码。输出与各卷一样有 `publish/` 下的 10 位及播放版本、中文字幕和校验记录。播放版与 10 位合片的差异见 `metrics.json`。结合 `screen/` 中的实际画面，放大检查车轮、金色笔画和花瓣有没有重影。修改任一输入或制作参数时另选一个新目录。
- [小样校验](calibrate.py)实际交换两段影片的位置，检查分数秒寻帧、画面的顺序和 Y、Cb、Cr 三平面的漂移。此处裸视频管道两侧都需声明色彩参数。只标记输出时，某些 FFmpeg 版本会对本应保持的码值再次转换。

### 把完成的片段留在工作区

内存盘重启后会清空。长片可在第一次渲染前给 `SCOPE_RUSHES` 指定持久工作区内的独立目录。例如已准备好 `movie`、`fresh` 和下文的 `finish.xl`，可按下面的方法试第一段再继续。

```bash
mkdir -p private/xianlin
vault=$(mktemp -d private/xianlin/rainbreak-XXXXXX)
take=(bash "$fx/run.sh" render "$movie" "$fresh" --width 1280 --height 536
      --chunk 64 --spp 6 --adaptive --materials "$run/finish.xl")
SCOPE_RUSHES="$vault" "${take[@]}" --select 0
SCOPE_RUSHES="$vault" "${take[@]}"
```

每次续渲都用原目录与相同配置。将 `vault` 的实际路径和完整命令记在任务交接中。跨进程可重用已写出 MP4 与校验记录的片段，未完成的片段需要重算。几何、摄影数据、渲染程序、材质和采样等输入与 `plan.json` 不匹配时，改用新目录。不要在两个进程中同时写入同一片段。

这个选项只改变分段目录。仍须保存可复建的源工程，另行核验并归档 `publish/` 中的成片、字幕和母版。工作区外部备份仍有必要。不要把私有题字版、缓存或分段文件推到公开仓库。

### 直接重拍 31 镜

更换材质、镜头近景或布光时，可以直接从三维场景重新拍摄《雨过仙林》。这种方式只需四卷的摄影数据，无需先渲染四套 MP4。四卷均须先用同一版漫游的 `prepare` 建好，保留各自的 `edit/cut.json` 和 `edit/cut.xl`。源卷依次为《仙林一日》《下课以后》《太阳雨》《最后一束光》。

下面沿用[材质工作台](../../finishes/README.md#给摄影镜头换材质)的 `movie`、`run` 和同一次构建生成的 `finish.xl`。选择新的空路径。检查机位后再开始长时间渲染。

```bash
fresh="$run/rainbreak"
SCOPE_STREET=1 SCOPE_GARDEN=1 SCOPE_BOOKS=1 SCOPE_CRANE=1 SCOPE_CANOPY=1 SCOPE_DEW=1 \
  bash "$fx/run.sh" prepare "$movie" "$fresh" --feature "$cut" "$after" "$wet" "$sunset"

bash "$fx/run.sh" stills "$movie" "$fresh" --width 1280 --samples 8 --materials "$run/finish.xl"
bash "$fx/run.sh" render "$movie" "$fresh" --width 1280 --height 536 --chunk 192 \
  --spp 6 --adaptive --materials "$run/finish.xl"
bash "$fx/run.sh" publish "$movie" "$fresh"
```

原摄影机先走完全程再按出点裁切，避免把门厅那一镜的变焦压缩到较短时段。每次切镜都重置时间采样历史。人物、列车和雨滴仍按原场景时钟运动。脚本从漫游重新计算各镜相机，逐帧比对二进制摄影数据与人物变换，再检查合成后的路径。遇到不同版本的漫游或镜头表应重建对应源卷。

`track/cut.json` 保留四卷剪辑表，与 `track/music.flac` 成对使用。`edit/cut.json` 另带漫游与场景的来源摘要。重拍的静帧、动态片段和放映版都用后者。两份表的帧号和镜头顺序相同。用 [compare.py](../../finishes/compare.py) 的 `--screen` 合并 31 组同机位材质对照时，两轮静帧均指向同一份 `edit/`。原来从四套成片合成的流程仍可单独使用。

### 31 镜同机位对照

为四卷分别拍摄上文的 `control` 和 `stills`，使用相同尺寸和采样数。默认每镜取一帧。若自行指定 `--frames`，每卷要覆盖合片中实际使用的镜头并落在入出点之间。合片使用每段中间时刻最近的一组。四卷中有同名的镜头，脚本还会核对来源卷、剪辑摘要和裁切后的帧号。

```bash
.venv/bin/python -I "$fx/contacts.py" "$feature" "$feature/Proof.html" "${rolls[@]}"
.venv/bin/python -I "$fx/contacts.py" "$feature" "$feature/Show.html" "${rolls[@]}" --film
```

两种对照页都可使用前面的 `--pickup` 和 `--prints`。片中抽掉的停顿不会改变剧照的相机和演员采样时刻。网速或内存受限时，单独使用第一份页面和播放版 MP4 即可。整片页面将影片编码放进 HTML，体积明显更大。

## 本机出图

`Scope.blend`、`Xianlin.blend`、`libraries.json` 与 `Libraries/` 保持同级。打开 `Scope.blend`，在 `NJU · Xianlin / Scope` 的视频序列编辑器中查看全片、章节标记和嵌入音轨。每个编号场景可单独调灯、调焦点和合成，帧号沿用原漫游时间线。例如全片第 531 帧对应门厅镜头的源帧 4704。编辑时留存原件，用同级副本保存。

在剪辑第 531 帧看杜厦门厅题壁。该镜头通过 [practicals.py](practicals.py) 找到图书馆与灯光的两个集合实例。只将门厅场景中的面灯降至原功率的 9.4%，把灯带的自发光强度设为 0.08。保留原网格和灯具位置，通过物体上的材质槽覆盖灯带。晚景继续链接原来的资源。剪辑第 871 帧是湖边逆光荷花，场景里有一盏名为 `XL · Petal bounce` 的柔光灯，单独提亮花瓣，可以关闭比较。这些数值用于摄影，未做照度标定。

- 如果只有[便携漫游工程](../../BUILD.md#带时间线的便携工程)，在对应版本的剪辑上执行 `bash "$fx/run.sh" blender "$movie" "$cut" "$dest"` 生成链接工程。勿将不同版本的主文件和分库拼在一起。
- 以下命令只需便携工程、仓库中的脚本和 Blender 4.5 LTS。用安装的 Blender 命令替代 `.venv-bpy/bin/python -I "$fx/proof.py"` 时，使用 `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$fx/proof.py"`，保留后面的 `--`。设备选择见[本机续拍](../LOCAL.md)。
- 回读检查覆盖原始工程、六个相对链接、已打包的资源、镜头帧段、完整的相机动画数据、对焦、太阳和曝光。每帧渲染后单独检查相机位置，重读图片并写入凭据。默认按镜头场景渲染。通过 `--sequence` 可检验剪辑时间线。加 `--freeze` 可关闭运动模糊。换参数用新输出目录。同一目录用 `--resume` 验证已有帧后继续。

```bash
.venv-bpy/bin/python -I "$fx/proof.py" -- "$dest" --report "$work/reopen.json"
.venv-bpy/bin/python -I "$fx/proof.py" -- "$dest" --frames 531 871 \
    --output "$work/proof" --width 512 --samples 4 --threads 3
.venv-bpy/bin/python -I "$fx/proof.py" -- "$dest" --span 531 534 \
    --output "$work/negative" --width 2048 --samples 64 --exr --threads 3
```

### 在本机编辑近景

在完整的便携目录里运行下面的命令。保留已有的 `Scope.blend`。创建时使用剪辑目录和打包的无损音轨。打开或重新出图时只需便携工程，音轨在文件内部。另存副本请保留相对路径。

```bash
.venv-bpy/bin/python -I "$fx/plates.py" -- "$dest" "$cut/edit/cut.json" \
    --music "$cut/track/music.flac" --closeups --name Studio.blend
.venv-bpy/bin/python -I "$fx/proof.py" -- "$dest" --name Studio.blend \
    --expected "$cut/edit/cut.json" --output "$work/studio" --frames 610 774 870 \
    --width 2048 --samples 64 --threads 4 --exr
.venv-bpy/bin/python -I "$fx/plates.py" -- "$dest" "$sunset/edit/cut.json" \
    --music "$sunset/track/music.flac" --canopy --name Light.blend
.venv-bpy/bin/python -I "$fx/proof.py" -- "$dest" --name Light.blend \
    --expected "$sunset/edit/cut.json" --output "$work/last-light" --frames 1 96 192 \
    --width 2048 --samples 64 --threads 4 --exr
```

在剪辑场景中用影片帧号。切入单镜场景后，帧号沿用原漫游。例如《最后一束光》的第 1 帧在 `01 Magic` 中是第 9708 帧。下表各项只用于对应机位，公共场景保持原样。

| 场景 | 便携工程里的可编辑部分 |
| --- | --- |
| 08 Shelves | 书脊折弯与蒙皮、封面织物、压金材质和纸页。98 排书共用四组网格，灯光与门厅分别控制 |
| 10 Song | 松针与风动形态键、木构漆面、灰瓦、玻璃和墙体 |
| 11 Canal | 四种荷花原型、叶脉与弯曲花瓣、折射率 1.333 的附着水珠。透明阴影近似，不求解焦散 |
| 01 Magic | 南岸第一株香樟的近景网格。几何节点按原有根位分流，两株树都保留原来位置、旋转和比例 |

`--closeups` 用于全长的 [sequence.json](sequence.json)，包含 `--macro`。只有带 Magic 镜头的剪辑才能用 `--canopy`。两项都不会改动链接库。Cycles 自行计算阴影、反射、间接光、散焦和风动。EXR 是合成节点输出的场景线性半精度图，已包含各镜曝光和光晕。预览使用 AgX 和 Medium High Contrast，注意避免重复套用显示变换。

### 让雨丝、书脊和铜鹤进入 Blender 时间线

在[光落仙林](#光落仙林)或[雨过仙林](#雨过仙林)完成准备步骤后，按需建立对应的剪辑。两版的音乐、切点和下雨时刻不同。各自的剪辑表和无损音轨要成对使用。用新的文件名保存，每份剪辑都保留七个相对链接。

```bash
.venv-bpy/bin/python -I "$fx/plates.py" -- "$dest" "$gold/edit/cut.json" \
    --glint --music "$gold/track/music.flac" --name Glint.blend
.venv-bpy/bin/python -I "$fx/proof.py" -- "$dest" --name Glint.blend \
    --expected "$gold/edit/cut.json" --report "$work/reopened-glint.json"
.venv-bpy/bin/python -I "$fx/plates.py" -- "$dest" "$feature/cut.json" \
    --rainbreak --music "$feature/music.flac" --name Rainbreak.blend
.venv-bpy/bin/python -I "$fx/proof.py" -- "$dest" --name Rainbreak.blend \
    --expected "$feature/cut.json" --report "$work/reopened-rainbreak.json"
```

- 用 `--glint` 建立五镜，书库保留装帧底色与烫金遮罩，南门铺地增加积水，东亭屋脊使用近景铜鹤。第 30、90、150、210、336 帧分别看五组表面。
- 用 `--rainbreak` 建立 31 镜，包含香雪海园漆木和松针。五个雨景各有独立的[雨丝几何和运动曲线](drizzle.py)，可按对应场景调整。水面和地面用局部副本，保留原来的凹凸、路面纹理和干燥版本。雨丝按快门长度近似，在 Cycles 中没有逐滴计算建筑和树冠遮挡。长时间段的水圈是着色器动画。
- 回读时除了相机和声音，还核对雨丝三轴轨迹、湿膜的材质分配、铜鹤和荷花原型。先用 `--output` 和 `--frames` 检查静帧。要另测剪辑时间线，在不同目录加 `--sequence`。

## 光线与材质

[print.cpp](print.cpp) 使用 Blender 导出的实际场景及 Embree 光线追踪。每帧重算像素。180° 快门在单镜头内围绕中心时刻插值相机，运动物体和风使用快门中点。薄透镜采样产生焦外光斑，深度与亮度方差控制重建滤波，切镜时清空历史。体积光使用相机空间的 32 层单次散射近似。近景增加一次间接光采样，远景继续使用原漫游的漫反射缓存。阳光可穿过多层门廊玻璃。

[macro.py](macro.py) 在衍生副本中细分荷塘的四个原型，收圆花瓣末端，为叶柄与叶片补出连续过渡，并修正早期缓存中的玻璃透光率。[borders.py](borders.py) 只在南门前 13 米范围内替换三组近景实例。每丛草复用 [mown.py](../../campus/mown.py) 的 653 片草叶。三色堇沿原有花轴展开花瓣，暗斑和纹路随花瓣转动。原校园、实例位置和演员编号不变。布面书脊、题字金漆、石面凿痕、潮湿地砖各有独立反射处理。原生 Cycles 场景复用光源方向、相机、几何与焦点，天空、间接光、喷泉粒子、门前花坛、荷叶材质和后期会随渲染器而异。

缺乏实测的光度、薄雾密度、行人和陈设均为画面设计。可用同机位比较视觉变化，实景配准误差仍见[校区记录](../../notes/campus-01.md)。
