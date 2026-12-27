# 仙林 01 · 仙林大道与基础实验楼

此包使用 `survey` 的本地米制 XY 及已生成的 `campus/ground.py` 地形。先选足迹和需要挖去的梯井，再用最终地形定竖向。索引中的实验楼为一个地坪组，按组整体加对应 Z。两项 `absolute` 集合已经写入绝对场景高程，不再位移。景观需在全部铺装、散植与地形扣除 `cuts` 四个梯井，避开各口前方。外圈的 `w187486133`、`w863035760`、`w863066554` 已接管。

仓库根目录可按下列顺序重建。向 `vectors`、`ground` 传入总装实际使用的路径，输出必须使用新目录。前两行选择完成后即可将索引传给地形程序。

```bash
a=campuses/xianlin/approaches
d=$(mktemp -d build/xl-entry-XXXXXX)
.venv/bin/python -I "$a/selection.py" "$vectors" "$d/groups.json" "$d/approaches.json"
# 地形目录中需要 field.npy 与 pads.json
.venv/bin/python -I "$a/stage.py" "$vectors" "$d/approaches.json" "$d/groups.json" "$ground" "$d/stage.json"
.venv-bpy/bin/python -I "$a/build.py" "$d/stage.json" "$d/approaches.blend"
.venv-bpy/bin/python -I "$a/check.py" "$d/approaches.blend" "$d/stage.json" "$d/check" 512 2
```

`check.py` 可去掉最后两个参数仅做几何检查，也可以在其后指定机位列表。镜头仅用临时天光和单一平面，地下通道审片时隐去临时平面。总装仍需复核城市地面与井口衔接。

## 证据及误差

- [设计院工程 85](http://www.adinju.com/projectpost.php?id=85) 记录 2009 年竣工、建筑面积 53,093 m²。结合[校方 VR](https://vr.nju.edu.cn/) 的 xl-1 左、xl-3-08 前及两侧、xl-3-09 后视，保留 5 层两条主翼、白色上悬外廊、深色双层柱廊、凹阳台、浅红窗裙、窗机与露台。8 个面直接推 5 层会高估面积。依据照片的露台高度，将 w608727879–881 改为一层屋面候选，其余高层轮廓保留。按楼板外包络估算的上限从首轮架空后约 67,863 降到 58,546 m²，仍高约 10.3%。未扣双层门厅、悬挑、退台与开敞连廊，局部对应关系需竣工图确认。道路 w448870005、w479395146、w608727875、w690292109 与首两层闭合体的平面交集为空。
- [2021 年站房航照](https://commons.wikimedia.org/wiki/File:南大仙林校区站站房20211219_02.jpg) 以及 2025 年[站台](https://commons.wikimedia.org/wiki/File:Full_Platform_of_NJU_Xianlin_Campus_Sta._of_Nanjing_Metro_Line_2_20250823.jpg)、[外立面](https://commons.wikimedia.org/wiki/File:Facade_of_NJU_Xianlin_Campus_Sta._of_Nanjing_Metro_Line_2_20250823.jpg)、[站厅](https://commons.wikimedia.org/wiki/File:Concourse_of_NJU_Xianlin_Campus_Sta._of_Nanjing_Metro_Line_2_20250823.jpg) 可核实弧形雨篷、采光带、V 形分叉、岛式站台、站房东段玻璃幕墙与北侧露天梯口。五个 OSM 点的坐标与版本见 `stage.NODES`，源自 [OSM map API](https://api.openstreetmap.org/api/0.6/map?bbox=118.9401,32.1060,118.9660,32.1330) 的 2026-12-27 外围摘录。1、2 口的东西位置由 n8040237016、n8040237017 投影到立面。东侧另两处暂以镜像试位，[车站条目](https://zh.wikipedia.org/wiki/南大仙林校区站) 的侧栏和正文出口数不一致，未找到认证坐标。
- 以 n9164739489 为站点，局部轴向按轨道和站体取 10°。n8040237018、n8040237019 的横坐标为 −8.03 与 +7.98 m，站台两轨道中线间隔取 16 m。站外以双线 OSM 中线三次插值、在 62–122 m 区间过渡，普通区间最小线间距取 4.30 m。钢轨内侧距 1.435 m。此版沿线中点累计约 1,908.21 m，距站心纵向 132 m 以外对各自底图横向 RMS 约 1.04 m，全线最大偏移 4.00 m。按给定地面进行高架竖曲线试排，纵坡峰值约 1.22%，轨面至地面最小约 8.00 m。72 根独立支柱按中线布置，对地面主路与下穿通道作平面避让，常规站外最大采样跨距约 30.03 m。桥梁尺寸、接触线、排架、道床及站台高度均为视觉重建假设，不用于行车或土木工程。
- 四个过街口按 OSM 台阶顺向或逆向抵达地下分支，净走面约 4.4 m。29、34、29、33 级包含各一段休息平台。北廊、南廊高程估计为 −9.52、−7.58 m，最小中心覆土约 1.19 m。独立重开 Blender 后，四梯双侧、两条横廊和主通道的 805 个采样位置做上下射线，最小净高约 3.00 m，最大落脚高差 0.060 m。这只检查本包几何连续性。扶手、灯箱、导向和隐蔽段剖面为示意。
- 最终包 1,440 个对象、62 个独立网格、498,480 个独立三角面，实例展开 998,824 个三角面。检查独立几何的三角形面积、有限坐标和 UV0。审片后修订了站房的弧面分缝、天窗、站名牌及实验楼立面分区。

地图 © OpenStreetMap contributors，派生数据库依 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。地形沿用 Copernicus GLO-30-F 的修改成果，对外使用附 [测绘许可与声明](../survey/NOTICE.txt)。上列影像只作观察，未作为贴图或嵌入资产分发。
