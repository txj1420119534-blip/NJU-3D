# 西区行政楼 · 2026-12-29

接续 58c1f33。按[校方正面 G00](https://njusz.nju.edu.cn/_t2379/ff/13/c68185a851731/page.htm)、[东南斜视 G01](https://njusz.nju.edu.cn/_t2379/ff/14/c68185a851732/page.htm)、[地图 M1、M2 与视频 V](../survey/README.md)第 125 秒重建 01 号建筑。两页均于 2026 年 12 月 9 日发布，拍摄日期未确认。原图、视频和中间帧不随模型分发。

![左为接管后西区原模型，右为本轮。上为带主点偏移的正面，下为东南斜视](../evidence/office.jpg)

## 量取和误差

- 3308 像素宽的 M1 上，主楼屋面中心约 (1406,1385)，东西檐约在 1339、1473。转入 1500 宽的校图坐标，中心暂定 (637.54,628.02)。M2 按 4600 宽，从左上 (1250,1220) 起取 1050 × 1218 窗口。主楼檐口横跨窗口的 719–874，核对了主塔偏南、双配楼朝向和临街退距。校图符号会遮挡屋顶，整体定位仍受[校区配准](../README.md)误差限制。
- [共用模型](../survey/officefit.py)用两组独立视点、视轴、有效焦距和主点，约束一套檐口、塔座、水平分缝和门廊。G00 以 6000 × 4000 图的局部细节折算到 922 × 615，G01 为 799 × 449。拟合的主点分别为 (462.00,412.76)、(403.53,294.59)，允许取景裁切和移轴，不据此认定镜头型号。有效焦距分别为 681.34 和 553.56 像素。代码保留先验尺度、观测点和权重。
- [网格复算](../survey/photogates.py)在相应构件上就近取实际顶点，按保存的镜头投影，再从相机向顶点检验可见性，终点余量 0.38 m。[逐点结果](../survey/officefit.json)含吸附距离、遮挡面与残差。门廊、压边、玻璃周边、标尺人物和灌木挡住的点均保留。下表为行政楼分区，遮挡数量随整校景物改变。

|观测面|控制点数|遮挡数|全部 RMS|可见 RMS|另查中层窗角 RMS|另查底层窗角 RMS|
|---|---:|---:|---:|---:|---:|---:|
|正面|27|6|2.456 px|2.329 px|10 点，1.906 px|6 点，3.074 px|
|东南|24|8|4.182 px|4.382 px|5 点，5.551 px|3 点，3.169 px|

初次拟合控制点 RMS 为 2.482 和 3.722 像素。另查中层的东翼外窗时发现最大偏差 13.12 像素。调整窗距后降至 7.46 像素，随后用未参与调整的底层两侧窗角复查。山花按斜视中星徽的露出范围向南移，斜视全部控制点的 RMS 增加 0.46 像素。保留这一取舍。底层窗角有 1 个被前院遮挡。像素残差仅表示同画幅下的投影一致性。

## 可编辑部分和通行

- [主体](../campus/office.py)分主墙、连坡金属屋面、塔楼、入口、接待厅、东西配楼、院坪与南阶。主屋面宽约 68.92 m，檐口高程 15.93 m，山花尖端 32.36 m，八级入口上至 1.14 m。墙身按灰砖、酒红色窗框、檐下横窗和转角长窗分层建模。白栏、山花和星徽是独立几何体。中英文草坪字复用和扩展 [Noto Serif CJK SC Bold 轮廓生成](../survey/typework.py)（SIL OFL 1.1，`--civic`）。未复制照片、校徽图形或手书。
- 上述米数是照片及图幅推算。北立面、院内树木、坡道纵断面、门厅位置和照明均可修正。室内只建公开入口和接待空间。无办公室的室内图纸。十盏编辑用灯光在 Blender 的 `95_office` 集合。GLB 依靠宿主照明。
- [步行检查](../web/civicwalk.py)覆盖八级台阶、两侧坡道、两条连廊的往返及五项预期阻挡，共 15 项。初版坡底转弯碰到扶手，门槛约 28.5 mm。放大底平台、调整转弯和降低门槛后，无台阶模式从南阶外分别经东、西坡道到接待厅，每条单程 115.13 m，最大单步高差 17 mm。模型仍会阻挡直闯台阶、玻璃、柱和接待台的路线。仅作虚拟漫游测试。
- [道路复验](../survey/civicroads.py)比较路缘与各构件所有三角面的平面投影。修正南侧支路后，西配楼、东配楼及南阶院坪到最近路缘的投影间距分别为 2.077、3.588、0.847 m。支路东端与西环路共用采样点，平面差约 0.01 mm，铺装差 3.81 mm。道路按 [ODbL 来源和许可说明](../survey/NOTICE.txt)使用。

![第一版接待厅和山花在左，几何和布光修订后在右](../evidence/office-light.jpg)

![左侧铺装与台地重合形成黑面，右侧两段廊面分别抬高 6 和 12 毫米，增加格栅和灯带](../evidence/office-walk.jpg)

## 分区复验

在仓库根运行。下面的示例使用一个新目录。使用 [film](../film) 下的编译方法准备本校区渲染器，可在摄影命令末加 `--tool` 和编译得到的路径，按两份原始画幅出图。示例中 Cycles 采用 16:9 居中裁切。对照板由 [compare.py](../campus/compare.py) 核对相机、宽度与采样数后拼合。

```bash
bash tools/storage.sh --list
z=campuses/suzhou
r=$(mktemp -d build/suzhou/run-XXXXXX)
p=.venv/bin/python
b=.venv-bpy/bin/python
"$p" -I "$z/campus/build.py" "$r/site" --part office
"$p" -I "$z/campus/check.py" "$r/site" --report "$r/check.json"
"$p" -I "$z/survey/officefit.py" "$r/site" "$r/metric"
"$p" -I "$z/survey/civicroads.py" "$r/roads.json"
"$p" -I "$z/web/inspect.py" "$r/site" --report "$r/walk.json"
"$b" -I "$z/campus/blender.py" "$r/site" "$r/Office.blend"
"$b" -I "$z/campus/render.py" "$r/Office.blend" "$r/cycles" \
  OfficeShift OfficeOblique OfficeFoyer OfficeTower OfficeWalk OfficeAir OfficePlate -w 768 -s 8 -j 3
bash tools/storage.sh --list
```
