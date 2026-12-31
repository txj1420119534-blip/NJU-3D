# P47 · 离线沙盘的数据量

2026-12-31 UTC，以 `29ecac9` 的门区和两条过街路线做对照。每个网格批次已有四列 16 位无符号数，分别是相对于包围盒的三轴顶点和调色板编号。原有的三角索引按批次使用 16 位或 32 位整数。现在先对逐行差值按位宽取模，分列重排同一字节位置，再送入原 gzip。浏览器在交给 WebGL 前做逆变换，每次的暂存只涉及一个数组。没有改动原有量化、顶点共享、材质、视距筛选、碰撞和楼层判定。

- [预处理](../viewer/mesh_bytes.py) 与 [运行端](../viewer/view.js) 共享格式名 `delta-columns-le-v1`。可用 `pack.py --plain` 生成未重排版。旧包内置旧版查看器。位宽回绕、跨 255 号材质、填充、近远索引和错误检测可运行 `.venv/bin/python -I campuses/pukou/viewer/mesh_check.py`。
- 先在 P31 已有整校包上试算，2,628 批次共 84,320,560 字节的二进制主体逐字节还原。沿用原头部计算内嵌数据量，63,963,632 降至 23,302,748 字节。只读取了旧包。该数字只说明旧包上的压缩试算。
- 新建 8 m 轴线对照包，各取 GateWestCross 与 GateEastCross。生成器默认、`--plain` 两次运行得到 9,361,728 与 23,946,604 字节，减少约 60.9%。两包均用 Node 实际调用查看器的还原函数，所得二进制 SHA-256 都是 `beddd9d5c2d854a4a83b9170631c16e2e3d6d63e7ecd748dc90025b8c2c604de`。57 条路径 23,230 次位置测试结果相同，无异常。Python 另行还原并核对 505 种材质、899 个网格批次、41 个立面和 2,026,933 个源三角形的角点与材质对应关系。
- 两套均在离线 Chromium 156.0.8078.79、SwiftShader、850 × 506 窗口从内存打开。分别看过 RoadOpposite 街对面、RoadJunction 路口俯瞰、SouthPorch 柱脚和檐底。六张截图按机位两两 PNG 哈希一致，无脚本异常。这一对照只验证压缩前后的一致性。
- 本机复核日志和截图在 `build/pukou/run-P47-encoding-a/`、`build/pukou/run-P47-encoding-b/`。后者保留约 2.4 MiB，完成后磁盘余 2,501 MiB。对照 HTML 仅在临时装配中生成。当天原样执行 LTS 复检，基准样例总览、南立面、东立面、草坪人视与 Blender、GLB 回读正常。未在真实手机、独显、VR、Unity 或 UE 测试。下一步用新树冠与整校数据复查实际体积、行走和立面。

在模型、镜头、步行文件已经生成后，从仓库根按下列方式复核。输出放在新建目录，保留原文件。

```bash
p=campuses/pukou
.venv/bin/python -I "$p/viewer/pack.py" "$model" "$shots" "$out/Guide.html" --walks "$walks"
.venv/bin/python -I "$p/viewer/palette_check.py" "$model" "$out/Guide.html" "$out/palette.json"
node "$p/viewer/navigate.cjs" "$out/Guide.html" "$out/nav.json"
```

## P45 A · 整校可编辑文件与交换文件的实包测量

12 月 30 日至 31 日 UTC 的试验从 `23f0b3f8ad3b010ccdafc33dcdf9d925b42f127b`（P44 K）导出，早于学府路的改动。复看此前 P44 K 的门区人视、立面、过街朝向和明湖画面，另看本页 P47 的网页配对。P45 A 只查文件和几何回读，没有生成新渲染。默认仍由 Blender 压缩。可在 [studio.py](../studio.py) 的 build 以及 [exchange.py](../exchange.py) 的 export 后加 `--raw-blend`，用于跨文件压缩试验。独立文件的局部原点、原型复用、单位和材质保留原约定。

- 装配分辨率 4 m，用时 92.63 秒。132 组资产、2,766 个部件、10,239,159 个源三角形。整校 Blender 场景 23,682 个物体。导出和回读各 22,521 个网格物体与 492 种材质，源、GLB 和回读均为 49,662,702 个展开三角形。GLB 根坐标误差最大值为 0。各组在整校 GLB 回读后的包围盒最大误差约 0.0614 mm。
- 新进程 `exchange.py verify "$out" --all` 另测 132 组本地原点 GLB，外加会堂 LOD1。96 份建筑和道具的独立 Blender 文件也逐份打开。分组 GLB、分组 Blender 包围盒误差上界分别约 0.0923、0.0229 mm，异常表为空。地形与植被等在整校 Blender 中可编辑。误差是文件交换误差，不能代替实地测量。
- 整校 Blender 978,925,557 B，整校 GLB 795,484,448 B，独立 Blender 和 GLB 目录各约 694、801 MB。四类分别用 tar 接 zstd 长窗口模式，得到 223,056,366、288,476,602、119,332,364、288,203,742 B。再按两种格式各自合并，tar 接 xz，LZMA2 单线程、768 MiB 字典、hc4、nice 92。编辑文件共 216,678,884 B，GLB 共 366,615,360 B，合计约 556 MiB。两次 xz 合计约 37 分钟，峰值常驻约 5.2 GiB。只对压缩输出计数，不把这两份试验流列作交付。
- 本机记录在 `build/pukou/run-P45-size-a`，约 1.2 MiB。导出文件仅在内存盘用于文件测试，B 复用这批临时输入。当前盘余约 2,486 MiB，按仓库余量要求不能直接保留上述两次试验流。未清理旧文件，未在 Unity 或 UE 中测试。下一步验证针对已知几何数据的可逆变换，逐份核对还原哈希。

## P47 C · 维持路口标线，复查步行接管

[软件渲染下的同站对照](../evidence/P47-pavement.jpg)。先看上次的 RoadJunction，发现影像中的两处过街标线在网页里消失。用 P46 I 同一份 4 m 轴线几何，取 `10f47fe` 的查看器生成对照版。两套页面保留 918 批网格，38,704,960 B 未压缩数据。浏览器使用 Chromium、SwiftShader 和 960 × 540 窗口，网络关闭，加载本机生成的页面。

- 原来软件渲染从高于 52 m 的视角排除第三级细节，连同 `land_marks` 一起排除。现在让路标和路面在静止的同一机位一起显示。仅改查看器细节分类。校外背景开关同时控制新增的 `southScreen`，不影响近处路面、行道树和碰撞。
- 看了前后两个相同格网坐标的鸟瞰窗口，西侧过街与关掉背景的西侧过街，东侧过街、街对面望门楼、按键出发与停止、两个方向的暂停与接管。模型中西口由本地 (−42.77, −436.16) 走到对面人行道，行进约 32 m 后停下。西、东路线暂停和 G 接管时读数分别保持为 E −7.9、N −466.7 和 E 29.9、N −465.8，显示精度 0.1 m。过街路线仅作虚拟体验。
- 实测入口 `python campuses/pukou/viewer/smoke.py "$guide" "$out" --street`，需要 Playwright 和 Chromium，输入须为可信的本机生成物。导航复查 57 条轨迹、23,230 个位置，异常数为 0。测试包约 11.24 MB，Cloud `build/pukou/run-P47-pavement-c/` 保留约 3 MiB 日志和截图，全盘约余 2,473 MiB。本次未测试真机 GPU、移动浏览器或游戏引擎。下一步在完整整校和其他路口复查。

## P45 B–C · 原文件无损还原

12 月 31 日 UTC。可先用 `python -I campuses/pukou/bundle/check.py` 跑小样。正式打包要求同目录的整校原始 Blender、分组源文件、交换文件与完整回读记录。先按上文导出，再跑 `exchange.py verify --all`。使用一个有足够空间的临时目录，打包时会完整还原一遍。

```bash
p=campuses/pukou
.venv/bin/python -I "$p/bundle/pack.py" "$model" "$out/Pukou-models.zip" --scratch "$temp"
```

接收端须核对发布文件的 SHA-256，只运行可信包。用含 NumPy 的 64 位 Python，在压缩包所在目录执行以下两种命令之一。目标目录必须尚未创建，父目录须存在。普通 ZIP 查看器可直接看说明、署名、清单和回读记录。要还原二进制模型请用脚本，预留 5 GiB 盘及数 GiB 内存。实测 Python 3.12.14、NumPy 2.5.5、Linux。无需 Blender 参与解压。

```bash
python -I Pukou-models.zip Pukou
python -I /path/to/campuses/pukou/bundle/restore.py Pukou --archive Pukou-models.zip
```

末尾加 `--main-only` 只取整校 `Pukou.blend` 和 `exchange/Pukou.glb` 以及随包文档。完整还原还含 `exchange/source/` 和 `exchange/individual/`。成功后检查 `model-hashes.json`。还原报错请保留现场，换新目录重试。

- [打包](../bundle/pack.py)依据原始文件的 Blender 4.5 数据块和 glTF 索引复用重复片段。逐字节比较通过的面角、UV 和顶点才用坐标映射。法线保留原二进制值。从 [还原](../bundle/restore.py) 得到的数据须逐文件符合原导出哈希。发布包另核对一遍实际写出的文件。任何一步失败都不能当成交付。试验不量化，不合并源资产，也不改原件。
- B 沿用 A 的 4 m 整校输入。231 个模型文件共 3,269,417,612 B，其中分组 Blender 96 个，分组 GLB 133 个，后者含会堂的额外 LOD。测试归档 177,037,251 B，约占原文件的 5.42%，封包 251.72 秒，231 个文件全部通过还原校验。B 尚未包含 C 新增的五份文档和独立命令入口。
- C 从 `6313b32` 的 8 m 轴线场景构建，27 组中选 6 组测试交换。12 个模型文件共 258,176,127 B，完整测试包 20,179,613 B。经命令入口解压、核对写盘内容。再从源码只取两份主文件共 229,668,880 B，逐字节与原件相同。已有目标目录被拒绝。独立[小样测试](../bundle/check.py)覆盖三种位宽、浮点正负零、法线、跨文件引用、越界路径、内容不符及截断和多余字节，四组均通过。
- B、C 的导出和还原工件只用于内存盘试验。Cloud 的 `build/pukou/run-P45-repack-b` 和 `build/pukou/run-P45-zipapp-c` 仅存日志、哈希等约 208 KiB，全盘余约 2,465 MiB。复看 P46 J 前后两对取景与四个门区视角，封包本身不产生新画面。未测其他操作系统及游戏引擎。下一步在交付版整校上复跑含独立入口的全量流程。
