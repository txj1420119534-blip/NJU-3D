# NJU-3D

南京大学四校区的可编辑 Blender 外景工程。首个样例为鼓楼北大楼与楼前草坪，包含可复建的 Python 源码、四个固定机位和模型验证脚本。建筑按公开图纸与实景近似重建，景观为示意。其余三个校区当前仅整理了建模参考资料。

![北大楼及楼前草坪，Blender Cycles 实际渲染](sample/overview.png)

[Blender 工程](sample/north.blend) · [GLB 模型](sample/north.glb) · [草坪视角](sample/lawn.png) · [南立面](sample/south.png) · [东立面](sample/east.png) · [验证结果](sample/verify.txt)

## 校区资料

[鼓楼 · 北大楼](campuses/gulou/README.md)　[仙林 · 杜厦图书馆](campuses/xianlin/README.md)　[浦口 · 科学会堂](campuses/pukou/README.md)　[苏州 · 东区教学行政综合体](campuses/suzhou/README.md)

## 在 Codex Cloud 跑第一轮

使用已关联本仓库的环境。已有任务先检查工作区改动和当前提交，确认根目录有 `AGENTS.md` 和 `tools/check.sh`。任务若仍处于建仓时的版本，先保留本地工作，再同步 `main`。首次配置可在网页或桌面端选择 Work in → Cloud → Create environment，关联本仓库并填写以下任务。

> 读 README.md 和 AGENTS.md。用 bash tools/check.sh 复现鼓楼北大楼，先只验证环境。确认 Blender 版本、Cycles CPU 渲染、四张 PNG、重开 blend 和重新导入 GLB。逐张查看本次构建的预览并贴出概览和草坪视角，说明哪几个几何问题影响辨认。暂不改建筑。把跑通的安装流程记录为可复用环境配置。

如果环境没有可用 Blender，Linux x86_64 脚本会尝试从 [Blender 官方下载站](https://download.blender.org/release/Blender4.5/)获取 4.5.16，核对 SHA-256 后安装到用户目录。按需允许 download.blender.org 和实际重定向到的下载域名。如果缺少系统动态库，让设置会话按报错补齐。已有合适版本时，建模与测试可离线运行。环境验证通过后，保存并 Publish 到个人环境，使用新任务复跑。环境设置见 [Codex Cloud 官方文档](https://learn.chatgpt.com/docs/environments/cloud-environments)。

样例用 Blender 4.3.2 的 Linux 版本、Cycles CPU 制作并验证。4.5.16 的自动下载与安装分支尚未实测。请在目标环境单独验证，并尽量统一云端与本地的版本。程序不需额外的 Python 包。检查脚本会生成独立目录，避免旧预览混入。

## 常用命令

在仓库根目录用 Bash 运行。第一条完成低分辨率构建和验证。第二条可选，按仓库内样图的参数运行。

```bash
bash tools/check.sh
WIDTH=1440 SAMPLES=48 bash tools/check.sh
```

如需指定可执行文件，可设置 BLENDER 为其完整路径。若要固定到 4.5.16，可在未设置 BLENDER 时运行 `bash tools/check.sh --pinned`。只给环境准备软件时用 `bash tools/setup_blender.sh`，它会输出可执行文件路径。每轮结果在终端最后一行打印。Windows 本机也可在仓库根目录用 PowerShell 调用已加入 PATH 的 Blender，使用全新输出目录。

```powershell
$dest = "build/gulou/" + [guid]::NewGuid().ToString("N")
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P campuses/gulou/north.py -- --out $dest --width 840 --samples 6
if ($LASTEXITCODE -eq 0) {
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/verify.py -- $dest
}
```

## 样例与后续迭代

`sample/` 保存首版样例，`build/` 存放每次重建的独立结果。可在本机浏览样例或运行下方命令单独验证原始模型。

```bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/verify.py -- sample
```

后续建模任务可使用以下提示。

> 以鼓楼北大楼为样板，先读 campuses/gulou/README.md 的图纸与实景。把南、东立面与本轮渲染按地面和塔顶对齐，用半透明叠图检查塔楼前后位置、东西山墙、歇山顶转折、翘角高度、门窗间距。图纸与实景不一致时注明年份和取舍。选视觉影响最大的三处修正并复渲，给我同机位前后对比、未决尺寸和可打开的模型。没有拿到原图就把比对标成未完成。只改本校区源文件，保留现有相机作为对照。

## 如何扩大范围

以[四校区导图](https://gbpx.nju.edu.cn/lxwm/xqdt/index.html)建立楼名清单，用[校园 VR](https://vr.nju.edu.cn/)及同年代实景核对空间关系。先定目标年份。每个校区各用一个本地米制原点。若以实际地理数据建底图，将建筑轮廓、道路、水体和地形转换到同一平面坐标系，记录投影、原点、旋转和数据日期。不要直接把经纬度当米，示意图也不能直接量距。

每个校区先完成一条能辨认的步行路线和一个地标，附近保留简化体块。校对无误后再向外围扩展。公共构件可逐步抽离进共享代码。每轮单独重建受影响的片区。手工精修资产单独维护，生成器在组装时链接或导入。大图、模型、视频放在独立的版本化存储中，仓库跟踪其路径和版本。不要把云任务的临时状态当作备份。
