# 苏州 01 ｜ 从整校网格复切平面与剖面

这套线稿可用来逐面检查模型。模型高度、房间划分和设备布置含推定，不适合作为竣工图、测量成果、通行或工程安全依据。原图、照片、视频不随线稿分发。外形依据及限制见[资料记录](../survey/README.md)和[跨层路线](../notes/levels.md)。

## 建筑坐标

整校零点在南雍楼北入口，X 东、Y 北、Z 上，单位米。每幢的坐标轴取自分栋 Blender 项目。索引的 `anchor = [X0,Y0,Z0,a]` 中，a 是从局部平面旋到整校平面的逆时针弧度数。

```text
X = X0 + x cos a - y sin a
Y = Y0 + x sin a + y cos a
Z = Z0 + z
```

| 图号 | 截面 | 纸面向右 | 纸面向上 |
| --- | --- | --- | --- |
| N01–N09、L01–L08、C01–C02、T01–T03、W01–W02 | 楼面参考高度上 1.21 m | 局部 +x | 局部 +y |
| A1–A4、D1–D2、E1、G1–G2、H1–H2 | 固定局部 x，望向 +x | 局部 −y | +Z |
| B1–B6、E2、F2、G3–G4、H3–H4 | 固定局部 y，望向 +y | 局部 +x | +Z |
| F1 | 沿河两厅斜剖，固定旋转后的 x′ | 局部东南方向 −y′ | +Z |

十七食堂首轮 F1 固定局部 x，只截到北厅和平台。修订后将剖切坐标轴从建筑坐标逆时针旋转 arctan(0.60)，令 x′ = (x + 0.60 y) / √1.36 = 5.86 m，贯穿两座错开的梯形厅。横向跨度从约 26.5 m 变为 96.8 m。纸面横坐标 u = −y′ = (0.60 x − y) / √1.36。索引里只有这一道额外带 `yaw` 字段。

南雍楼的四张地下平面分别从报告厅前区 −8.03491 m、车库 −6.163712 m、下沉庭院 −4.91 m 和报告厅后区 −4.102564 m 起算。这些数字方便重建时定位，位数不代表现场精度。每张都以同一水平面切过整幢，因此也可能切过相邻空间的顶板、坡道或座阶。轿厢与门使用导出时的位置。

## 复切

在仓库根目录指定同一次构建的输出根 `R`，保存 `site/mesh.bin`、`site/campus.json`、`blend/catalog.json`。输出要用新目录。仅复切需要已有 GIS Python 的 NumPy。

```bash
Z=campuses/suzhou/sections
.venv/bin/python -I "$Z/test_cuts.py"
.venv/bin/python -I "$Z/cuts.py" "$R/site" "$R/blend/catalog.json" "$R/qa/cuts" --entrance
.venv/bin/python -I "$Z/through.py" "$R/qa/cuts" "$R/qa/section-entrance.json"
```

[切面表](schedule.py)有两套。新版整校选 `--entrance`，得到五栋、48 个连续平面。复现三栋的历史版时省去此选项和最后一条命令。两版都要使用配套的分栋目录。[切割程序](cuts.py)沿用影片的三角化次序。四边形按 ABC、ACD 对分，顶点在平面上时只计从下方进入的边。略去全共面三角形、点接触和长度不超过 10⁻⁹ m 的截线。两个相邻面若各自贡献同一段边，仍保留各自的身份。这里没有沙盘小地图的 0.26 m 最短线筛选或厘米取整。

每张 NPZ 包含 `segments[n,2,2]`（两端点的纸面坐标，双精度）和 `addresses[n,5]`（原型序号、原型内实例号、源面号、前/后三角形 0/1、材质号，均从零起算）。原型索引对应整校 `parts`。用 `asset_id` 和 `source_index` 可回到整校 Blender 对象。面号指 SJ01 源网格，软件重新三角化后可能改变。

## 五栋整校版的截面校核

在 [N8 整校](../notes/horizon.md)上复切得到 24 张平面和 24 道竖直剖面，共 415,058 段。截线索引 SHA-256 为 `4ac6e1546cf17d09e4e5748b1324de612971d8c89907cccc34d3a8cba18a5a42`。实景推定依据见[天枢楼高厅](../notes/high-hall.md)、[西侧连桥](../notes/west-garden.md)和[入口交接处](../notes/joints.md)。

| 校图 | 平面参考高度 m | 剖切内容 |
| --- | --- | --- |
| 09 天枢楼 | 0.031、5.210、10.890 | G1 纵切南北两部回旋梯的东段，G2 纵切西侧连桥。G3 从西庭经门洞到镜池，G4 横切南端两侧梯段。 |
| 10 文正楼 | 0.038、4.620 | H1 为西梯上段，H2 为东梯下段。H3 沿东西内廊，H4 一次横穿两处梯井及四段梯。 |

[剖面独立读取](through.py)直接在保存的线段上检索局部横坐标、材料、原型和高度，不读取原始网格或沙盘碰撞面。检查 70 个踏步位置、2 个平台位置、115 个桥面位置、202 个内廊位置，以及桥下地面和镜池。共 391 处，最大高度差 1.97 × 10⁻⁷ m。这是模型内部的计算差。建筑尺度仍有推定，普通与无台阶模式的交互实测另计。

如有三栋旧版截线，在最后一条命令末尾追加 `--old "$OLD/qa/cuts"`。35 个已有图号中 34 份逐字节相同。F1 里 `canteen_17_guest_3` 的第 4 号实例从 22 段变为 6 段。其余 6,156 段的坐标、原型、实例、源面、三角形和材质完全一致。该处跟随[就餐者姿态修正](../notes/figure-audit.md)。

## 三栋历史版的截面校核

修改 F1 前，同一几何版本重复生成两次，35 份截线文件逐字节相同。修改后另 34 份仍逐字节相同。程序另从整校实例姿态取原三角形，反算每个端点到原三角形有限边的最短距离。以下是数值运算残差。

| 校图编号 | 建筑 | 分栋实例 | 候选三角面¹ | 平面 / 剖面 | 截线 | 端点最大残差上界 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 08 | 南雍楼 | 2,764 | 2,034,226 | 9 / 12 | 279,847 | 6.87 × 10⁻¹⁴ m |
| 04 | 图书馆 | 459 | 598,732 | 8 / 2 | 62,351 | 1.42 × 10⁻¹³ m |
| 37 | 十七食堂 | 120 | 255,336 | 2 / 2 | 16,342 | 7.32 × 10⁻¹⁴ m |

¹ 进入求交程序的全部三角面，包括在切面之外的三角面。三个分栋来自同一份整校 SJ01。网格 SHA-256 为 `37c0e9ee3c25122fabf761545efb10bc9766256ace99202a8217973ad245c96b`。

## CAD 交换

准备隔离的 Python 写入环境与带 GDAL 的读取环境。这里用自带 ezdxf 的 Python 和系统 GDAL，均已存在，无需改动项目解释器。各路径必须来自同一批网格。假设上一节的索引在 `$R/qa/cuts`。

```bash
Q="$R/qa"
python3 -I "$Z/dxf.py" "$Q/cuts" "$Q/cad"
/usr/bin/python3 -I "$Z/gdal_read.py" "$Q/cuts" "$Q/cad" "$Q/gdal.json"
```

- 二维文件放在 `cad/uv/`，每个图号有一份 DXF。三维文件在 `cad/xyz/`，另按楼栋合并，在整校坐标系复位。DXF 是 AutoCAD 2010 格式，模型空间 1 单位为 1 米。XYZ 保留 Z。默认视口从上往下看，切到轴测并按图层筛选，可看出各剖面之间的对应关系。
- 图层以图号开头。大类按可辨认的构件区分楼梯、连桥、玻璃、电梯、车、植物等，详见 [分组函数](cuts.py)。`NJU_SZ01` 扩展数据在 LINE 上顺序记录图号、线段行号、原型、实例、面号、三角形序号、材质。其中行号可直接取同图号 NPZ 的一行，余下五项等于该行的地址。
- [写入及回读](dxf.py)用 ezdxf 1.4.5 检查每条实体、单位、顺序和扩展数据，要求文档审计零错误零修复。[独立读取](gdal_read.py)另用 GDAL 3.10.3 的 DXF 驱动，按原始平剖面参数重新计算 XYZ，逐条检查图层和两端点。GDAL 这一步未读扩展数据。两套检查均用全量文件，`--only` 与 `--sample` 只用于开发。
- 三栋版共 38 份 DXF，183,263,521 字节，408 个非空图层（各文件分别计数）。两种坐标各有 358,540 条线段。ezdxf 读回最大坐标差 0 m，GDAL 对照 717,080 条 LINE 的最大端点差 1.61 × 10⁻¹³ m。它们只反映数据交换的数值误差。没有用 AutoCAD 客户端验收。
- 改变 F1 前后有 36 份 DXF 的 SHA-256 完全一致。改变的是 `uv/F1.dxf` 和 `xyz/canteen_17.dxf`。修订后的截线索引 SHA-256 为 `8f64b8e1b75166d25c90f8871f6473a373ae405a7ae264014955619352f04c8d`，CAD 审计表为 `a316ffcb11dd7a12270fc65e1354bf7d71441cf3207f2f65bfb04237eb18c6ed`。

## 44 页 A3 图册和 CAD 包

先读[随包说明](readme.txt)。[排版器](plates.py)仅从同一版截线、实渲和模型索引取数，浮点坐标转换到纸面毫米。索引指向建筑的切面分布图，切线端部的圆点可以跳到剖面。图上的数字、比例尺和箭头为矢量文字或图元，首层七院和各层电梯标记用于定位。仅画切到的构件，因此剖面内的空白不表示后方没有建筑。各标高是模型的相对值。

本次用原有 Python 3、Pillow、NumPy、ezdxf、ReportLab、PyMuPDF、fontTools、Noto Sans CJK SC 2.004 和 Poppler。Noto 使用集合中的简体中文面。按需以 `NJU_NOTO` 指定含 `NotoSansCJK-Regular.ttc` 和 `NotoSansCJK-Bold.ttc` 的目录。保留 CFF 字形号，嵌入使用字形的子集，查验简体中文可复制和检索。构建自有文件，不把设计院或校方图像写入包内。

下例的 `R` 指[增订版整校 N8](../notes/horizon.md)，需先生成上文的截线与 CAD，另有整校影片输入记录 `film/source.json`、正射 `ortho/Both.jpg` 和同目录的相机及实渲记录。按实际输出设置 `cut`、`cad`、`ogr`。在仓库根执行，每个构建步骤都使用新目录。若已有同批补图，可直接复验，保留旧图。

```bash
bash tools/storage.sh --list
p=.venv/bin/python
z=campuses/suzhou
Z="$z/sections"
cut="$R/qa/cuts"
cad="$R/qa/cad"
ogr="$R/qa/gdal.json"
paper="$R/sections/output/pdf"
check="$R/qa/tmp/pdfs/print"
"$p" -I "$z/film/frame.py" "$ray" "$R/site" "$R/sections/images" \
    RidgeAbove SouthAir MealSky Passage786 Wenzheng TianshuRead GardenHole \
    GardenBridge GardenDoor TianshuHall TianshuStair WenzhengHall PorchDoor \
    PorchOffice WenzhengNorth -w 1536 --height 864 -s 12 -j 1
"$p" -I "$z/porch/back_views.py" "$R" "$R/sections/back" --shoot "$ray" -j 1
python3 -I "$Z/plates.py" "$R" "$cut" "$paper"
pdfinfo "$paper/Suzhou-Sections.pdf"
pdffonts "$paper/Suzhou-Sections.pdf"
python3 -I "$Z/printcheck.py" "$paper" "$check" --dpi 94
"$p" -I "$Z/release.py" "$R" "$cut" "$cad" "$ogr" "$paper" "$check/check.json" --inspect
# 目视逐页核对后，去掉 --inspect，写入 Suzhou-Sections.zip 并逐项回读。
"$p" -I "$Z/release.py" "$R" "$cut" "$cad" "$ogr" "$paper" "$check/check.json"
bash tools/storage.sh --list
```

- [文正楼北侧](../notes/camera-supplement.md)首轮图中被元和楼遮住部分二层窗带。W02 采用独立补拍机位 WenzhengGap，原图和两组机位都保留来源记录。K4 的斜视为构图缩图。摄影读点按 1300 × 731 原读数窗口计算，不在纸面测像素。
- 本轮标记 `SZ01-A3/2`。44 页 420 × 297 mm，333 条内部链接、10 条外部链接。图册内从总目录出发可达全部 44 页。逐页用 Poppler 26.05.0 与 MuPDF 1.26.6 按 94 dpi 绘制，检查文本提取、非空链接、同页热区重叠和打印尺寸。深色像素在另一幅左右上下 2 px 内无相邻墨迹的最大比率 0.214%，在 W02。该值反映栅格化差异。
- 12 月 31 日 UTC 实看 8 张逐页校样，并放大复核封面、索引、G1–G4、H1–H4、W02 和来源页。另测原编 `SZ01-A3/1` 共 33 页，没有混入本次压缩包。未做纸质打样、现场测绘或商业 CAD 软件验收。
- 增订本 53 个 DXF 共 212,660,718 字节。两种坐标合计 830,116 条线，分别核验 415,058 条。GDAL 3.10.3 回读最大坐标差小于 1.61 × 10⁻¹³ m，仅代表数据交换。图册与 DXF 尺度来自模型。楼间、楼内的通行和楼面位置请在[整校](../web/README.md)里核对。
