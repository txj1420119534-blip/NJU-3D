# 汉口路校门 · 斜光下的金属、红漆与抹灰

[后续近景版与离线试拍](roadside-06.md)可取回原始版、两版上色和另外修订近景零件的版本。

[四组同位对照](../../../docs/evidence/campus-06/Enamel.jpg)　[三组材料复核](../../../docs/evidence/campus-06/Mineral.jpg)　[全校材质审片](materials-review-06.md)　[原校门工程](plaster-06.md)

![从上到下看字面的反光、金色笔画、红漆和地面漆线。左为原校门交换件，右为 Enamel。](../../../docs/evidence/campus-06/Enamel.jpg)

**查看原幅**　「京」字的[原表面](../../../docs/evidence/campus-06/Enamel-Draw-Old.jpg)与[金属拉丝](../../../docs/evidence/campus-06/Enamel-Draw-New.jpg)。右柱「紧」的[原表面](../../../docs/evidence/campus-06/Enamel-Glaze-Old.jpg)与[清漆层](../../../docs/evidence/campus-06/Enamel-Glaze-New.jpg)。各 1536 × 864，比较时保持同一光向、焦点和曝光。

## 两次上色

固定输入为 `933289f` 的 [Hankou.html](../../../docs/evidence/campus-06/Hankou.html)。从中恢复原校门 Bench.glb，19 个材质已有贴图。第一遍比较只换表面。金字的反光原来和红漆、黑桩共用一套抹灰衍生的纹理。新金字的拉丝沿笔画正面的水平方向分布，少数失光斑同时改变金属覆盖率和粗糙度。红色底漆和微小起伏之上留一层介质清漆。两者边缘按已有倒角方向补侧面颜色。黄白线露出铺地骨料的凸起，磨损斑点在第一轮过大，已缩小。

第二遍把视点降到路桩黄色套环。近看套环上也有路面的磨损斑点。检查发现警示色材质覆盖了地面 72 个面和套环 720 个面。相同问题还出现在路桩和伸缩门滚轮。逐个三角形检查位置，再把原索引按连续区间分别交给独立的材质，保留顺序和绕向。字后墙面沿用原有的纵向雨痕，补充砂粒和孔隙。斜光照到的下半部分可以看到散落的小凹孔。

![左列 Enamel，右列 Mineral。观察第一行黄色套环、第二行檐下墙面、第三行竖向接缝旁的抹灰。](../../../docs/evidence/campus-06/Mineral.jpg)

| 近景材料 | 三角面 | 贴图边长 | 每次平铺 | 估计的响应 |
| --- | ---: | ---: | ---: | --- |
| 金色校名 | 1,972 | 1024 | 260 mm | 有方向的金属高光 |
| 红字 | 5,008 | 1024 | 260 mm | 介质漆膜和细小起伏 |
| 抹灰 | 504 | 1024 | 1000 mm | 起伏、砂粒、雨痕与细孔 |
| 黑色路桩 | 360 | 1024 | 730 mm | 低光泽粉末涂装 |
| 白线和黄线 | 84 + 72 | 1024 | 2500 mm | 底层沥青起伏与细小露底 |
| 路桩黄环 | 720 | 512 | 156.25 mm | 细砂和清漆。未模拟真实逆反射 |
| 伸缩门滚轮 | 864 | 512 | 365 mm | 橡胶与附尘 |

共 9,584 个面。每组含 sRGB 底色、线性切线法线及线性 ORM。ORM 红、绿、蓝通道分别为环境遮蔽、粗糙度、金属度。两种 glTF 扩展 `KHR_materials_clearcoat`、`KHR_materials_anisotropy` 作为可选项。基础金属度和粗糙度仍可单独读取。全部视觉参数为建模估计。原有灰泥和沥青等通用样本的作者及许可见[贴图记录](../campus6/patina6.json)，来自 [Poly Haven CC0](https://polyhaven.com/license)。校园底图 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL 1.0。

## 从仓库生成 GLB 和照片

使用 Node.js 18 或更高版本，无需安装 npm 包。保留仓库文件的 LF 换行。从仓库根目录执行，每条命令都使用新目录。前两条只生成模型，后几条重拍照片。选择需要的命令即可。

~~~bash
mkdir -p build/gulou
s=campuses/gulou/campus6
node "$s/mineral6.cjs" build/gulou/mineral-year
node "$s/enamel6.cjs" build/gulou/enamel-year
node "$s/printgate6.cjs" build/gulou/enamel-study
node "$s/printgate6.cjs" build/gulou/enamel-gold Draw
node "$s/printgate6.cjs" build/gulou/enamel-red Glaze
node "$s/proofcoat6.cjs" build/gulou/mineral-study close
node "$s/proofcoat6.cjs" build/gulou/mineral-sign hero
~~~

推荐打开 **Gulou-Hankou-Mineral.glb**，内嵌全部 30 张图，56,311,068 字节。默认规格的 SHA-256 为 `3146d41b583bed5ba2401e80f0b98aa3949560f0fa11b399e3c85e9d05af8a0b`。[逐项校验值](../../../docs/evidence/campus-06/Mineral.json)。可用 Blender 的 glTF 2.0 导入器打开。第一遍用 **Gulou-Hankou-Enamel.glb**，42,095,884 字节。仓库保存生成器、源网页和小幅证据。大型 GLB 在构建时生成。

## 验收边界

- 独立 JavaScript 环境从已发布网页取回精确输入字节。两版 GLB 都实际生成后重新解析。校区位置、15 个网格、79,660 个几何顶点、44,200 个三角面的索引、绕向和属性范围均复核。可贴图表面共 21,796 个三角面，未发现零面积面。米制 glTF 右手系，+Y 朝上、−Z 朝北，根平移为 (−30.35990, −9.30220, 342.85849) m。[坐标规范](../../../docs/assets.md)。套环和滚轮另设 UV 比例。未添加碰撞体和烘焙光照 UV。
- 在 JavaScript 引擎中加载同一组模块，文件和压缩接口由内存适配。第二次从网页生成的两件 GLB 均与首次逐字节一致。拍摄读取实际 GLB 的相机空间三角形、法线、贴图、切线和新增顶点色。用透视校正光栅化、GGX 高光、分层日光深度图、局部地平线遮蔽及几何反射采样。曾见檐口反射的碎线与墙上锯齿状字影，分别改用粗糙度相关的方向采样和近处独立的日光深度图后复拍。属于受控的实时材质参照。与前期 [Blender Cycles 试片](plaster-06.md)使用不同成像流程。未在本轮直接运行 Node 命令行、Blender 导入器、Khronos 校验器、Unity 或 UE5。
- 校门是有限范围的独立模型。不能从局部试片判断整校成片质量。原滚轮之间有几何穿插，分离材质没有改变原轮廓。旧路桩为十边形，近景能看到折线，花盆也重复。现场材料、磨损和颜色未标定，摄影棚日光不对应具体拍摄时间。
