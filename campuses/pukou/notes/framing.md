# 浦口 P59｜树冠、墙角与固定机位

## 全景与立面分开看

树木、路灯、晾衣架、挡墙都参与漫游和透视渲染。看建筑细部时可以在交互沙盘选独立立面，并用周边开关放回原处。云湖 26 至 29 幢每栋各增加四面，`Yun26SOrtho` 到 `Yun29WOrtho`，长面宽 57 m，山墙图幅宽 48 m，中心标高 13.482 m。各图保留本栋所有分件。北侧仍按 P53 的推定保留。

P58 的 O 总装有 771 个透视机位。A、B 按实际放置变换遍历场景，C、D 复查 51 个重点画面和 22 张索引图，并回看 P58 T 的 24 幅。D 共 771 个视锥，含相同镜心的 WorksOct 与 WorksOpen，索引所用的永久几何不含临时施工网。工地两层要按 `notes/approvals.md` 另查。

- 有 4 个几乎看不到主体的机位。三舍至六舍之间、16 幢楼端、艺术楼北面和室外器材区都进了树冠。云湖南岸横路镜头也被横伸的枝条截断。
- 从七食堂南看北翼，右边的近墙遮住三分之一画面。运动馆正南虽能看见门，灯杆却正压住馆名。两处都未被第一版阈值标记。
- 整校区位图有一次误报。视锥采样的 2 km 远端比渲染器的 11.7 km 近，导致道路和建筑全被计作天空。E 统一了独立机位检测与成像的远裁剪，并纳入不同树皮材质。
- F 在 28 个机位附近作 15,743 次取景试算，查看原位和各三幅新角度。G、H、I 又看了 48、24、18 幅，主要检查离地高度、梯下视野、招牌、侧门、树篱及沿路视线。原图和候选均在 Cloud，本轮只收录自有模型的合成对照。
- 固定视点按各栋局部坐标调整眼位或朝向。孔子路向东、向西和望艺术院仍共用同一站点。测绘配准机位、几何和路线不因裁景而改动。桩号与高度均是模型内的度量。

## 复核方法

`film/framing.py` 只对独立透视相机取景。每台发出 33 × 19 条射线，按 36 × 20.25 mm 画幅记录首个三角面的距离和材质，另记镜心 3 m 内最近表面。15 × 9 中部区域单独计算。枝叶位于目标距离 72% 之前才计入近景，距离阈值限制在 1 至 24 m。警示还考虑极近物、近墙和大面积天空。警示需要看图辨别，分数不能确证地物，也不能替代对实际行走轨迹的 `scan.py` 或 `stride.py` 检查。

原生实例与完全展开的对照片分别检验 34,485 条视线。逆序读回外部相机，比较近物、中心与首次命中的材质，最后一个斜射地面的视点距目标 3,812.724 m。48 个剖面采样最大差约 0.000001，另比较 6 幅 RGB，拒绝零、负和非有限的缩放。

### 复建对照图

先按本校区 README 生成整校、路线、CPU 渲染器和新模型的 `scene.pk4`。下面的 `old` 是保留的 P58 相机清单所在目录，`m` 为新模型，`out` 为新建输出目录。P58 O 在两处入口复查视点加入前生成，使用 P58 完成版也可取得同名 28 台旧相机。两边都直接读同一份新模型。

```bash
py=.venv/bin/python
p=campuses/pukou
"$py" -I "$p/film/instance_test.py" "$cpu" "$out/instance.json"
"$py" -I "$p/film/framing.py" "$cpu" "$m" "$out/framing.json"
keys="EndSlip GableAwning GableRacks GableCross GableDoors GableUnit LixingRear LixingTraining LixingEast PalmWall PalmStationHill PalmStationRoad BankEightVerge StoneRise YunWell YunFront D7NSouth SevenUpper BankFold PolyEast TwinPorch TeachingRearC OctagonCorners Dorm16 Gym ArtNorth OrchardStreetSouth GymSquare"
for side in before after
do
  here="$old"
  if [ "$side" = after ]
  then
    here="$m"
  fi
  n=$("$py" -I "$p/film/coverage.py" "$here" "$out/$side" --compact --geometry "$m/scene.pk4" --only $keys)
  "$cpu" "$m/scene.pk4" 464 261 3 3 0 "$n" 24 --rig "$out/$side/rig.pkv" --strata |
    ffmpeg -loglevel error -n -f rawvideo -pixel_format rgb24 -video_size 464x261 -framerate 24 -i pipe:0 -c:v mjpeg -pix_fmt yuvj444p -q:v 4 -threads 1 -start_number 0 "$out/$side/v%02d.jpg"
done
"$py" -I "$p/film/framing_board.py" "$out/before" "$out/after" "$out/framing.jpg"
```

## 同一份整校的旧新机位对照

![运动馆、横路、宿舍、教学楼和艺术院等八组机位](../evidence/P59-views.jpg)

J 使用 4 m 地形，由 `06c9a6b` 的模型和本轮修改生成。几何约 102 s。162 个资产，3,413 个分件，11,428,169 个源面，展开 62,077,335 面。与 P58 O 的分件登记对比只有星湖北岸两棵已在 P58 P 调整的树位不同。L 在 J 的同一场景中以 464 × 261、3 样本逐一复查了 28 对。

| 位置 | 对照观察 |
| --- | --- |
| EndSlip、YunFront、YunWell、Dorm16 | 从路上可看过丁字口。26 幢东端梯井正对蓝棚顶，南侧低层仍有真实前景，细部另看正投影。16 幢展开阳台、弧形楼端和两幢间的门厅顶 |
| GableDoors、GableRacks、GableAwning、GableCross、GableUnit | 六舍北廊露出铺地和两侧台阶。晾架、棚面、挑窗和空调机组在树冠旁可见 |
| LixingRear、LixingTraining、LixingEast、PalmWall、PalmStationRoad、PalmStationHill、BankEightVerge | 看清力行馆北窗、草地高差、站房西窗与后墙、挡墙路肩。仍保留两侧树干 |
| D7NSouth、SevenUpper、BankFold、PolyEast、TwinPorch | 七食堂北翼屋面与退台、东坡阶梯、主席台天窗、高分子楼折角、沿街栏板可辨。上方车道仍有部分树冠 |
| StoneRise、TeachingRearC、OctagonCorners、Gym、GymSquare、ArtNorth、OrchardStreetSouth | 雄狮与花池、后窗、八角楼上层转角可见。运动馆中轴草地离地约 1.68 m。孔子路看见艺术院屋脊、窗列与院墙 |

J 与 N 用同一个检测器、同组 773 个视点，旧版缺少的 SouthTwoEdge 和 SouthTwoLane 直接取 J 的位置。比较各 484,671 条视线，警示由 29 处减至 10 处。19 个消除警示，另 9 个修正来自目视问题。N 复看剩余 10 幅和南二门两幅。保留 WoodShade、RidgeHill、JinWalk、PoleLower、TwinHedge、Grove 的近树、树篱和竹丛，Stone 的校名石、Bleacher 的窗玻璃、ArtSill 的月洞门，以及 GardenArchive 的历史取景。最后一处镜心离最近物仅 0.157 m，亭身仍完整。

J 基础检查无退化面或错误，25 幢、云湖宿舍、金陵大道、公寓、食堂专项检查均完成。196 条路线 92,015 帧未报告障碍冲突，另外 15 段 1,644 帧分镜通过视线与穿面检查。本阶段未重跑步幅扫描。K 从 J 单独装入四栋 191 个分件，688 × 387、6 样本、10 月 8 日北京时间 10:13 的 Blender Cycles 立面全部目视，合计约 112 s。四边最小留白 5.77%。26、27 幢入口在北，28、29 幢在南，低台和檐口随各栋单独保留。

## 浏览器独立立面

J 导出单页 61,569,624 字节，SHA-256 `de480ea98fca10818b595bffac0bc7fa3769def0ba8b9f3cdbf99891a0fa2707`。从文件回读 4,660 批网格、594 种材质和 177 个立面集合。115,881 个行走网格节点最大压缩差 0.25 mm，此值只反映编码误差。

M 用 `python -I campuses/pukou/viewer/smoke.py Guide.html browser --elevations`，Chromium 156 软件 WebGL2，离线载入本机生成的 HTML。逐个切换 177 个独立立面，分别核对阴影与主画面的实绘批次、三角面数。目视 960 × 540 下 37 个立面截图，含云湖四栋的五面，以及 10 幢显示周围、再切回、390 × 844 竖屏和重置全校，共 41 幅。能看到 10 幢前方建筑，恢复独立视图后画布 PNG 摘要与初始相同。南大之星底缘离下方工具栏约 10 px。手机宽度下仍有一个快捷地名露出半截。

M 测试文件完整，外层命令返回 1，未在日志中找到原因。P 对同一 HTML 在新目录独立复跑，逐项记录 `smoke=0`、两份 test.json 逐字节比较 `cmp=0`、容量检查 `disk=0`，以 P 为准。Cloud 本轮 `build/pukou/run-P59-*` 约 19 MiB，盘余 2,197 MiB，整校输入与网页在临时盘。没有实地核验遮挡、楼后形制和室内照度，未测实体手机、Unity 或 UE。下一步核对金陵大道一带的室内补光和窄屏操作。
