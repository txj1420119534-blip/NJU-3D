# 鼓楼六稿 | 造型与实渲复核

每个新单体按局部米制独立建模。总装使用集合实例。位置见 district.json 中的 pose，为横向米、纵向米、相对地坪米、绕 Z 轴弧度。影像、图纸、年代与模型的对应见[测绘记录](survey-06.md)。本轮开始于同一已验收 Cloud 实例，未修改运行依赖。实渲采用 Blender 4.5.16 LTS 的 Cycles CPU。

## 首组单体

在仓库根下给出已有五稿输出目录 V5 与尚不存在的目录 NEW。

```bash
.venv-bpy/bin/python -I campuses/gulou/campus6/district.py "$V5/metric.json" "$NEW" \
    --only villa meng management stacks --views buckEast lounge pearl room porch crown lib meng yifu foyer \
    --width 540 --samples 5
```

四座楼合计 258,280 个三角面，压缩库约 4 MiB。首组工作样为共用定位未调整的四稿 metric，位置和五稿一致。建完保存，关闭重开，核对单体集合、位置、三角面、UV0 及有限面积，再在临时地坪拍摄。单体图的太阳随视角变化，客厅与门厅加 1.64 EV。建筑以外不表示实际地形。Noto Serif CJK Bold 字形已转网格。索引与地图衍生数据使用 ODbL 1.0，© OpenStreetMap contributors。

**赛珍珠故居** · [六机位检查图](../../../docs/evidence/campus-06/villa.jpg)

- 东立面尺寸链 3.115 + 4.385 + 0.570 + 2.385 + 0.570 + 5.145 + 2.515 = 18.685 m。轴线及中心沿用投影框，屋身以档案标注优先。相对地面层高点为 1.070、4.200、7.230、12.715 m。五处烟囱、老虎窗、地下室通气口、转角窗、台阶和阳台按图分解。竖向窗棂、百叶窗、铜把手、书脊和吊灯均为几何。
- 初版客厅暗部丢失，书架遮挡西侧采光。移位并加入暖色局部光源，同机位复看壁炉、椅背与墙板。东向正交复查后补次门和短阶、调整两翼屋脊，主入口改为双开门向内开启。正交图含室外地面以下的基础，透空部分保留真实窗孔。门厅、前室、客厅和折返楼梯可见。
- 次要厚度、进深、隔墙及陈设为图纸比例与照片估计。二层仅作分隔，地下室和阁楼未做室内复原。资料出现的院前肖像未建。开放的门扇体现模型展示状态。

**蒙民伟楼、逸夫管理科学楼和图书馆** · [四机位检查图](../../../docs/evidence/campus-06/skyline.jpg)

- 以图核查冠部斜面、上层格栅、侧面竖窗、管理楼下部架空和入口。将蒙民伟楼冠部试镜从 56 mm 调为 51 mm，保留天线。模型最高点 113.600 m 恰在 OSM 标签高度。管理楼高度 79.69 m 为层数估算。
- 图书馆西侧 25 跨、三层格栅共 4,200 片遮阳构件。后部书库、连桥、采光顶和机组可从高机位检查。各分部为 4、5、6 层的估计，索引层数指西翼。立面窗后未建完整阅览空间。试样尚未复核 Unity、UE5。下一步为整校替换与联查，尤其关注下沉台地、树木与檐口。

照片只在本地参考，发布图为本轮模型生成。未以规划效果图替代建成依据。

## 第二组单体与剖面

```bash
.venv/bin/python -I campuses/gulou/campus6/siting.py "$V5" "$SITE"
.venv-bpy/bin/python -I campuses/gulou/campus6/district.py "$SITE/metric.json" "$NEW" \
    --only lecture villa chapel physics observatory --width 625 --samples 6 \
    --views zheng zhengArc hallway class northernCourt tianwen sciencePark dome bell physics
.venv-bpy/bin/python -I campuses/gulou/campus6/clearance.py "$NEW"
```

[教学楼剖面实渲与其他单体](../../../docs/evidence/campus-06/section.jpg)。教学楼在校准地形参数下单独拍摄，其余机位从同批较早的 560 px、4 样本单体复核中选取，均为 Cycles。实测五座集合重开、位置、UV0 和三角面。625 px 工作样渲染器峰值约 80 MiB，非全部进程常驻内存。下一阶段需要在真实地坪查看门廊、临路树和地下室收口，尚未在游戏引擎运行。

- 教学楼由两侧镜像门廊改成南侧下行十级、北侧高台和采光井，打通首层中央门厅，内设十五级转接与一间阶前教室。检查南门、入口近景、南北通道、讲台与北平台。早期临时地面遮没南阶，相机穿入门扇，模型腰线还横跨了实际入口。分段处理门缘后重拍。教材、钟、灯、桌椅、扶手是按功能推定的三维家具。
- [净空检查](../campus6/clearance.py)在重开后的实际网格上向下、向上、四侧投射。通道采样 398 处，教室 67 处，故居 93 处。方向固定，侧向半宽分别约 0.29、0.23、0.23 m。只代表所取折线的可达性，不是消防或无障碍认证。
- 天文楼重做临路圆塔的窗框朝向并加入侧窗。高机位发现平台发黑，拆开重叠基层和踏面，复看阳台、花盆和三座分瓣穹顶。物理楼检查五层柱间节奏、入口与室外机栏杆。小礼堂按卡片和 W32 补钟亭及拱门。除教学楼中央局部外不含可用室内，背面与庭园陈设待测。

## 南园、陶园与其他立面

[十二机位检查图](../../../docs/evidence/campus-06/facades.jpg)用单体地坪检查。首排依次为八舍、陶园南楼、拉贝故居。第二排为中山楼、六舍、知行楼。第三排为大活、网络信息中心、体育活动中心。末排为南园教学楼与食堂、逸夫馆、健忠楼。前两阶段的图仍可用于比较。入口细部按校方 VR 与 JJC4 各卡片，有些楼仍是同用途的类型估计。

完整集合从当前版本生成。为防止覆盖，SITE、NEW 均为尚不存在的路径。

```bash
.venv/bin/python -I campuses/gulou/campus6/siting.py "$V5" "$SITE"
.venv-bpy/bin/python -I campuses/gulou/campus6/district.py "$SITE/metric.json" "$NEW" \
    --views eightLeft redDoor rabe sunYat lane study service info swimGate hostel visit jian \
    --width 600 --samples 5
```

- 由 8 栋专门分解的单体扩展到 120 栋，按用途和测绘判断产生不同窗距、屋脊、山墙、楼梯窗、廊道、挑板、空调及雨篷。每栋可单独链接，外壳及二级构件分网格。ODbL 署名与不可测事项见测绘记录。OSM 中没有门位时，用 GIS 候选面及局部实景修订，不能用于实际寻路。
- 首次正面图发现八舍大门高且封闭。VR05 中入口接近平地，匾下有窗，两边是浅蓝灰门柱。改成可看入值班台的退进门厅，补砖红门、瓦脊和侧墙裙。拉贝故居按 VR08 撤掉了初版支柱，重做镂空栏板、红毯与老虎窗。陶园南楼西入口与红窗框见 VR07。所建门厅在数米后结束，房间分布未知。
- 知行楼补投影与挡板。浅雨篷遮住体育活动中心字号后上移牌面并重拍。安中楼、南园教学食堂楼的内院按比例估计，尚无实测剖面。立面检查图中健忠楼取自前一批，体育活动中心为改牌后 622 px，其他为 600 px。路面、邻楼与树荫需回到总装复看。
- 单级台阶首检在网络信息中心检出 56 片零面积面。成因是两扶手端点重合，已在没有斜段时省略该构件。原面积极限保持不变。最后全库重开得到 120 个建筑集合，1,818,762 三角面，约 32 MiB。包含打点重开和单幅测试的建库进程峰值约 771 MiB，十二机位工作样峰值约 783 MiB。未在 Unity 或 UE5 实测。下一步为全校链接复验及道路衔接检查。

## 整校合成测试 A

[相同摄影机下的十组画面](../../../docs/evidence/campus-06/fixed.jpg)取自第六稿院落、地形和城市第一次合成。阶段 A 仍使用第五稿原有树位与六个重点资产库。街道和绿化改造在本轮后续阶段进行。图中第五稿第 5、6 行是同坐标拍到的建筑壳体内壁。前轮未设置这两个室内。第 1、2 行远处有依地图补入的城市楼群。

1. [装配](../campus6/assemble6.py)先从 05 读取六个单体库哈希、场景版本、地形拓扑和围边顺序。只在新文件中替换旧的 120 个建筑占位和一组示意城市轮廓。背景楼采用独立集合，按 26 类归组。高程变化同步到植被、落叶、灯柱和旧动画形态键。顶点顺序保持不变。场景保存后由第二个进程重新加载，检查所有楼名、放置、链接、网格和地表坐标。
2. 05 和 06 使用同一光照积分与相机坐标，各出 44 幅视点检查，另取十幅 744 × 438 四采样图，排版时等比缩小。采用 Embree 4 的真实三角网格求交、太阳阴影、漫反射探针和屏幕空间接触阴影。基于 05 光照代码，增加树冠透射及远景空气透视。第一遍在 900 m 处截断远景并出现明显大块空白，改为 7,600 m 后重拍两版。地图资料沿用 05 的许可文件。原图版权保留在各来源方，本图未使用实景照片作背景。
3. 检查全场时发现退到单体摄影距离的若干机位已进入邻楼或树冠，尤以教学楼、物理楼及体育活动中心为甚。第 22、28、29、34 帧树位和尺度待修，第 27、36、38、42 帧需按实际街道空间调整视点。固定对照保留原位置，后续漫游单独选路。
4. 本次重开检查得到 131 个校内建筑实例、8 个相对链接和 52,601 个原始地面三角形。预览导出 842 个网格原型、4,117 个实例、14,152,850 个唯一三角面。实测装配峰值 2,358,420 KiB，重开含导出 2,627,232 KiB。[对照图](../../../docs/evidence/campus-06/fixed.jpg) SHA-256 为 `090897389f7d25a3c0b8a476d3b53b9f520cb75435b6f3f4dbcf81fdbefed0a2`。这是首轮合成数据，后续请按发布版清单核对。

```bash
s=campuses/gulou/campus6
.venv-bpy/bin/python -I "$s/assemble6.py" "$ASSEMBLY" --previous "$V5" \
    --site "$SITE" --district "$NEW" --surround "$CONTEXT"
.venv-bpy/bin/python -I "$s/assemble6.py" "$ASSEMBLY"
bash "$s/proof.sh" "$V5" "$ASSEMBLY" "$PROOF"
```

上述命令保留实际的相对路径副本。仅在同一机器试装时可以加入 --draft，指向输入库的符号链接不可移交。V5、SITE、NEW、CONTEXT 分别为五稿、地形、建筑库与校外库。ASSEMBLY 和 PROOF 使用新的目录名。

## 双梯及三处公共纪念物

[八张小样](../../../docs/evidence/campus-06/civic.jpg)依次为二源壁正反两面、鼎东面与范纹、纪念碑两跑台阶与题刻、教学楼北出口和采光井。均为 Cycles 单体实渲，临时地坪与单色环境只用于辨认轮廓。图 SHA-256 为 `f592129cb37140b66e46cbcd4cfb4cdf23c853ee0dfc1ad78b3a6eda84bcac73`。三处公共物件分别有 124,638、107,968、348,000 个三角面，单独保存为可链接的集合。二源壁两向不同，南面按旧匾右起排字，北面左起，制字按可用字库重排。鼎腹中空，耳、足、几何纹、座沿、缓坡和座凳独立建模，纹样取周期与层次，不逐线复制。纪念碑按阶梯、栏柱、上收碑身和两侧分层绿篱制作，第一次试片石斑和叶片过大，后缩小。

```bash
.venv-bpy/bin/python -I campuses/gulou/campus6/public6.py "$PUBLIC" --views all --width 642 --samples 5
.venv-bpy/bin/python -I campuses/gulou/campus6/clearance.py "$NEW"
```

G 版 120 栋在重开时合计 1,820,338 三角面。教学楼北门初测 7 处被窗挡住，排查为门宽随循环变量变化。修正后按 0.293 m 侧向半径向四方投射，西、东梯南北贯穿分别通过 375 和 376 点，最低净空均为 2.139 m，脚下最大误差均在 11 mm 内。拐入教室和另一栋住宅的门廊至起居室分别通过 67、93 点，净空 2.348、1.958 m。仅限记录的路线及高度，未做无障碍认定。测点平地约 127 mm 一次，楼梯逐级取踏板中点，行走动画还需连续插值并在总装查碰撞。

## 由街道反查植物

[梧桐小样和主路](../../../docs/evidence/campus-06/avenue.jpg)前两行是相同镜头的两轮 Cycles 剖面，末行是试装全部建筑后的整校视图。两轮都使用枝干、根颈、斑片、果序和分裂的掌状叶几何。第二轮抬高枝下视线，向车道探出长侧枝，弱化涂白交界和树干规则分面，加半透叶片。参照 VR25、35，季相沿用前稿。图 SHA-256 为 `28fbfd209f5614b0bb0883ec7543472b98470f5e9a70946a8301cdf24e5dc88b`。

```bash
s=campuses/gulou/campus6
.venv-bpy/bin/python -I "$s/census.py" "$V5" "$STOCK"
.venv-bpy/bin/python -I "$s/public6.py" "$PUBLIC"
.venv/bin/python -I "$s/avenues.py" "$SITE" "$STOCK" "$PUBLIC" "$GARDEN"
.venv-bpy/bin/python -I "$s/publicway.py" "$GARDEN"
.venv-bpy/bin/python -I "$s/treeproof.py" "$CHECK" 2 2 540 4
```

STOCK 记录 05 中 2,642 个植物物体与 1,004,932 个合批顶点。16 棵原树在前稿已单独移位，必须以 Blender 中的位置为准。GARDEN 记录 143 棵树、118 株灌丛及 20 根灯柱的避让，其中 36 棵进入路中绿带。约束包含实际纪念物、门前净空、体育场、慢行和车行空间，移位最远 10.93 m。造景位置由算法产生，不具备校产树木清查效力。六个梧桐原型合计 1,144,342 三角面，两通道形态键。道路等 423,404 三角面，含 9,200 片落叶、6,271 丛草和 14 个箅子。井盖与落叶属于气氛细节，非实测设施。独立街道库中的树排列仅供查看，实际行道树位由总装读取。

## 整校植栽和路面复查

[同机位四组实渲](../../../docs/evidence/campus-06/sightlines.jpg)，图 SHA-256 为 `3a8b52589050d81409437f4322af6ed610a0998a29b4fbdbed3da951da9390ca`。第一轮 44 张。第二轮选 28 张复查，其中二源壁斜向镜头中央第一处几何从 1.456 m 移至 12.741 m，郑钢楼门廊从 2.027 m 到 17.518 m。北口横道范围去掉多余的路缘。修复“青石”的英文名称触发玻璃反射的问题。鼎座、叶与玻璃另行处理。第二轮视幅 602×350，第一轮 652×380，每像素两次采样，均使用本轮几何及日光追迹。修正后未检验的方向仍可能有遮挡。

第二轮重开为 10 个相对链接、16,050,826 个唯一三角面、4,137 个渲染实例。1,740 个低精度树冠存入不在场景内的备选集合，按物种、原位与朝向替换成分枝和细叶较完整的两个变体，保留五稿风动形态键。另有 36 株新梧桐。没有移除路边全部枝叶。固定检查点 ding23 与 frame-physics 恰在树冠内。额外试了 12 个视点，鼎宜用 tripod0，物理楼宜用 physics3，后者仍会看到遮蔽半个立面的行道树。quad0 到 quad2 可查看北大楼前草坪。用下列方式保留遮挡样本和替代机位。

```bash
s=campuses/gulou/campus6
.venv-bpy/bin/python -I "$s/assemble6.py" "$JOIN" --previous "$V5" --site "$SITE" \
  --district "$NEW" --surround "$CONTEXT" --garden "$GARDEN"
.venv-bpy/bin/python -I "$s/assemble6.py" "$JOIN" --export
.venv/bin/python -I "$s/streetviews.py" "$JOIN" "$GARDEN" "$FRAMES" \
  crossing lineage19 ding21 frame-zhengArc ding23 tripod0 frame-physics physics3 quad0
```

按原地形坐标读取测点，部分旧机位保持五稿绝对 Z 以便对照，不宜直接作为人眼摄影机路径。实际漫游需使用场景表面更新 Z 并逐段验碰撞。零散单元背景的内饰与位置有推测，见 survey-06。

## 北大楼修整

[卷头四案和试制细部](../../../docs/evidence/campus-06/crest.jpg)的 SHA-256 为 `25e8fde44f491760212ade1c1f42c614b3d619fabca739a5cda9e30a3fc323e4`。与第五稿差异及实景误差见[三图复测](survey-06.md#北大楼上翼复测)。五稿库只读。所有新增细节批次与旧物体分开，保留旧物体名、摄影机、独立集合。原有塔顶网格直接在另存的副本内变形，保留原面、UV 与折面星的所有尖点。塔顶保留 32.225 m。新脊瓦的首轮测试发现两端各一个孔被端座压住，修正后在重开的库中沿 +Y 穿过 24 个菱孔中心，无阻挡。实际看过正面、上方、红星、端座、航拍视角及藤枝近景。手工叶缘及部分石刻放大后仍有分面。

```bash
s=campuses/gulou/campus6
.venv/bin/python -I "$s/crest6.py" fit "$V4/fit.json" "$CALI"
.venv-bpy/bin/python -I "$s/crest6.py" trial "$V5/north.blend" "$CALI" "$TRIAL"
.venv-bpy/bin/python -I "$s/northroof.py" "$V5/north.blend" "$ROOF" front high metal carving
.venv-bpy/bin/python -I "$s/heritage6.py" "$ASSETS" north --previous "$V5" --calibration "$CALI"
.venv-bpy/bin/python -I "$s/heritage6.py" "$ASSETS" north --views archive tendril seminar corridor --width 640 --spp 6
```

CALI 为新 JSON 文件。TRIAL、ROOF、ASSETS 为新目录，后续各建筑共用 ASSETS。基线每个库的哈希从五稿对应的 `*-craft.json` 读取。北大楼保留旧库 602 个物体、28 个机位，另加屋顶细部、两片藤叶、研讨室和走廊五个网格，分别为 18,350、264,661、159,536、51,128、57,168 三角面。塔身与翼部共 302 条新梢，8,643 片叶。第一轮在同进程第三次打开后切换庭院显示时曾以 139 退出，没有生成外立面图。将显示列表冻结、复用本轮已打开的场景、让渲染也可独立执行。原文件另进程渲染 archive 和 tendril 成功，外立面检查峰值 2,348,864 KiB。第二轮增设的书架、八张长桌上的纸品与照明、墙面图示均独立于承重及楼梯结构。重建至重开 80.9 s，峰值 1,353,932 KiB。保留原始入口 12 条、研讨室 3 条及走廊 2 条射线和 7 级门前台阶、6 处门槛、四路各 20 级楼梯的检查。前门方向的纤细浮雕、室内墙色和各翼二层仍需近照。
