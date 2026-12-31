# 苏州第一轮复建入口

**2026-12-31 增订**　取最终装配的整校几何，请先读[从源码复建 N8](../REBUILD.md)。本页的 `release.sh` 工作流生成原版 H 及其制作资料，仍保留以便比较。以 H 为输入，按[回装顺序](../porch/README.md#整校回装至阅览与过道版)可独立复现 N8。两次导出的项目、影像、深度表和步行记录各有来源摘要，不能跨版拼接。

在仓库根目录使用已验收的 GIS 和 Blender 4.5.16 LTS 环境。[release.sh](../release.sh) 只汇集苏州命令。传入一个从未使用的 `build/suzhou/run-*` 目录名。整套交付使用同一个网格和相机文件。先按根文档完成环境检查和 LTS 回归，再开始大件总装。启动检查若提示存储紧张，须先复核已有产物的归档和权限。

```bash
z=campuses/suzhou
r=build/suzhou/run-sz01
bash "$z/release.sh" prepare "$r" "${INCLUDE:-/usr/include}"
```

先看 `$r/qa/keys/` 的六个机位、射线摘要和实例数，再决定整片。正式影片 59 镜，最长的一项，可独立按章续渲。以下每项只跑一次，Blender 重开和 GLB 导入依次进行，避免两个内存高峰重叠。用 `$r/logs/` 下的新文件保留各项输出。

```bash
bash "$z/release.sh" film "$r"
bash "$z/release.sh" blend "$r"
bash "$z/release.sh" glb "$r"
bash "$z/release.sh" web "$r"
bash "$z/release.sh" walk "$r"
bash "$z/release.sh" survey "$r"
bash "$z/release.sh" exchange "$r"
bash "$z/release.sh" review "$r"
bash "$z/release.sh" storage "$r"
```

- `prepare` 记录 Git 版本和本地逐文件 SHA-256，编译 [Embree 渲染器](instances.md)，生成 SJ01，查网格、庭院、屋顶断面和逐帧遮挡。此阶段输出错误时先读日志，不以检查失败的场景继续。
- `film` 以 1920 × 1080、每像素 9 采样、24 fps 和 CRF 17 编码，片名与章节来自相机元数据。只在原进程退出且输入一致时将 `film` 改为 `resume`。保留原目录。若采用后续合成，用 `review "$r" cut_02` 等实际名称重新解码。
- `blend` 和 `glb` 各含整校和单独资产，依次重开。检查报告分别在 `qa/blend_site`、`qa/blend`、`qa/glb_site`、`qa/glb`。GLB 使用 Blender 的 glTF 2.0 导入器验证，未覆盖游戏引擎。
- [Blender 整校与资产包](blend-01.md)同时检查三角面和四边面的顺序、材质和逐角 UV，并写出 `Suzhou-Blender.zip`。下载压缩包后先解压，保留 `NOTICE.txt`，可在解压目录运行 `sha256sum -c SHA256SUMS`。整校和单栋共享建筑，勿合并叠放。[GLB 读回与 Khronos 校验](glb-01.md)另列。
- `web` 生成单文件沙盘，直接用桌面浏览器打开 `Suzhou.html`。`walk` 复验通路、人物与影片中的步行段。另按 [Web 说明](../web/README.md) 执行浏览器及触摸测试。
- `storage` 只读汇报使用量。完整成品可能使后续 LTS 的起跑检查暂停。遵循根目录的存储规定保留验收证据和归档，不能自动删除旧产物。

在 `walk` 后做 `survey`，后者会复用接触检测。完成 `blend`、`glb` 和 `survey` 后，可用 `exchange` 同时核对两套文件和压缩包。先确认 Node 可解析 `gltf-validator@2.0.0-dev.3.10`，缺失时按[单独检查的说明](glb-01.md#从实际交付包复核)只补项目工具。不要重复解包。如果已经单独完成解包和 Khronos 两项验证，直接执行 `.venv/bin/python -I "$z/atlas/evidence.py" exchange "$r"` 即可。报告见[整校验收索引](exchange-final.md)。

## 长片中的局部核看

分章出片期间可指定已验完的章节，序号从 1 起。输出用新目录。例子抽查东门和水院，逐帧解码这两章，记录亮度、相邻帧变化、完全重复帧和各五张取样。目视检查条带及报告提示的突变位置。场景摘要不符、缺少验收记录、重复编号、超出范围时停止。

```bash
.venv/bin/python -I "$z/film/review.py" "$r/site" "$r/film" "$r/qa/watch-02-03" --only 2 3
```

整片拼接后再运行上面的 `review`，它对交付文件本身做完整解码。整片检查不能指定 `--only`。
