# 南京大学苏州校区 · 第一轮阶段交接

2027-01-01 UTC 停在 **N8 底版与 23 步增订**。推荐用增订 Blender 整校查看当前几何，用 N8 沙盘浏览两区和试走。整校长片尚未完片。当前没有后台续渲任务。

[验收数据与文件 SHA-256](evidence/stage-01.json) · [工程打开和复建](notes/edition-04.md) · [校图、图纸与资料许可](survey/README.md) · [首验与环境](ROUND-01.md) · [接管记录](CLOUD-OWNER.md)

![南雍楼连桥、屋面和下沉通行空间实渲](evidence/hill-passage.jpg)

## 当前范围

- 东西两区沿用 59 个编号。东区按[七座院落、中央山脊和覆土坡屋顶](notes/levels.md)、[架空层、高厅与连桥](notes/entry-floors.md)、[玻璃和折檐](notes/hill-27.md)逐步修订。保留台阶、下沉空间、跨层通行与坡道推定。朴园、食堂、科研、生活、运动、出入口、山水和西区已建范围按[总说明](README.md)、[平剖面](sections/README.md)及图册核查。[勇园](notes/yong-02.md)和[体育馆筛墙](notes/screen-02.md)为最近两步。
- 米制，X 格网东、Y 格网北、Z 上。南雍楼北门门槛为局部零点，EPSG:32651，E 250848.295 m、N 3471915.293 m。绝对海拔未测。九处独立路网点的水平 RMS 为 18.83 m。图纸标注、实景估计和暂定细部按各专项保留。楼背、室内、绿化、连接件和立面反射仍可修订。模型通行验证不能证明实际无障碍合规。
- N8 在 [59 站步行测试](web/README.md)中重放全部 3,422 个有向站点对，共 31,076,076 步。最长为 45 至 49，约 2,244 m。该结果仅对应核过的 N8 路网。后续路径复测及增订版净空仍须独立完成。

## 交付位置与打开方法

GitHub 保存本目录内的可复建源码、数据、样图、说明和小型验收清单。下表文件仅在 SZ-01 的 `build/suzhou/run-sz01-c46b4ca/foot7/north8/` 下。尚无已核验可回取的外部长期归档。新实例不一定有这些文件。保留原件、源记录和署名。不要向 Git 提交原始参考图、视频帧、密钥或构建缓存。

|用途|本机相对路径|范围与核验|
|---|---|---|
|最新整校|`edition-link1/Suzhou-Edition.blend`|同级已有 `Suzhou.blend`，两者需同时保留。4.5.16 LTS 回读通过，共 48,688 个实例、1,436 台固定相机、6,330 帧运动|
|迁移 Blender 工程|`Suzhou-Blender.zip` 与 `stage-01/Suzhou-Updates.zip`|分别解压，复制底模到增订主文件旁。分栋使用 11 个增订及 65 个沿用工程，全部重新打开并核验。参见[操作说明](notes/edition-04.md)|
|沙盘|`highview2/Suzhou-Walk.html`|在浏览器本地打开，含两区站点和室内路线，基于 N8|
|图册与图纸|`Suzhou-59-Views.zip`、`Suzhou-Cycles.zip`、`Suzhou-Sections.zip`、`Suzhou-GIS.zip`|看点实渲、Cycles 样图、53 个 DXF、44 页 PDF 及定位资料，可直接阅 `sections/output/pdf/Suzhou-Sections.pdf`|
|已完成短片|`balcony1/Suzhou-Landing.mp4` 与 `glide1/revised/shot.mp4`|南雍楼室内登阶 1080p，24 fps、552 帧、23 秒，已独立解码核对。另有[桥下至屋顶](notes/hill-23.md) 720p、217 帧的局部同轨试拍。各片保留拍摄时版本|
|静态交换|`Suzhou-GLB.zip`、`edition1/Suzhou-Edition.pyz`|前者为 N8 整校和 76 个分栋。后者还原第 22 步版本，76 个分栋已回读，整校只比对还原摘要。第 23 步 GLB 未交付|
|复建与核对|`Suzhou-Rebuild.zip`、`stage-01/SHA256SUMS`|源码包只含 N8 底版。新版本用当前分支目录复建。在 north8 目录执行 `sha256sum -c stage-01/SHA256SUMS`|

收尾时目视抽查室内登阶起止与转折，保留贴近台阶挡板的遮挡和玻璃屋面透视，另核对 H 版西区图书馆正面。低采样细线和植被仍有噪点。筛墙修正只比了新旧首帧，整段动态复验未完成。Unity 和 UE 均未实测。

## 接续次序

1. 只在 `dev/suzhou/campus-01` 工作，先核对远端与接管人。实例 SZ-01 使用已发布 Cloud 第 1 版，配置号见[首验记录](ROUND-01.md)。首次 `bash tools/accept.sh` 直接通过，首验前无人工恢复。启动时已有环境，无法区分快照继承与启动安装。最后一次 `bash tools/check.sh --lts` 因存储保护退出，未进入公共样例构建。收尾时磁盘余约 0.3 GiB。先核实唯一文件、归档和可用空间，再运行日常检查与后续重型作业。
2. 新检出按 [N8](REBUILD.md) → [22 步](notes/edition-02.md) → [西区筛墙](notes/screen-02.md) → [整校与分栋](notes/edition-04.md)接续。已有本机装配 `screen1` 对应新目录 `updates/screen`，`yong1` 对应 `updates/yong`。先核对摘要。重拍第 48 章筛墙，复核候选移轴机位，补齐增订 GLB 验收。
3. 影片已逐章比对字节、SHA-256 与帧数。N8 完成 49/59 章共 5,304 帧，H 完成 42/59 章共 4,626 帧。两版各有 6,330 帧相机路径。`50_swim_01`、`43_student_01` 等中断目录保留，不纳入完成数。`--resume` 会跳过没有 `verified.json` 的旧目录。下列命令仅供原实例在解决容量问题并复核 `source.json` 后逐条续跑，优先 N8。`--until 59` 只完成章节，留足空间后才能去掉该参数另行合片。H 版西区 Cycles 补图也尚未拍完。

```bash
z=campuses/suzhou
p=.venv/bin/python
r=build/suzhou/run-sz01-c46b4ca
h="$r/foot7"
n="$h/north8"
bash tools/storage.sh --list
sha256sum -c "$h/frozen.sha256"
sha256sum -c "$n/model.sha256"
"$p" -I -u "$z/film/movie.py" "$r/ray" "$n/site" "$n/film" -w 1920 -s 4 -j 4 --crf 17 --preview-jpeg --resume --until 59
bash tools/storage.sh --list
"$p" -I -u "$z/film/movie.py" "$r/ray" "$h/site" "$h/film" -w 1920 -s 9 -j 4 --crf 17 --preview-jpeg --resume --until 59
bash tools/storage.sh --list
```
