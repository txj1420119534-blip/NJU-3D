# 仙林建筑题名

本页记录早期九组题名的工作顺序。后续的[公教二区两面字牌](../teaching/README.md#公教二区的两面字牌)加入同一个查看器。保留原来的九组导出命令以便回看。南门四石和西门门楣另见[校门](gate/README.md)。

常规人文、教学及体育建筑库用文字转写。首批复核 6 处共 41 字，另补南京大学档案馆、淮安楼和思善堂共 13 字，合计 9 处 54 字。两座校门另计。保留原 `humanities.blend` 和 `landmarks.blend`。总装时可选链接同名副本，集合名、位姿、落地与引用规则不变。同一场景只链接一版。

## 复建与核验

使用项目现有 GIS Python 和 Blender Python。先按两个单体的文档建好原库和同名 JSON，然后在仓库根执行。用本地有权使用的参考缓存时省略 `--fetch`。缺资料、内容哈希变化、遇到旧输出或原字牌标签不符时中止，仍可使用旧库。代码不会主动删除任何成果。

```bash
s=campuses/xianlin/inscription
p=private/xianlin/01
h="$p/humanities/ready/humanities.blend"
g="$p/landmarks/ready/landmarks.blend"
mkdir -p "$p/inscription"
d=$(mktemp -d "$p/inscription/check-XXXXXX")
.venv/bin/python -I "$s/prepare.py" "$p/inscription/ref" "$d/trace" --fetch
.venv-bpy/bin/python -I "$s/stamp.py" "$d/trace/outlines.json" "$d/ready" "$h" "$g"
.venv/bin/python -I "$s/review.py" "$d/trace" "$d/ready" "$d/preview"
.venv-bpy/bin/python -I campuses/xianlin/landmarks/check.py \
  "$d/ready/landmarks.blend" "$d/ready/landmarks.json" "$d/ready/validation.json"
.venv-bpy/bin/python -I "$s/plates.py" "$d/ready" "$d/renders" "$h" "$g"
```

`preview` 每图从上至下依次为校正照片、旧版顶面和重开后新版顶面，三行按等高、同中心对齐。两版轮廓交并比写入 `scores.json`。它反映从本次照片阈值分割到网格的保真度，不能评价真实字迹、外墙尺寸或年代。掩膜以像素中心定义，核验宽高采用像素数减一，忽略该约定会让横向长牌累计产生十余像素位差。`renders` 临时隔离建筑，以同镜头、700 × 224、单线程 Cycles 6 采样检查字牌近景，灯光及相机不写回。

用 `--width 1120 --samples 8` 可以放大到 1120 × 358。拍摄前会把源库和副本逐个与 `audit.json` 中的摘要核对。完成后打开 `renders/stations.json`，其中含每张图的 SHA-256、镜头、相机与太阳矩阵。若两版的机位、画幅、光照方向不同，或 PNG 完全一致，脚本会报错。两张图有差异只能提示需要肉眼复核，仍应逐字检查是否断笔、漏掉内孔、碰到墙角或左右颠倒。

`ready/audit.json` 记录原件与副本 SHA-256、各牌尺寸和三角面数。脚本逐件验证原字串、独占网格、重开后的闭合性、边方向、体积、最小三角面积、UV0，校对原件哈希，并对比场景集合、变换、材质槽和其他网格顶点、面索引、UV 摘要。人文清单中的面数同步更新，原构建时长仍表示初建过程。两座库可独立输入，清单和几何均在新目录生成。

## 读图与实测

采用[南京大学校园全景](https://vr.nju.edu.cn/)中实拍的局部瓦片，体育馆用另一个正面来源。代号为全景场景、立方面、层级。默认保留模型的字高、厚度及总中心，在原范围内按读图长宽比调整横向排布。量纲以原模型字高为锚点，宽度是视觉估算。

| 牌面 | 来源 | 原宽→拟合宽 (m) | 旧→新轮廓交并比 |
|---|---|---:|---:|
| 社会学院 | xl-7-05 f 3 | 6.160→4.144 | 0.060→0.980 |
| 电子科学与工程学院 | xl-2-04 l 4 | 13.889→10.829 | 0.073→0.963 |
| 地球科学与工程学院 | xl-2-05 l 4 | 16.279→12.420 | 0.082→0.973 |
| 地理与海洋科学学院 | xl-2-06 f 4 | 16.279→12.429 | 0.101→0.949 |
| 左涤江楼 | xl-3-07 b 3 | 7.470→5.288 | 0.054→0.960 |
| 方肇周体育馆 | KrUDSO4 2010-06-03 | 8.624→6.879 | 0.133→0.974 |

六牌共 12,272→21,032 三角面。其余 4,495 个物体沿用原版，包括 Ivy 单面叶片。新教学体育库复核 4,429 物体，1,962,080 独立三角面，展开 10,149,840 三角面，无零面积面。人文库 72 物体，1,035,180 三角面。另核对文学院和新闻传播学院，实景有过曝、反射及笔画粘连，继续按字库转写。展览馆入口金字可见于 xl-3-01 左面，因角度过斜未在本流程描摹。

立方面按 90° 视场和直立墙面假设，通过等高中心线两端距水平线的比值估算两端深度比，修正局部透视。远离水平线、整面同平面、字迹无遮挡才适用。体育馆全景中红色百叶穿过笔画，换用近正对原图作四点校正。每字原始高度约 30–110 px，插值、平滑和限面不能恢复丢失的细笔或判断原题者。学、肇等密笔仍有粘连风险。墙体材质及牌面原有金属色保留。

扩充时先给 `pins.py` 增加有权使用的瓦片编号和 SHA-256，再在 `prepare.py` 声明实物文字、对应对象、校准框和分割参数。不同分辨率要同步换算立方面半宽。提取复用 `campus/epigraphy.py` 的带孔掩膜及约束三角剖分。输入为独占网格的 `xl_<key>_sign`，本地 XY 排字，Z 为厚度。重开后若轮廓交并比低于 0.91 或未优于旧转写，应回到原图重新核准遮挡、几何方向及取框。`--keep-width` 仅供固定宽度排查，强拉横向比例时可能无法通过该核验。

## 追加三处题字

[档案馆原图](https://dawww.nju.edu.cn/images/default/26ad370b5eaf47bda12553c5deb5d7b.jpg)中，近门处为「南京大学档案馆」，檐上另有「淮安楼」。近门处「学」上部的三笔与南门题名石不同，同一校名在不同载体上分别取样。两排分属两个平面，各自按四点整饰。思善堂从[校方全景](https://vr.nju.edu.cn/) xl-3-05 核准。竖排第一个字跨越前面和顶面接缝，按像素中心向两个立方面投射后再消除透视。这一批次的「思源楼」仍用转写。后续根据东面全景的窗角重新定位，独立重建了[「思源楼」竖题](../teaching/README.md#公教二区的两面字牌)。

从带时间线的[便携工程](../BUILD.md#带时间线的便携工程)分出新副本。下例假设旧版放在 `$p/source/Xianlin-01`。有本地输入包时可从其中取 `mounted.json`，省去照片处理。全景瓦片文件名、三张照片的摘要及按像素的校正步骤见 [letterpress.py](letterpress.py)。`--brush` 是可选的手工校订，按原图修补被高光切断的笔画，分开檐边的粘连。原始照片与修改标记都留本地。跳过校订得到的轮廓不同。

```bash
s=campuses/xianlin/inscription
p=private/xianlin/01
a=$(mktemp -d "$p/letters-XXXXXX")
base="$p/source/Xianlin-01"
new="$a/mounted/Xianlin-01"
.venv/bin/python -I "$s/letterpress.py" "$p/door-photos" "$a/traces" \
  --brush "$p/Additional/brush.json"
.venv-bpy/bin/python -I "$s/mount.py" "$base" "$a/traces/mounted.json" "$new" "$a/log"
.venv/bin/python -I "$s/review.py" "$a/traces" "$a/log" "$a/scores"
.venv-bpy/bin/python -I "$s/door.py" "$base" "$new" "$a/log/audit.json" "$a/renders" \
  --edge 1400 --samples 9
```

`mount.py` 替换两库的五个网格，保留建模编号及旧 `label`，另记 `plate_text`。新增 13 字连同旧六牌共 54 字。重开前后核对其余 507 份网格和 6,241 个非目标对象。五网格由 4,208 增至 8,324 三角面，含檐上支杆。下表以照片校订掩膜为基准，对齐后比较字面轮廓，数值只说明转几何的保真度。

| 部位 | 原转写 IoU | 重开 IoU |
| --- | ---: | ---: |
| 门内横额 | 0.109 | 0.974 |
| 女儿墙前楼名 | 0.260 | 0.986 |
| 思 | 0.192 | 0.977 |
| 善 | 0.272 | 0.975 |
| 堂 | 0.309 | 0.972 |

字面阶段只按原结构安放。之后再根据门洞和檐口的尺寸等比缩放，校准门廊和台阶。比较时先看原挂点两稿，再看整栋楼重建。单次派生只移交主文件、六个库、摘要和使用说明，早期相册不会自动变成新版。

## 资料与发布边界

[南大仙林体育馆](https://commons.wikimedia.org/wiki/File:南大仙林体育馆.jpg)由 KrUDSO4 拍摄，原图及其裁切、透视校正和照片衍生部分按 [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) 处理。请随私有副本附上 `ready/credits.txt`。校方全景仅限有权使用的内部核对。照片许可不自动授予题字、标志或其他独立作品的使用权。原图、衍生字形、掩膜、轮廓、场景及对照图限私有工作区，未经许可不入公共 Git 或公开发行。正常环境验收不依赖这些资料。

## 导出九组题名

[楼牌工具](metal/relief.py)读两个已挂字并完成门廊修订的库以及同批次的地坪表。输入须依次完成六组初始轮廓、三处新增题名、[淮安楼和思善堂](../humanities/records/README.md)的整校装配。导出目录不能已存在。单独使用三个脚本时，先设 `PORTABLE` 为工程文件夹、`PADS` 为同一版 `landscape/grid/pads.json`、`job` 为本次试验目录。

```bash
set -eu
tools=campuses/xianlin/inscription/metal
.venv-bpy/bin/python -I "$tools/relief.py" "$PORTABLE/Libraries" "$PADS" "$job/reliefs"
.venv-bpy/bin/python -I "$tools/imported.py" "$job/reliefs" --campus "$PORTABLE/Xianlin.blend"
.venv/bin/python -I "$tools/gallery.py" "$job/reliefs" "$job/Letters.html"
```

- `Reliefs.glb` 以杜厦工程所在的整校局部坐标系定位，Blender 的 (x, y, z) 对应 glTF 的 (x, z, −y)。每座建筑的地坪补偿只加一次。每个题名同时输出一个居中的独立 GLB。原点在字面中心正后 18 mm，右、上、外分别为 +X、+Y、+Z，单位为米。思善堂保持三个网格同一父节点。淮安楼背架计入总包围盒，字面尺寸只量最前端。
- `imported.py` 在空场景逐件导入，检查摘要、父子关系、每个三角角点的位置、法线、主 UV、基色、金属度、粗糙度。指定 `--campus` 时另从主文件读取集合挂位，逐角点与场景内的真实变换交叉核对。保留输入库的主着色器参数，程序化外观和照明不随模型输出。输入字面需要统一的 36 mm 推定深度。校准面宽和高度不等于现场实测值。验证限于格式和 Blender。
- 如需完整校样页，在最后一条命令后加 `--scores "$six_masks" "$three_masks" --cycles "$six_renders" "$three_renders"`，四个参数依次对应两次 `review.py` 输出、`plates.py` 与 `door.py` 输出。轮廓都在同高配准下比较。上墙成对图保留早期挂点以分离观察笔形，三维文件采用后续按门廊、转角校准的尺寸。支持旋转、切换掠射光方向、查看前后版本和下载。无 WebGL 2 时显示从正面三角形提取的有孔轮廓。全册与 `Stone.html` 同目录放置，后者用于南门石刻。
- 页面、GLB 和 JSON 含题字轮廓及定位信息，需和整校声明一起保管。GLB 的版权字段保留体育馆照片出处和改编许可。不要在公开仓库、公共展览或品牌素材中使用未获授权的内容。

## 两座校门

[南门石刻与西门题名](gate/README.md)采用独立的几何和 PBR 交换流程。含原门区的题字装配可另行制作南门基座、斜面石与嵌字，西门石构、柱面与双向题名。九张局部试片从交换件导入后重拍。精修前先确认所见面和原文，校门所用的“學”、南墙横额所用的“学”以及西门内侧自右向左的次序分别保留。

## 同一处题名，从近景退到地面

[步行沙盘](../BUILD.md#在建筑原位看题字)的带字版共 21 处。选一处后可直接用前后箭头。保持相同月份和太阳时，先在环绕状态逐个保存机位，再进入步行状态逐个保存地面机位。完整复核包的 `Cameras/Inscriptions` 里已按下表的文件名整理。同一个模型导出的机位可以在 [Blender 里复拍](../edit/README.md)。

| 文件名 | 用途 |
| --- | --- |
| `sign-ink-stone4.json` | 南门“學”字近景。其余近景也以 `sign-ink-` 开头 |
| `sign-street-ink-stone4.json` | 同字的地面视点。其余地面视点也以 `sign-street-ink-` 开头 |
| `Locations.json` | 沙盘里以 `ink-` 开头的 21 项按原顺序编排。公教横书与竖题单列 |

在仓库根目录设置 `PORTABLE` 指向已解压的本地整校工程。下面命令使用两个新目录输出 42 张渲染和机位参数，最后合为离线阅读页。若要复拍自己的机位，把 JSON 按同样的文件名放入新的机位目录。单张复拍用 `--scout` 即可。

```bash
set -euo pipefail
x=campuses/xianlin
b=.venv-bpy/bin/python
p=.venv/bin/python
cams="$PORTABLE/Cameras/Inscriptions"
mkdir -p private/xianlin
w=$(mktemp -d private/xianlin/visits-XXXXXX)
"$b" -I "$x/campus/render.py" "$PORTABLE/Xianlin.blend" "$w/near" Scout \
  --frame 580 -w 1440 -s 10 --diffuse-sky --exposures "$x/inscription/near-ev.json" \
  --scout-set "$cams"/sign-ink-*.json
"$b" -I "$x/campus/render.py" "$PORTABLE/Xianlin.blend" "$w/street" Scout \
  --frame 580 -w 1200 -s 9 --diffuse-sky --exposures "$x/inscription/street-ev.json" \
  --scout-set "$cams"/sign-street-ink-*.json
"$p" -I "$x/inscription/visits.py" "$PORTABLE/Locations.json" "$cams" \
  "$w/near" "$w/street" "$PORTABLE/NOTICE.txt" "$w/Ink.html"
```

档案馆和淮安楼的金属字处于挑檐阴影里。用薄云光源减弱直射，让立面的凹处接到更多天空光。相机坐标、镜头、太阳方向和字体轮廓保持不变。曝光表里的值是每个机位的 Blender EV，未按现场照度标定。南门四石用同一档，便于比较反光和笔画。

曝光表的键是机位文件名去掉 `.json`，必须和本次日光 `--scout-set` 一一对应，值为 −5 到 5 之间的数。若只拍部分视角，另存对应子集，或去掉 `--exposures` 并用 `--ev` 统一曝光。复拍晴天时移除 `--diffuse-sky` 和 `--exposures`。每次复拍使用新输出目录，便于比较原稿。

编页前逐个对应原机位、渲染记录和 PNG，检查模型标识、站位、画幅、镜头、光向和帧号。地面与近景视点间距至少 20 厘米。页面中的图片是 WebP 阅读副本，原始像素和脚本记录留在两组输出目录。左右键换地点，上下键换视点，点击大图再点笔画检查局部。“保存机位”可取回拍摄位置。不要把受限题字、影像或相应的离线页添加到公开构建。
