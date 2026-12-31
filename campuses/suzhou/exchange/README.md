# 苏州 01 · 可重装的独立资产与整校 GLB

[第一轮导出与 77 份 GLB 的 Blender、Khronos 复验](../notes/glb-01.md)包含本轮清单、校验和、离线检查与适用范围。

另见[分栋和整校同机位近景](../notes/details.md)。13 组保留近景相机及整校原位参数，允许局部裁切。完整取景检查仍覆盖 76 组共 459 幅。

源网格仅生成一次。整校 Blender、单体 Blender、整校 GLB、单体 GLB 与离线沙盘使用同一组米制顶点和实例变换。请把下面的 `site` 换成一次完整总装的输出目录。所有输出路径都要求新建，任何环节均不改动源工程。

```bash
z=campuses/suzhou
s=$z/campus
x=$z/exchange
r=$(mktemp -d build/suzhou/run-XXXXXX)
.venv/bin/python -I "$s/build.py" "$r/site"
.venv/bin/python -I "$s/check.py" "$r/site" --report "$r/source.json"
.venv-bpy/bin/python -I "$s/blender.py" "$r/site" "$r/Suzhou.blend"
.venv-bpy/bin/python -I "$s/blender.py" "$r/site" "$r/blend" --assets
.venv/bin/python -I "$x/glb.py" "$r/site" "$r/gltf"
.venv-bpy/bin/python -I "$x/verify.py" "$r/site" "$r/blend" "$r/checked_blend" --blend
.venv-bpy/bin/python -I "$x/verify.py" "$r/site" "$r/gltf" "$r/checked_glb"
.venv-bpy/bin/python -I "$x/verify.py" "$r/site" "$r/gltf" "$r/checked_site" --keys campus
```

快速检查可在 Blender 的 `--assets` 后加 `nanyong tianshu office forum`，对应 GLB 命令末尾加 `--only-individual --keys nanyong tianshu office forum`。单体检查命令末尾加同样的 `--keys`。仅制作整校交换件使用 `--only-campus`。将 `--relight` 加在 GLB 回读时，可在检查目录另存重新布光和添加相机的工程。其材质仍取自 GLB。可用 `campus/render.py` 复渲 `Asset_View Asset_Front Asset_Plan`。

## 范围和回填

44 号[东门](../notes/gate-walks.md)组内的 6 株乔木和 10 丛灌木与其它区域共用网格。用 `gate_planting` 和 `source_index` 取实际放置记录。其 `ranges` 字段用于截取行号。请用 `alternate_of` 识别 22 件替换用分栋。

[目录映射](../campus/catalog.py)支持 54 个独立组和 22 个[生活区分栋](../notes/buildings-01.md)，共 76 份。范围包括教学行政、生活社区、科研楼群、公共设施、两座运动场、五座校门、两个站台及望湖亭。共用楼层、校园商铺和附属庭院随主楼打包，散布的路树、行人、座椅、道路和校内基础地形留在整校。校图地点与资产并非一一对应。单体工程展示地下部分时不叠加场坪。

分栋与原组共用源实例。导入整校时无须叠放单体。单独换一栋时按 `alternate_of`、`source_block` 和每个网格的 `source_index` 选择旧件，保留原组公共区域。勇园甲、丙还分别包含快递网点和门诊。知园各栋单独带八盏灯，组团另有六盏廊灯。

在 Blender 文件保存后，可按独立的楼牌顺序表和整校实例复核目录，另用 Linux CPU 出 459 个无周边建筑的机位。先设置 `RAY` 并用本文末尾的命令编译，再运行

```bash
.venv/bin/python -I "$x/residences.py" "$r/site" "$r/instances.json" --catalog "$r/blend/catalog.json"
.venv/bin/python -I "$x/plates.py" "$RAY" "$r/site" "$r/plates" -w 960 -s 6 -j 4
```

每份图页有独立的 `plate.jpg` 和各视角原图。查阅 `plates/index.json` 核对 SHA-256 和四边实渲像素余量。各机位单独取景，白底照明跟随相机转动，仅用来检查构造。外墙朝向和日照须在整校中查看。

- 以 `catalog.json` 中每组的 `anchor = [x,y,z,a]` 放回校区。把本地空物体平移到前三项所示米数，绕校区 +Z 逆时针旋转最后一项给出的弧度。对子物体沿用原变换。本地向量 q 放回后为 `Rz(a) q + (x,y,z)`。前向为正视机位选择的展示侧，不能视为经测量的实际门朝向。
- 整校原点为南雍楼北门槛，+X 格网东，+Y 格网北，+Z 向上。GLB 为右手米制 Y 向上，映射为 `(x,z,−y)`，父级本地变换也按相同基变换写入。已有引擎导入器会自动处理轴向，勿二次翻转。目录坐标保持源工程的 Z 向上约定。
- GLB 使用标准 2.0 三角图元、共用网格节点和真实父子关系。源楼板窗框保持硬边，叶簇同材质顶点平滑，法线随相同基变换。程序将每个房间、表皮或分区保留为原有网格，按材质分图元。依赖为 GIS Python 的 NumPy 与 Pillow。无需联网。

## 材质和测试边界

- 贴图均为原生程序生成的可平铺表面。提供砖缝、石材、铺地、木材、屋顶、草地、球场、人行铺面与土层的 256² 基色及切线法线。基色 sRGB，法线为线性数据。纹理嵌入 GLB，平铺米数见 `manifest.json`。UV0 按物体局部主投影平面展开，图块每米像素数由 256 除以各轴平铺长度得出。GLB 的 V 轴与图像行方向一致，切线按局部主轴求得。粗糙度、金属度使用 PBR 参数。玻璃局部透明，双面材质保留细叶、玻璃、栏板和水面的可见性。
- 未烘焙 Blender 着色节点、独立 AO 或灯光 UV1。更换槽位时须单测法线绿通道、透明排序、接缝与高光。粗糙度和金属度未合成 ORM 包。GLB 不包含摄影机、灯光或调试线。部分薄片有意开边，不能直接作为打印实体。
- 回读检查使用空场景、Blender glTF 导入器、原资产编号、层级与每个实例。在源顶点和回读唯一坐标集合一致后，根据平移差、线性变换差的谱范数、网格最大半径和局部误差求点位误差上界，限制为 1 mm。另检查材质槽、UV、内嵌图像、三角数、节点数量与正行列式。地点相对于实地的米级残差另见[控制记录](../survey/README.md)。
- `lod` 是源部件的精细程度。沙盘按投影尺寸降低绘制量。全套四档 LOD、分块流送与引擎碰撞仍需另测。Unity 和 UE5 未实机验证，保留[统一转换要求](../../../docs/assets.md)。交付、衍生和移动工程时保留 [NOTICE](../survey/NOTICE.txt)。

## 反射面与法线

Blender 4.5.16 逐批创建顶点和面后，旧生成器未显式关闭砖柱、玻璃和水面平滑。镜池水平面的角点法线读成 (−0.57735, −0.57735, 0.57735)，使反射向岸边卷曲。现按每个面的材质只保留叶片平滑，水面角点的 Z 分量为 0.99999994。回读时对原生工程逐面核对平滑开关，再分别检查原生与 GLB 镜池顶面角点 Z 分量大于 0.9999。薄水面的微扰保留在材质节点中。这一项与几何位置和实例变换分开检验。

## 单体取景和灯光复验

每个单体可在 `90_views` 选择 `Asset_View` 透视、`Asset_Plan` 正交俯视及 `Asset_Front`、`Asset_Back`、`Asset_Left`、`Asset_Right` 四面正交。左右从正视画面判断。场内物体会彼此遮挡，需要看地下、天井或内院时，可另行隐藏遮挡网格。正交立面和斜视均取 16∶9。

2026-12-29 检查东区运动场单体时，旧 33 mm 斜视裁掉了近端跑道。[现取景](../campus/catalog.py)旋转两座运动场的斜视方向，按实际实例顶点投影范围选择焦距和移轴量，保存到 `catalog.json` 的 `perspective`。保持物体轴、比例和定位锚点不变。首遍在 Blender 4.5.16 内生成 47 组 282 个机位，以相机矩阵复投影，最小画边余量 5.75%。[回读脚本](verify.py)另对磁盘重开的原生单体执行同一检查，要求所有顶点在纵深范围内，四边各留 5% 以上，至少一个方向覆盖画幅 84% 以上。可在每项 `framing` 查看。带 `--relight` 的 GLB 单体按同样方式检查新加的机位。

灯组清单包括南雍楼默认关闭的沿山路暮景灯、日常室内灯和东区运动场小看台 10 盏面光。检查能量、父子关系与灯组名。GLB 原件无灯，回读参数 `--relight` 会另生成带灯的 Blender 文件。

## 在同一 ZIP 中交付整校与单体

把 GLB 命令的输出目录替换为新文件名 `$r/Suzhou-GLB.zip`，会边写入边复读压缩后的数据，每一项仍是标准 GLB。文件还包括每组的局部坐标与锚点、几何/贴图清单及许可。复制归档后应先按外部校验表核对 ZIP 的 SHA-256。内部清单用来核对每一件，不能单独证明来源。Windows 和 macOS 请先解压，按目录方式回读。Cloud Linux 可用以下命令，逐项从压缩包读入内存文件，交给 Blender 的 glTF 导入器。

```bash
.venv/bin/python -I "$x/glb.py" "$r/site" "$r/Suzhou-GLB.zip"
.venv-bpy/bin/python -I "$x/verify.py" "$r/site" "$r/Suzhou-GLB.zip" "$r/checked_glb"
.venv-bpy/bin/python -I "$x/verify.py" "$r/site" "$r/Suzhou-GLB.zip" "$r/checked_site" --keys campus
```

![左为 Blender 原生材质，右为 ZIP 中 GLB 重新布光的实渲。透视、俯视和左侧](../evidence/exchange-zip.jpg)

用 `--only-individual --keys east_sport` 试装。GLB 解压为 4,223,132 字节，18 个网格、297 个实例、70,349 个三角面、34 种材质、10 张嵌入贴图。Blender 4.5.16 回读的全局位置误差上界为 0.0088 毫米。同取景的 Cycles 实渲（632 × 356、4 采样）可见白线、跑道终点延伸段、篮球场和高杆保留。回读的球场绿地和跑道比原生的稍亮。GLB 保留基础色与法线，未复刻整个 Blender 节点树。尚未在 Unity 或 UE 实测。

## 移轴和横滚的回读

整校 `.blend` 回读还会从真实相机读取世界矩阵、投影类型、焦距或正交宽度、传感器和移轴，逐台与 `site/campus.json` 的命名相机核对。单体保持六视角逐顶点投影。原始 GLB 只检查模型，`--relight` 补回镜头与灯组后再查命名相机。渲染器更新了相机行格式，复建请重新编译。下列命令在仓库根目录运行，输出用新的空路径。

```bash
bash campuses/suzhou/film/compile.sh "$RAY" "$EMBREE_INCLUDE"
.venv/bin/python -I campuses/suzhou/survey/optics.py "$QA/optics" --tool "$RAY" --bpy .venv-bpy/bin/python
```

- 静态镜头的 `offset` 是像面向右、向下的位移，以整幅宽度为单位。`roll` 是绕相机局部 +Z 的弧度，正值使画面内的景物顺时针旋转。绕光轴旋转后再移轴。沙盘在手动移动时回正。影片按各自的真实三维位姿逐帧渲染。
- [投影试验](../survey/optics.py)在不同深度布置 6 块红色校准片，依次测水平、移轴、双向横滚加移轴、单独横滚和复位共 36 个中心。2026-12-29 的 768 × 432 试装中，Blender 4.5.16 相机和 Node 内的网页矩阵与解析值的最大差分别为 0.00025 和 0.00014 像素，Embree 实渲取色块质心为 0.202 像素以内。矩阵试验之外另做浏览器行走与画面复核。这些数字不表示与真实镜头的吻合程度。

[十七食堂](../notes/seventeen-02.md)在通用六机位外追加 `Asset_River`、`Asset_Return` 和 `Asset_Court`。前两个方向互为反向，正对相对局部轴倾斜的长边。南入口保留为资产前方。独立 .blend 和整校 .blend 的 `83_seventeen` 灯组均应有 37 盏。GLB 重新布光需要使用 `--relight`。

## 旋转模式与整栋回装校核

在 Blender 4.5.16 中，原生分栋根对象通常使用 XYZ 欧拉角，glTF 导入器使用四元数。给后者写 `rotation_euler.z` 不会改变生效的旋转。测试取同一份天枢楼 GLB，在原点核过全部子件后挂接局部相机。直接写欧拉角时，`Detail_PorchF818` 的位置偏差约 2.1603 m。回看导入矩阵发现只完成平移。改用米制平移与朝向的完整变换矩阵，不切换根的旋转模式，重新核对相机基向量、焦距及主点。

在 Blender 脚本中，`anchor` 是目录中的四个数，`root` 是刚导入的单体根对象。已有整校文件无需执行此步。

```python
from math import cos, sin
from mathutils import Matrix
import bpy

x, y, z, a = anchor
c, s = cos(a), sin(a)
root.matrix_basis = Matrix(((c, -s, 0, x), (s, c, 0, y),
                            (0,  0, 1, z), (0, 0, 0, 1)))
bpy.context.view_layer.update()
```

[回读程序](verify.py)拒绝已移动或已有父对象的根。每栋都将原点状态和回装状态分开核对，即使原 GLB 不带相机。前者的 `max_world_error_bound` 是在当前文件坐标系内的误差上界，后者的 `placed.max_error_bound_m` 相对于整校实例直接计算。在内存中移动根节点、更新场景，逐个读取实际子节点的世界矩阵。用平移误差、线性变换差的谱范数乘以网格半径、局部顶点偏差乘以尺度求和。两次上限均为 0.001 m，结束还原原矩阵，不覆盖源件。本地历史参考件未定址，跳过回装。

用 `.venv-bpy/bin/python -I campuses/suzhou/exchange/test_placement.py` 重跑 XYZ、四元数、轴角共十五组旋转、回装与还原测试，每次另试重复回装，预期拒绝。两组试装的文件往返误差不代表现场测绘精度。[天枢楼与文正楼的新版资产](../porch/README.md)另有灯具实体和局部镜头核查。

## 从 ZIP 复验全部 GLB

下面用[增订本](../porch/README.md#分栋照明与近景)的 `ns`、`n8`、`nq`、`p` 和 `b`。在仓库根目录运行，输出文件及各子目录应当尚未存在。先查看可用空间。重建整校、Blender 回读和 Khronos 整校校验应分别执行，避免多套总装常驻内存。

```bash
x="$z/exchange"
e="$z/porch/exchange8.py"
pack="$n8/Suzhou-GLB.zip"
"$p" -I "$e" "$ns" glb "$pack"
"$p" -I "$x/unpack.py" "$pack" "$n8/glb" --metadata-only
"$b" -I "$e" "$ns" read-glb "$nq/glb" --source "$pack"
"$b" -I "$e" "$ns" read-glb "$nq/glb_site" --source "$pack" --keys campus
```

`--metadata-only` 逐个解压到内存流，核对大小、CRC 和清单内每个 GLB 的 SHA-256，只把清单、目录和署名写回磁盘。取出可直接导入的 GLB 时，请省去此参数并传入新的目标文件夹。仅需整校时也可从 ZIP 单独提取 `Suzhou.glb`，同时保留署名。两个回读命令分别覆盖组织在同一包内的 76 个分栋和整校。GLB 根节点携带锚点，导入后按[四元数回装](#旋转模式与整栋回装校核)一节还原位置。

Khronos 工具使用独立环境内的 `gltf-validator@2.0.0-dev.3.10`。将 `NODE_PATH` 指到含该包的 node_modules，另需命令行 `unzip`。输入既可为原 ZIP，也可为完整解压目录。校验器一次只处理一个 GLB。模型和纹理不上传。

```bash
node "$x/khronos.js" "$pack" "$nq/khronos" individual
node --max-old-space-size=8192 "$x/khronos.js" "$pack" "$nq/khronos_site" campus
"$p" -I "$x/test_uvcheck.py"
"$p" -I "$x/uvcheck.py" "$pack" "$nq/khronos" "$nq/uv.json"
"$p" -I "$x/uvcheck.py" "$pack" "$nq/khronos_site" "$nq/uv_site.json"
```

[uvcheck.py](uvcheck.py) 从活动场景的根节点追到每一次放置和每个图元，再到材质、贴图、采样器、访问器和缓冲区视图。检查三角形计数、UV0 及切线、透明度与混合模式，核对二进制尾段摘要。将每条 `UNUSED_OBJECT` 的 JSON 指针与未贴图图元的 `TEXCOORD_0` 做双向集合比对，拒绝截断、重复或不属于此集合的记录。保留纯色材质的 UV0 可供后续改材质。

| 验收对象 | 文件 | 放置 | 图元 | 有贴图 | 预留 UV0 | 内嵌 PNG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SJ01 分栋 | 76 | 15,387 | 9,999 | 3,300 | 6,699 | 698 |
| SJ01 整校 | 1 | 47,557 | 9,026 | 3,145 | 5,881 | 20 |
| n8 分栋 | 76 | 16,530 | 10,110 | 3,344 | 6,766 | 698 |
| n8 整校 | 1 | 48,703 | 9,177 | 3,195 | 5,982 | 20 |

分栋按独立文件求和，包含可替换体块，不能加到整校上。SJ01 是 `388764e` 的构建，[更早试装](../notes/glb-01.md)另计。n8 分栋包内的每条信息均匹配上述情况，Khronos 零错误、零警告，未截断。Blender 4.5.16 重开 76 件后缺失为零。局部误差上界最大 0.02454 毫米，回装后 0.10684 毫米。只评价文件往返，未测试 Unity、Unreal Engine。

## n8 整校与分栋交付核对

[2026-12-31 UTC 回读记录](../evidence/exchange-n8.json)按文件名给出 154 份模型的摘要、几何计数、误差、内嵌图数量及分栋复位结果。22 个可替换分项有重合范围，请勿把所有分项一起叠回整校。可编辑场景以 `Suzhou.blend` 为准，保留 1,436 台相机、6,330 帧主路线和 852 盏室内灯。[补拍相机](../notes/camera-supplement.md)单独追加。GLB 用于几何和材质交换，不含完整的 Blender 动画、室内灯及浏览器导航功能。

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| Suzhou-Blender.zip | 359,733,244 | `d785acb4dea28cc25d4b773f95f30e0676a8a37f85bac6070728549ddbfc77df` |
| Suzhou.blend | 208,854,249 | `7305a8e3f45d495c6ffc9050f98a3aab5fee8fe430fe61e59858c20abf489472` |
| Suzhou-GLB.zip | 488,599,745 | `dad0dcf5299172a1d614c195cbd9b3004bd6c73c586afbb306e5d471493e659a` |
| Suzhou.glb | 795,236,396 | `a6c5ad9e3f5f90b62c5b71e71eaee4fda15202caf3fc9994e87737a3b07cc0b3` |

两种整校回读均保留 1,132 个网格、48,703 个放置，展开为 103,289,687 个三角面。原生场景的几何误差上界为 0.01700 毫米，GLB 为 0.03536 毫米。Blender 回读进程的内存峰值分别为 2,990 与 4,150 MiB 以内。整校 GLB 校验无错误或警告，5,982 条提示逐条落在上表未贴图的 UV0。毫米数只表示从该建模版本到交换文件的数值变化，不能外推到竣工建筑。

在新目录内按上文完成核对，并具备原生工程及灯光、分项重复放置测试后，按[回读汇总](../notes/edition-audit.md)生成 `qa/final-exchange.json`。仅在整校和分项 GLB 均保存在同一交付压缩包、磁盘只展开目录及署名时使用下列命令。

```bash
"$p" -I "$z/atlas/evidence.py" exchange "$n8" --compressed
"$p" -I "$z/atlas/packing_test.py" "$n8" "$nq" --complete
```

本轮逐件重读的 77 个 GLB 合计 1,436,018,588 字节，均与 Blender 导入摘要相同。另用一件实物和独立临时副本检查了 20 个应拒绝的输入。复建完整版图册时，`build.py --full` 支持从该 ZIP 校验并流式写出独立 GLB。单独解压的 GLB 与压缩包内文件不能混用。若已完整解压，按原来的目录核验方式构建即可。

供本机制作访客压缩包时，可用 `build.py "$n8" "$n8/press" --archive-input`。工作目录可能与源图片、影片和沙盘共用文件，须按只读方式处理，不能交付该目录。用 `package.py "$n8/press" "$n8/Suzhou-Visit.zip"` 输出独立包并回读。普通模式和 `--full` 仍产生独立副本。上述 SHA-256 对应本轮原件，重建产生的打包时间、Blender 文件内部序号可能改变，应以本次回读报告重新校核。
