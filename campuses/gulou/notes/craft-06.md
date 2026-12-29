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
