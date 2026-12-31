# 鼓楼 · 砖石与秋草

[工程文件清单](../../../docs/evidence/campus-06/Gulou-Garden.parts.json) · [装配核对](../../../docs/evidence/campus-06/Gulou-Garden.garden.json) · [北大楼墙脚](footing-06.md) · [瓦与漆](gable-06.md) · [材质说明](patina-06.md)

当前静态摄影工程为 **Gulou-Garden.blend**。这是 32 机位的整校场景。每帧切换一次相机。选中相机视图后再按帧号前往观察位置。完整的 Gulou-Garden 文件夹应有 18 个 .blend，缺一不可。复制整个文件夹到本机再编辑。文件夹内的源库由多个工程共用，本次 Cloud 交付目录采用硬链接和内存盘，直接就地修改可能连带影响其他副本。

| 帧 | 位置 |
| --- | --- |
| 1–4 | 爬山虎、红星、北大楼南侧、汉口路 |
| 5–10 | 校史博物馆、木楼梯、东大楼、西大楼、大礼堂外部与门厅 |
| 11–14 | 奠基石、南门、走廊、阅览室 |
| 15–18 | 题年与藤影、低处、回看、沿墙步行 |
| 19–23 | 彩屏、红星折面、瓦当、瓦垄、脊饰 |
| 24–29 | 沿南墙向东、墙基近拍、接缝、反看、转角、草与落叶 |
| 30–32 | 西侧门廊、北面石砌、东翼转角 |

## 从交付文件恢复

这个版本在 745486b 的北大楼基础上更新。站点采用米制，整校的定位、地形、道路、灯光及未补建处的精度见[第六稿场地记录](campus-06.md)。塔顶漆面、石基、藤蔓、室内灯光和季节均含美术推定。骑行机位另见[动态材质](duet-06.md)，两套场景使用不同的运动数据。

已有 Gulou-Garden 目录时直接取用 18 个文件。也可以用先前的 Gulou-06-Blender.zip 加七个材质版文件重新组装。原压缩包 SHA-256 为 `42f557349e2aee112fd4a38982e5945fd75c46a089e245cedc8afeeefda58c08`。使用其中 11 个基础库，保留未采用的摄影母版。另需以下文件共 67,193,289 字节。

- Gulou-Finishes.blend、Gulou-Atelier.blend 提供[公共样板与整校材质](atelier-06.md)。
- Gulou-1919.blend、Gulou-Crown.blend、Gulou-Footing.blend 提供北大楼细部。
- Gulou-Reunion.blend 与 Gulou-Garden.blend 提供两级装配。

压缩包、七个补充文件和核对脚本放在同一目录，或将变量 src 指向包含工程文件的目录。脚本需要 Python 3.11 或以上。可使用仓库副本，也可以将 [gather6.py](../campus6/gather6.py) 和 Gulou-Garden.parts.json 放在同一处。第一次只核验，第二次输出新副本，第三次通过 Blender 重新读取。手动解压时只需把 .blend 文件放在同一处，打开场景无需运行脚本。

~~~bash
set -eu
s=campuses/gulou/campus6
src=build/gulou/six/delivery
.venv/bin/python -I "$s/gather6.py" "$src"
.venv/bin/python -I "$s/gather6.py" "$src" --out build/gulou/Garden-Work
.venv-bpy/bin/python -I "$s/gather6.py" "$src/Gulou-Garden" --blender
~~~

## 从源码生成

按[勒石与塔顶](gable-06.md)和[墙脚](footing-06.md)准备复建目录 d。保留同名记录。第一次生成及装配复验需要本地 JSON，用于核对源库。交付给 Blender 用户的 18 个文件不依赖这些 JSON。

~~~bash
p="$d/Gulou-Garden.blend"
b=.venv-bpy/bin/python
"$b" -I "$s/yardmaster6.py" "$p" --prepare
"$b" -I "$s/yardmaster6.py" "$p"
.venv/bin/python -I "$s/gather6.py" "$d" --index --record "$d/Gulou-Garden.parts.json"
~~~

打开已有的 23 机位场景，用新北大楼和草地对象替换两处引用，再链接砌块与草丛。地形使用原网格。新增九台相机，未引入摄影棚的反射地面和补灯。合并前后对照原有对象集合，复测汉口路标线、塔顶、墙体和草根。在多重链接中个别构件的世界矩阵缓存为空，改为沿原父链组合变换之后再对照 22 个网格摘要。所有摘要都必须吻合。

Blender 4.5.16 LTS。场景直接拥有 4,475 个对象，含集合实例和相机。保留 17 个链接库，18 个文件合计 883,090,457 字节。装配峰值约 3.30 GiB，重新读取约 3.19 GiB。分别从基础包加七件、展开的文件夹两条路径逐字节核对。另将这 18 件单独放在新位置，不带源码和检查记录，用独立的 Blender 进程逐库核对路径与文件尺寸，再核对 32 帧的实际相机。峰值约 3.26 GiB。

以上是工程完整性检查。视觉依据包括已检查的[原整校材质试片](patina-06.md)、[塔顶五组](gable-06.md)和[墙脚局部](footing-06.md)。完整整校光照需另拍，尤其应沿墙回看和检查山墙门廊。可选的 `--near` 只用于减少同时在场的物体，不会保存筛选过的场景。Unity、UE5 和实际摄影机参数待核对。
