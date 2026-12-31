# 苏州 01 · 在 QGIS 里复核位置

[图层说明与坐标换算](readme.txt) · [逐程回放](../guide/README.md) · [平面和剖面](../sections/README.md) · [格网依据](../survey/README.md) · [数据署名](../survey/NOTICE.txt)

![完整工程换目录后，QGIS 显示两区 59 个校图编号与实际导览线](../evidence/geo-campus.jpg)

**查看两区。** 解开 `Suzhou-GIS.zip`，保持同级文件不动，用 QGIS 打开 `Suzhou.qgs`。起始画面朝北，西区在左。原校图编号为红圆，绿三角表示可双向抵达的模型站位，沿青线查询可见逐步高程。用编号查询时可分别筛选 `map_marks`、`walk_starts` 和 `cameras` 的 `no` 字段。例如 14 号中庭取景点与站位水平相距 9.05 m，起步点移到了草坪北侧的铺地。

**核对剖面。** 只勾选 06、07、08 和 14，放大南雍楼。由剖切线的 `code` 转到 PDF 的同号图纸，或在 CAD 打开同名 DXF。橙色方块按井道标注，选中同一 XY 可查询各停站高度。报告厅和负层的高度、梯位、实际用途仍需现场复核。按需打开 10 号图层，虚拟摄影机至观测目标的连线可能被树、挑檐、百叶等挡住。按来源和局部解算分组读 `px_error`，不要跨画幅合并不同单位尺度的误差。

![七院与 5 部模型电梯在 12 道剖切线中的位置](../evidence/geo-nanyong.jpg)

## 复建与读回

从同一整校的网格、站位、正射、[相机取点](../atlas/picking.md)、35 张切图和 3422 程[回放结果](../guide/README.md)开始。下例在仓库根运行，`r` 指本次全套结果，`cuts` 指含 `index.json` 的切图目录。缺少 `qa/calibration.json` 时，先在尚未使用的 `qa/gates` 评估七组观测。源照片不参与下列计算。

```bash
z=campuses/suzhou
q="$r/qa"
p=.venv/bin/python
mkdir "$q/gates"
for name in linkfit canopyfit roadfit bamboofit poolfit screenfit
do
  "$p" -I "$z/survey/$name.py" "$r/site" "$q/gates/$name"
done
"$p" -I "$z/survey/riverfit.py" "$r/site" --strict --output "$q/gates/riverfit.json"
"$p" -I "$z/atlas/calibration.py" "$r" "$q/calibration.json"
```

前两步用带 GDAL 3.10.3 和 QGIS 3.40.6 Python 模块的系统解释器。QGIS 使用隔离配置和离屏渲染。请使用新建的子目录，保留先前结果。

```bash
/usr/bin/python3 -I "$z/geo/export.py" "$r" "$cuts" "$q/geo"
/usr/bin/python3 -I "$z/geo/project.py" "$q/geo" "$q/map" "$r"
"$p" -I "$z/geo/release.py" "$r" "$q/map"
```

- `export.py` 依据 `Both` 相机写入像素角点变换，逐通道比较 TIFF 与源正射 JPEG 解码后的 11,798,080 个像素。原点为南雍楼北门门槛，XY 使用 EPSG:32651。地面 9 个独立道路点的校验 RMS 为 18.831 m。Z 是建模用相对高，未设竖向基准。请勿用作现场导航。
- `project.py` 把数据、工程和内部样式附件复制到另一目录，新建读取进程内的 QGIS 项目，核对 13 层矢量与表格和 1 层栅格的来源与可用性。实际读取 204 条有向折线的 426,002 个 XYZ 顶点（425,798 步及 204 个起点）、59 个起点和 6330 个摄影机位置。减去格网偏移再与源数据比对，最大差约 2.34×10⁻¹⁰ m。此差只衡量存储精度。地图上的 59 个编号和局部图的七院、五梯均在重开后重新排注。
- `release.py` 限定可入包文件。首轮 `Suzhou-GIS.zip` 为 26,854,232 B，11 项 CRC 和 SHA-256 通过，摘要 `2eb2996662c12b6e54583493c8719189f5cb8c48e8e2032fd270793c5bc6c16e`。详细哈希见 [验收记录](../evidence/geo.json)。QGIS 层 ID、附件名和保存时间会随复建而变，验收时重查数量、坐标和来源。

## 增订本 n8 的切图复位

[平剖面](../sections/README.md)增加天枢楼与文正楼。增订本 08 图层有 24 道剖切线，09 图层有 24 个平面范围。南雍楼、图书馆、十七食堂和两栋增补建筑都用同一格网。按 `code` 列查找图纸编号。要看入口两栋，在 08 图层筛选 `"asset" IN ('tianshu','wenzheng')`。G1 至 G4 属天枢楼，H1 至 H4 属文正楼。竖剖线第二个端点对应图纸右侧，平面边框表示切图范围。

### 只验切面位置

先按[整校更新](../porch/README.md#远景与完整装配)和[切图](../sections/README.md)设置 `n8` 和 `cuts`。以下命令不需要影片或图册。单独输出两个图层的试验件，完整 GIS 工程另行生成。

```bash
z=campuses/suzhou
nq="$n8/qa"
/usr/bin/python3 -I "$z/geo/checkdrawings.py" "$cuts/index.json" "$n8/site" "$nq/geo-cuts"
```

[逆算程序](cutcheck.py)直接读 GeoPackage 的三维几何。减去 UTM 原点和楼栋锚点，扣除楼栋及局部剖面的旋转，对照每张图的方向、平面标高、截面边界和绘图坐标。平面外环允许改变起点和绕向。竖剖必须从图左到图右。用十七食堂 F1 的斜剖检验附加转角。标签、索引和标高也要一致。

[试验记录](../evidence/geo-drawings.json)覆盖 48 个竖剖端点和 120 个平面外环顶点，含闭合点。最大数值偏差约 2.33 × 10⁻¹⁰ m，来自坐标表示和变换。9 个负例分别改动角度、楼层标高、锚点、切面偏移、图号、图框、校图编号、切线方向和末点 Z，均被检出。独立用 QGIS 的 WKB 再读得相同结果。此检查只比对图纸和模型，路网定位误差仍按 18.831 m 理解。

### 装配更新后的全校工程

需要同一版 `site`、`starts`、`ortho`、`qa/calibration.json` 及完整回放结果。设 `routes` 为含 `pathways.json`、`verify.txt` 和 `final-guide.json` 的同一目录。新版的 204 条有向线共含 426,180 个行走步点和每条线起点各 1 个。回读同时检查 59 个起站、6,330 个摄影机光心和上述切面。旧版的 425,798 个步点单列核验。

```bash
/usr/bin/python3 -I "$z/geo/export.py" "$n8" "$cuts" "$nq/geo" --route-dir "$routes"
/usr/bin/python3 -I "$z/geo/project.py" "$nq/geo" "$nq/qgis" "$n8" --route-dir "$routes" --cuts "$cuts"
.venv/bin/python -I "$z/geo/release.py" "$n8" "$nq/qgis" --route-dir "$routes" --cuts "$cuts"
```

预览的取景根据实际筛出的剖切线范围计算。固定窗口试渲曾截掉 G4 东端约 1.05 m。修正后各端点距取景边缘至少 14 m。入口图保留全部 8 个剖号，南雍楼图保留 12 个剖号、7 个院名和 5 个电梯站名。出图筛选只在内存中使用，会在关闭前恢复全体 24 道剖线。
