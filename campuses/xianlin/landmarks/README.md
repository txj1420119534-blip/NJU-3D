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
