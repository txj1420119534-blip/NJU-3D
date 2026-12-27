# 杜厦图书馆与藜照湖 · 地图尺度候选

本研究用于核对图形、制定实测计划与搭建比例样块。地图轮廓有米制投影，图纸尚缺少独立实测基线。不能据此确定施工轴线、精确门槛、岸线水位、层高或建筑总高。

![两幅图各自投到 OSM 的偏差](map.svg)

## 水平尺度

取 [OpenStreetMap 地图快照](https://api.openstreetmap.org/api/0.6/map?bbox=118.946,32.109,118.962,32.124) 中的[图书馆关系 14737621 v3](https://www.openstreetmap.org/relation/14737621)、[外围 1107356755 v1](https://www.openstreetmap.org/way/1107356755)、[内孔 1107358368 v1](https://www.openstreetmap.org/way/1107358368)、[藜照湖水面 608727939 v3](https://www.openstreetmap.org/way/608727939)及两处入口。此快照的图书馆关系版本日期为 2026-05-21，湖面为 2026-05-22，内外环均为 2022-10-27 编绘的第一版。另读[单关系完整接口](https://api.openstreetmap.org/api/0.6/relation/14737621/full.json)，46 个要素的版本、全部节点坐标与地图快照一致。这两份数据同源。无法从标签确认测量手段或误差。

以 WGS84 经度、纬度为输入，按 EPSG:32650 投影为 E、N 米。图书馆多边形最小面积外接矩形约 132.59 × 98.28 m。东、西两侧外角间的直线距离分别约 97.80、97.19 m，北、南分别约 130.93、132.59 m。北侧两端自西向东相连，相对投影东逆时针约 9.88°，起点真方位角约 81.16°。四边长度均为弦长，无法表达弧面、凹角和挑檐。

外环围合约 11,810 ㎡，内孔约 1,102 ㎡，扣除后平面投影约 10,708 ㎡。与[建设概况](https://lib.nju.edu.cn/gytsg/xlxgjsgk/xlxggk.htm)中占地近 13,000 ㎡、总建面 51,223.8 ㎡和[图书馆服务页面](https://lib.nju.edu.cn/gytsg/gzbj/xlg.htm)总面积 53,000 ㎡的统计范围不同，未按面积反推尺寸。校方称该馆由南京大学建筑设计院设计，目前缺少有明确尺寸的设计院图纸。

建筑与地图水面之间的最短平面距离约 8.04 m，临湖入口点至水面约 9.12 m。南、东侧两点只标 entrance=yes。候选门槛、步道、水岸高度及季节水线应实测。未将入口点写成校园原点。OSM 坐标不与未经转换的互联网地图坐标混用。

## 保留点与敏感性

[仙林校区平面图](https://jjc.nju.edu.cn/60485/list.htm)原图 3544 × 5315，[一层平面图](https://lib.nju.edu.cn/gytsg/gzbj/xlg.htm)原图 1210 × 775。原始读数见[上级配准记录](../README.md)，测点依次为西北、东北、西南、东南、西侧北翼与西侧南翼转角。图像原点在左上角，u 向右、v 向下。两图分别根据 P1、P2、P3 拟合 E+iN = a(u−iv)+b，不串联变换。P4、P5、P6 留作检查。P1 至 P6 的 OSM 标识、拟合参数与残差分量均在输出目录的 study.json 中。

| 来源 | 米 / 像素 | 控制均方根差 | 保留均方根差 | P4 | P5 | P6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 一层图 | 0.15484 | 0.15 m | 3.28 m | 1.48 m | 2.82 m | 4.70 m |
| 校园图 | 0.57686 | 0.38 m | 1.13 m | 1.28 m | 1.27 m | 0.77 m |

改用四个外角拟合后，一层图比例为 0.15548 m/px，西侧两点仍差约 2.95、4.89 m。图面与 OSM 可能分别指向地面层、连廊或上部轮廓。西侧图形不能强制吸附。残差为数源间差异，不能解释为现场误差。建议优先测一条长轴、两个入口的相互位置、两翼外端和湖岸法向距离，另留独立检核点。

## 竖向线索

[校方各层原图](https://lib.nju.edu.cn/gytsg/gzbj/xlg.htm)均为 1210 × 775，[levels.json](levels.json) 记录直链、SHA-256 和标高三角形横线左端像素。读数置信度只评价文字辨认。

| 位置 | 图示约读 | 读数置信度 |
| --- | --- | --- |
| 二层南入口外平台 | 4.750 | 较低，单一标注约五像素高，末两位待核 |
| 三层 | 9.300 | 中等，B 区较清晰，另两处局部与其他线条重叠 |
| 五层 | 18.300 | 中等，A 区较清晰，B 区也有近似读数 |

若以米为单位且共用基准，则三层至五层相差约 9 m。三位小数仅按图面文字记录，原图字号很小。二层外平台不等同室内标高，不能默认三、四、五层等高。一层零点、四层、屋顶与绝对高程留空。仓库仅记录读数、定位与出处。

## 离线复算

在仓库根目录运行。使用 Python 3.12 与项目 GIS 环境。本次使用 pyproj 3.8.0、Shapely 2.2.0。第一步复用[一层图与校图的坐标](../register.py)，第二步读取本目录中的筛选数据，生成 study.json 和 map.svg。两个步骤均不联网、不改写已有结果。

```bash
d=campuses/xianlin/du_xia_01
mkdir -p build/xianlin
run=$(mktemp -d build/xianlin/run-XXXXXX)
.venv/bin/python -I "$d/register.py" "$run/points"
.venv/bin/python -I "$d/metric/metric.py" "$run/points/registration.json" "$run/metric"
```

复核时按厘米四舍五入比较图上残差，原快照应能复现上表。此阈值只用于代码回归。若已有上方地图接口下载的 OSM 原始 XML，可以另存独立候选。两条路径已使用同一份快照验证，输出的地图数据、JSON 和 SVG 逐字节一致。将来地图更新时先复核版本、各节点和环的对应关系。

```bash
.venv/bin/python -I "$d/metric/metric.py" "$run/points/registration.json" "$run/candidate" --xml "$map_xml"
```

## 地图署名

[© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。[library-lake.geojson](library-lake.geojson) 及其衍生地理数据库按 ODbL 1.0 提供，筛选时仅保留轮廓、入口节点、标识、版本和少量地图属性。再分发地图请保留署名、许可和衍生数据获取方式。校方图纸权利归原作者，原图及其放大图均未打包。
