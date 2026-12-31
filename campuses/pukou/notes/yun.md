# 云湖北岸 · 26 至 29 幢

## P53 A–B · 位置与屋面

2026-12-31 UTC，`dev/pukou/campus-01`，从 `302733d` 的 `home26` 至 `home29` 暂定体块接续。仍用整校米制大道局部网格，入场景之前按约定转 1.35°。所有图像估值可改。以下小数便于复算，不代表测绘或竣工精度。

- [资产管理处 2024 年 9 月校图](https://zcc.nju.edu.cn/dzdt/pkxqdt/index.html)的文字层和图形共同确认北排从西到东 29、28，南排 27、26。院路夹在两排之间，东西两组屋顶均不相接，28 幢东南有附属小房。[后勤集团 2026 年 6 月报道](https://hqjt.nju.edu.cn/c7/c6/c1211a837574/page.htm)可确认 26 栋运营记录，未确认单体竣工日期和分户用途。
- [浦口校方全景](https://vr.nju.edu.cn/static/krpano/pukou.xml)未标拍摄日期。3-05 左面看山墙、脊线、院内停车与西端棚，3-13 正面、2-17 右面看四个红色坡顶、竖向内凹与开窗。2-20 冬季和 2-06 正面可看两排间距和窗口重复，3-04 正面可清楚分辨大窗之间的小方窗、空调机位、浅色竖框和深色横带。3-11 左面保留为独立检查。体育馆上空另见屋顶，但是树梢稠密，未作点位约束。六层连续窗列之上还有带老虎窗的屋顶，不能据此认定房间用途。北面缺少近照。原先为每栋 48 × 11 m、五层平顶的示意楼。全景与校图的受权范围不明，未随模型复制。
- [卫星检验](../survey/yun_bands.py)复用[卫星序列](../survey/sentinel-series.json)和[补充波段](../survey/pond-bands.json)，每景校验 B04 / B03 原窗哈希。Contains modified Copernicus Sentinel data 2024–2026。取大道格网中东向 −774 至 −642 m、北向 141 至 219 m 的 104 个 10 m 像元。逐景红光减绿光，25 期中位数上用高斯模糊矩形和南北变化的二次背景拟合。南排东头约 (−659.80, 157.77)，作平面软约束，排距约 38.15 m 未参与图像排距拟合。逐景估计排距 P10 / 中位 / P90 约 36.51 / 38.23 / 39.29 m，东端 X 约 −663.46 / −659.58 / −656.87 m。保留弱观测日期。红色响应受树冠、阴影、大气与像元混色影响，跨期分散不等于绝对定位误差，禁止从中读取单窗和建成年份。
- [全景复算](../survey/yun_fit.py)在[几何与机位参数](../survey/yun.py)的裁图尺度按坐标分量计算像素 RMS。89 点参与、27 点留出。六台相机分两组局部平移，东侧三台 (−3.13, 0.40) m，金陵大道三台 (2.84, 7.47) m。3-04 另估北向修正 −6.56 m。各相机另作小角度局部修正。以上不改变医院、原五六食堂和 16 至 25 幢的定位。3-04 西边被 25 幢遮住，初次误拾遮挡边，试解横向偏差约 104 px。撤下这个假端点后改用窗间竖框检验。3-11 的五个读点连同相机位置、姿态全程留出，面向树枝的两处脊端有辨读歧义。

| 全景与窗口 | 原姿态全点 RMS | 参与点数 / RMS | 留出点数 / RMS |
| --- | ---: | ---: | ---: |
| 3-05 · yunGables | 4.92 | 14 / 4.13 | 2 / 5.38 |
| 3-13 · yunSoutheast | 16.78 | 22 / 3.49 | 5 / 4.15 |
| 2-17 · yunHill | 15.58 | 20 / 2.03 | 5 / 1.80 |
| 2-20 · yunWinter | 21.94 | 15 / 3.53 | 4 / 6.08 |
| 2-06 · yunFarthest | 43.39 | 14 / 5.45 | 4 / 6.25 |
| 3-04 · yunAttic | 65.23 | 4 / 1.29 | 2 / 3.56 |
| 3-11 · yunEast | 11.83 | 0 | 5 / 11.83 |

- 联合估计坡顶长 50.31 m，屋脊间距沿东西 58.37、沿南北 38.57 m。脊顶相对整校基准约 24.91 m，南檐低约 3.44 m。三组双窗间距约 15.44 m，外端第一支柱距屋顶端部约 8.15 m，内侧留量较大。全体拟合 RMS 3.67 px、留出 RMS 6.64 px。原姿态一列显示片区间配准差异，不应据拟合后的误差夸大定位把握。

先在新的输出目录复核数值。第二个脚本不需要原图，可省去 `--bands` 单独运行。第一项需要既有 25 期私有波段缓存或对新目录用 `--retrieve` 按哈希取数。

```bash
p=campuses/pukou
.venv/bin/python -I "$p/survey/yun_bands.py" "$cache" "$out/bands.json"
.venv/bin/python -I "$p/survey/yun_fit.py" "$out/roofs.json" --bands "$out/bands.json"
```

### 原模型目视检查与复算

A 用上述数值脚本核对校图、全景与 104 像元、25 期的配对波段。B 第一次渲染，2-17 右边界在缩放后多出一列，渲染器报错退出。B2 改用先取整两端再作差的办法。主点和焦距仍沿用读图时的裁窗。用以下机位复现。输入由同提交的 `campus.py --layout campus --step 4`、`route.py` 与 `film/export.py` 在新目录生成，CPU 编译见[摄影说明](../film)。逐窗输出的 `views.json` 记录原始 RGB 的哈希。

```bash
.venv/bin/python -I "$p/film/detail.py" "$cpu" "$model/scene.pk4" "$out/views" \
  yunGables yunSoutheast yunHill yunWinter yunFarthest yunAttic yunEast \
  yunLake yunCourt yunLane yunRear yunRoad yunAir --samples 3 --strata --threads 3
```

逐张看过 B2 上表七窗和另六处校内机位。旧版明亮平顶、通长等宽窗和深绿玻璃，东山墙有少量小窗，湖边有一条横穿水边的简化路，院路偏北。模型 `yunLake` 左下被枝叶挡住，`yunLane` 朝向门间空隙却正对东栋。以后同机位重看。Cloud 的 `build/pukou/run-P53-sensor-b2` 只存日志和缩图，最长边取至 896 px。yunHill.jpg 的 SHA-256 为 `8049bf5c65baefba21188838e97f707fbfc02c91af27cfa8356f3a4bd8a60949`。A、B、B2 共约 1.3 MiB，余约 2,307 MiB。此步仅留旧几何对照，未据此认定新公寓外观或引擎验收。接下来改四栋屋顶、窗带与梯间。

## P53 C–E2 · 梯间和老虎窗

2026-12-31 UTC，从 `7d44e82` 的机位接续。[楼身](../models/yun_body.py)与[屋顶](../models/yun_roof.py)按栋独立成组。保留 `home26` 至 `home29` 的键名。坡面逐段开口，每栋三组双窗与七个小方窗。窗台、百叶、金属栏杆、深浅色玻璃、外机层板和立管按层建模。东、西山墙以不同朝向重复六组双跑楼梯，外面可看见转台。歇脚平台、背面开间、檐后检修设施、机位数量与室内门为推定。玻璃后有遮光层，不推断房间布置和人员活动。

- C 局部装配用原十三窗逐张目视。屋顶高差、坡面、窗列和空隙已出现，向南能看见湖面。但背面与山墙有多根立管高出屋顶。查出圆柱基点错用了中点高度。D 改从墙脚起算，删掉重复的窗下横带，调整屋面及窗色、后檐。复看 yunGables、yunHill、yunAttic、yunCourt、yunLane 和 YunFront、YunWell、YunWindow、YunAttics、YunStair、YunCaps。细杆消失，南窗及梯间可分辨，背面不再是一片空台。
- 继续按层核查发现，最后一跑会撞入平铺到两端的顶板。E 留出梯洞与到顶平台，增加扶手、踏步防滑条，补齐上下平台薄缝。重渲并看过 YunWell、YunStair、YunCaps 三窗。用 `.venv/bin/python -I "$p/survey/yun_check.py" "$model" "$out/yun-check.json"` 检查导出网格，含重复件真实放置。四栋合计 329,784 个展开三角面，八座楼梯各 108 次升高、每级三处，共 2,592 点。按模型每级约 169 mm，踏面约 309 mm，取样净高最小约 2.76 m。另核对 40 个窗位、4 栋屋脊与檐角，顶点离设计值至多 0.031 mm。E2 单独抬高立管、封住楼梯顶、去掉小窗的三项负对照均能触发检查。以上仅检验数模，梯间不开放为公众穿行路径。
- C–E2 只有本组、局部道路及整校地形。41.86 m 院内试线 269 帧未遇包围盒，未覆盖台阶和正常交互。27 幢西端地坪最低仅露出 35 mm，湖岸与院路还需接平。下一步复核附房和院路位置，校正场地后做整校同视角、路线与交换。无 Unity 或 UE 测试。
- Cloud 新目录 `build/pukou/run-P53-{sawtooth-c,dormers-d,headroom-e,return-e2}` 合计约 1.8 MiB，余约 2,305 MiB。局部网格在运行内临时生成。这里只保存实渲缩图、检查与姿态，不外发校方照片。

## P53 F–J · 苗圃、围栏与云湖

2026-12-31 UTC，以 `44b9972` 为起点。校图在 29 幢以北标有苗圃基地，向北止于侨康路，西侧临永固路。旧的 [OSM](../survey/NOTICE.txt) w89782182 斜切该区，渲染围栏紧贴公寓后侧。3-05 左、2-17 右能看到绿地和白墙，后者另见永固路一侧的金属栏杆和云湖以西的间隔。3-13 正面是远距复核。现只在场景和漫游边界中[调整西北折线](../survey/yun_edge.py)，保持原始底图、东北角 P35 复原和两个接头不动。增加的约 25,938 ㎡ 只说明同场景拼接范围改变。不得作为校产界线或面积。

| 窗口 | 读点 | 旧线 RMS，m | 修改后 RMS，m | 假设标高升 1 m 时反投影位移 RMS，m |
| --- | ---: | ---: | ---: | ---: |
| yunWest · 2-17 西栏杆 | 10 | 12.44 | 0.45 | 2.93 |
| yunField · 3-05 白墙 | 5 | 108.10 | 4.99 | 4.49 |
| yunWinterField · 2-17 白墙 | 7 | 109.56 | 3.26 | 4.27 |
| yunNorth · 3-13 白墙 | 4 | 115.91 | 10.19 | 7.65 |

- [数值复核](../survey/yun_edge_fit.py)用前述屋顶解，取栏杆落地标高 2.8 m、白墙 3.0 m，计算投影点至折线的最近距离，包含用于修形的读点。3-13 仍有显著出入，白墙的精确进退、持续时间和墙背面待核。按既定城市道路宽度估计，修改段中心与永固路、侨康路行车面最近分别约 6.53 / 0.95 m。
- 复用 [P28 波段](lakes.md)，Contains modified Copernicus Sentinel data 2024–2026。25 期以 SCL 4、5、6 且红光近红外有效的原始像元取窗内 NDVI 中位数。4 窗都各有 21 期至少 10 个像元。西侧苗圃、北侧草地、东侧林区与北侧道路的跨期中位分别为 0.592、0.600、0.821、0.266。平移 ±5 m 的极差中位 0.079、0.110、0.012、0.067。支持林草差别，不能确认林种、建筑用途、边墙和窄路位置。
- 保留原水面推定标高 1.12 m 与南岸控制。按 2-17 树下岸线和 3-05 可见反射的内点圆顺岸线。云湖北侧 10 点到岸距离 RMS 从 1.87 降至 0.59 m。六个镜面内点在新岸内 1.59 至 14.27 m。原裁剪水面约 4,934 ㎡，新面约 4,972 ㎡。西端与围栏相距约 10.20 m。岸顶形式为估计。旧“西环道”在金陵大道以西穿过水边，图上和实景均无依据，已截至大道中心。沿水面第一圈网格局部压低，顶点保留水下余量。
- 使用同一水域轮廓绘制可编辑 `yunLake` 组与沙盘禁行面。[检查脚本](../survey/yun_edge_check.py)裁切实际网格后，I 的 4 m 网共 2,949 个交点，J 的 8 m 预览网共 881 个，最小水下净距 0.068 / 0.085 m。这个间距只用于防穿模。两档各查 3,576 点岸石和 835 点围栏，轮廓到数模水边差不超过 0.071 mm。J 仅验网格与画面，临时试线的元数据仍写 4 m，不计入行走验证。

从库根复算。波段目录与 A 相同，无缓存时也可省去 `--bands` 只核几何。

```bash
.venv/bin/python -I "$p/survey/yun_edge_fit.py" "$out/outer-fit.json" --bands "$cache"
.venv/bin/python -I "$p/survey/yun_edge_check.py" "$model" "$out/margin.json"
```

F 在旧边界整校 4 m 版以同一 `film/detail.py` 三样本逐张看过 yunWest、yunMirror、yunWinterField、yunField、yunNorth、yunHut、yunWalk、yunCorner、yunPorch、yunLift、yunEntry。旧路压岸，白墙、附房及苗圃缺失，院口被树干挡住。H 用新边界局部复看 yunWest、yunField、yunWalk、yunCorner、yunLift、yunMirror 和 YunWater、YunEdge、YunOver，发现按格中心着色会让褐色湖床漏到岸上。I 对水底材质区再内缩半个网格对角线，重看后三张，岸边三角色块消失。J 看过 yunMirror、yunWalk、yunWest。Cloud 的 `build/pukou/run-P53-{before-edge-f,margin-g,shore-h,stones-i,lake-preview-j}` 共约 1.85 MiB，余约 2,303 MiB。H–J 未装入林带、院路和其他建筑。全量沙盘回归、游戏引擎和新边界整校重渲尚未做。下一步接续院路、停车与附房。

## P53 K–P · 金陵大道弯道、院路与停车

- [弯道读点](../survey/yun_lane_fit.py)沿用 A 的固定相机。2-17 取西路缘 6 点、假设标高 2.857 m，至原折线左偏 5.5 m 的 RMS 为 4.71 m，至 OSM 道路 89782168 左偏线为 2.55 m，至[新弯道](../survey/yun_lane.py)左偏线为 0.89 m。3-04 另取 4 点，假设 2.79 m，RMS 1.45 m，最大 2.85 m。两面都用于看图修形。路宽、路面高差、停车边线均为估值，不能作独立测量精度。OSM 数据署名和许可同整校 NOTICE。
- 2-17 绿色和浅色客车下沿到道路中心线约 4.44 至 7.52 m。保留 11 m 贯通路幅，两车处向东南展宽约 2.8 m，设独立 `yunShuttle`。车形、车头朝向、颜色仅示意，牌照留空，无班次或当前泊车含义。3-05 院内轿车图上端点按路面标高 2.862 m 落位。两排车影夹着较窄的中间通道。M 将院路中线向南移 0.556 m，五点距新线约 1.59 至 2.10 m，取消宽路外白线停车带，改成局部略加宽的混凝土板。26 至 29 幢的入户方向按校图和两排之间的院路推测。北侧苗圃几段及西环道上山段仍待核。
- N 的 8 m 预览在西环道入口测出局部纵坡 12.68%。向东的斜坡三角面连到了道路右侧。O 加宽这一段整坡范围，支路从大道边开始，10 mm 铺装厚差在路口以东渐变。O / P 分别在 8 / 4 m 网格重测，入口 36.16 m 的最大纵坡 2.62% / 2.72%，最大横坡 3.56% / 2.85%。[网格回读](../survey/yun_lane_check.py)每档在 11 段铺装、约 876.92 m 上沿 5 条测线取 24,580 点，含约 0.18 m 间隔内跨板接缝的高差。未发现露土。两车车身平面凸包到铺装边最小 0.64 m，每胎核对胎底中心及两端到路面的高度，8 胎最大差 1.54 / 0.91 mm。这些数值检测数模接地，不能推论实际道路的坡度、法规符合性或可达性。

```bash
.venv/bin/python -I "$p/survey/yun_lane_fit.py" "$out/lane-fit.json"
.venv/bin/python -I "$p/survey/yun_lane_check.py" "$model" "$out/lanes.json"
```

K 已看 yunWalk、yunHut、yunPorch、yunLift、yunEntry、yunCourt、yunLane 和 JinBend、JinWalk、JinCourt、JinShed、JinNursery、JinRise。L / M 连续看过 yunBlue、yunJunction、yunParking、yunShuttle 和 JinBend、JinWalk、YunBus、YunPickUp、YunReturn。P 重看 yunJunction、yunParking、yunPorch、yunShuttle、JinBend、JinCourt、YunPickUp、YunReturn。院路和两车可见，路面接续，缺院口小房、棚、树荫和入口的细部。Cloud 局部测试 `build/pukou/run-P53-{curvature-k,pauses-l,tarmac-m,lanegrid-n,grade-o,join-p}` 共 2.25 MiB，余约 2,301 MiB。P 为 388,734 源三角，求值 630,722 三角。院路裸场 793 步试线无障碍冲突。未验整校、引擎和现地通行。

## P53 Q、S–U · 院口附房、两处西棚、蓝棚

[四座小建筑及陈设](../models/yun_huts.py)各有可独立编辑的组。屋顶和距墙尺寸沿用 K 的相机与[低位读点](../survey/yun_lane_fit.py)。屋面高度是位置解的条件，不能据屋顶读点贴合度反推出层高。

| 对象 | 影像约束 | 采用高程与点到矩形轮廓 RMS | 保留不确定性 |
| --- | --- | --- | --- |
| yunHut | 2-17 深色平屋面、粉色墙、浅窗、深雨棚、右侧浅窗下墙 | 6.192 m 时 4 点 0.059 m，地面 2.862 m 时 3 点 0.256 m | 正面分格为估计，背墙无近照，功能未定 |
| yunBlue | 2-17 树间浅蓝色多边形、26 幢东山墙 | 5.692 m 时 5 点 0.903 m | 西北角投到地面距山墙东北角 8.53 m，按低棚则为 0.75 m。采用单坡薄棚解释。3-13、2-20、2-06、3-04、3-11 受树冠和楼遮挡，未能确认构造。自行车及车架示意可单独隐藏 |
| yunStore | 3-05 院路西端浅色长屋面 | 5.953 m 时 5 点 0.842 m | 屋顶有遮挡，按单层双坡推定 |
| yunFieldHouse | 3-05 苗圃西、外路东浅色屋面 | 6.48 m 时 4 点 2.236 m | 四角能见度不同，最大偏差 4.22 m。两处附房的骨架、门窗和室内用途均待核 |

- 沿用 K 的命令复核。T 的 8 m、U 的 4 m 网格，在三处基底按下表面轮廓裁切地形，最小埋深分别 0.400、0.399 m。蓝棚柱脚和落水管共 11 点均与铺地交接。棚下 3 线共 534 个点，最小净高 2.37 m，棚距低处山墙突出构件至少约 0.23 m。11 辆院内小车 44 个轮心正下方接地，车体凸包含后视镜，最小对向空隙约 2.73 m，首尾间至少 1.52 m，到最近四条入户步道中线至少 3.47 m。无实际道路规范或当前停车状况含义。
- Q 看过 yunHut、yunParking、yunBlue、yunWalk、yunField、yunPorch 及 JinCourt、JinShed、YunOffice、YunRows、YunCover、YunShade、YunTin、YunRoofline。肩高视点看出蓝棚斜撑未接横梁。S 按坡向改连接点，增自行车与架，看前三张和 JinCourt、YunRows、YunCover、YunShade、YunBike、YunTin。U 复核支承、梁和踏脚后再看 yunHut、yunField、yunPorch、JinShed、YunOffice、YunShade、YunBike、YunTin。云端局部实验 `build/pukou/run-P53-{low-q,racks-s,pads-t,gap-u}` 合计约 1.91 MiB，余约 2,299 MiB。U 为 14 组、448,894 源三角、741,430 求值三角。尚缺公寓入口过渡、成排树冠、整校和引擎复验。

## P53 V–Z4 · 四个门槛与两向步行

- [台阶段面和十条试线](../survey/yun_steps.py)使用既有门洞轴、室内楼面 Z 3.095 m。门前铺装 2.871 m，采用两级 112 mm 踏步、411 mm 进深、约 1.65 m 上平台，均为建模假设。[四栋门外](../models/yun_foyer.py)增加可改编号、扶手、门扇、入口灯和雨棚。为测试内外过渡，26 幢内开门后仅构造共用前厅示意，设座椅、告示底板和封闭后门。没有房间信息。其余三幢止于门外。门窗样式、编号位置、北立面、开闭状态和通行均未获现地证实。
- 十条 Jinling 路线接入整校，[网页](../viewer/view.js)和[步行相机](../walks.py)共用入口局部坐标、两级标高和铺装多边形。Z2 预览自大厅走向 28 幢、院路去 27 幢、西端到 29 幢时都以一整屏门扇结束。Z3 将终点视线平滑转向侧院，26 幢停驻处移到门内约 1.81 m，前后两段共用落脚点。三处止步点保留。目视 Z3 有栏杆作近景，能看到另一排楼及前场。十段累计约 747.19 m，8 fps 试线共 4,709 帧，分段转速峰值约 25.15°/s。十段分镜可独立播放，非全长无剪辑实拍。
- [网格回读](../survey/yun_steps_check.py)在四处入口各查五线，共 8,155 个点，3,588 点位于顶盖下。26 幢最小净高 2.412 m，另外三处检查到门外，最小 2.472 m。踏面与解析式最大差 3 mm，含防滑条和地坪缝。沿十条相机轨迹及左右各 227 mm 共查 44,367 点，实体地面仅在预定台阶处出现大于 92 mm 落差。8 m 的 Z3 和 4 m 的 Z4 均通过。两次均按每帧 33 × 19 个方向检查视锥和相邻相机连线。没有穿网，最近采样约 0.732 m。两档 [离线导航](../viewer/navigate.cjs) 各 49 项、33,379 个位置，含门槛双向三线、接续、回程与定位检查。另抽 12 个应不可达的点，均被拦截。
- Y、Z4 以 Chromium 156.0.8078.79 离线载入局部网页，按真实键位走进 26 幢、倒退、从室内向外再走一次、在 28 幢关闭的门外止步。两轮均看过 start、stair、top、interior、returned、lookout、left、closed 八张截图。Z4 另断言界面读数依次为 4.5、4.6、4.8、4.8、4.5、4.8、4.5、4.8 m，未报脚本错误。Y 的收边比台阶前伸约 16.5 mm，Z 起改为从台阶边向里包边。V 看 JinDoor26 至 29、JinStep、JinFoyer、JinSeat、JinWindow。Z2 同机位回看 JinStep、JinDoor26、JinSeat。另看 Z2、Z3 两轮各十段首尾共 40 幅轨迹实渲。仍缺湖岸植被、整校背景，尚未在现场和商业游戏引擎实测。
- Cloud 局部测试 `build/pukou/run-P53-{porch-v,doors-w,next-x,bridge-y,threshold-z,transit-z2,arrive-z3,keyboard-z4}` 共约 2.59 MiB，余约 2,296 MiB。Z4 约 455,474 源三角、748,010 求值三角。下一步核对白刷树干、苗圃林带和水边绿化。整校回归时需要复测与通用行人、车辆和树木的冲突。

在新输出目录复验，`Guide.html` 需用同版 viewer 打包。行走文件为 `walks.py` 产生的 `$model/walks.json`。`smoke.py` 使用已具备 Playwright 的 Python 和本机 Chromium。

```bash
node "$p/viewer/navigate.cjs" "$out/Guide.html" "$out/nav.json"
.venv/bin/python -I "$p/survey/yun_steps_check.py" "$model" "$out/steps.json" --nav "$out/nav.json"
python -I "$p/viewer/smoke.py" "$out/Guide.html" "$out/yun-browser" --yun
```

## P54 A–B · 医院弯道的树列与弯臂灯

- [树位](../survey/yun_trees.py)取 2-17 白刷段下缘 16 点，按 2.78 m 等高面投影，4 点落入假定路幅。保留沿线站距，按树根让开铺装调整横距，平移量 RMS 0.71 m，最大 1.28 m。标高增加 0.5 m 时读点平移 RMS 1.23 m。3-04 另见的 5 个树干至模型最近树位 RMS 1.79 m，未做逐株配对。7 株在树影缺口补间。冠幅、枝高、树种、刷白范围及具体颜色均为估计。
- [模型](../models/yun_green.py)将一棵挡客车的旧示意树移到东侧小树丛，南侧调开一株树冠。以 3-04 灯杆底、起弯处、灯头为参考，底面按 2.72 m 估，A 灯头向路中多伸 14.25 px，B 将水平投影从 1.124 改为 0.618 m，水平差约 0.18 px、竖向差约 0.77 px。灯高约 5.6 m，后五盏重复布置，缺少实测。蓝车尾估点偏差约 (3.37, −5.65) px，停车时态只对应该全景。
- B 在 4 m 导出网格测 23 株树基和 6 个灯座，至铺装最小净距分别为 0.437 和 0.168 m。蓝车轮胎各取中心和两端，最大差 0.049 mm，车身含后视镜的平面凸包到路边最近 0.294 m。树列、灯具及附近医院阔叶树对车身和自行车蓝棚检查，凸包外加 76 mm，取相交三角面最低顶点。两辆客车无投影重合，蓝车和蓝棚分别至少留出 2.75 和 1.80 m。局部重跑 10 段镜头、4,709 帧，沙盘检查 49 项共 33,379 个位置，未报冲突。仅核模型间距。
- A、B 逐张看过 yunShuttle、yunJunction、yunHut、yunBlue 和 JinRow、JinCoach、JinLamp、JinBend、JinWalk、YunBus、YunPickUp、YunReturn。B 南望北能看清绿车背窗与灯头，树列以西、院路和环道外尚空。局部 528,219 源三角，1,313,357 求值三角。Cloud `build/pukou/run-P54-{row-a,post-b}` 共 1.77 MiB，盘余约 2,294 MiB。实景树位、引擎和本次整校遮挡待核。下一步补水边与院后林地。

```bash
.venv/bin/python -I "$p/survey/yun_tree_fit.py" "$out/tree-fit.json"
.venv/bin/python -I "$p/survey/yun_tree_check.py" "$model" "$out/trees.json"
```

P54 G–Q 与 25 幢两条横路合装，发现横路中有一棵补植树。现为 16 个读点和 6 棵补植树，弯臂灯仍为 6 盏。[路口修正、步行与键盘复验](residences.md#p54-gq--25-幢西端和两条横路)。

## P54 R–Z、P55 A–B · 南岸高枝与西北小畦

[相同机位四组对照](../evidence/P54-shore.jpg)由本仓几何实渲。前两组看空岸与树列，第三组排查水面分类，末组看西端空隙。校方全景仅作对照，使用范围与上文相同。

- 冬季 2-17 右面从左上像素 (5686,5633) 起取 1224 × 504。按[树冠读点](../survey/yun_wood.py)逐一回投 13 个梢顶，预设树列在估计岸线以南约 4 m，再补 7 株。4 m 地形下相对树高 18.83–24.76 m，模型梢顶对原输入最大差 0.16 px 以内。此值仅检查程序能否还原输入。把整列再向南移 3 m，保持同一像素读数，X 平均向东变动 2.62 m，顶标高平均增加 1.29 m。这里缺少独立测距，树列深度会改变位置和高度。
- 2-17 的北岸细干、亮黄植被、东侧暗色块与围栏内小块深色地，与 3-05 左面的夏季树冠、3-04 正面绿车旁的高树互证。[九套树模](../models/yun_woodland.py)共 136 株，保留基部、白刷带、分叉与上部残叶。南岸高枝、北岸疏枝、东侧密林兼顾深秋轮廓。[小畦和岸草](../models/yun_patch.py)用 25 条土带、536 株幼苗、4 条带肋低棚和 22 丛岸草示意。季节、物种、畦数、尺度、设施及使用情况均不确定。
- [网格检查](../survey/yun_wood_check.py)读取每株树基部的整圈地下顶点，兼容斜切树干和底部未封口的阔叶树。在 4 m 与 8 m 两档局部装配中，埋深均不小于 0.170 m，根盘距水面和铺装至少 2.03、0.50 m。树冠投影包络距 26 幢至少 1.02 m，铺装上方枝条净高下界 3.09 m。畦面约 235.79 ㎡，距最近根盘 1.00 m。两档分别检查 1,312、760 个畦面点，加上所有苗位和岸草中心。土面抬高 66 mm，与渲染地形相符。P54 Z 以中点定低棚范围，两处下坡支脚最多漏 163 mm。P55 A 起改为逐棚取极值，检查每个顶点只落入所属的一座棚架碰撞体。
- 3-05 左面俯角大时水面深绿，近岸视角能看到楼影。P54 V 的独立水色误走外墙分支，贴水仍呈实色。W 起[检查水面材质](../survey/yun_edge_check.py)，[摄影机渲染](../film/film.cpp)按观察角度和双尺度波纹调节反射，[Cycles](../studio.py)设折射率 1.33、粗糙度 0.133，移除金属和外涂层。两者均为材质近似。P54 X 看过 Cycles 的 YunWater、YunTwigs、YunCanopy 三张 704 × 396 试片，树下能看通岸边小道，低角度能看到水平翻转轴下的公寓楼影。另逐轮比对了 yunMirror、yunPeaks、yunShoal、EndRim、YunSoil、YunReed 等及上图的四处画面。

```bash
.venv/bin/python -I "$p/survey/yun_wood_check.py" "$model" "$out/wood.json"
.venv/bin/python -I "$p/survey/yun_edge_check.py" "$model" "$out/margin.json"
```

P54 Z 与 P55 B 分别用 8 m、4 m 地形在 Chromium 156 离线观察 EndRim、YunTwigs、YunWater、YunCanopy、YunOver、YunSoil、YunReed、Bank54Air、Bank54North。后两处为局部试机，北向回看随当地地形升降。Z 鸟瞰的残叶凸包像整排色块，畦面的小苗被按模板原点裁掉。[B 的远景](../viewer/detail.py)按高度和方位取原树梢，主枝、残叶分开，幼苗独立分级。复看已能透过细枝看到水面，苗行可见。此时浏览器仅反射近似天色。

P55 A、B 分别按 8 m、4 m 复跑 12 段步行共 6,425 个姿态，视锥和相邻位置都未检出穿网。每档导航 105 项、53,926 个位置，无报错。B 局部 31 组、676 个部件，1,466,698 源三角、6,415,319 求值三角。Cloud `build/pukou/run-P54-*` 末尾 R–Z 及 `run-P55-{canopy-a,boughs-b}` 共约 9.42 MiB，盘余约 2,276 MiB。未核现场尺寸、整校遮挡或游戏引擎。下一步检查网页低角度楼影与北侧苗圃。

## P55 C–I · 沙盘两湖倒影

[网页对照](../evidence/P55-water.jpg)上两行是前述 P54 Z 和 P55 B。相机保持不变，地形由 8 m 细化至 4 m。末行由 B 到 I 固定 4 m 和日照，岸树与公寓开始随观看位置映入水中。

- [WebGL 绘制](../viewer/view.js)读取云湖和明湖各自水体顶面，在水面反射观察点。将近裁剪面移到水上 8 mm，水下地形随之裁掉。镜像与主画面共用本次太阳位置、阴影、立面和实例朝向，水面片元加两组位置相关的波纹。只对投影占画面 0.17% 以上的近处水面启用，距离和高度衰减。屏幕占比由水岸多边形估算，未扣建筑或荷叶遮挡，隔楼朝水也可能增加绘制。最远的校外环境、城市场景和星湖低水湖床不作镜像，正交立面关闭。镜像纹理软件端 416 × 416，硬件路径 832 × 832，缓冲不可用时保留天色近似。相同距离下远端树和小构件可能比主画面更简略。
- [投影检查](../viewer/water_check.cjs)在 Z 1.12 与 −6.12 m 两个水平面上检查横、方、竖屏和三个焦距。360 组相机、21,600 个空间点，屏幕归一化最大偏差 0.00000187 以内。检查 4,320 条反射线的前后遮挡深度和 144 组可见性或投影面积断言。实际速度仍取决于浏览器和设备。
- 4 m 局部场景用 Chromium 156 软件绘制。C、E 逐张看过 YunWater、YunReed、EndRim、Bank54North、Bank54Lake、YunOver、YunTwigs、YunCanopy。D、F 看过 MinghuSoffit、MinghuWeir、MinghuStems、MinghuClovers、MinghuWest、MinghuTeaching、MinghuAir、MinghuGate。E 另查 EndAlong、JinDoor26。E、F 的镜像按水岸覆盖率和独立距离分级，八处合计提交的反射三角面由 5,723,136 降至 2,918,359、由 5,601,718 降至 3,191,234。D 临时试装带入了未装配的 16 幢等元数据，导航拒收。F、H 仅登记本区已装入的模型，7 项导航共 6,758 个位置。云湖 E、I 为 105 项共 53,926 个位置。整校仍逐项校验宿舍。
- E 对岸黄叶树仍像一整块。G 在九主枝远景试装中暴露半径标量类型不符，I 显式转换后打包成功。I 的 YunReed、YunWater 各提交 485,938、318,485 个反射三角面，和八处 E 合计分开报告。

```bash
node "$p/viewer/water_check.cjs"
python -I "$p/viewer/smoke.py" "$guide" "$out/water" --water
```

H 和 I 在两个局部沙盘运行新增的 `--water`。目视 YunReed、YunReedTurn、YunWater、YunOver、MinghuSoffit、MinghuSoffitTurn、MinghuWeir、MinghuAir。拖动后眼位变化，两处水中仍各自映出窗列、桩脚。分别切换至下午、早晨后跳到另一侧，最后升高，两处鸟瞰反射绘制均为零，未见浏览器脚本错误。Cloud `build/pukou/run-P55-*` C–I 共约 3.02 MiB，盘余约 2,272 MiB。未验证独立显卡、手机、整校连续播放及 Unity 或 UE。下一步核对苗圃疏密、院内路边与远景。
