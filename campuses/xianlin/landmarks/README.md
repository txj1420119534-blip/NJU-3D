# 仙林一期 · 体育、教学、生活与东门建筑

## 独立复建

在仓库根目录执行。先按上级流程生成本期 `survey` 的 `vectors.json`，把它的路径传给环境变量 `VECTORS`。首步依赖项目 GIS 环境的 Shapely 2.1，后续依赖 Blender 4.5 LTS、NumPy 和系统字体 `fonts-noto-cjk`。Noto Serif CJK Bold 用于重新排印通用文字，建库后转为封闭网格并移除字体引用。构建无网络请求。

```sh
set -eu
s=campuses/xianlin/landmarks
mkdir -p private/xianlin
d=$(mktemp -d private/xianlin/landmarks-XXXXXX)
.venv/bin/python -I "$s/prepare.py" "${VECTORS:?请设定本期 vectors.json 路径}" "$d/plates.json" "$d/landmarks.json"
.venv-bpy/bin/python -I "$s/build.py" "$d/plates.json" "$d/landmarks.blend"
.venv-bpy/bin/python -I "$s/check.py" "$d/landmarks.blend" "$d/landmarks.json" "$d/validation.json"
.venv-bpy/bin/python -I "$s/review.py" "$d/landmarks.blend" "$d/landmarks.json" "$d/views" 578 5 gym dusk_gym teach1 dusk_teach1 admin dusk_admin star hotel_street pool
```

`build.py` 末尾可追加组名，如 `gym pool`，输出仅含指定组的试渲库。完整性校验只对全库运行。其余视角见 `review.py` 的 `CAMERAS`，以 `dusk_` 前缀切换同机位低太阳高度角。试渲使用临时平面、天空和太阳，最多两个 Cycles 渲染线程，光向随摄影机调整，未在库内写入相机、灯光或地形。请在总装复查道路、绿化遮挡和落地关系。

## 合装约定

- 45 个顶层集合，覆盖 74 个 OSM 建筑面和两处田径场附属设施。宿舍 26、27 幢共享一组。独立集合不代表单栋计数。地理底图为 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，采用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。索引保留来源摘要、归属和许可。
- 坐标为 EPSG:32650 米制坐标减南门参考点 n1985941955 的 (684449.8279712782, 3554970.995896871)。每个集合内所有物体已处于世界 XY，基面 Z=0。总装按 `landmarks.json` 中 `level_ids` 统一升降组内所有物体，避免二次平移或旋转。建筑占用 `ids` 应跳过通用楼体，`weihua` 和 `track2` 仅建看台、灯杆等，不占跑道、场地。两组教学楼与连廊保持相同地坪。
- 以有内庭的真实投影环做约束三角化并核对面积。楼板跟随底图，幕墙分格在近似共线段上合并，出挑、外阶和高区退台另建。窗洞有进深、框与独立玻璃。房间、课桌、客房与看台为可见部分的推断。门牌和招牌按可读文字另排。无分发许可的校方全景、原图和手写字形没有进入库或源码。
- `check.py` 重开文件，核验组、占用、来源、边界、顶点、材质、UV0、零面积三角形和边邻接。行政南楼的爬山虎叶片为单层折片，检查单列叶缘。UV0 为每两米重复一次的局部投影，未展开独占光照贴图。建筑组件间允许接缝与穿插，检查不证明整栋封闭、碰撞、消防疏散或游戏引擎可直接使用。

## 取证与取舍

| 部位 | 资料与复建约束 |
| --- | --- |
| 方肇周体育馆、炜华田径场 | [校体育部通知](https://tyb.nju.edu.cn/fzlm/zxdt/20260702/i399972.html)、[校方全景](https://vr.nju.edu.cn/) 仙林 3-03、3-02、[体育馆实拍](https://commons.wikimedia.org/wiki/File:南大仙林体育馆.jpg)。方肇周体育馆属仙林。底图点 n1986044613 对应红色主馆、东平台、北附馆和外阶四个面。以入口点、透光百叶和竖向窄窗修正，未推断施工结束后的变化。 |
| 游泳馆、第二运动场风雨操场 | 南京大学建筑规划设计研究院[游泳馆](http://www.adinju.com/projectpost.php?id=135) 2012 年竣工，4421 ㎡。双馆错位、短红条金属裙墙、玻璃底层、竖向遮阳和侧阶据实照，50 × 21 m 八泳道为试布。[风雨操场](http://www.adinju.com/projectpost.php?id=452) 2015 年竣工，5213.81 ㎡，参照俯视图与室内照片处理折面、缝窗、钢架和运动地板。 |
| 公教楼、逸夫楼、左涤江楼和国际学院 | [设计院公教楼](http://www.adinju.com/projectpost.php?id=86)、[国际学院](http://www.adinju.com/projectpost.php?id=84)、[实拍](https://commons.wikimedia.org/wiki/File:南大仙林教学楼.jpg) 和全景 3-05 至 3-07。对应灰框红窗、白色双层基座、架空廊桥和有色遮阳板。公教一、二区主楼合计投影约 7092 ㎡，按五层估算约 35460 ㎡，与项目公布总建筑面积 36506 ㎡量级相符，架空、连廊、附属面积未校平。 |
| 南北行政楼及南轴四院系 | [行政北楼](https://vr.nju.edu.cn/static/krpano/image/notes/16.jpg)、全景 2-03 至 2-07、设计院[地学楼](http://www.adinju.com/projectpost.php?id=99)与[电子科学楼](http://www.adinju.com/projectpost.php?id=100)。行政北楼按照片落实通廊、窄红格带和七排上部办公窗。潘忠来、常州、朱共山、昆山楼分开制作入口、挑檐、窗列、壁柱与红色翼楼。 |
| 学生公寓、餐厅 | [校图](https://zcc.nju.edu.cn/dzdt/xlxqdt/index.html)、[本科宿舍](https://commons.wikimedia.org/wiki/File:南大仙林本科宿舍.jpg)、[2021 年航拍](https://commons.wikimedia.org/wiki/Category:Nanjing_University_Xianlin_campus)、全景 4-02 至 4-04、5-08 和 6、6-01、6-02。南区低层、北区高层、公寓连廊分别建模。根据邻楼形态判断设计院[第四食堂工程](http://www.adinju.com/projectpost.php?id=117)为北区餐饮综合楼，区别于南区第四餐厅。靠 24 幢侧按较晚全景排“众创空间”。 |
| 星云楼、南大国际会议中心 | 对照[2010 方案](http://www.adinju.com/projectpost.php?id=212)、[2017 竣工照](http://www.adinju.com/projectpost.php?id=436)、[西阶](https://vr.nju.edu.cn/static/krpano/image/notes/4.jpg)、[街景](https://vr.nju.edu.cn/static/krpano/image/notes/13.jpg)、[校美术馆](https://museum.nju.edu.cn/)和 2025 年校图。采用竣工照中的退台、配对红窗和交错红 L 形窗套。[校图原件](https://zcc.nju.edu.cn/DFS//file/2025/10/31/20251031135649554qnxxha.jpg)显示西侧星云楼与东侧 U 形客房楼。美术馆位于星云楼内，两个旧 OSM 面作为联合基座，不额外重复建馆。 |

仍缺原始竣工 CAD、标高实测和统一拍摄年份。设计院公布面积为工程口径，底图面积为平面投影。层高、上部外轮廓、机电布置和室内尺度均需后续复测。照片只作观察依据。未构建完整室内交通与无障碍路线。

## 可选精修版

原入口默认保留首版。精修版在新的文件夹中使用 `--film`。两版集合名、南门局部坐标和底图索引相同。总装只链接其中一版，切换前重新装配。以下命令中的 `s` 与 `VECTORS` 同上。

```sh
d=$(mktemp -d private/xianlin/landmarks-film-XXXXXX)
.venv/bin/python -I "$s/prepare.py" "$VECTORS" "$d/plates.json" "$d/landmarks.json"
.venv-bpy/bin/python -I "$s/build.py" "$d/plates.json" "$d/landmarks.blend" --film
.venv-bpy/bin/python -I "$s/check.py" "$d/landmarks.blend" "$d/landmarks.json" "$d/validation.json"
.venv/bin/python -I "$s/windows.py" "$d/landmarks.blend" "$d/windows.json"
.venv-bpy/bin/python -I "$s/review.py" "$d/landmarks.blend" "$d/landmarks.json" "$d/views" 464 4 gym gym_roof gym_entry teach1 classes dorm_roof wing
```

如需授权范围内的六牌副本，按[题字流程](../inscription/README.md)把 `$d/landmarks.blend` 与人文库一起传给 `stamp.py`，输出到另一新目录。保留生成的 `credits.txt`。重开核验时一并换用新目录的 `landmarks.json`。通用字库不需要原图。

- [多视角校核](../registration/README.md)支持方肇周体育馆红色檐缘距场地约 20 m。精修版从 22.77 m 调至 20.10 m，另有 81 mm 金属压顶。主屋盖基面 18.70 m，北附楼压顶 11.05 m。保留东平台、底层出入口与 10.35 m 以下的主体空间。主脊换向，增补低区遮阳百叶和分座。航拍角点相对底图向南偏移约 3 m，尚无法区分悬挑、投影与测量误差，暂保留原足迹。
- 对照 [2021 年航拍 03](https://commons.wikimedia.org/wiki/File:南大仙林校区航拍20211219_03.jpg)、[05](https://commons.wikimedia.org/wiki/File:南大仙林校区航拍20211219_05.jpg)、[10](https://commons.wikimedia.org/wiki/File:南大仙林校区航拍20211219_10.jpg) 与设计院公教楼实照，调整公教楼石材转角、窗台、机组、课桌和室内遮阳。1 至 5 幢长翼试排 25 开间，内翼 22 开间，沿街端部设置灰色窗带与红白梯间。南北公寓分组共用阳台、折叠织物、晾衣杆和设备。屋面风化、排气管、落水管、室内陈设和晾晒位置为可复现的视觉推断。
- 经敬文学生活动中心背景公寓同机位小样排查，原有两层透明混合在远景 4 采样时产生密集暗点。单独旁路透明项后暗点消失。精修版的镀膜玻璃在相机距离 22–76 m 平滑降低透明权重，远处保留反射与色调。该优化服务于 Blender 漫游及低采样预览。近景材质仍可能有采样噪声，导出时需另设目标引擎的玻璃材质与远景替代方案。
- `windows.py` 为选用的玻璃共面排查，调用 Blender 子进程从保存库读取实例，在报告旁生成临时数据并自动回收。逐集合检查 `Batch.box` 的竖直矩形，先过滤局部面积不大于 0.06 ㎡ 的小面，再对世界面积大于 0.15 ㎡ 的玻璃面筛查平行重叠。两端距离小于 0.81 mm、重叠大于 0.018 ㎡ 且宽高均超过约 3 cm 才计为冲突。精修字牌副本检查 45 组、2192028 个矩形及其中 65292 个玻璃面，未检出此类冲突。该项不覆盖斜面、跨组相交或一般体积碰撞。
- 复开精修通用字版为 4532 物体、217 独立网格、98 材质、2218952 独立三角形。六牌版教学体育库为 2226368 独立三角形，展开 13098384 三角形。未检测到退化三角形，刻意保留单面藤叶边界。
