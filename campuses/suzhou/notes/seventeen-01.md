# 十七食堂 · 双折檐和河边楼梯

2026-12-30，`dev/suzhou/campus-01`，接续 `31b9c1b`，校图 37。上一版[仁园与勇园](ren-01.md)的整片三层楔形外包不符合航拍。保留宿舍及其坐标，分开南北两间餐厅，从上层平台中间挖出楼梯洞。临河外墙后退，下部是通透玻璃和两个斜向实墙墩。人在首层可横穿两厅，上到二层后可从条形遮阳板下方望河。

## 读图与估算

- [M2 版校图](https://zcc.nju.edu.cn/dzdt/szxqdt/index.html)文件标注 260825。以 200 dpi 取左上角 (6820,200)、842 × 1120 像素窗口。转入[仁园局部网格](../campus/ren_frame.py)时用 (252.75,918.22) 为零点，6.448708 像素折合 1 m。读到北端横边约 (352,144) 至 (422,144)，中间挑出一组约从 (466,305) 至 (510,305) 的小屋面，南端屋面约 (521,654) 至 (674,654)。南端圆弧凸出屋面，校图紫色短廊接仁园乙。图上的细白边、断缝与文字遮挡均影响量读。没有查到本楼的层高和构造详图。
- [校方 2023 年穿越机 F](https://njusz.nju.edu.cn/c5/39/c67331a640313/page.htm)末段有一次绕过食堂的转弯。使用该段可读帧，110.40 秒起连续解码 121 帧，核对其中 5 个时点。画面旋转是摄影机滚转，建筑轴线以校图为准。已建屋面、栏杆、遮阳序列与 M2 共同使用。早期工地材料、远处包网和施工状态不进入近期版。无权分发的校图、影片及截帧未随源码发布。
- [拟合脚本](../survey/seventeenfit.py)把观测统一到 1200 × 675 像素。在仁园乙、丁、己和勇园丙找屋面角点，用其估计相机位置、朝向、焦距、像心和滚转。A、B、E 三帧共同优化两条长屋面、平台和小屋面的 17 项参数。C、D 相机只用宿舍，不以食堂点优化这两帧的姿态。属于同一段视频的留出检查，选点时已看过这些画面，不能代替独立测量。
- 实渲相机从模型读回后，按各屋面及楼板单独找最近网格顶点，再重投影。允许屋面角点邻差小于 49 mm，宿舍女儿墙或转角小于 650 mm。遮挡从镜头对实体求交，末段留 385 mm 容差。被遮的推断端点也计入总误差。下面都是像素差。

|机位|秒|食堂点|全部 RMS|可见点|可见 RMS|最大差|宿舍 RMS|
|---|---:|---:|---:|---:|---:|---:|---:|
|RenTurnA|110.84|12|4.880|8|2.724|14.292|3.489|
|RenTurnB|112.00|12|3.813|10|3.935|6.137|2.500|
|RenTurnE|114.80|13|3.096|13|3.096|5.862|2.881|
|RenTurnC|112.84|13|5.761|11|5.601|8.636|3.399|
|RenTurnD|114.20|13|9.935|13|9.935|23.480|3.084|

D 的北厅外角下沿 NE 读到 (903,481)，实模为 (926.19,477.34)。该处在斜视中与端墙相接，点位歧义和镜头畸变未分离。保留 23.48 px 偏差，不据此整体缩短北厅。A 中屋面 sn、连桥 CT、apex、wc 四个点在模型中有遮挡，B 为 CT、wc，C 为 nw、apex。玻璃中只把透明类当作可穿透，校外远景组不参与检测。

## 构造与步行

[实体](../campus/seventeen.py)将南厅东檐的低点落在局部 (64.93,40.85)，北厅高点在 (25.96,119.37)。两厅东边随 y 每向北 1 m 向西收约 0.35 m。南北两片外檐分别由 6.34 m 升至 12.13、12.02 m，内檐约 10.84 m，桥上另起一片较短的斜顶。每片[金属板面](../campus/seventeen_roof.py)用闭合网格，分缝、檐边、背面设备平台、幕墙和遮阳片各自可改。在展开后的立面上估读到每厅约 20 列遮阳片，相邻列错半节。初稿亮厚边在斜视下连成白带，复渲换成 234 mm 的深色托架和 93 mm 的窄亮边，竖向节距约 912 mm。南厅读回 104 块，北厅 102 块。前后景差异最大的南端加了半圆平台和爬梯。

首层铺装约 1689 ㎡，二层约 1372 ㎡，均含外廊。这是模型平面展开值，不能用作建筑面积。两层间高差 3.9772 m。二层在楼梯与电梯分别开洞，楼梯洞约 23.36 ㎡。两跑各 12 级，踏步宽约 307 mm、升约 166 mm。测线逐级读回了踏面高度和上方板洞。展示用电梯和外梯位置、构造、开门方向、桌椅、柜台、木吊顶及照明均为推定。53 张四人桌、4 组软座、12 组取餐台和 26 个带餐盘人形分别采用实例，见[室内](../campus/seventeen_inside.py)和[就餐者](../campus/seventeen_diners.py)。未推排后厨。门楣沿用[仁园字库](ren-01.md)的独立排字。

- 西门首测存在约 68 mm 高差，北厅另一入口撞柱。两个门口用长 1.682 m 缓坡返回院坪，柱按门边调整。在整校上对 23、24、37 和关联编号执行 60 项抽测，全部符合预期。其中特设[餐厅用例](../web/meal17.py) 30 项。外楼梯去回各 148 步。关梯门、幕墙、栏杆及无台阶模式前进遇楼梯都应停下。
- 南侧过廊 → 南厅 → 桥下 → 北厅 → 乘梯 → 二层连桥 → 南厅角桌，原线折返。第一次落脚后连续行进 2428 个小步，水平路程 325.38 m，步行最大高差 22 mm。模拟另一名访客两次从异层调走轿厢，在关门前止步、呼梯、进轿、乘坐各两次，414 次动态采样。抵达 (56.16,48.14,4.0462) 后回到 (55.10,35.32,0.047)。这检查模型通行和操作，不能判断现场设施与规范。
- 第一轮渲染中树干压在桥下入口。按 F 的浅色铺地位置划出两段入口，避让一株乔木和一丛灌木，其余保留。整校共检查 11,702 处树位。北门外同角度仍有左侧树冠，另用门内视角核对。沿河车道在画面中偏外，宿舍凹廊与竖向色带也有差异，留待按同组照片复测。

## 整校实渲

![左为原来的连续体量，右为两片扭面及连桥](../evidence/seventeen-turn.jpg)

从上到下是 `RenTurnA RenTurnB RenTurnE RenTurnC RenTurnD MealRiver MealGate MealFins MealBridge MealRound MealNorth MealRoof MealEye MealEnd MealSky MealLane MealWall Seventeen`。整校光追 1036 × 584，每像素 5 个样本，[配对前核对](../campus/compare.py)每个机位、画幅和光照参数。MealRoof 主要拍到了邻楼，保留原角度。门楣在 MealGate 过近，下图另补远一步的入口。整校在本步为 1092 组网格、46,996 次放置、约 5427 万个展开三角形。工程网格缓冲区 173,358,936 字节。构建树约 5102 MiB，渲染工作集约 5.2 GiB，临时中间件在内存中。证据图 SHA-256 为 `57799cfc08e2cb27b7eeb5655879a34bff59867a79b7d9c0147e01ea897396b2`。

![从南入口到二层并看两厅背面，逐行从左向右](../evidence/seventeen-inside.jpg)

逐行从左至右为 `MealThreshold MealHall MealService MealQuiet MealUnder MealSplit MealClimb MealCab MealUpper MealRamp MealTruss MealCorner MealWest MealTriangle`，1000 × 562、6 样本，整校光追。两幅第七排分别在宿舍间和北侧上方看楼。SHA-256 为 `88e2c20d64e8c927467db5db07df62782d043f64c95b0bea7b69ffcc921460b5`。同一整校在加入北厅电梯后复跑了南雍楼往返 3703.65 m、26 次乘梯，以及图书馆往返 511.44 m、14 次乘梯。

## 复建与复验

从仓库根目录执行。只改本栋时可在建模命令后加 `--part ren`，省去整校的两个跨区回归、全景和网页集成测试。以[项目说明](../README.md)编译相同的光追程序，`ray` 指向它。每次使用新目录。

```bash
bash tools/storage.sh --list
z=campuses/suzhou
r=$(mktemp -d build/suzhou/run-meal17-XXXXXX)
p=.venv/bin/python
"$p" -I "$z/campus/build.py" "$r/site"
"$p" -I "$z/campus/check.py" "$r/site" --report "$r/check.json"
"$p" -I "$z/survey/seventeenfit.py" "$r/site" "$r/fit.json"
"$p" -I "$z/web/inspect.py" "$r/site" --report "$r/walk.json"
"$p" -I "$z/web/accessible.py" "$r/site" "$r/meal.json" --seventeen
"$p" -I "$z/web/accessible.py" "$r/site" "$r/garden.json"
"$p" -I "$z/web/accessible.py" "$r/site" "$r/library.json" --library
"$p" -I "$z/film/frame.py" "$ray" "$r/site" "$r/views" -w 1036 -s 5 -j 4 \
  RenTurnA RenTurnB RenTurnE RenTurnC RenTurnD MealRiver MealGate MealFins MealBridge MealRound MealNorth MealRoof MealEye MealEnd MealSky MealLane MealWall Seventeen
"$p" -I "$z/film/frame.py" "$ray" "$r/site" "$r/inside" -w 1000 -s 6 -j 4 \
  MealThreshold MealHall MealService MealQuiet MealUnder MealSplit MealClimb MealCab MealUpper MealRamp MealTruss MealCorner MealWest MealTriangle
bash tools/storage.sh --list
```

详见[离线沙盘](../web/README.md)。几何、脚步及显示测试均不能替代 Unity、UE 或手机实机验证。未在这三个环境运行。
