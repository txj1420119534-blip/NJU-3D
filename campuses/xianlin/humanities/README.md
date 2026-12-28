# 杜厦以北的学院与文科组团

12 个独立的建筑集合，覆盖 18 个 OSM 建筑面。含档案馆、网络中心和远北的天文与空间科学学院。保留测图的主楼板与内环，按实景制作各向立面、通高门廊、百叶栏杆、檐顶、附楼及局部架空层。用途为校区中远景和入口识别。单体室内没有可通行的复原，门后只设了饰面、玻璃背衬或约两米深的门厅布景。

## 离线生成及试拍

以仓库根目录为工作目录。需要系统字体 `/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc`，Debian 包 `fonts-noto-cjk`，以及相邻 [landmarks](../landmarks/) 的批量网格与描边函数。没有联网取图、云端字体或外部贴图步骤。

```bash
set -eu
src=campuses/xianlin/humanities
mkdir -p build/xianlin
job=$(mktemp -d build/xianlin/humanities-XXXXXX)
.venv/bin/python -I "$src/../survey/vectors.py" "$job/map"
.venv/bin/python -I "$src/project.py" "$job/map/vectors.json" "$job/plates.json" "$job/index.json"
.venv-bpy/bin/python -I "$src/build.py" "$job/plates.json" "$job/ready"
.venv-bpy/bin/python -I "$src/review.py" "$job/ready" "$job/doors" 420 3
.venv-bpy/bin/python -I "$src/review.py" "$job/ready" "$job/press" 520 5 journalism corner
```

生成 `ready/humanities.blend` 和 `ready/humanities.json`。后者的 groups 给出 key、collection、ids、level_ids、anchor、yaw 和 front。与总装联接时直接加载每个集合，XY 已在 EPSG:32650 减 n1985941955 的米制世界坐标中。只按各组地坪修正 Z。front.xy 为正门中线，toe 为沿外法线伸至台阶脚的中点，axis 为立面水平切线相对 +X 的逆时针弧度，threshold 为门槛高。height 是顶层楼板高度，坡顶、设备可高出楼板。摄影测试临时加入单色环境、太阳和灰色地板。保存的库无灯光、相机、字体、网络依赖或实景图片。

## 定位和出处

[南大仙林校方全景](https://vr.nju.edu.cn/)的场景编号来自[公开场景表](https://vr.nju.edu.cn/static/krpano/demo.xml)。表中五个场景有地理坐标，可用于核对门朝向。其他入口按道路和对面楼的位置推断。表内的设计院链接指南京大学建筑规划设计研究院的公开作品。网页仅支持 HTTP，本地观察照片，公开项目不再分发原图。

| 集合后缀与全景 | 参考和本次实现 | 保留的不确定性 |
|---|---|---|
| archive · xl-1-03 | 淮安楼砖红通柱、水平窗梃、两段大阶、出挑雨棚与两处字牌 | 台阶 11 级，进深依影像估计 |
| network · xl-7-09 | [网络中心](http://www.adinju.com/projectpost.php?id=88)三层深灰筛网与红色门墩，从 xl-7-01 背面核对屋顶机组 | 与 w189265606 步道投影相接，门前实测高差未知 |
| foreign · xl-7-01 | [文科组团](http://www.adinju.com/projectpost.php?id=94)侨裕楼多折翼、红色凹窗、浅色栏杆、灰坡顶与院内立面 | 缺少各廊桥标高，未猜补跨路连桥 |
| society · xl-7-05 | [社会学楼](http://www.adinju.com/projectpost.php?id=104)河仁楼，西向大门、阶式门套、红砖顶层、四片不同高度的翼楼 | 北侧联体屋面分段为近似 |
| letters · xl-7-06 | 文学院灰砖配赤色窗侧、浅色门框、筒瓦滴水、双灯笼 | 校方全景可见石狮，尚缺清晰像及尺寸 |
| journalism · xl-7-07 | [新闻传播学院](http://www.adinju.com/projectpost.php?id=447)紫金楼，首层柱廊、连续圆角、上三层红砖错列、玻璃女儿墙、西南标石 | 参考首图 5472×3648。官网总建筑面积 31,422.14 ㎡ 与地图四层投影约 9,179 ㎡ 差异大，建设范围和地下楼层需核实 |
| philosophy · xl-7-08 | [文科组团首图](http://www.adinju.com/projectpost.php?id=94)薛光林楼高出檐口的格栅塔、凸门、长阶 | 塔顶遮挡，进深与高度未实测 |
| government · xl-7-10 | [政府管理学院](http://www.adinju.com/projectpost.php?id=105)圣达楼，短边主门、大石框与双柱折坡木门廊、坡道 | 窄缝连通性与坡道起点待定 |
| astronomy · xl-7-11 | [天文与空间科学学院楼](http://www.adinju.com/projectpost.php?id=111)航照 4909×2728 与校方全景左侧，东西向翼楼、中段幕墙、竖向格片与空调架 | 主体五层，按底图四层面处理东端门厅。该楼与山顶天文台独立 |
| history · xl-7-12 | [历史学楼](http://www.adinju.com/projectpost.php?id=433)大美楼，航照 4089×2273、东南木构双檐与灯笼，西侧独立小连廊 | 真实院内有水院，未并入本次地坪方案 |
| management · xl-7-18 | [信息管理大楼方案](http://www.adinju.com/projectpost.php?id=106)及现状金属挑棚、双语标牌与红色窗带 | 设计图为合院构想，现有挂牌与建成轮廓以全景和地图为准 |
| kuang · xl-7-19 | 匡亚明学院的灰色挑棚、右侧玻璃幕墙、另一侧实墙和镂空砖 | 路面到门厅的真实高差不详 |

**字牌** 依据实景判读字样和安装位置。Noto Serif CJK Bold 转曲，使用近似字距。没有使用原题字笔迹、书法照片或商标贴图。21 个独立字牌物体以 label 标明内容，圣达楼竖排三字各一件。仅对字体描边取样并按奇偶规则重构封边，孔洞保留。相邻的 [lettering.py](../landmarks/lettering.py) 会比较三角化前后的字面面积。底图来自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供 [投影流程和来源](../survey/README.md)。

## 复查记录

第一次实渲逐栋检查了 12 座主入口。发现砖墙横缝与楼板外表面重叠、紫金楼窗格太齐、匡亚明学院临街立面没有足够的虚实变化。第二次将砖面移出楼板边沿，给紫金楼加连续曲面、玻璃顶栏和交错窗带，另对匡亚明学院区分实墙和幕墙。对照新增设计院资料后又调整政府管理学院与天文学院门向，增加哲学系东端格栅塔和两片附属坡顶。最后复拍了圣达楼、薛光林楼、天文学院和紫金楼圆角。门窗背后可见玻璃反光，低采样的密集格栅和窗纱仍会闪烁，远景屋顶的脊线为退距生成的近似。

Blender 4.5.16 LTS 复开统计 72 个可编辑网格、38 种材质、1,033,836 个三角形。每个网格均有 UV0，平铺参照局部主轴，2 米对应 1 UV 单位，暂未做独立烘焙图集。逐网格每条边均由两面共用，未发现零面积三角。此检查只覆盖拓扑，实体相交、未复原室内、道路接缝和实景配准需另行验收。

## 入口近景

整校第一稿另有[淮安楼校准及装配](records/README.md)。两张航片约束屋面和东墙，两张地面视角核准入口。近景库支持内凹门廊、三段台阶与分立的楼名及馆名。原群体模型保留，供同机位和坐标复核。
