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

### N8 整校复验

2026-12-31 UTC，在 `6700bf5` 基础上复建。[N8 验收记录](../evidence/geo-n8.json)收录整校网格、QGIS 工程和图版摘要。页首两张图为 H 版。下图是本次 QGIS 对增订本的实际输出。背景由 N8 三维模型垂直正射生成，© OpenStreetMap contributors，地形及其他来源见[数据署名与许可](../survey/NOTICE.txt)。

![天枢楼与文正楼，G1 至 G4、H1 至 H4 八道剖切线](../evidence/geo-entry-n8.png)

- 59 个校图编号、59 个起步点和 59 个取景点分层保留。全体 3,422 组有向行程在沙盘同版算法中走了 31,076,076 步。地图以 204 条有向线和行程索引复用几何。线段共 426,384 个顶点，包含各段起点。摄影机轨迹的 6,330 行保存设计位置，不能据此判断成片进度。
- 第 10 层 `observations` 新增对位时所用的图幅和两组二维读数。原版验收表把总数固定为 311，第一次在 N8 上拒绝出包。现按版核对 311 或 498 条，按相机、研究组、读点名和构件共同识别，不依赖顺序。N8 中解算 309、留出 175、复读 14。116 条命中前景，留出中 137 条可见。核查入口摄影时可按 `"study" = 'porch' AND "role" = 'held' AND "blocked" = 0` 过滤。G14 复读点用 `"role" = 'reread'` 选出。
- QGIS 3.40.6 将工程换目录重开，检查了每条视线的两个 XYZ、最近遮挡物、点名、级别、原图读数和投影。最大端点存储差 2.33 × 10⁻¹⁰ m。由已舍入行列重算像面距离与源记录的差最大 0.00665 px。两者都是文件往返差，路网平面 RMS 仍为 18.831 m。另用 GDAL 3.10.3 读实际 GeoPackage，倒序重测，并在内存改坏坐标、语义和顺序对应关系。[H 版 21 例](../evidence/geo-test-h.json)与 [N8 版 29 例](../evidence/geo-test-n8.json)均被拦截。
- 目视检查 Campus、Nanyong、Entrance 三幅正射底图和叠图标注。修正字段后再次出图，三图与首次复核版逐字节一致。整校图有 59 个编号，近图有 7 个院名、5 个电梯名及两组共 20 个剖号。三幅 PNG 可脱离 QGIS 查看。未实测场地，未测试 Unity 或 UE。
- `Suzhou-GIS.zip` 为 27,377,981 B，12 个文件逐项核验。SHA-256 为 `571fc09866756c1c77d8cf7481ffa1b438b394a10e77fc63f111333f46f87271`。生成用的两套 GIS 工作目录合计约 175 MiB，首份未出包，全部与压缩包一起留在 Cloud。

下例可直接检验解压后的目录，需保留生成该包的整校 `site` 和 `qa/calibration.json`。使用一个未占用的输出文件。

```bash
/usr/bin/python3 -I "$z/geo/checksights.py" "$n8" "$unpacked" "$nq/sight.json"
```
