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

## 来源

[Poly Haven](https://polyhaven.com/license) 的参考材质采用 CC0 1.0。清单逐项列出作者、原始链接、物理范围、通道、校验值和均值。色彩按 sRGB 解码，其余图为数据。参考扫描来自不同地点，不能据此认定现场使用了某一牌号的石材、金属或皮革。公开演示保留[底图与高程署名](../survey/NOTICE.txt)，原始贴图、外部照片、题字输入和含受限内容的工作副本留在本地。
