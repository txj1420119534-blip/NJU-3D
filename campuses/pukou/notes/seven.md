# P50 · 原七食堂与东坡

## A–B · 衔接南北两组标定

2026-12-31 UTC。[学校全景目录](https://vr.nju.edu.cn/static/krpano/pukou.xml)在 2-18 注「学生食堂（原七食）」。正面能见到架空柱廊、上层长窗、退后的入口和坡下的停车场。左转可见售卖窗与上二层的外梯。2-17 下视能直接数出 3 × 5 个锥形天窗，红边弧墙下的屋面和挑出的方角分处不同高度。另核对了 2-08、3-12、3-13、2-04 和 2。[资产管理处](https://zcc.nju.edu.cn/dzdt/pkxqdt/index.html)和[档案馆](https://dawww.nju.edu.cn/lxbg/dldt.htm)校图用于核对地块与邻接关系，OSM w89782127 为带折角的简略轮廓。未取得现状实测图，未获可确认本体已改建或仍由原商户营业的证据。这里沿用全景时期的身份，参照[项目时间表](approvals.md)区分工程阶段。保留公开出处、数值读点和模型，不分发照片或校图，沿用[底图和许可](../survey/NOTICE.txt)。

### 重算

在仓库根使用已有科学计算环境。全景按理想 90° 立方面采样，缩窗尺寸和原点见 [seven_fit.py](../survey/seven_fit.py)。U 从二楼东南角沿南面向西，V 沿东墙向北，模型 Z 为相对于科学会堂入口的米数。角度为度，站位第二个坐标按既有标定记负 Y。整校绝对精度仍受[底图配准](../survey/README.md)限制。

```bash
p=campuses/pukou
r=$(mktemp -d build/pukou/measure-seven-XXXXXX)
.venv/bin/python -I "$p/survey/seven_fit.py" "$r/local.json"
.venv/bin/python -I "$p/survey/seven_join.py" "$r/join.json"
```

- A 在北区局部系复用 2-17、2-08、3-12 和 3-13。固定四站的中心，以正面和左面反求地面站。用 78 处共同观测及 11 点弧檐求解。表中是各自缩窗的单坐标均方根，另 15 点未参与最后的损失函数，均已看过。重合的两幅 3-12 裁片只记一次同名点。各图像的像素不能直接换算为统一米级误差。

| 方案 | 拟合 px | 复核 px |
|---|---:|---:|
| 固定方向重解 | 5.16 | 9.55 |
| 北区四站允许局部小幅转动 | 2.09 | 4.41 |
| 北区局部解用原方向回看 | 6.49 | 8.67 |
| B 南区落位后，在变换后的四站与地面站 | 2.24 | 5.54 |

- B 加入 [12–15 幢的标定](orchard.md)。同一 2-17 全景在南北区的位置相差约 7.51 m。在南区 2-04 和 2 的原机位看 A 的解，10 点和 15 点误差分别 72.54、80.27 px。用这 25 点、南区的 2-17、地面两面和回望 15 幢时墙角的横坐标共同估计相似变换，局部微调柱距、退进、地面站。没有移动其他楼栋、改写相邻片区的相机或共用格网。
- [seven_join.py](../survey/seven_join.py) 在 B 的原始南区两机位重新投影得 11.41 和 19.04 px，另加本地角度修正后 4.51 和 3.42 px。比较画面 `sevenDistant`、`sevenCentre` 使用南区原机位，其余空中窗口沿用统一变换后的北区局部观测站。最大留出差在 2-18 左面西端柱脚，约 21.97 px。回望 15 幢的东北角按首层以下 0.387 m 试投，水平偏 26.43 px、纵向偏 87.55 px。墙脚有遮挡，坡度、两区高程和楼层高度均有疑问。保留此读数，不用它单独修改公寓高度。
- [seven.py](../survey/seven.py) 中的 `MODEL` 为放入整校的参数。东南角约 (−427.58, −173.94)，二层东南外檐 Z 约 13.44 m，明廊地坪约 3.67 m。相对 A 的等比系数约 0.97405。南侧柱距 6.86 m，东侧 6.89 m。四级踏步进深估计 0.340 m，每级约 0.144 m。弧檐半径约 18.34 m。十进制位数用于复建。

### 模型修改前的对照

- 看了 `build/pukou/run-P49-final-t/before/` 的北区原机位五幅。下视的圆筒没有中间天窗，西塔、东梯和屋顶弧墙均缺。东坡大多落成草坪和行道树。A 在 `build/pukou/run-P50-station-a/views` 另看了 2-18 的四面和四个局部窗。原站位正对旧路中线，回望中公寓和现场错开。A 可用 `seven.windows(study=True)` 的位置复原。
- B 在 `build/pukou/run-P50-join-b/views/` 看了 `sevenRoof`、`sevenEast`、`sevenWinter`、`sevenRear`、`sevenNorth`、`sevenDistant`、`sevenCentre`、`sevenSouth`、`sevenFlight`、`sevenGate`、`sevenHill` 和 `sevenFaceF/L/B/R`。回看已能见 15 幢东北角，前景仍是路缘、草带和旧占位柱子。后续对照以 B 的取景为准。
- 使用 `--layout campus --step 4`。A、B 组装分别 99.37、93.24 秒，同一旧场景 141 组、2,890 件、10,606,118 源三角形，展开 52,887,341。两个目录合计约 2.7 MiB，余盘约 2,367 MiB。本阶段仅核对位置与比例，没有复测交换或引擎。下一步以两站影像核对 OSM w99661971 和草坡，重做楼体及外梯。

## C–O · 从停车场上育英路

2026-12-31 UTC。全景 2-17 的下视面可沿三段浅色踏步数出 33 道级面，方向与 [w99661971](https://www.openstreetmap.org/way/99661971) 接近。2-18 正面、2 正面和 2-10 右面能分别看到下口、侧面和上平台。改成下方宿舍环道南段到停车场，上方通往百年亭的弯道延续，之间走楼梯。全景所见的通行方式和绿化不能证明今天的开放情况。

### 尺度与矛盾

- C 在 2-17 下视原面 (614, 6570) 起的 105% 窗口读三个十一峰组，不把两处长平台折算成级数。与两张正面影像中 9 个高视点、6 个低视点扶手读数联合估计，进深 0.356 m、踢面 0.144 m、两处平台各约 2.484 m、宽 4.04 m。由 (−414.18, −147.95, 3.102) 升至 (−400.18, −140.95, 7.838)。该高度抬高了育英路西口，2-10 原机位石球最大偏差达 62.37 px，眼高只余约 0.97 m。相邻道路和机位此前已由独立近景标定。
- K 起保留这段育英路和十颗石球的控制，增加 2-10 右面的 9 个建筑读数、4 个栏杆读数、1 个留出点及下视四角。无约束解约 0.1212 m 每级，到顶 7.105 m。沿用几何检查的 122–166 mm 试建区间，给首级下方缓坡留 0.5 mm 余量，解落在下限 0.1225 m。这是通行建模的取舍，须实测。宽约 3.94 m、进深 0.378 m、平台 2.514 m，扶手高 0.933 m。坡脚 (−414.183, −147.944, 3.099)，坡顶 (−399.512, −140.711, 7.142)，高差 4.0425 m。
- 下表列各自裁片的单坐标均方根，留出列单列一点的二维距离。见 [下口解](../survey/seven_rise_fit.py)、[上口反查](../survey/seven_crest_fit.py) 和 [落位](../survey/seven_rise.py)。右面诊断机位与 2-10 原站位间的差约为 (+0.65, −0.91, +0.064) m，角度约 (+0.23°, +0.97°, +1.05°)。只用于看东坡和食堂，未替换路口机位。上口拟合的改善很大程度来自这组变化。修正后两处斜看扶手的最大点差仍达 54.99 px。影像拼接、尺度、相对高程和同名点选取均可能有偏差。

| 解 | 下视沿梯 px | 下视横向 px | 俯看扶手 px | 仰看扶手 px | 上口楼面 px | 上口栏杆 px | 留出 px |
|---|---:|---:|---:|---:|---:|---:|---:|
| C、路口原位 | 0.60 | 1.11 | 8.59 | 12.86 | 37.36 | 141.22 | 123.18 |
| L、路口原位 | 0.80 | 2.11 | 11.29 | 20.69 | 37.36 | 135.65 | 107.19 |
| L、诊断机位 | 0.80 | 2.11 | 11.29 | 20.69 | 3.35 | 3.01 | 27.32 |

### 看图和修正

- C 在 `build/pukou/run-P50-rise-c/` 看了 SevenRise、SevenMiddle、SevenDrop、SevenReturn、SevenWall、SevenUpper 六幅及上下行 16 帧。网页抽测 12 条路径、7,264 个位置均可通过。用三维脚底射线查到上行 1 处、下行 2 处踩到横过主路的圆缘石。D 在路中线前 4.175 m 截短挡边，再看 SevenReturn、SevenWall、SevenUpper。双向检查恢复通过。浴室道路检查的裁窗同时向南扩到 Y −208，覆盖改后的南端。
- 修正 E 的数学函数引用。F 看同组六幅、sevenHill、sevenNorth、步行 10 帧。G 以 2-18 的暗土堆与乱石修正直墙，增设坡地九处彩色胎圈、六盏灯、前场三辆车、树和灌丛。看六幅和 sevenHill。H 扩大接地检查范围，补进漏掉的四株。I 在整校复看六幅、sevenSouth、sevenHill、sevenNorth、sevenCentre 和 25 帧。659 条路径有两条异常。往双亭园的 TwinLane、TwinRide 分别有 8、7 个样点穿过 (−385.98, −129.14) 附近的新树。J 按路面外扩 0.96 m 避让，复看 SevenUpper、SevenReturn、sevenHill 和 20 帧，双向人体侧距最小约 0.446 m。
- K 看 sevenOver、sevenStrip、sevenSteps、sevenBack、sevenBend、sevenHill 及 SevenDrop、SevenReturn、SevenRise、TwinStones。局部场景最初缺西侧支路，第一次楼梯拟合也未达首级要求。L 补上支路和限界，复看上述前五窗与前三张人视。按实景只在一侧续长约 3.42 m 扶手。平台另做 2,829 枚浅嵌卵石、对侧灯和边石。路旁尚有一段深色直沟。M 回填并建横穿小径，看 SevenDrop、SevenWall、SevenReturn、sevenStrip、sevenOver。N 进一步补两翼缓坡，看七帧横穿、两幅定点与上两张裁窗。转身俯看时前景有栏杆，视线能越过上沿看到下口和停车位。

### 整校 O

`build/pukou/run-P50-ridge-o/`，地形 4 m。143 组、2,915 件，源三角形 10,708,299，展开 53,501,538。装配 95.24 秒。看过 sevenOver、sevenStrip、sevenSteps、sevenBack、sevenBend、sevenHill 六窗，SevenReturn、SevenDrop、SevenWall、SevenRise、TwinStones 五站和下列八条路径各四帧。网页包 57,454,942 B，在 Node 调用实际网页导航代码，660 条检测路径合计 402,132 个位置无告警。本轮没单独启动 WebGL。场景和 HTML 在内存盘复建，日志与小图另存。

- [踏步、接路和车轮检查](../survey/seven_rise_check.py)读取落盘网格，21,021 个踏面点、2,343 个起步点、6,336 个坡顶点、7,320 个横向点。横径相邻 38 mm 内最大高差约 16.87 mm。32 株新树的树干外缘离所测路面最少 0.661 m。三辆车的十二个轮底与接触面高差均小于 0.001 mm。这是构件接合精度。
- [育英路](../survey/laneway_check.py)复测 40,021 个路面点和 46 个车轮，轮底高差最大 0.6522 mm。西口 2-10 原机位石球最大偏差回到 7.6531 px。三处石球投影检查和两端路面的回读须随路面变更一起复做。
- [三维步行](../film/stride.py)按 5 cm 间隔测试 16,130 个位置。SevenClimb、SevenDown、SevenLateral、TwinLane、TwinRide、BathPass、BathReturn、OrchardLane 均无异常。双向主阶最小侧距 0.399 m，最大级差 0.126 m，横径最小侧距 0.466 m、上方净空约 3.02 m。未按无障碍路线验收。

从仓库根新建目录后执行。另按[浴室](bath.md)复查北侧，按[双亭园](shuangting.md)复查西端接缝。下面的 `model` 是对应版本以 `--layout campus --step 4` 生成的目录。

```bash
p=campuses/pukou
r=$(mktemp -d build/pukou/check-seven-XXXXXX)
for name in seven_rise_fit seven_crest_fit
do
  .venv/bin/python -I "$p/survey/$name.py" "$r/$name.json"
done
for name in seven_rise laneway green arcade twin
do
  .venv/bin/python -I "$p/survey/${name}_check.py" "$model" "$r/$name.json"
done
```

[东坡前后对照](../evidence/P50-ridge.jpg)。第一行 B 和 O 均为整校。第二行 K 仅搭了路面和东坡，O 在同一诊断窗口可见两端路径导向、侧面的回填、卵石和下方建筑。O 尚保留旧圆筒楼，朝下看时会遮住建筑背后的树，下一步按 A–B 的控制重建原七食堂。O 目录约 2 MiB，全盘余约 2,354 MiB。没有新增现场测量、Blender 交换或游戏引擎验收。

## P–W · 两层楼、天窗与西侧外梯

### 西侧测读

P 在既有底图上复核 2-18 左、正，2-04 正和 2-17 下，回看 2 与 2-08。同一点的多幅缩窗仅用于检验相对位置。新读的像素见 [seven_west_fit.py](../survey/seven_west_fit.py)。四窗各有 14、2、6、6 个读点，单坐标 RMS 依次 9.95、4.13、12.27、8.45 px。另 5 个复核点最大二维距离 32.65 px。15 根玻璃竖梃的投影拟合 RMS 3.59 px，圆弧半径约 19.15 m。两端按等距延伸，局部水平偏差可达 50 px。西端采用折回收口。2-10 等既有机位及整片山坡未随此调整。

两跑内外半径约 17.77 / 21.25 m。中转平台 Z 5.72 m，二层 7.70 m。遮挡段按每跑 12 级推定，级高约 171 / 165 mm。入口玻璃、台阶、雨篷内侧和楼板按 [seven_west.py](../survey/seven_west.py) 和 [seven_walk.py](../survey/seven_walk.py) 的角度衔接。沿街能看到红色店招、挑檐、外机和透明小窗。「小吃窗口」是概括用途的自制标记，不认定店名和现行经营。门扇开启和后勤区布置待查。

### 回看与修正

以下为原生三维低采样实渲，Q–S、U、V 为局部装配。各轮在 `build/pukou/run-P50-*-<轮次小写>/` 留下日志。

- Q 按窗列重建两层轮廓、挑空的柱廊、退后的弧形入口、台阶、两端转角、红边弧墙及开洞屋顶。看过 sevenSouth、Gate、Flight、East、Roof、Over、Rear、Centre 和 D7Glazing、Porch、Roof、Atrium、Rear、Air。屋面机房长短轴取值错位，大块方盒遮过天窗，西侧外挑件反向。
- R 纠正尺寸的对应、翻回托架，调天窗透光。[对照上图](../evidence/P50-turn.jpg)同机位看 sevenRoof，另看 sevenEast、Rear、Centre、Flight 和 D7Atrium、Roof、Air。新增 [seven_check.py](../survey/seven_check.py) 从回读顶点校核柱脚和檐口。故意单独平移机房或弧墙短柱的两种临时错误均能被检出。R 机房仍待细分。
- S 加入扇形两跑、深红砖、金属扶手、两片青色雨篷及外梯下的独立窗口。看过 sevenSouth、Flight、Gate、Distant、Roof 和 D7Glazing、Foot、Turn、Shade、Market、Canopy、Air。售卖窗三角撑悬出约 27 cm，红色板边穿进梯帮。T 换了落点和折面方向，收短店招、加下托。[对照下图](../evidence/P50-turn.jpg)为 R / V。
- T 动线首次测试 5 条中 3 条异常，天窗下半径越界切回一楼，柱廊斜穿 c1。改为保持当前楼层，横穿位置移约 1.46 m。U 五条主线通过。额外沿半径 18.364、19.510、20.656 m 分别双向走，内侧首阶旁的玻璃收口墙两向各挡 6 点。V 将首跨角度折回，内端退出踏面，原容差不变。U 与 V 复看 D7Foot、Market 等近景和 30 帧行进图，U 看 sevenGate、Flight，V 加看 Centre。V 局部 21 条路径、11,515 个位置均通过。室内白地、远侧车场尚空。
### 整校 W

`build/pukou/run-P50-house-w/` 用 4 m 地形，143 组、3,001 件、源三角形 10,773,897、实例化后 53,567,136。装配 95 秒，场景临时写入内存盘。检查脚本除 O 的项目外，增加如下两项。后续装修会改变遮挡，应再复测。

```bash
.venv/bin/python -I "$p/survey/seven_west_fit.py" "$r/west.json"
.venv/bin/python -I "$p/survey/seven_check.py" "$model" "$r/house.json"
```

- 53 处控制包含柱底均值，最大偏差 0.01522 mm。回读投影 78 点 RMS 2.236 px，另 15 点 RMS 5.542 px。15 个天窗共 60 条采光线穿到二层，13 根短柱共 52 个底角埋入屋面至少 72 mm。前一轮的问题涉及机房次序，故顶层控制覆盖机房、采光顶、围合弧墙和两个出屋面竖井。
- 扇梯验算内净采样宽 2.85 m，共 12,975 点。踏步 48 个端角最大偏差 0.01569 mm，面层附加厚度最大 3.101 mm。此为构件定位误差。上方构件筛选仅算整片高于 6.642 m 的三角面，另用 stride 近身检查扶手、挑檐、门框等。SevenFan、SevenFanDown、SevenDining、SevenExit、SevenPorch、SevenDown 六条共 7,506 个位置，最小侧距 0.35051 m，门下实测模型净高最小 2.1218 m，弧梯线 2.28477 m。网页包 57,611,480 B，Node 运行网页导航 671 条测试路径、409,197 点无告警。此轮未重开浏览器、Blender 或引擎。
- W 看过 sevenSouth、Flight、Gate、Roof、Over、Centre、East、Rear 与 D7Porch、Glazing、Canopy、Roof、Rear、Air，逐条看上述六线各三帧。东坡栏杆后能见到转角和出挑的二层，西侧外梯接通校道前坪与上层入口，后勤墙外草地仍缺卸货面。P–W 目录共 5.6 MiB，全盘余约 2,347 MiB。下一步复查门头、门帘、前场小件、室内推定和后勤接地。

## X–Y · 门头和檐下

再读 2-18 正面、2-08 左面和 2-17 俯看。正面可见的「就餐出口」「就餐入口」分别挂在相邻透光门头下。玻璃前有两组活动展板，近侧七格，远侧遮挡格数暂按七格。两侧浅色横牌和转角双面竖牌在照片中基本褪白，不辨识其原文。用自绘抽象图形、素色和结构描出，未引入原海报图案或照片。门帘暂按向门边收拢的状态，保留中间可步行的开口。

- [檐下两轮对照](../evidence/P50-lobby.jpg)。X 使用原有机位，2-18 正面缩窗三处牌框角落偏差最大 14.294 px，东展板左边外机与柱脚重叠。Y 将正面横牌按 156 mm 前凸回算，另改转角牌宽度。回读 3 点误差 1.645、3.552、1.634 px，属于调形点。将外机向南转到柱前。按网格筛出下部三角面再投影，X 被新检查检出，Y 外机至柱脚、入口窗框间距最小约 354、109 mm。展板至外机、柱脚与窗框均超过 1 m。门洞实物净宽、外机型号、展板位置及其现如今是否还在都无法确定。
- `run-P50-lobby-x` 与 `run-P50-panel-y` 局部测试，约 1.6 MiB。两版看过 sevenGate、South、East、D7Porch、Glazing、Entry、Displays、Foot、East，分别看 20、15 帧行进图。五条三维路线和 21 条网页导航路径复测无告警。Y 局部展开 985,350 三角形。未复建整体或测试引擎。下一步补两层推定内装和周边。
