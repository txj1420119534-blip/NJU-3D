# 檐下的光 · 汉口路校门

[下载交互查看器](../../../docs/evidence/campus-06/Hankou.html) · [文件校验](../../../docs/evidence/campus-06/Hankou.json)

下载 HTML 到本地，用近期版本的浏览器打开。右下角可以保存新版 GLB。改动后的粗糙度与法线强度会随模型一起保存，按「全部复原」再导出可取得网页原来携带的模型。选「看 Cycles 实渲」看独立的五对固定照片。

[校名对照](../../../docs/evidence/campus-06/LettersAB.jpg) · [校名近景原幅](../../../docs/evidence/campus-06/Hankou-Letters.jpg) · [路面与黄线](hankou-06.md) · [整校取景](patina-06.md)

![左列基础材质，右列加入贴图。依次为横梁、门柱、金属字侧面、路桩与全景。](../../../docs/evidence/campus-06/GateArt.jpg)

把相机移到金字正下方。从前的横梁几乎是一整块均匀的灰色。现在檐口的石料、竖向水痕、金属表面的磨痕和抹灰层各有自己的起伏。路桩下方，同一片铺地在漆线内外粗糙度不同。两版校门都用了已经落到坡面上的标线。没有将这次几何改动算成材质收益。

两列均在 Blender 4.5.16 LTS 用 Cycles CPU 渲染，1024 × 576，每像素 12 次采样，固定种子 61，OIDN 使用颜色、法线与反照率。五对相机的矩阵、焦距、灯光、画幅与采样均相同。检查了十张图的摘要与对照图。低位太阳和环境光用于检视侧面和檐下。它们不代表具体拍摄日期。单体没有旁边的树木、围墙与周围道路，图中能看到模型边界。花盆有重复，字面厚度和石料、雨痕、漆及金属参数还需现场近照核实。

## 交换范围

以前一轮的 [Gulou-Gate.glb](hankou-06.md) 为基准。保留原件、米制坐标、15 个部件和全部 44,200 个三角面。对 21,796 个面按实际尺寸作平面投影，在砖角和缝边拆点，写入纹理坐标、法线和含方向符号的切线。重读后逐面展开，比较顶点与绕序。单位长度及正交性检查中的最大误差为 8.45 × 10⁻⁸。24 个材质中 19 个带贴图，另外 5 个沿用原样。

| 表面 | 材质数 | 三角面 | 主要观察点 |
| --- | ---: | ---: | --- |
| 骨料与石材 | 6 | 3,100 | 门额边、盖板、嵌缝 |
| 涂装与金属 | 9 | 15,780 | 金色校名、红字、伸缩门 |
| 抹灰 | 1 | 504 | 横梁和立柱 |
| 粗面铺地与漆线 | 3 | 2,412 | 黄白标线和地面交接 |

每组含 3 张 1024 × 1024 的图。底色按 sRGB 读取，法线与通道合成图按线性数据读取。合成图的红、绿、蓝分别为环境遮蔽、粗糙度、金属度。金属比例由材质因子提供。石材取 granular_concrete，涂装和抹灰取 grey_plaster，铺面借用 asphalt_07 的颗粒。三者来自 [Poly Haven CC0](https://polyhaven.com/license)，作者、下载地址、平铺尺度与输入摘要见[材质来源表](../campus6/patina6.json)。这些样本均为通用参考。

## 在 Blender 中查看

独立打开 Gulou-Hankou-Studio.blend。默认第 7 帧是校名。1 到 3 帧看全景、白线和黄线，4 到 7 帧依次看「京」、右柱红字、铺地、金字全幅。时间线标记已绑定七台摄影机，切换帧后可按 F12 出图。12 张图已全部打包，改动集中在材质节点，导入物件保留校区位置。图中的对照用同一 GLB 较早生成的工程，在拍摄时切换至同样的斜光。Studio 版把这组照明和取景保存在工程内。

重开检查了七台相机、十二个字、15 个网格、贴图连接和面数。再测白线 84 个面心，距地 0.992–3.426 毫米。黄线 72 个面心为 1.871–2.130 毫米。Khronos glTF Validator 2.0.0-dev.3.10 检查 GLB 返回错误、警告、提示均为零。未做 UE5 或 Unity 上机测试。Blender 工程的文件摘要可能因内部标识而不同。

| 本次文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| Gulou-Hankou-PBR.glb | 9855804 | `3b17c9d0a762c6c5c4c98736073a589bc1c89dbd6dc457390e47d6df4b9afc47` |
| Gulou-Hankou-Studio.blend | 7602992 | `06fac943ac2409714baf09c267f344be0dc24cf72e65b0b43aac08122b56faf1` |

## 复建近景

在仓库根目录执行。先完成[入口提取与重开](hankou-06.md)，保留同名的 GLB、Blender 工程、两份 JSON。SCANS 指向材质输入目录，out 为刚才的提取目录。NODE_PATH 指向能加载 gltf-validator 的 node_modules。生成物不得和前次同名。

~~~bash
s=campuses/gulou/campus6
py=.venv/bin/python
bpy=.venv-bpy/bin/python
src="$out/Gulou-Gate"
asset="$out/Gulou-Hankou-PBR"
studio="$out/Gulou-Hankou-Studio.blend"
"$py" -I "$s/patina6.py" fetch "$SCANS"
"$py" -I "$s/gatefinish6.py" "$src.glb" "$SCANS" "$asset.glb"
node "$s/validate6.cjs" "$asset.glb" "$asset.validator.json"
shot=("$bpy" -I "$s/gateproof6.py" "$asset.glb" "$studio")
"${shot[@]}" --new --rake
"${shot[@]}"
light=(--rake --samples 12 --width 1024 --threads 3 --views Letters Red Step Gold Gate)
"${shot[@]}" "${light[@]}" --control "$src.blend" --proofs "$out/before"
"${shot[@]}" "${light[@]}" --proofs "$out/after"
"${shot[@]}" --compare "$out/before" "$out/after"
~~~

五对照片在两条影片同时渲染时用三个线程约 17 分钟。本次构建区磁盘余量仅约 62 MiB。大件保留于当前实例的共享内存，工作区交付目录以链接指向它们。仓库只收源码、说明与精选实渲。校园底图 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL 1.0。

## 实时查看

桌面上拖转校门、按住 Shift 平移、滚轮拉近。手机可单指转动、双指缩放或平移。对照时拖动中间的细线，左边显示原有材质参数，右边显示新版。两边共用模型、投影、阴影和着色程序。太阳方位和高度是相对展示方向的参数，没有换算成真太阳时。贴图起伏改变法线强度，保留顶点位置。粗糙度乘数作用在材质因子上，上限为 1。底色、世界空间法线和粗糙度三个通道可以逐项核对。

实时着色以 WebGL 2 读取 GLB 中的三角面、枢轴与嵌入图片。先求阴影深度和观察方向的深度，再估计凸字边缘、飞檐和墙角对天空光的遮挡。屏幕外的遮挡与反射仍是近似。光照预设是检视用的棚拍条件。合成视图在路面网格下另铺了一块接景地面，可在下方操作说明中关闭。它不投影、不参与面数统计、通道导出或 GLB 保存。小图、照片模式和无 WebGL 时的备用画面使用 Cycles 实渲，保留实物件的几何边界。

选中「对照」后保存画面，可得到没有网页文字和拖动手柄的 PNG。静态模式保存的是内嵌照片按分界线重新拼合的 PNG，照片已经过 JPEG 编码。网页不联网取模型或图像。浏览版的三维数据使用浏览器自带的 DecompressionStream 解压，缺少相关功能时仍可看照片。

| 独立 HTML | 贴图边长 | 每幅对照照片 | 网页字节数 |
| --- | ---: | --- | ---: |
| Hankou.html | 512 px | 640 × 360 | 2,335,671 |
| Gulou-Hankou-Light.html | 1,024 px | 1,024 × 576 | 14,111,696 |

浏览版用 Bench.glb，4,243,040 字节。12 张图缩小再编码。复查所有节点、网格、材质、访问器和顶点数据均与完整版一致。完整版用本篇上方的 Gulou-Hankou-PBR.glb。拍摄输出沿用上一节的 before、after 目录。

~~~bash
"$py" -I "$s/lightbox6.py" "$asset.glb" "$out/Bench.glb" --reduce
node "$s/validate6.cjs" "$out/Bench.glb" "$out/Bench.validator.json"
options=(--control "$src.glb" --proofs "$out/before" "$out/after")
"$py" -I "$s/lightbox6.py" "$out/Bench.glb" "$out/Hankou.html" "${options[@]}"
"$py" -I "$s/lightbox6.py" "$asset.glb" "$out/Gulou-Hankou-Light.html" "${options[@]}"
node "$s/lightboxcheck6.cjs" "$out/Hankou.html" "$out/desktop" desktop
node "$s/validate6.cjs" "$out/desktop/Edit.glb" "$out/desktop/Edit.validator.json"
~~~

实测时让 Chromium 的离线夹具只响应一次网页请求，载入文件原字节。以 1440 × 916 检查两版的换景、分界线、角度、日光、表面设置、通道、全屏、照片切换及导出。另在 390 × 844 和 320 × 695 视口模拟触摸操作浏览版，关闭 WebGL 后复核五对照片和 PNG 保存。受本机策略限制，未直接从 file:// 启动测试，也未在实体手机上测试。

从两版网页原样保存的 GLB 分别与嵌入资源的 SHA-256 相同。将起伏改为 200%、粗糙度改为 25%，逐个对照调整后的材质。19 个贴图材质的参数均按预期改变，其他材质、模型节点、网格定义与二进制区段保持不变。两份新 GLB 均经 Khronos 校验，四项计数为零。以上只确认到文件层，导入其他引擎后仍要检查法线方向、粗糙度和环境光。
