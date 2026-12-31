# 鼓楼第六稿 · 在近景里看材质

[校名宽幅原图](../../../docs/evidence/campus-06/Hankou-Aurum.jpg)　[石刻树影原图](../../../docs/evidence/campus-06/Grain-Wide.jpg)

[北大楼奠基石的六面材质](ashlar-06.md)　四组相同机位的近摄，可以旋转观察新旧表面、换光和导出两份交换模型。

[汉口路校门新试片与模型](roadside-06.md)　十组材质与几何对照，可在本地重新调光、试拍、生成四版 GLB 与引擎贴图包。

![北大楼西南角。左侧原来的墙脚，右侧补做石缝、吸水痕和草丛。](../../../docs/evidence/campus-06/After-Stone.jpg)

先看转角底下的第一道石缝，再看草叶遮住石头的边缘。这三对画面是重开 Blender 工程后，固定机位、镜头、曝光和日光重拍的。局部同时改了几何和表面，拍摄时只保留附近楼体。详见[墙脚与草根](footing-06.md)。

## 五份离线样片

点击下载，保存为 HTML 后在浏览器里打开。若 GitHub 显示源码，可用页面右上方的 **Download raw file**。下面的链接固定在 `933289f`。每份自带图像，左边是各自试验前的基线。不同册的起点、照明和相机不同，只在同一对里比较。

| 位置 | 看什么 | 网页中的图像 | 制作记录 |
| --- | --- | --- | --- |
| [整校 · 14 组](https://github.com/txj1420119534-blip/NJU-3D/raw/933289f384e77ebd63553de8ebc6bc9aa5efd81c/docs/evidence/campus-06/Surface.html) | 叶柄与主脉、回廊砖缝、门厅木作和路面反射 | 1024 × 432 | [摄影机与贴图](patina-06.md) |
| [北大楼南檐 · 8 组](https://github.com/txj1420119534-blip/NJU-3D/raw/933289f384e77ebd63553de8ebc6bc9aa5efd81c/docs/evidence/campus-06/South08.html) | 石柱、铜把手、木格、题字、室内 | 704 × 297 | [南檐试片](portico-06.md) |
| [塔顶 · 5 组](https://github.com/txj1420119534-blip/NJU-3D/raw/933289f384e77ebd63553de8ebc6bc9aa5efd81c/docs/evidence/campus-06/Kiln.html) | 瓦垄高光的断续、红漆折面、格栅和脊饰 | 768 × 324 | [瓦片与红星](gable-06.md) |
| [汉口路校门 · 5 组](https://github.com/txj1420119534-blip/NJU-3D/raw/933289f384e77ebd63553de8ebc6bc9aa5efd81c/docs/evidence/campus-06/Hankou.html) | 抹灰、金属字侧面、红漆和标线。可转动灯光，导出 GLB | 640 × 360 | [Cycles 原幅与交换](plaster-06.md) |
| [奠基石 · 1 幅及可旋转模型](https://github.com/txj1420119534-blip/NJU-3D/raw/933289f384e77ebd63553de8ebc6bc9aa5efd81c/docs/evidence/campus-06/Gulou-1919-S.html) | 从侧面看 1919 字槽的斜壁和右侧凿纹，导出 GLB | 1200 × 800 | [刀痕与叶影](stone-06.md) |

![北大楼奠基石的 Cycles 实渲，含藤影与墙脚。](../../../docs/evidence/campus-06/Stone-1919.jpg)

上图是按照片推定的三维场景。石块 GLB 只含刻石本身。条目中的位置、材质和风化程度都没有现场仪器标定。汉口路校门 GLB 保留门前有限的地面，单体之外的校园不在其中。

## 同一套作品的不同版本

- [整校外景对照](../../../docs/evidence/campus-06/Surface-Garden.jpg)、[叶片返修](../../../docs/evidence/campus-06/Petiole.jpg)、[屋顶五对](../../../docs/evidence/campus-06/Kiln-5.jpg)、[校门五对](../../../docs/evidence/campus-06/GateArt.jpg)可直接看图。整校对照的原幅为 2048 × 864，独立校门的原幅为 1024 × 576，石刻原幅为 3072 × 2048。
- [动态对照](duet-06.md)记录了校门段。仓库里的长片 **Gulou.mp4** 沿用前期材质。静态对照不能证明整段运动时的反光稳定性。
- Blender 总装 [Gulou-Garden](garden-06.md) 有 **32 台相机**，包含以上区域及后续添加的机位。相机数量与网页的 32 组对照恰好相等，两者各有机位表。完整工程需主文件与 17 个链接库，一共 883,090,457 字节。仓库提供[逐件索引](../../../docs/evidence/campus-06/Gulou-Garden.parts.json)、[重开记录](../../../docs/evidence/campus-06/Gulou-Garden.garden.json)、[恢复脚本](../campus6/gather6.py)及[重建步骤](garden-06.md)。索引仅供核对，未附 18 个二进制原件。

## 从远端文件回读

按每册对应的 JSON 核验了 **5 个 HTML** 共 8,529,944 字节。逐张读出 64 张配对图和 1 张单幅，尺寸和格式与上表一致。前三册的 54 张 WebP 和刻石的 JPEG 逐张比过已有摘要。校门 10 张 JPEG 的原记录只有整页摘要，此处核对整页及每幅尺寸、有效文件头尾和差异。65 幅去重后仍有 65 幅，共 3,382,777 字节。

| 从网页复原的 GLB | 三角面 | 有贴图的面 | 贴图 | 字节 |
| --- | ---: | ---: | --- | ---: |
| 校门，复原默认参数 | 44,200 | 21,796 | 12 张 512² JPEG | 4,243,040 |
| 题年石，按高程和对角线重建 | 609,452 | 601,520 | 3 张 768 × 228 PNG | 22,991,964 |

两件分别与 [Hankou.json](../../../docs/evidence/campus-06/Hankou.json) 和 [Gulou-1919-S.json](../../../docs/evidence/campus-06/Gulou-1919-S.json) 中的 GLB SHA-256 完全一致。逐项检查了缓冲区范围、索引、顶点属性、贴图引用和图像尺寸。未发现零面积三角形，已有法线及切线的长度误差和正交误差均小于 0.00000008。五组未贴图的校门表面由导入器按面生成法线。该次回读使用独立的 JavaScript 计算环境，未重跑 Blender 或 Unity、UE5。

两件均为 glTF 2.0 米制 Y 向上。校门根节点已有校园位置。题年石原点在正面，先按节点 extras 中 local_axes 转回局部，再应用 site_matrix_rows。[坐标约定](../../../docs/assets.md) · [通用纹理与作者](../campus6/patina6.json) · [Poly Haven CC0](https://polyhaven.com/license) · 校园底图 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL 1.0。
