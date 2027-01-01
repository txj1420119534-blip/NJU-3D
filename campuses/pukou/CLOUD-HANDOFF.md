# 南京大学浦口校区 · 第一轮重建交接

## 2027-01-01 UTC · 浦口独立顶层对话阶段收尾

交接已经完成。[接管记录](CLOUD-OWNER.md)沿用，分支仍为 `dev/pukou/campus-01`。接续点为该分支包含 P76 阶段小结的最新远端提交。见[本机首验与起点](notes/campus-01-next.md)、[本阶段结果、复建及限制](notes/P76-close.md)和[中央大道实渲](notes/aisle.md)。本阶段结束不改变负责人。接续先核对远端和工作区，保留尚未归档的原件和日志。重建另开新目录。

## 旧交接记录 · P16 子线程移交前

本线只写 `campuses/pukou/`，使用 `dev/pukou/campus-01`。仓库为 [NJU-3D](https://github.com/txj1420119534-blip/NJU-3D)。本轮由鼓楼主对话的浦口子线程在独立检出中执行，与鼓楼、苏州共用机器，未操作仙林。此文件用于交给用户从列表单独打开的新对话。新对话有自己的上下文和磁盘，不能假定能访问旧工作区。

1. 在独立工作空间检查 `git status -sb`、`git remote -v`、`git fetch origin dev/pukou/campus-01`、`git log --oneline --decorate -12 FETCH_HEAD`、`git log --oneline --left-right HEAD...FETCH_HEAD`，保留后续提交和本地未归档成果。最新远端应包含建模基线 `c5e4adeb4dc158d7d0ff304903594ea7e296be93`。该哈希只作溯源，继续工作从最新分支头开始。
2. 如需新检出，使用 `git clone --branch dev/pukou/campus-01 --single-branch https://github.com/txj1420119534-blip/NJU-3D.git NJU-3D-pukou`。如已在正确分支且本地干净，可作快进更新。遇到分叉或有未提交成果，先保留现场并协商。禁用强推、重置和以旧版 main 覆盖新提交。
3. 由用户指定的新浦口顶层对话接班时，先检查是否已有 `campuses/pukou/CLOUD-OWNER.md`。没有标记且确认各方同意切换，再在同一分支**新建**该文件，注明接班日期、负责人或任务标识和承接提交。只提交这个文件，正常推送并核对远端。遇到已存在的接班标记，不得改名、删除或覆盖。原子线程在新阶段、每次推送前后都会查远端，见标记或其他来源新提交即停止向该分支写入，并保留旧工作区和在途计算成果。
4. 在仓库根目录读 `AGENTS.md`、`docs/workflow.md`、`docs/assets.md`，再读[复建说明](README.md)、[本轮记录](notes/campus-01.md)、[证据与坐标](survey/README.md)和[数据许可](survey/NOTICE.txt)。先核实例、配置版本、依赖状态，直接运行 `bash tools/accept.sh` 并检查实渲和交换结果。缺项在验收后按仓库规范单独处理，勿把人工修复计为自动继承。
5. 以后仅暂存本校区确需提交的文件，先用 `git diff --cached --check` 和 `git diff --cached --stat` 核对。推送命令为 `git push origin HEAD:refs/heads/dev/pukou/campus-01`。前后都检查 `git ls-remote origin refs/heads/dev/pukou/campus-01`，发生并发更新就停下核对。禁止在他人检出切换分支。

## 从 Git 源码复建

下列命令从仓库根目录执行，使用已有的 GIS 与 Blender 4.5.16 LTS 两个 Python 环境。每次创建新目录。共享主机先协调 CPU、磁盘和重型总装锁，另机可改用本机临时目录的锁。生成后须实际查看画面，命令返回成功只说明脚本没有报错。

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
p=campuses/pukou
py=.venv/bin/python
bp=.venv-bpy/bin/python
mkdir -p build/pukou
r=$(mktemp -d build/pukou/handoff-XXXXXX)
m="$r/model"
lock=/workspace/scratch/nju-heavy.lock
test -d /workspace/scratch || lock="$r/assembly.lock"
echo "$r"
"$py" -I "$p/survey/control.py" "$r/control"
"$py" -I "$p/campus.py" "$m" --layout campus --step 4 --lecture review
"$py" -I "$p/check.py" "$m" "$r/check.json"
"$py" -I "$p/route.py" "$m" "$r/shots.json"
"$py" -I "$p/walks.py" "$m" "$r/walks.json"
"$py" -I "$p/film/longtake.py" "$m" "$r/walks.json" "$r/arrival.json"
"$py" -I "$p/film/revisit.py" "$m" "$r/walks.json" "$r/revisit.json"
"$py" -I "$p/viewer/pack.py" "$m" "$r/shots.json" "$r/Guide.html" --walks "$r/walks.json"
flock "$lock" "$bp" -I "$p/studio.py" build "$m" "$m/Pukou.blend" --sun 2026-09-24T09:38
flock "$lock" "$bp" -I "$p/studio.py" render "$m/Pukou.blend" "$r/views" Whole GateArch Axis Star HallEye Inside ArtMoon Grove LibraryEye Dorm15 GymRoad -w 864 -s 5 --threads 2
flock "$lock" "$bp" -I "$p/motion.py" build "$m/Pukou.blend" "$r/Tour.blend" "$r/shots.json" "$r/walks.json" "$r/arrival.json"
flock "$lock" "$bp" -I "$p/motion.py" verify "$r/Tour.blend" "$r/tour-check.json" "$r/shots.json" "$r/walks.json" "$r/arrival.json"
```

下段接上段运行。实景图和含实景的比对页只作本地研究。影片逐帧计算真实三维视线。第一次运行编译脚本可能取回核验过的本地构建头文件。已有同版二进制可直接使用。

```bash
flock "$lock" "$bp" -I "$p/exchange.py" export "$m" "$r/exchange"
flock "$lock" "$bp" -I "$p/exchange.py" verify "$r/exchange" --all
"$py" -I "$p/glbcheck.py" "$r/exchange" "$r/streams.json"
"$py" -I "$p/engines.py" "$r/exchange" "$r/engines"
"$py" -I "$p/tiles.py" "$r/exchange" "$r/tiles.json" --routes "$r/walks.json" "$r/shots.json" "$r/arrival.json" "$r/revisit.json"
"$bp" -I "$p/fbx.py" "$r/exchange" "$r/fbx" star south hall siyuan teaching yuhui gym atelier room109 home19
bash "$p/film/compiler.sh" "$r/cpu"
cpu="$r/cpu/pukou-film"
"$py" -I "$p/film/export.py" "$m" "$r/revisit.json" "$r/revisit.pk4"
"$py" -I "$p/film/scan.py" "$cpu" "$r/revisit.pk4" "$r/revisit.json" "$r/revisit-check.json"
"$py" -I "$p/film/render.py" "$cpu" "$r/revisit.pk4" "$r/revisit.json" "$r/film" --width 960 --height 540 --spp 2 --threads 2 --batch 42 --sun 2026-09-24T15:45
"$py" -I "$p/film/checkvideo.py" "$r/film/Pukou-tour.mp4" "$r/revisit.json" "$r/decode" --samples 40
```

## Git、Cloud 和证据边界

- 已核对推送的版本含 P06 多机位源码 `864b031`、P14 连续镜头源码 `c5f9374`、P15 艺术楼与图书馆改版 `9bf0a77`、P16 场景 `c5e4ade`。Git 含可复建模型、程序材质、实景机位估计、裁剪地理数据、授权记录和自有实渲小图。新构建默认使用最新模型，复现旧版可用 `git archive` 将选中版本的校区源码导出到独立的新构建目录。
- 旧 Cloud 机器上的检出为 `/workspace/NJU-3D-pukou`。本地现有 `build/pukou/p16/Pukou.blend`、`Tour.blend`、`Guide2.html`、`Tour-check.json`、`compare/`、`coverage/`。P06 成片 `build/pukou/p06/film/Pukou-tour.mp4` 已解码并查看抽帧，68.5 秒。P16 整校交换已逐件验证。P14 长镜头在首次交接时尚未完成。检查实际输出与验收日志，不把脚本、预演或未合片片段当成成品。
- 未向 Git 上传这些大件，尚无经核验的异地备份。不要删除尚未移交或独立归档的文件。校方全景、现场照片和含照片的研究页不分发。保留 OSM、Copernicus 署名及许可。
- P16 有 70 组资产、5,151 个网格对象、约 817 万展开三角形、78 个固定机位、8 条步行。测量座标和出处见 [survey/README.md](survey/README.md)。校方 2024 年导览图独立核对 34 点平面 RMS 约 7.23 米，不能当成竣工测绘。校方 [浦口 VR 清单](https://vr.nju.edu.cn/static/krpano/pukou.xml) 没有确证拍摄日期。保留 109 报告厅旧全景与近年候选两版，后者的实际摄制房间待查。科学会堂室内、校外远景、行人车辆为推定。

## 实际验证记录

- P16 对应 `dbd60e47e5a095f0ce6412d468849a622ae83988`。整校 GLB、70 个独立 GLB 和会堂 LOD1 导出后逐个读取。独立 Blender 进程逐件导入，并重开 62 个可编辑源件。总装导入的 5,151 个网格物件、8,169,890 个三角形、182 个实际使用材质与导出前一致。GLB 二进制检查的最大格网分量误差约 0.130 毫米。十个 FBX 单件另做逐角点回读，不代表真实引擎验证。
- `build/pukou/p16/exchange/` 包含组装及分件，`engines/`、`fbx/`、`tiles.json`、`streams.json` 也在同级工作目录。分区索引读取 5,151 个 GLB 网格节点及 348 个碰撞框，测试了 32 条路径。99 个 128 米单元按包围范围引用，13 个跨大区节点暂常驻。该测试不测实时寻路或显存。
- P06 的 `build/pukou/delivery/Pukou-P06-movie.zip` 仅在旧 Cloud 工作区。48 个成员已重新解码核对。压缩包 SHA-256 为 `b7a1dca90af5c586a29995efcf767c8539463445c199b102ee69f72f5e94e96e`。新工具 `delivery.py verify 文件.zip` 可在不展开至磁盘的情况下逐项核验。

## 下一步

先检查三维实渲、离线交互和交换验证记录。使用 `film/align.py` 中的 24 组同机位逐项对读，优先复核 1-01 与 1-12 的校名石斜面和路面边界、3-04 宿舍树带、1-18 科学会堂石缝和标字、1-19 思源深廊、2-11 竹径接地与阴影。保留 2-15 艺苑双轴线推定。重新验收步行路径、遮挡和连续镜头。真实引擎中的材质、碰撞、导航、遮挡与分区加载需单独测试，数值换轴和 Blender 回读不能替代。
