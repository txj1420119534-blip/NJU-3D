# 林荫步道上的步行人物

用 6 套原创背景人物、12 条行进路线和 24 fps 的刚体动画标注街景尺度。服饰、身高、时间和人物关系均为虚构。人物适合街景中远景，近景还需面部、布料等细节。

[步道与停车湾](../avenue/README.md)先生成地表和车行轨迹。`lanes.py` 从砖面中心和横向偏移生成路径，以 0.125 m 或更密的位置采样高度，复核行走带留白。`gait.py` 用弧长锁定支撑脚并求解膝肘双连杆，`blocking.py` 先验行人相距和车身包围盒，再输出每帧的米制位置、四元数和缩放。早期 12 fps 插值在落脚处超出 12 mm 容许值，已改为按 24 fps 生成。

按[全校构建](../build.sh)产生两层清退绿化、周边石墩和最终动画。用渲染器的实际三角形核对鞋底和头顶的空间。这里的 `CACHE` 指 `film/export.py` 的输出，`LAYERS` 指 `film/maps.py` 输出，`BIN` 是 `film/compiler.sh` 的输出目录。

```bash
d="$WORK/landscape"
.venv/bin/python -I campuses/xianlin/people/support.py \
    "$CACHE" "$LAYERS" "$BIN/survey" "$d/walk/people.npz" \
    "$d/lanes.json" "$WORK/support.json" --strict
```

第一版中部分草和灌木穿出砖路，西侧石墩也落在行人让行带内。修订后每条线路以中心及左右 0.14、0.32 m 五列射线抽查。每个活动帧在每双鞋底的后跟、中部和趾部向下投射，报告中的支撑高度取这六处中的最小值。阈值 20 mm。动态人与人、人与车的净空另用 `blocking.json` 的近似包围体核查。射线检查只覆盖这条动画和场景的实物网格，无障碍通行与交通情况需另行测量。
