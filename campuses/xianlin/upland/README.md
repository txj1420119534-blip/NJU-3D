# 仙林 01 · 西门及北麓

保留 12 个原始 OSM 足迹，每栋一个世界 XY 集合。局部 Z=0 对应各自首层室外平台，楼群高程由总装提供。相邻南北两排不共用单一水平面。

在仓库根目录以全校测绘输出 `vectors` 重建。脚本复用 `landmarks` 的真实开窗、网格、材料、临时审片环境，以及 `approaches/check.py` 的几何检查。

```bash
a=campuses/xianlin/upland
d=$(mktemp -d build/xl-upland-XXXXXX)
.venv/bin/python -I "$a/selection.py" "$vectors" "$d/groups.json" "$d/upland.json"
.venv-bpy/bin/python -I "$a/build.py" "$d/groups.json" "$d/upland.blend"
.venv-bpy/bin/python -I "$a/inspection.py" "$d/upland.blend" "$d/groups.json" "$d/upland.json" "$d/check" 490 2
```

移除最后两个参数即可只检查几何。审片图使用临时水平地坪，不作为地形配准证据。重开二次修订库后共 57 对象、17 个不同网格、355,302 独立三角面，展开 365,062 面。8 处内院按各自环的顶点均值向下投射，均保持贯通。此项仅检验内孔采样点。首轮发现端部窗室相交，修订了窗后退距、医院入口、监控中心挑篷、三叉形院楼采光顶衔接。

## 身份及建模可信度

- [校医院设计资料](http://www.adinju.com/projectpost.php?id=209) 对应 r8455051。双层、细白面砖、竖向遮阳、南门长篷参考设计效果图。内孔和四侧通道端点由地图控制，图示水池未找到实地近照，暂不采用。两层楼板外包络约 4,386 m²，设计院记录 3,885 m²，高约 13%。退台、入口深度、雨篷投影及计容口径未核。
- [监控中心及运输中心](http://www.adinju.com/projectpost.php?id=210) 识别 r6990640 的深色立面、上悬窗组、尖挑屋面及红色标示。两层外包络约 1,500 m²。院方项目面积 1,697 m²，范围可能还含配套用房，未按面积缩放。
- [校方全景](https://vr.nju.edu.cn/) 的 xl-7-04 左视与 xl-7-16 左视显示山坳白色三叉形在建楼，东面横窗、局部悬挑、方形开口和折板采光顶作为 w1107314692 的外观候选。地图用途为国际关系学院，[学院简介](https://sis.nju.edu.cn/xyjj/list.htm) 记载 2021 年组建。[2009 年国际学院](http://www.adinju.com/projectpost.php?id=84) 的建筑及位置不同，未混用。层数、屋面折板数量、开口细节和现状用途仍待竣工图或现场照片确认。
- [校方导览图](https://zcc.nju.edu.cn/dzdt/xlxqdt/index.html) 在天文楼西侧、25 幢以北标注量子材料微结构研究中心。w448907848 约 32.2 × 30.8 m，按 OSM 单层和独立机电屋面估计。校内全景受林木及宿舍遮挡，未核实外墙。设计院[高分辨电子显微镜实验室](http://www.adinju.com/projectpost.php?id=82) 位于鼓楼金银街，不可套用。
- 北部 r14736889、r14736890 合计 5 处院落。校图与[基建处](https://jjc.nju.edu.cn/e1/ab/c18142a844203/page.htm) 可核实大数据与人工智能科研楼、先进技术楼项目，匿名关系面仍待逐栋匹配。两处试取 5 层，按院落设置机电与深色端墙。花房、25 幢旁附楼、实验动物影像中心及沿山三处细长建筑以足迹为主，蓝灰轻屋面参考全景施工期同区影像，外墙材料及开窗均为低置信试作。

原图只限本地观察，没有导入模型。地图 © OpenStreetMap contributors，派生数据库遵循 ODbL 1.0，发布时附[地理资料声明](../survey/NOTICE.txt)。
