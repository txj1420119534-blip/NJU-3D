# 南雍楼临路花园

2026-12-30 UTC。接 [d3e876c](https://github.com/txj1420119534-blip/NJU-3D/commit/d3e876c)。沿用[三机位近景解](glen-01.md)、同一米制坐标和来源许可。以[中衡 A12](https://www.artsgroup.cn/zhonghengdongtai/rewenlianjie/2023-12-29/558.html)核对格网与弧形边，按[校方影片](https://njusz.nju.edu.cn/c5/39/c67331a640313/page.htm) F34.4 读临路开口。F33.4、F33.6 用于核对路侧铺地的两端。两帧也用于上一版景石和相机求解。

## 铺装和临窗种植

旧版等宽直边令南侧开口偏窄，灯落在铺面上。将 d = 105.103–110.566 改为 105.105–115.483，沿斜路缘的开口宽约 10.46 m。向北转弯绕花坛，保留原来入廊方向和高程。按一套 391 mm 方格在边缘裁切铺石，下层连续找平，覆盖约 67.81 m²。靠坡口另做一条浅石沟，绕种植岛分流，窗墙下接低绿篱。材料、边界、沟深、单块石和植栽均为实景估算。开花颜色和实际雨水出路未知。

| 画面 | 用途 | 原版开口 RMS px | 改后两端 RMS px |
| --- | --- | --- | --- |
| F33.4 | 复核 | 32.78 | 6.41 |
| F33.6 | 复核 | 34.02 | 4.90 |
| F34.4 | 估读 | 96.37 | 13.19 |

- [回读程序](../survey/pocketfit.py)只检验路缘的两个端点，不将这些残差推广至整片花坛。6 条视线均未遇到阻挡。3,080 个铺地采样均有承托，包含接缝时与预设坡面最大差 5.56 mm。
- 按浏览器的无台阶模式双向走过主线 84.89 m，另测经扇面两侧入廊的 27.89、32.32 m 两条路径。主线最大单次高差 10 mm，另两线各为 9 mm。此为几何仿真，未核查建成坡度或无障碍规范。
- 旧三机位的 49 个建筑点仍可见。A12 有 3 个观测点被折板、树冠或背后窗遮挡，坡道口 F33.4 一处檐下仍被侧墙挡住。补植后发现旧版坡口移栽树正落在两牌之间，改植到林缘。浅色草地在画幅边缘还有一次矩形色差，向外延续了相同材质。

左 `run-glen2`，右 `run-pocket3`，整校 790 × 444 光追，各 4 样本。依次看 A12、F34.4、花坛转角、一层窗边。

![扇面和种植前后](../evidence/pocket-garden.jpg)

```bash
z=campuses/suzhou
.venv/bin/python -I "$z/survey/pocketfit.py" "$MODEL" "$QA/pocket"
.venv/bin/python -I "$z/web/inspect.py" "$MODEL" --report "$QA/walk.json"
.venv/bin/python -I "$z/film/frame.py" "$TOOL" "$MODEL" "$QA/views" RoadA12 GlenF344 GlenGarden HillLobby -w 790 -s 4 -j 4 --preview-jpeg
```

## 路口连续复核

左 `run-slope3c`，右 `run-pocket3c`，Blender 4.5.16 LTS，Cycles 整校 1264 × 711，6 样本，夏季 9.7 时。上两行沿路俯瞰，下行窗下人眼。两版之间还包括[山径](woodland-01.md)、[景石](glen-01.md)、道路和车库坡口的变化。重看右版标牌、斑马线与临窗绿篱，另看 RoadA12 和 GlenGarden，转角灯和曲线分缝可见。玻璃内仍为简化陈设，草沟与高差是推定。

![坡口与花境跨阶段对照](../evidence/pocket-cycles.jpg)
