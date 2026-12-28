# 仙林一期测图

地图只锁定空间关系。高程为平滑地表趋势，最终平台、台阶、路口和水岸需由总装调整。校图上的图标和文字不能直接当作实测轮廓。

## 离线复建

在仓库根目录执行。入口始终使用新的输出目录。锁定的开放数据已备齐，离线不访问学校或 OSM。

```bash
mkdir -p private/xianlin/01
run="$(mktemp -d private/xianlin/01/survey-XXXXXX)"
src=campuses/xianlin/survey
.venv/bin/python -I "$src/build.py" "$run/map"
```

运行得到 `vectors.json`、`elevation.json`、`report.json`、`checks.json`、`NOTICE.txt` 和原创校核图 `control.png`。如果只需要投影数据，改用 `vectors.py "$run/map"`。可给 build.py 加 `--verify-map /本地路径/campus.jpg` 核对校图 SHA-256。未提供原图时仍重新拟合已记录的数值观测，报告中的 checked_original 为 false。

- 坐标原点沿用[杜厦测图](../du_xia_01/metric/)，以 OSM 入口 n1985941955 为零点。WGS84 投影至 EPSG:32650，减去东 684449.827971、北 3554970.995897 米。X 向格网东，Y 向格网北。地形索引按 Y 从小到大排，每行按 X 从小到大排。用 `terrain.sample()(x, y)` 双线性取值，不做越界外推。水位用 `terrain.water(grid, x, y)`，仅适用于六个校内水面。
- `xianlin.geojson` 是经纬度输入。输出 `items` 各项为 id、kind、tags、date 和局部米制 geometry。形状沿用 GeoJSON 约定，不能再按经纬度读。点、线、面分别为 Point、LineString、Polygon。面逆时针，内孔顺时针，各环闭合。断开的同源几何按面积或长度排序，续接 .2 等后缀。源版本和最后编辑日期在输入属性中，日期不能用来判断建成年份。
- OSM 校界 w89910837 第 25 版，2026-01-28，面积 1,450,567.69 平方米。校界有通往天文台的狭长部分，南雍山林地大部分在界外。校外视景单列，不能把缓冲区计入校园面积。
- 校内共 160 个建筑面、41 个内环，足迹并集 289,213.63 平方米。25 幢 w448907846 修复了约 0.03 平方米自交尖角。化院旧面 w609155592 的 421.8 平方米已被 w609088088 覆盖，投影时标为 reference 供查证。其余建筑相交碎片合计约 0.14 平方米。校内 geometry 不能仅凭点名补楼，也不能重复铺满底层内院。
- 道路取中心线，453 段 road、22 段 bridge、4 段 tunnel。桥梁 role 分 deck、boardwalk、skywalk，分别 17、2、3 段。地面路面和水面分开生成。两处田径场的内场各有足球场面，第二场的外圈还须扣除内场。梦川 stream 仅为河道轴，不要当作额外水面。水面 w99814416 剔除与藜照湖、菜根潭重复的范围后拆分。六个水面互不重叠，总面积 26,215.65 平方米。香雪海公园范围内水体已包括在梦川中。
- 在 `context/` 下读可选远景。vectors.json 为校界外扩 450 m 的建筑、道路、水体等，主列表有 201 个建筑面、93 条路、11 处水面，另含地铁 2 号线、桥、隧道、溪流和暗渠。extensions 为校内长线裁切后的 18 条余段，唯一 ID，与旧端点吻合。woods.json 是同域校外林地遮罩，24 面，合并约 82.83 公顷。新旧道路交界保持同一 Z，桥单独抬高，隧道需要切开地表，不能用深色地面替代入口。地铁线路需按层级单独判断。
- `build.py` 检查杜厦、藜照湖与两入口点的旧版经纬度几何，校验投影、面环、重合面积、校门接路、远景续线接头与采样覆盖。首轮校验通过。变更 OSM 要同步检查语义、纠偏清单与高程掩膜，不能仅更换哈希。

## 校方核验

[基本建设处 2022 年 6 月导览图](https://jjc.nju.edu.cn/60485/list.htm)为 3544 × 5315 像素。control.py 在原图估读区域中心，以投影面的几何重心为对应点。8 点平面相似变换，尺度 0.557711 米/像素，图上向右方向相对格网东逆时针 1.123°。拟合 RMS 9.83 米。另 27 个保留点 RMS 11.34 米，中位 9.60 米，最大 22.28 米。此数包含画法简化、估读和底图偏差，不能作为大地测量精度。校核图中绿点用于拟合，橙点保留，线段以原比例画出导览图相对 OSM 的偏移。建筑轮廓没有为减小残差而拉伸。

2022 图漏掉的宿舍由[资产管理处 2025 年 10 月图](https://zcc.nju.edu.cn/dzdt/xlxqdt/index.html)核对。28 至 30 幢在太学路北，原 OSM 仍有两处旧用途，采用[独立试放方案](../science/dorms.py)。[保卫处通知](https://bwc.nju.edu.cn/01/31/c64533a852273/page.htm)确认南门四条机动车道及两侧步行通道。东、西门可通行，天启路和远东大道北口仅有地图节点。更多冲突见 [corrections.json](corrections.json)，均与原始测图隔离，其中两个试放盒只检验空间容纳度，不能代替实景建模。

## 相对地形

校区 `elevation.json` 步长 20 m，93 × 115，原始 GLO-30 的采样间距约 26 × 31 m。原点所在像元 36.052 m，受附近屋顶及植被影响。将建筑外扩 13 m 排除后，从最近 88 个有效样本中计算两种距离权重分位数。平地用尺度 46 m 的 30% 分位，山坡向尺度 29 m 的 47% 分位过渡。滤波后原点 16.149 m，再按同一点统一归零。3618 个校内节点的梯度 P95 约 21.56%。两个水池、藜照湖、菜根潭及梦川的水位均为衔接假定。低洼处需实测水位、路拱、桥下净空和台坎。

[USGS SRTM](https://s3.amazonaws.com/elevation-tiles-prod/skadi/N32/N32E118.hgt.gz) 和 [JAXA AW3D30](https://doi.org/10.5069/G94M92HB) 只用于独立地形对读，经同等处理后分别归零，不参与生成。相对 GLO-30 校内高差绝对值的中位分别 2.03、1.65 m，P90 分别 6.47、4.59 m。西北宿舍区中位分别 5.19、3.22 m，P90 分别 14.13、12.76 m。建设前后高差和树冠均可能造成大偏差。不可凭地形模型判断建筑层高。

`context/horizon.json` 同原点，边界为 ±8 km，步长 80 m，201 × 201。跨东经 119° 拼接两张 GLO 瓦片，降低孤立屋顶影响，保留连续山脊。校内外 160 m 过渡。采样时在主网边缘渐变至外网。远景范围约 −16.42 至 +294.30 m，适用于远山轮廓，建筑脚下另做找平。

## 开放数据更新

按 [NOTICE.txt](NOTICE.txt) 保留地图和高程的适用声明。地图及派生数据库遵循 ODbL 1.0。地形衍生自 Copernicus GLO-30-F，发布成果时须附署名和免责声明。校方原图及 VR 仅在本地观察，不随工程发布。严禁提交包含贡献者、版本编辑人信息的 OSM 原始 XML。

两份 OSM API map 原件用 `vectors.SOURCE` 与 `context/extract.py` 中的 SOURCE，分别归档为私有 campus.osm 和 outer.osm。2026-12-27 取得的两份 SHA-256 依次为 `8c33ac4dc8645d8884e95a99e6b956674ddbf70c7ddf9761de863840c644983a`、`aea0c2c7b18b8db9f14faf2826695cb4e1a65e4b45c2ca2ae7d8f1cc8927cf55`。在线数据会变化，离线复建不依赖这两份私有文件。GLO-30 东西两块的公开下载地址与哈希在 horizon.json 的 source、sha256 中。

如有原始资料，在新目录单独生成候选。先人工复核 campus.geojson，再以已审核的同目录 xianlin.geojson 投影。levels.py 可追加 `--srtm` 和 `--aw3d` 参数另存比较摘要。

```bash
.venv/bin/python -I "$src/vectors.py" "$run/campus.geojson" --xml "$raw/campus.osm"
.venv/bin/python -I "$src/context/extract.py" "$raw/outer.osm" "$run/district.json"
.venv/bin/python -I "$src/context/woods.py" "$raw/outer.osm" "$run/woods.json"
.venv/bin/python -I "$src/levels.py" "$raw/E118.tif" "$run/trend"
.venv/bin/python -I "$src/context/ridges.py" "$raw/E118.tif" "$raw/E119.tif" "$run/ridges.json"
```

## 复核模型的 QGIS 工程

先按[仙林构建说明](../BUILD.md)生成 `out`，需要摄影图层时另生成 `movie` 和全景目录。坐标、各层含义、铺装预留和标高限制见 [GIS.md](GIS.md)。地形及模型数据采用[随附许可与署名](NOTICE.txt)。

导出需 GIS 虚拟环境和 GDAL 的 `ogr2ogr`、`ogrinfo`、`gdal_contour`。已测 GDAL 3.10.3。可选的制图阶段使用与 QGIS 配套的系统 Python，已测 PyQGIS 3.40.6。不要把这些绑定装进 Blender。下面示例在仓库根目录运行，变量沿用构建说明。省略 `--cut` 可跳过摄影线和起点，省略 `--stations` 可跳过全景站。

```bash
gis="$work/geo"
"$p" -I "$x/survey/gis.py" "$out" "$gis" \
  --cut "$movie/edit/cut.json" --stations "$dest/stations.json"
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -I "$x/survey/qgis_project.py" \
  "$gis" --preview "$gis/Preview.png"
```

生成器逐点回读 GeoPackage（含高程），重读栅格所有像元并复核像元中心，独立检查图层名、投影和要素数。GeoPackage 与 GeoTIFF 可以单独使用。另建干净目录发布时，排除 QGIS 生成的辅助文件，再从归档切换位置重开，检查相对路径。

```bash
pkg="$work/Xianlin-01-GIS"
mkdir "$pkg"
cp "$gis"/{Ground.tif,Xianlin.gpkg,Xianlin.qgz,check.json,Preview.png,NOTICE.txt} \
  "$x/survey/GIS.md" "$pkg/"
"$p" -I "$x/archive.py" "$pkg.zip" --gis --create "$pkg" --extract "$work/moved"
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -I "$x/survey/qgis_project.py" \
  "$work/moved/Xianlin-01-GIS" --check --preview "$work/reopened.png"
```

请核对地形坡向、地标文字、校界、模型轮廓与底图的差异。字库与排版引擎变化可能导致标签位置不同。空间书签可以分别复核南门、杜厦、体育馆、生活区、西门和天文台。QGIS 提供空间工作底图，A2 剖面和 Blender 工程用于看实际切线与实体遮挡。

若需核对树冠、屋面和底图的相对位置，可继续生成[模型正射图和四波段高度记录](overhead/README.md)。
