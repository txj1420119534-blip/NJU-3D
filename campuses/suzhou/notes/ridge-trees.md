# 从天枢楼看庄里山 · 2026-12-31

![从天枢楼西侧、山林和东区上空核对两版模型](../evidence/ridge-trees.jpg)

[网格、图线断面与 RGB 摘要](../evidence/ridge-trees.json) · [西侧入口回装](west-garden.md) · [建模与地图许可](../survey/NOTICE.txt)

## 西望时看到了什么

把[西侧入口](https://github.com/txj1420119534-blip/NJU-3D/commit/8d399cbbb9ced73b3d6eed249ac1466f0432afb7)装回完整校园后，从步道和山脚看到了本来给极远景使用的冠块。对照[校方 G07 宽幅全景](https://njusz.nju.edu.cn/_t2379/ff/1f/c68185a851743/page.htm)和 [G08 右侧山林](https://njusz.nju.edu.cn/_t2379/ff/20/c68185a851744/page.htm)，可见山脊深浅不一的树丛和参差的亮部，没有原模型那么整齐的棱边。参考图只用来判断色调和枝叶密度，未推定树种、单株位置或物候，也没有收录原图。

- 在回装版上按 560 × 315 的 3D 相机第一命中核算。GardenWay 有 6,507 个像素对应 62 株低细节山林树，轴向深度约 55 到 147 米。At58 有 12,735 个像素，137 株，最近轴向深度约 21 米。LinkG08 更远，约 442 米起。此处的 G08 机位取自模型，照片编号的对应以[来源表](../survey/README.md)为准。
- [重建](../porch/wood.py)延用基干和每株的变换，读取原树冠各团块的顶底，建立主枝、次级冠丛、辐射叶簇和下垂短梢。向阳处稍亮，林内偏青绿。同步调整校外背景林，保留步道旁的精细树、岸边柳树和院士林小树。13 组 5,393 株共用原型。重读比较基干顶点、面、材质和所有实例记录，所有新顶点均在旧局部包围盒内。其余构件、相机与 6,330 个动态机位不变。
- 整校网格 `ce94f88fd93f65215799168f880e1b31e7e05d80fa003d1d5929a3ae77cb9d77`，场景目录 `7a177f9508251ada67dd6906d08b852ad6722986659f7f7e7ac9797f7588ec1c`。保留 1,129 个原型、48,700 次放置。源三角面 8,966,339 个，增加 50,632 个。实例展开 103,176,404 面，增加 20,241,448 面。SJ01 网格 195,716,084 字节，增加 1,591,312 字节。浏览器仍须独立测距离分档和实际提交的面数。
- 逐幅查看上图三组和原版的西侧入口临街、俯看树洞、沿路北望机位。拟合时未移动行人的视点。林间下坡侧和天际线的棱面明显减少。叶面是可编辑的几何概括，近处未逐叶测绘，薄叶和树丛逆光处仍有采样噪声。

## 小地图与路面一致性

上一版中沿山路沥青网格已修正，小地图还在抽取早期的中线。将同一条横移样条用于 `meta.routes_xy` 中 `east_inner` 的图线，原始 OSM 数据和两端坐标不变。仅在影响段加密，保留整条曲线既有样本的奇偶顺序。道路来源为 OpenStreetMap 贡献者的 [1597405504](https://www.openstreetmap.org/way/1597405504)，数据库衍生数据沿用 ODbL 1.0。

[复验](../porch/woodcheck.py)按建筑局部 y = −5.5 至 144.75 米，每 0.25 米与沥青三角面求交，以两边界 x 的中点为准。网页会隔点取值，并将格网坐标舍入到分米。

| 602 个断面 | 线偏出车道 | 均方根偏差 m | 最大偏差 m |
|---|---:|---:|---:|
| 旧目录 | 374 | 4.871 | 7.327 |
| 旧小地图 | 375 | 4.873 | 7.365 |
| 新目录 | 0 | 0.015 | 0.053 |
| 新小地图 | 0 | 0.026 | 0.077 |

这些数值只反映图线和模型之间的偏差。整校水平配准的不确定性另见[来源表](../survey/README.md)，不据此对真实道路放样或导航。

## 再现

以下 `parent` 指上一版完整回装的 `site` 目录，`ray` 为 [Embree 4 渲染器](../film/compile.sh) 的实际路径。在仓库根目录执行。需在 `build/suzhou/` 新位置输出，避免复用前次的网格、导航或渲染结果。

```bash
set -eu
z=campuses/suzhou
p=.venv/bin/python
t=$(mktemp -d build/suzhou/wood-XXXXXX)
n=$t/install
"$p" -I "$z/porch/wood.py" "$parent" "$n"
"$p" -I "$z/campus/check.py" "$n/site" --report "$n/check.json"
"$p" -I "$z/porch/woodcheck.py" "$parent" "$n/site" "$n/wood.json"
paired_views() {
  "$p" -I "$z/film/frame.py" "$ray" "$1" "$2" GardenWay At58 EastAir -w 744 --height 418 -s 5 -j 1
}
paired_views "$parent" "$t/before"
paired_views "$n/site" "$t/after"
"$p" -I "$z/porch/woodproof.py" "$parent" "$n/site" "$t/before" "$t/after" "$n/proof"
```

两批相同参数的 744 × 418 图用 Embree 4.3.3 单线程各 5 样本。图板文字采用 Noto Sans CJK SC。二次网格生成、整校检查和修订组三张实渲约 109 秒。4 核、16 GiB，另有主片和整校图集并行，不能用两轮不同的墙钟时间比较性能。构建后 `bash tools/storage.sh --list` 显示 build 20,112 MiB、余 10,254 MiB，累计容量提醒退出 1，未删除原件。GitHub 仅收复建源码、说明、三组对照及数值记录，完整制品在当前 Cloud。改后全图导航、WebGL、Blender 及 GLB 回读另验。未实测 Unity 或 UE。
