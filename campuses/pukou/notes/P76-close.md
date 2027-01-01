# 浦口校区第一轮 · P76 阶段小结

2027-01-01 UTC，模型提交 [846069c](https://github.com/txj1420119534-blip/NJU-3D/commit/846069c0a640a8e214a8fa18bf1bda6774dee1a5)。继续工作以 `dev/pukou/campus-01` 最新远端为准。[顶层接管记录](../CLOUD-OWNER.md)持续有效，承接时的远端为 `883a77d`。已复核 `6a90283`、`dbd60e4` 和 `883a77d` 的祖先关系。

![浦口三维总装，含西南鸟瞰、南一门、南京大学星、科学会堂、运动馆、云湖和室内](../evidence/P76-campus.jpg)

## 现在可以核对什么

- 整校按米制格网生成，X 东、Y 北、Z 上。原点暂取科学会堂入口门槛，工作轴到 EPSG:32650 局部格网绕 Z 轴转 +1.35°。[34 个独立点](../survey/README.md)比较两份资料，平面 RMS 为 7.230 米，未实测门槛海拔。外墙、背面和室内各有证据等级，几何回读的亚毫米数值只描述文件转换。
- [南一门](gatehouses.md)经[大道与台阶](aisle.md)、[南京大学星](meridian.md)到[科学会堂](crown.md)在同一场景中。其他代表区域有[教学楼](teaching.md)、[玉辉楼](yuhui.md)、[思源图书馆](library.md)、[文科综合楼](humanities.md)、[宿舍](residences.md)、[生活区](service.md)、[体育区](sports.md)、[艺术区](atelier.md)和[湖岸](lakes.md)。[明湖路径前后对照](../evidence/P76-paths.jpg)说明本轮最后一次修正。
- [学校与审批证据](approvals.md)按时间分层。十五食堂运营、宿舍出新、体育设施改善有校方记录。教学楼、玉辉楼 2026 年 10 月 28 日验线，科学会堂扩建 10 月 10 日验线。尚不能据此认定后续改造全部竣工。化工、药学等项目按已查到的施工进展记录，未把未核实的方案作为建成实景。校外体量、会堂后勤面、门厅及阅览室仍有推定。
- 4 米整校总装含 181 个资产组、3,971 个部件、15,026,922 个源三角面，实例展开后 93,401,161 面。登记了 195 条道路及步道、1,102 个机位。整校脚本未报退化面、跨组超阈重叠、建筑中心越界或道路侵入。检查限于已建几何、采样和登记轮廓。
- 已看 864 × 486、每像素三采样的 Whole、Gate、GateArch、Axis、Star、HallEye、HallNorth、Inside、Yuhui、TeachingCourt、LibraryRead、YunOver、GymAir、ArtMoon，共 14 张。教学楼东面仍被树冠部分遮挡，校外高层窗列较简略。另看 20 张 Aisle 视图及 10 张改前整校图，清单见[步道记录](aisle.md)。图像均为自有三维模型的射线渲染。

## 行走与导览

239 条导览、118,738 个相机姿态。离线页内的路线接管逐帧检查，连同专项通道测试共 1,070 条测试线、667,070 个抽样位置。导航脚本未报错，最大眼高偏移 0.153 米以内，限值为 0.205 米。西步道另查了 267 个面内位置。

独立对三维实体按不大于 5 厘米间隔复测 428,081 处。南一门至会堂的 `AvenueWalk` 最大单次高差 0.162 米，最小头顶净空 2.239 米。近看雕塑的 `StarWalk` 有 **两处 0.314 米石台** 超过常规阈值 0.215 米。保留两处警告，单列为近看机位。常规通行请用主线。全部路线均未做实地无障碍或安全验收。

[网页实测画面](../evidence/P76-guide.jpg)为 Chromium 156 的离线窗口，分辨率 960 × 540。本机浏览器限制直接访问 `file:`，用仓库测试程序的 `content=True` 读取这份 HTML。看过玉辉楼东西两面、南坡、切换步行前后和移动后画面。首次按住 W 后等候只在停下时更新的相机字段，测试超时。改用 [smoke.march](../viewer/smoke.py) 读取实时坐标，松开后量相机位移 1.960 米。复查五个停点，页面和控制台无报错。此项是对已生成内容的实走抽测，浏览器是否允许双击打开取决于本机设置。

复查同一版网格和相机数据的视线。每帧用 33 × 19 的画面采样和中心视线检查近景遮挡，按镜头切点区分连续移动。239 段的复核清单为空。主线最近采样距离 0.579 米，画面中心最近命中 7.357 米。该检查不能排除采样格之间的细枝和极小构件。

场景描述 SHA-256 为 `4e171362b3c9b1ee28b0cdcc4e76911f25ee0d0e0c8fce9e36e5e291f39ae836`。同一场景的已保存副本可按下列哈希核验。重建时 Blender 的对象顺序、时间等可能影响二进制，宜再比较数量和包围盒。

```text
07f47fd390ab2e0f18bba79ea50758ef6b1326456f93ff5da5140eef31d830f8  Pukou.blend
efde94bd11f93b051acace0a48a7b4a79b45b971c44924b6fe0f394f3183dbf2  Guide.html
af99d02df6ee5094eba8e767861a145d2ad389da4f7ff5bd23df98bfa34fe20f  selection/Pukou.glb
```

## 成果位置与验证

本实例临时包 `Pukou-P76F.zip` 为 875,721,732 字节，SHA-256 为 `754a849e89978830014f70a353eb80ebc37a65e517cfa49306343dd549a7c312`。重开压缩包核过 82 项的 CRC 和清单内 80 个文件的 SHA-256。另两项为说明和清单本身。解压后先看 `views/P76-campus.jpg` 和 `README.txt`。根目录的 `Pukou.blend` 和 `Guide.html` 对应整校，`selection/Pukou.glb` 只含下方命令指定的 14 组。导览暂停后按 G 转为手动步行，用 WASD 移动。

| 内容 | 本次实测 |
| --- | --- |
| GitHub | 仅含本校区可复建源码、数据、[许可说明](../survey/NOTICE.txt)、证据记录和压缩实渲图。无受限参考原件、视频帧或大型制品。 |
| 本实例整校 | `campus/Pukou.blend` 540,346,638 字节，32,867 个物体。按组编辑，共用网格。离线 `campus/Guide.html` 87,474,421 字节，含 206 个立面视图和 239 条导览。 |
| 本实例选件 | 独立 Blender 进程重新打开整校，导出 14 组选件的组合 GLB、14 个局部原点 GLB、会堂 LOD1 和 13 个可编辑分件。另起进程回读，组合件导出前后均为 13,987,888 个三角面、331 种材质，组包围盒最大差 0.061 毫米。局部 GLB 和分件 Blender 的最大差分别约 0.027、0.029 毫米。异常表为空。另读 16 个 GLB 数据流，最大坐标差 0.086 毫米以内。大道绿化保留在整校工程中。 |
| 旧版影片 | P19 雕塑 870 帧，P22 图书馆 2,814 帧，P28 大道 6,683 帧。均为 1024 × 576、24 fps 的实际三维相机运动。收尾重新核帧数和 SHA-256。复看三张成片抽帧表。[主线记录](walkability.md#p28-主线整片复核)为南一门至会堂观众席，影片早于本轮最后的植被和路面修正。 |
| 归档 | 未核实有可独立恢复大型制品的外部归档。临时存储可能随实例回收而丢失。既有影片、原始唯一文件及构建目录均保留。Unity、UE 未实机测试。 |

[首次验收与依赖来源](campus-01-next.md)保留了直接执行 `bash tools/accept.sh` 的记录。验收前未装依赖，快照与启动安装各自的贡献未知。收尾再次查到来源与已发布配置均为 `cecfgver_6b2f992d3e04819d83b57a152ed65e83`。平台起始和收尾返回的实例标识格式不同，两份原记录仅留本机。工作区、分支与文件持续可读。启动记录为独立顶层 Persistent 对话，收尾时未开启持续监控，无法核实 Fast。1 月 1 日 `bash tools/check.sh --lts` 生成和回读均返回 0，复看四张样例图。浦口使用上述独立检查。

本实例的 `build/pukou/run-P76F2-tlnwEi/` 保留报告及哈希，其中 `Cloud-RAM/` 指向同机临时制品。4 核、16 GiB，重型总装、绘图和交换依次取得锁。收尾前 `build` 约 4,792 MiB，磁盘余约 2,074 MiB。打包后 `build` 约 4,794 MiB，磁盘余约 2,071 MiB。临时制品合计约 2.6 GiB，内存盘余 576 MiB。 后续优先取得已竣工实景及现场控制点，复核湖岸宽度、教学区、会堂后场和室内，补全新版本的全量交换与长片。

## 从干净目录复建

在仓库根目录使用[整校复建命令](../CLOUD-HANDOFF.md#从-git-源码复建)至写出 `Pukou.blend`。按需要继续下列命令。脚本不覆盖旧输出。全量交换可按原文省去 `--only`，需另留存储余量。[P45 全量回读](packing.md)的数字只适用于当时的模型。

```bash
bash tools/storage.sh --list
"$py" -I "$p/survey/avenue_green_check.py" "$m" "$r/beds.json"
"$py" -I "$p/survey/ming_check.py" "$m" "$r/ming.json"
node "$p/viewer/navigate.cjs" "$r/Guide.html" "$r/navigate.json"
bash "$p/film/compiler.sh" "$r/cpu"
cpu="$r/cpu/pukou-film"
flock "$lock" "$py" -I "$p/film/export.py" "$m" "$r/shots.json" "$m/scene.pk4"
flock "$lock" "$py" -I "$p/film/stride.py" "$cpu" "$m" "$r/walks.json" "$r/stride.json" --assess-plinth
flock "$lock" "$py" -I "$p/film/scan.py" "$cpu" "$m/scene.pk4" "$r/walks.json" "$r/depth.json" --compact
flock "$lock" "$bp" -I "$p/exchange.py" export "$m" "$r/selection" --only \
  south star hall yuhui teaching avenuePosts avenueParking avenueGarden siyuan gym humanities home19 dining15 atelier
flock "$lock" "$bp" -I "$p/exchange.py" verify "$r/selection" --all
"$py" -I "$p/glbcheck.py" "$r/selection" "$r/streams.json"
bash tools/storage.sh --list
```

用同一 `scene.pk4` 输出 14 个独立机位。文件名从 00 起，对应 `panels/index.txt`。单视角实渲请结合[步道复拍](aisle.md)核对。

```bash
bash tools/storage.sh --list
"$py" -I "$p/film/coverage.py" "$m" "$r/panels" --compact --only \
  Whole Gate GateArch Star Axis HallEye HallNorth Inside Yuhui TeachingCourt YunOver GymAir ArtMoon LibraryRead
flock "$lock" "$cpu" "$m/scene.pk4" 864 486 3 4 0 14 24 --rig "$r/panels/rig.pkv" --strata | \
  ffmpeg -v error -n -f rawvideo -pix_fmt rgb24 -s 864x486 -i - -frames:v 14 -start_number 0 "$r/panels/v%02d.png"
bash tools/storage.sh --list
```
