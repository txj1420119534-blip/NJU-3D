# 檐下的光 · 汉口路校门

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
