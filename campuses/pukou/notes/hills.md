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
