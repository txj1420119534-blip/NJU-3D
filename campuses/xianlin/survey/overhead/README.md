# 仙林校园正射图与高度核查

从[影片准备阶段](../../BUILD.md#漫游与分段续算)的网格、纹理、间接光缓存和实例生成。俯视图适合检查塔楼、屋顶、树冠、台阶、连廊与底图的相对位置。所有数值都来自模型，勿作现场测绘使用。

## 打开与判读

先读 `View.jpg`。配合[校园地理底图](../GIS.md)，在 QGIS 中打开 `Xianlin.qgz`，再加载本包的 `Campus.tif` 和 `Heights.tif`。彩色图层放在底图上、工作轮廓和道路轴线下。将轮廓设成半透明或仅描边。高度图层用单波段模式，点击识别要素可同时查看四个波段。可单独在图册中用“正射”“叠图”浏览彩色版，保留 `index.html` 旁的 `Nadir` 目录。

- 水平坐标为 EPSG:32650，像元行从北往南，列从西向东。全幅覆盖局部 X [−994, 626]、Y [−640, 1420] 米。局部原点见 `Nadir.json` 的 `origin`。地铁外景与远山有部分在图外。
- `Campus.tif` 在像元内分布多条光线，固定太阳方位角 211.676°、高度角 42.718°。风相位取零。包含静态车辆、栏杆、玻璃与植物，省略移动演员及喷泉粒子。水面反射、透射和阴影会让颜色与第一个交点所属物体不同。
- `Heights.tif` 的 1、2 波段分别为正上方向下首先碰到的静态表面与建筑构件。相同像元中心各发一条射线。以厘米整数记录，−32768 为缺测，除以 100 得模型米制 Z。Z=0 沿用杜厦一层。第 3、4 波段为对应网格编号，从 1 开始查 `Nadir.json` 的 `names`，0 表示未碰到。按原型筛选的建筑构件包含部分连廊、台阶、挑檐及外墙字牌。遇到树冠、玻璃、透明叶片时第一层交点可能与视觉遮挡不同。
- [地理包](../GIS.md)内的 `Ground.tif` 只表达整平处理后的地形。它与两个表面读数含义不同。0.25 米是正射图采样间距，1 厘米是数据量化单位。实际高程仍受低分辨率高程数据、道路坡面与推定水位限制。
- `Gaps.json` 保留第一层无交点的行列（从 0 起）、局部 XY 与最近一块地面三角形的投影距离。距离用双精度平面计算，略去垂直侧边。距离为零时像元中心已经落在地面网格的投影上。无论距离大小均不填补。仅建筑波段缺测通常表示空地。
- `Inventory.json` 逐面计算 159 个工作轮廓、6 处水面，沿 453 条道路和 22 段桥线按不长于 2 米的等分段中点读取首个表面。检查表保留引用的 GeoPackage 和栅格摘要。桥下、树下和楼体内的中心线只能观察到上层表面，无法据此推断路面无障碍或桥下净高。

### 建筑统计

以像元中心严格位于工作轮廓内为准，扣除孔洞。建筑构件超过或达到该面 `platform_z` 加 1.8 米的采样点，除以全部采样点，得到 `fraction`。中位数与第 95 百分位也只统计这些点。另列 0 至 1.8 米（不含上限）的低构件和高出建筑构件 10 厘米以上的遮挡数量。工作轮廓变更处另列未调整的底图结果。软件不按产权判断构件归属，内院、连廊、隔壁屋檐都可改变统计。覆盖率不能用作还原率或工程完成度。

[敬文塔前](../../east/README.md#塔前第二个轮廓)这类低覆盖点需看实景和构件清单。杜厦二层轮廓与屋面、28 至 30 幢工作轮廓与楼体都共享部分几何输入，调整后覆盖增加可以用于自检，不能替代独立测量。

## 仙林 01 全幅读回

工作版每米 4 像元，6480 × 8240，颜色每像元 8 条光线。两张 GeoTIFF 的西北角为 (683455.827971, 3556390.995897) m。GDAL 核对了坐标系、图幅、方向和像元尺寸。下列统计来自含本地题名的装配，公开版重跑时首个交点可能不同。

- 53,395,200 个像元中有 5,387,542 个碰到建筑构件。完整表面与建筑构件相交时，未发现建筑物高于完整表面的反常值。两者并非独立高程源。
- 476 个像元的垂直探针无交点。最远的一个离最近地面三角形的水平投影约 4.03 mm。缺测点保留原值，着色与探针独立。159 个工作轮廓内及道路线、桥线取样均无缺测。六个水面合计有一个，位于 w99814416 边缘的 (−415.375, 32.125) m。
- 杜厦在工作轮廓内取 173,889 点。高出整平面至少 1.8 m 的结构覆盖比例从原底图的 88.71% 变为 100%。敬文的塔前附属轮廓内共 3,700 点，3,541 点落在低构件上，中位数高 0.81 m。还有 44 点碰到塔体等较高构件。切勿把少量高点的中位高度直接用作楼高。

## 复建

在仓库根运行。沿用构建指南中的 `x`、`work`、`out`、`movie`、`dest`、`p` 和[地理数据生成步骤](../README.md)的 `gis`。先完成 `tour.sh prepare`，无需等待影片。需要 Embree 4、C++17、OpenMP、Zstandard 命令行和 GDAL。数据与声明应对应同一次总装。

```bash
over="$x/survey/overhead"
job=$(mktemp -d "$work/overhead-XXXXXX")
g++ -O3 -ffast-math -march=native -fopenmp -std=c++17 -Wall -Wextra -Wno-unused-parameter \
  -I"$movie/compiler/bin/includes/usr/include" "$over/nadir.cpp" -l:libembree4.so.4 -o "$job/nadir"
export OPENBLAS_NUM_THREADS=1
"$p" -I "$over/nadir.py" render "$job/nadir" "$out" "$movie" "$job/rows" \
  --threads 2 --samples 8 --ppm 4
"$p" -I "$over/nadir.py" assemble "$job/rows" "$job/product" --movie "$movie"
"$p" -I "$over/inventory.py" "$job/product" "$gis"
```

可先在新目录用 `--samples 0 --ppm 1` 只做高度检查。也可用 `--bounds -224 -144 224 208 --samples 2 --ppm 2` 检查杜厦与藜照湖，中途试跑使用 `--limit 2`。局部范围不能执行全校轮廓清点。每 256 行单独压缩、校验，沿用同一命令去掉 `--limit` 续算。输入、程序、范围、采样或处理器变化时更换目录。合并后回读所有高度与编号，逐字节对照。请检查 `void_over_1cm`、`excess_pixels` 和 `excess_cm`，后两项用于追查建筑层高于完整表面的异常。

```bash
# 在生成图册索引前放置浏览版
"$p" -I "$over/tiles.py" "$job/product" "$dest"
pkg="$job/Xianlin-01-Ortho"
mkdir "$pkg"
cp "$job/product"/{Campus.tif,Heights.tif,View.jpg,Nadir.json,Gaps.json,Inventory.json} \
   "$dest/NOTICE.txt" "$pkg/"
cp "$over/README.md" "$pkg/Ortho.md"
"$p" -I "$x/archive.py" "$pkg.zip" --ortho --create "$pkg"
```

地图数据 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。其余数据、标识和纹理分别遵循附带声明。含受限素材的图册、影像或模型只在有权使用的私有环境中查看。本文的相对文档链接以[项目源码目录](https://github.com/txj1420119534-blip/NJU-3D/tree/dev/xianlin/campus-01/campuses/xianlin/survey/overhead)为准。
