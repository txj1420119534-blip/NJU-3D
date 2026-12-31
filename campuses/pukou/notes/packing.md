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
