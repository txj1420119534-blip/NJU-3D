# 普通步行 · 树冠下与石墙边

**2026-12-31 UTC。** 用[整校 N8](../REBUILD.md) 的放置网格和浏览器落脚点重新核对 59 站。仅调整 102 条连线中 24 条的中间点，保留每站坐标和原有双向连接。改线后须用[新数据](ordinary.json)复建，早先的网页没有自动换线。[无台阶试走](level.md)另用靠近地面的净空与坡度条件。

## 步点之间

旧版每一步有 62 条射线。08 到 44 第 3,127 步，叶片三角形伸到两次采样之间。新增[连续检查](walking_strip.cpp)，按前后两只脚中较低的一只向上 316 mm，至较高眼位上方 84 mm。眼高 1.63 m。将每个三角形在这个高度区间内截取，投到水平面，量整个步段与投影最近处的距离。网格含树叶、人物、台阶和装饰。半米以外统一记 0.5 m。程序逐向取最近面，用另一套边与平面交点及 GEOS 凸包重算距离。本次有 184 个方向在量程内。

|检查|旧线|首选曲线|复走后定线|
|---|---:|---:|---:|
|有向连线|204|204|204|
|实走步段|426,180|426,306|426,306|
|小于 0.18 m 的步段|66|10|0|
|涉及方向|24|2|0|
|最小距离，m|0|0.11932|0.18516|

- [局部搜索](recenter.py)从 0.185 m 起筛出 30 处，含已过 0.18 m 但贴边的地方。对 3,194 条候选曲线先用旧线高程估计，留 1,657 条。[浏览器落脚](recenter_select.js)逐处双向试走，取前五个落脚可行的方案。初选仍在 08 至 44 两向碰到枝叶净距问题。该处改用第 5 个，即从 0 数起的索引 4，曲线 16，最大局部侧移 0.50 m。其余保留首选。每次都重新落脚，再做全线检查。
- 08 到 44 往返各 3,473 步，单向 358.605 m，整条最窄处换成灯具，距中心线约 0.19315 m。03 到 25 西区石墙从 0.18239 m 增至 0.22724 m。全网最窄在 26 到 38 第 347 步的岸边。独立核对 559 个人物全身凸包，最近约 0.20085 m。
- 新线 26,430,972 条点位射线，侧向最小 0.18545 m，向上最小 0.28928 m。两种距离的测法不同。最高一步约 0.22546 m。半径 0.18 m 用于模拟普通行走，容许跨踏步。不能用这些数值推断实地安全、轮椅通行或无障碍合规。
- 此阶段的直接复走覆盖 204 个方向。组合回放、同方位渲染和改版网页须分别验证。此前已看西区路缘实景与高程图、两侧平台前后对照和普通站位图。叶下与墙边的几何结果基于校准模型，未现场测量或在商业引擎中测试。复走文件约 56 MiB，每版连续检查约 1.6 MiB，原始记录留在 Cloud。

## 复建定线

仓库根目录执行。先按[无台阶试走的第一段复建命令](level.md#复建)生成同版 `s` 及 `q/links`，含 `direct1`、`contacts.bin` 和 `layout.txt`。下例 `q` 位于本次新建的 `build/suzhou/` 子目录，已有输出请改用空目录。依赖 Python、Shapely、Node、G++ 与 Embree 4。若开发头文件未安装到默认位置，令 `include` 指向本地存在 `embree4/rtcore.h` 的目录。

```bash
set -euo pipefail
set -C
z=campuses/suzhou
p=.venv/bin/python
g="$z/guide"
d="$q/links"
m="$q/clear2"
mkdir "$m"
g++ -std=c++17 -O2 -Wall -Wextra -fno-math-errno -march=native -fopenmp -I"${include:-/usr/include}" "$g/clearance.cpp" -l:libembree4.so.4 -o "$m/height"
if test ! -e "$d/direct1/verify.csv"; then
  "$m/height" "$s/mesh.bin" "$d/layout.txt" < "$d/direct1/verify.txt" > "$d/direct1/verify.csv"
fi
g++ -std=c++17 -O3 -Wall -Wextra "$g/walking_strip.cpp" -o "$q/walking"
"$p" -I "$g/ordinary.py" restore "$d/direct1/pathways.json" "$m/pathways.json"
"$p" -I "$g/ordinary_test.py" "$d/direct1" "$g/ordinary.json" "$q/walking"
NJU_SUZHOU_SAMPLES="$m/verify.txt" "$p" -I "$g/network.py" verify "$d/contacts.bin" "$m/pathways.json" "$m/verify.json"
"$m/height" "$s/mesh.bin" "$d/layout.txt" < "$m/verify.txt" > "$m/verify.csv"
"$p" -I "$g/walking_scan.py" "$s" "$d/direct1" "$q/walking" "$q/walking1" source
"$p" -I "$g/walking_scan.py" "$s" "$m" "$q/walking" "$q/walking3" accepted
"$p" -I "$g/network.py" journeys "$d/contacts.bin" "$m" "$m/journeys"
"$p" -I "$g/proof.py" "$s" "$m" --target "$m/final-guide.json" --summary "$m/summary.json"
```

定线 SHA-256 为 `6dac4c442829e24492cca633a4e3662934d3697be0b799bd88768ad27add9333`。以仓库小文件恢复后与实际运行数据逐字节相同。测试还拒绝了 30 份损坏的改线数据和 6 组错误步序或超限轨迹。

## 重新寻路与成对渲染

```bash
"$p" -I "$g/recenter.py" "$s" "$d" "$q/walking" "$q/walking1/segments.gz" "$q/nudge1"
"$p" -I -c 'from pathlib import Path; import sys; sys.path.insert(0,sys.argv[1]); from network import call; call(Path(sys.argv[2]),"recenter_select",sys.argv[3:])' "$g" "$d/contacts.bin" "$q/nudge1/alternatives.json" "$q/nudge1/local1.json"
"$p" -I "$g/recenter_routes.py" "$d" "$q/nudge1/alternatives.json" "$q/nudge1/local1.json" "$q/resolved" --choices '{"8_44_3127":4}'
cmp "$m/pathways.json" "$q/resolved/pathways.json"
"$p" -I "$g/walking_pairs.py" "$s" "$d/direct1" "$m" "$q/walking1" "$q/walking3" "$ray" "$q/comparison"
```

`ray` 指整校同版渲染器。首选反例省略 `--choices`，在新目录按相同流程生成 `verify` 的三个文件，再用 `walking_scan.py` 的 `interim` 模式检查。实际改线只改变走位，比较画面采用两边实走到达的眼位，匹配朝向和焦距。

接续[低枝的两组同机位对照和西区柱间改线](portico.md)，包括受影响的 24 条完整行程和复建命令。
