# 八至十一舍北侧与山路

## P34 A　保持原投影的局部取景

分支 `dev/pukou/campus-01` 从 `8888d62` 接续。仍用 [P32 分区](gables.md) 及 [P33 坐标](upper.md)，北侧分区在 4 m 地形上有七至十一舍、力行馆、原八食堂、站房及部分道路和树木。仅比较 [校方全景](https://vr.nju.edu.cn/static/krpano/pukou.xml) 相应时期的可见形态。楼面与低坡的高程、隐藏面和绿化都是待核估值。本轮没有竣工尺寸、现场通行或引擎测试。未经许可不再分发参考照片，模型图的底图来源见 [NOTICE](../survey/NOTICE.txt)。

[局部取景](../film/detail.py)与 [渲染器](../film/film.cpp)只对浦口生效。`--window` 依次指定整幅宽、高、左上角横纵像素。输出宽高仍用原参数。保持原机位、滚角、主点、视场和子像素采样，避免对每一块局部重新拟合相机。先跑 `bash tools/storage.sh --list`，在仓库根设置 `p=campuses/pukou`、`py=.venv/bin/python`、`r=$(mktemp -d build/pukou/run-XXXXXX)`。下例假定已按 [上轮步骤](upper.md) 在新目录得到分区的 `m/scene.pk4`，变量 `m` 指向该目录。

```bash
bash "$p/film/compiler.sh" "$r/cpu"
cpu="$r/cpu/pukou-film"
"$py" -I "$p/film/section.py" "$m/scene.pk4" "$r/palms" palms --compact
"$py" -I "$p/film/window_check.py" "$cpu" "$m/scene.pk4" "$r/palms/rig.pkv" "$r/byte.json"
"$py" -I "$p/film/detail.py" "$cpu" "$m/scene.pk4" "$r/detail" \
    ninth west south eighth eleventh bank below row --samples 2 --threads 3
bash tools/storage.sh --list
```

- 实测用 `build/pukou/run-P34-ties`，复用 P16 的固定校验值 Embree 头文件包，未安装系统依赖。另以 `--old` 对比 P18 留存的同机渲染器，透视三种采样和柱面一种。共 656,330 个整图像素与旧程序相同，四个局部的 133,631 个像素与整图对应范围逐字节相同。六个越界输入均拒绝。结果见 `byte.json`。按原版和新版独立运行同一试件，CPU 二进制分别以 d6d596c7、e7e82f2f 开头（SHA-256）。
- 目视 `base8.jpg`，另以原尺寸看 `base/ninth.jpg` 和 `base/eighth.jpg`。对应全景 3-01 左、3-05 左、3-13 正、3 背、3-11 背、3-01 右、3 下、3-05 左远景。两张 3-05 共用机位。局部列表及像素指纹在 `base/views.json`，相机 `base/rig.pkv` SHA-256 为 `a52fa21cd40c646121c7f6b71b2217b1e9ca4c99c1edb8ff6a7cb5f3db1a1e99`。
- 基准图中九、十舍之间地面下陷，八舍三个门区落在不同高程，十一舍后裸坡缺棚，环道东侧可见上山突坡。未载入的运动场和其余街景只在整校复查。下一步从白色棚柱、挡墙、冠下小路与四个宿舍的门洞恢复通路，再以相同窗口对照。构建区 4,847 至 4,850 MiB，余 4,985 MiB。本轮目录约 3.5 MiB，仅 Cloud。本机另保留 23 个早期分区文件 76,223,099 B，同卷移动前后 inode 和哈希一致。

## P34 B　沿九舍上坡，经西山路、十舍回到力行馆

承接 `c7b0723`。以 [3-05 左图](../survey/terrace_fit.py) G 的 7 对路缘读数为依据。固定 P33 相机，暂以减速带附近高程 5.3 m、东口 4.2 m 和西段 6.1 m 估算。内段 6 次折线接近图中轻微转弯。统一路宽 2.546 m，端部向力行馆放宽。取导出网格的外轮廓投影与各横排相交，4 m 地形的 14 个水平偏差 RMS 2.51 px，最远 4.81 px。相对于 G 的实际像素，这组读数参与设计。十舍的树遮更重，只能估北侧有路，暂定宽 2.595 m。西端衔接西山路和中段连廊均待核，不以这个局部符合度推断全校地面定位。

- [道路数据](../survey/terraces.py)给出相对楼檐与地面的位置。九、十舍各有两翼、每翼两门。每门目前按两级踏步接到北廊，门外止步。深色双扇、门卡、小灯、扶边由一至七舍的组件生成。两处坡脚地形过高使原设计不可行，按真实三角形梯度约束调整。每舍的路、两条连接坡及平台共用三角网，西边用西山路高程，东边接已解的力行馆西路网格。西山路只在两路口截短缘石。
- 在同一新目录跑过 `campus.py --layout north`、`check.py`、`route.py`、`walks.py` 和 `film/export.py` 后使用下列命令。编译步骤同 A，`cpu` 为已构建的 `pukou-film`。报告均由重读实际网格得到，交互高度采用相同的单精度三角面，台阶另作眼高平滑。

```bash
bash tools/storage.sh --list
"$py" -I "$p/survey/terrace_check.py" "$m" "$r/links.json" "$r/terraces.json"
"$py" -I "$p/film/stride.py" "$cpu" "$m" "$r/links.json" "$r/links-stride.json"
"$py" -I "$p/film/stride.py" "$cpu" "$m" "$r/walks.json" "$r/stride.json"
bash tools/storage.sh --list
```

- 本机 4 m 的 `build/pukou/run-P34-west-b`，8 m 的 `run-P34-west-8b`。两版各核 8 门 16 级、38,512 个踏面点，最小净高 2.825 m，单级合计范围 0.1736 至 0.1824 m。4 处路口逐段比对裁切轮廓，再沿每段两侧各退 0.2 mm 采样。初查直接对标名义宽度，西端圆角缩短 3.2 mm。改为核实际轮廓，差限 0.1 mm。最大衔接高差分别为 0.0531 和 0.0296 mm。这只衡量数值拼接。局部坡度可到 15.31%，不可据此判断无障碍条件。
- 8 条走到门前的测试各版合计 4,202 个人体位置。正式分区 15 条路线，每版 23,853 个位置。均检查中间与左右足底、头顶及身体半径，未报穿插。4 m 版 `slope16.jpg` 先看 4 段各 4 张，上坡终点面对空地、下坡终点对着白墙。改为沿道路转头，再增 186.71 m 的 `RidgeLoop` 闭环。目视 `circuit.jpg` 15 张和同机位 `west3.jpg` 的三景。二版路径见 `walks2.json`、`stride2.json`。左右灌木、南侧墙、红色小设施和棚顶仍明显缺失。下一步补齐后复测遮挡与通路。
- 构建区 4,850 至 4,867 MiB，余 4,963 MiB。分区留档约 18 MiB，完整日志和图仅本 Cloud。无新依赖。
