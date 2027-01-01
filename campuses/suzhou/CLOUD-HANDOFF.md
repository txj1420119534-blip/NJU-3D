# NJU-3D｜苏州校区｜第一轮重建

## 2027-01-01 UTC 阶段收尾

先读[阶段交接](STAGE-01.md)与[验收清单](evidence/stage-01.json)。最新 Blender 为 N8 与 23 步增订，整校和 76 份分栋已回读。静态交换、沙盘及影片分版记录。全部任务已停，保留原始文件和未完章节。下次先核对远端、原件与可用空间。接管人和分支不变。

## 接管与 N8 底版

2026-12-29 11:20:56 UTC 起由苏州独立顶层 Cloud 对话负责，见 [CLOUD-OWNER.md](CLOUD-OWNER.md) 与[直接首验记录](ROUND-01.md#2026-12-29-utc-首验)。此前子线程的记录保留在下方，不再作为推送指令。唯一开发分支为 `dev/suzhou/campus-01`。接管提交 `60c9af4`、补记 `e9b988c` 都是正常快进提交。

2026-12-31 UTC 选择 N8 作为东、西两区的完整增订版本。请按[当前复建入口](REBUILD.md)从仓库输入开始。若已有 H 输出，须先验证它的网格和场景摘要再接续。H、N1、N2、N4、N6、N8 的网格与场景均已逐级核对。整校交换与分栋见[回读清单](evidence/exchange-n8.json)，平剖面见[图纸验收](evidence/sections-n8.json)。这些小型记录可以在 GitHub 读取。模型、图册包和手头影像保存在本次实例，尚无已验证可回取的长期外部归档。切勿假定 GitHub 存有二进制成品或其他实例已继承本机的忽略文件。

## 早期子线程记录

2026-12-29。接续入口为远端 `dev/suzhou/campus-01`。本轮从共同基线 `6a90283e15735c5a9013f92e3f04af9fcc860e15` 启动。初始执行者是主对话内的持续子线程 `/root/suzhou`，独立检出位于 `/workspace/NJU-3D-suzhou`，与另外两线共享 Cloud 主机算力。没有独立的顶层对话链接。新实例可从 GitHub 重建源码和模型，不能假定旧主机的忽略目录、账号或渲染进程会跟过来。

## 接管前先核对远端

只维护 `campuses/suzhou/`。不要干预仙林、浦口或鼓楼分支。阅读仓库 `AGENTS.md`、`docs/workflow.md`、`docs/assets.md` 及本目录说明。在独立检出操作，禁止在共用工作目录切换分支。先保留本地独有改动，再检查远端。不得从旧 main 重开，不得强制重置、强推、覆盖分歧提交或删除已有交付。

```bash
ref=refs/heads/dev/suzhou/campus-01
git status -sb
git remote -v
git ls-remote --exit-code origin "$ref"
git fetch origin "$ref"
git log -8 --oneline FETCH_HEAD
git log --left-right --oneline HEAD...FETCH_HEAD
git merge-base --is-ancestor 6a90283e15735c5a9013f92e3f04af9fcc860e15 FETCH_HEAD
git ls-tree FETCH_HEAD -- campuses/suzhou/CLOUD-OWNER.md
```

新顶层对话在空闲、已对齐远端的苏州独立检出里，用一个独立提交新建 `campuses/suzhou/CLOUD-OWNER.md`，写入接管者、时间和接管前 HEAD，并普通推送到指定分支。已有接管记录时先辨认它的来源，不能覆盖。同一时刻只保留一个向该分支交付的执行者。接管前后的旧执行者在每轮写入和推送前复查远端。发现接管文件或其他来源的新提交时停止向该分支写入，保留本地独有工作，并向主对话报告差异。新旧对话不共享运行状态，在新环境请重新确认 Persistent 与 Fast 的实际可用性。

## 可复建内容

- [总说明与迭代实渲](README.md)记录了东区教学行政综合体、西区公共建筑、两侧生活区与运动区、科创组团、庄里山、水系及周边的建设范围。定位 59 个校园标号，定义 47 组可独立回填资产。建筑完整度有分级，不能将“有标号”理解为逐栋逐层实测。
- [资料和误差](survey/README.md)列出校图、设计图、实景、视频、地图与地形出处。南雍楼北入口为米制坐标原点，EPSG:32651。九处独立校图路网检核 RMS 18.83 m。楼内局部图纸检核、影像回投和资产交换误差须分开理解。原图和视频只在本地研究，不随 GitHub 分发。保留 [NOTICE](survey/NOTICE.txt)。
- 历史落点包括 `b7e85ff` 的第一版整校模型、`fb62fc1` 的单文件 WebGL 与分章影片、`24b8a5d` 的平剖面与悬挂教室、`3c6f822` 的西侧讲堂、`fb20fe1` 的宿舍和学生社区、`343fcd3` 的西看台与体育馆、`71515c0` 的西向十八食堂。接续时以远端最新提交为准，不能回退到这些对照版本。
- 最新一轮补入朴园中间小院、沿院通道、门房及种植，修正南雍楼西中院与石溪院暗部。新增路线从西穿过朴园门房至东侧廊下，另查庭院边路。主体依据两张校图估位，门房用途、庭院屋高度和水景尚属推定。

## 新实例复建

从仓库根执行。依赖允许复用时先直接运行 `bash tools/accept.sh`，再根据实测缺项处理，避免重复安装。该脚本测试公共工具链。苏州线仍要单独生成、检查模型并打开实渲图。输出到新的 `build/suzhou` 子目录，不得覆盖原件。实跑 Blender 4.5.16 LTS、GIS Python、FFmpeg。共享机器重型总装与高采样渲染分时加锁，先检查实际内存和磁盘。

```bash
set -e
bash tools/storage.sh --list
mkdir -p build/suzhou
r=$(mktemp -d build/suzhou/handoff-XXXXXX)
z=campuses/suzhou
p=.venv/bin/python
b=.venv-bpy/bin/python
"$p" -I "$z/campus/build.py" "$r/site" --part all
"$p" -I "$z/campus/check.py" "$r/site" --report "$r/mesh.json"
"$p" -I "$z/survey/sections.py" "$r/site" "$r/sections.json"
"$p" -I "$z/survey/village.py" --model "$r/site" --report "$r/village.json"
"$p" -I "$z/survey/field.py" --model "$r/site" --report "$r/field.json"
"$p" -I "$z/survey/lakes.py" "$r/site" --report "$r/hill.json"
"$p" -I "$z/survey/food.py" "$r/site" --report "$r/dining.json"
"$p" -I "$z/survey/hall.py" "$r/site" --report "$r/hall.json"
"$p" -I "$z/web/inspect.py" "$r/site" --report "$r/walk.json"
"$b" -I "$z/campus/blender.py" "$r/site" "$r/Suzhou.blend"
"$b" -I "$z/campus/render.py" "$r/Suzhou.blend" "$r/views" \
  All Foyer WestTwo Dining Village WestField -w 640 -s 5 -j 1
"$p" -I "$z/web/pack.py" "$r/site" "$r/Suzhou.html"
"$p" -I "$z/exchange/glb.py" "$r/site" "$r/glb"
bash tools/storage.sh --list
printf '%s\n' "$r"
```

若整校检查失败，保留报告并查明是哪一处合装冲突，不能自动跳过。分区试装使用 `--part east`、`--part east_zone`、`--part west`、`--part lakes`、`--part district` 或 `--part dry`。上述各项检查有对应区域要求。整校 GLB 与独立 Blender、GLB 的空场景导入和复验详见 [exchange/README.md](exchange/README.md)。[web/README.md](web/README.md)包含浏览器实测、触屏及离线使用说明。自动化通行测试需 Node.js，浏览器图像实测还需 Playwright、Chromium。

## 影片续作与保存

`film/compile.sh` 使用 Embree 4、GCC 和 OpenMP。当前主机有 `libembree4.so.4`，系统默认目录缺开发头文件，曾借用本机共用的匹配头文件编译。新实例先查头文件路径，确实缺失时将匹配版本的官方开发包解压到独立构建目录并传给脚本。不可把旧主机绝对路径写进源码。Blender、网页和 GLB 不依赖这个预览渲染器。

```bash
m=$z/film
inc=/usr/include
# 若头文件另有位置，令 inc 指向包含 embree4/rtcore.h 的目录。
bash "$m/compile.sh" "$r/ray" "$inc"
"$p" -I "$m/probe.py" "$r/ray" "$r/site" "$r/probes"
"$p" -I "$m/frame.py" "$r/ray" "$r/site" "$r/keys" \
  $(cat "$r/probes/samples.txt") -w 480 -s 2 --motion
# 先逐张看首中尾关键帧，修正遮挡和运动问题，再按通过的模型生成全片。
"$p" -I "$m/movie.py" "$r/ray" "$r/site" "$r/movie" -w 1280 -s 2 --checkpoint 24
"$p" -I "$m/review.py" "$r/site" "$r/movie" "$r/review" --final "$r/movie/cut_01"
```

同一源摘要和参数的未完成任务才可加 `--resume`。每章可按 `--checkpoint 24` 留下已验证的 24 帧片段。恢复时使用原来的分段长度。同一目录不能让两个实例并发写同一个分镜。不同模型的片子分开存放。校验帧数与摘要之外逐段查看联系表、实景差异和移动时的遮挡。

## 存放与待办

截至本次更新，GitHub 保存苏州源码、手工读数和开放地理数据、可复建脚本、文档与 `evidence/` 内自渲对照图。下列项目只在原 Cloud 主机的 `/workspace/NJU-3D-suzhou/build/suzhou/`，未上传 GitHub，也没有外部永久归档。新实例未必可见。

| 相对路径 | 当时用途 |
| --- | --- |
| `run-focus02/Suzhou.blend`、`run-focus02/campus.json`、`run-focus02/mesh.bin` | 第一版完整总装和 1980 帧相机，保留原版供对照 |
| `run-focus03/Suzhou-d.html`、`run-focus03/all-glb/` | 首版离线沙盘、整校 GLB 和 47 个单体 GLB，已做浏览器及 Blender 初验 |
| `run-side05/`、`run-daylight01/`、`run-pu02/`、`run-sport03/`、`run-food03/` | 近期分区试装、实渲和通行记录，精度高于第一版部分区域 |
| `movie-01/`、`watch04/` | 初版 19 段影片正在分批渲染。此前 12 段 1200 帧已完整解码并查看。11:14 UTC 会话刷新时第 7、19 章渲染中断，首试目录保留，已改在各自第二个试次续渲。未核对合片前不作成片交付 |
| `private-proof/` | 本地参考照片与模型小图，只供内审，不可混入公开分发包 |

望湖亭西侧阶梯与山坡高差、丽泽湖岸和两湖桥台已在 `run-shore03` 分区重查。脚下检测见 `walk.json`，实际梯面与地形的高差见 `hill.json`。旧版 `Shore` 在水上，`LakeWide` 也落在水面边缘，不能作为可步行机位。新版已移至东岸小台和北岸草坡。大礼堂的主屋面、展墙、台阶和西侧弧廊已在 `run-hall02` 复核。主檐跨度改为约 57.8 m。下一步优先核对魁星湖岸线、山径和合装后的天际线。再按最新源码合装、复做全路线、分区资产读回和 WebGL 桌面及移动视口验收。后期短片要和第一版漫游分开。Unity、UE5 导入尚无实机证据。最终列明实际 GitHub 提交、可靠归档及仅 Cloud 可见的文件，附校验摘要。
