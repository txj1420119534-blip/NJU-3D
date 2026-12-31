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
