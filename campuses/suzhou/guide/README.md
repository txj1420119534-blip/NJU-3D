# 苏州 01 · 从校图编号走到另一处

[站位表](../notes/starts.md)的 59 个取景起点是原始参照。带路另存一份可双向行走的折线网，单位米，X 东、Y 北、Z 上。所有点都来自整校地面或楼面。编号 14 的相机在中庭凸起的草坪上。其北侧边缘在返回时超过模型可迈上的高度，故为带路另选北侧铺地 `(-403.5141, -609.1648, 0.046)`，与原站位平距 9.05 m。原编号定位、At14 和地图标点均保留。

## 数据约定

- `pathways.json` 是可编辑的发布数据。先核对 `model` 和 `scene`，分别为 `mesh.bin` 与 `campus.json` 的 SHA-256。`stops` 存站位的视点，含 1.63 m 眼高。`edges` 中的 `a`、`b` 依次是小号和大号，`via` 存两者之间的视点折线。可以在程序外改动或另增一条，所有改动都应重新实走。
- [网页带路](../web/path.js)用 Dijkstra 求已入网连线中水平距离最短的一串。两站共用部分的折线只存一次。角点高度用于检查楼层。每一步都由沙盘的 [Surface.move](../web/walk.js) 在原几何上算出新高度。仅出发时吸附一次。转入下一段时不重放相机，不清缓存。全程可能经过台阶、草地和山坡。不能据此认定实际场地开放、无障碍、坡度达标或适于通行。
- 测试覆盖地面、桥面、架空通道、院内抬高铺地与山路。额外的[无台阶和乘梯检查](../notes/walk-final.md)使用不同的半径、支承面和门禁条件。路径和地面均为本模型推定，校图与测量尺度的不确定性见[资料索引](../survey/README.md)。地图数据与转载边界见[声明](../survey/NOTICE.txt)。

## 发布网复核

在仓库根目录使用项目 Python、Node、C++17、OpenMP 和 Embree 4。第三个参数 `$inc` 为含 `embree4/rtcore.h` 的目录，默认 `/usr/include`。输出到新的交付子目录，脚本拒绝沿用已有目录。重复运行前检查空间。中间采样和渲染缓存只留在构建区。

```bash
z=campuses/suzhou
p=.venv/bin/python
bash tools/storage.sh --list
bash "$z/guide/run.sh" "$r/site" "$r/guide" "$inc"
bash tools/storage.sh --list
```

1. `verify.js` 先核查 59 × 58 对不同起终点均有路线，再以普通步行方式逐条正反行走。相邻水平采样不超过 104 mm。保存真实接触面、抬落差、按不大于 1 m 间隔内插的地面标高剖线。剖线单位毫米，用于图册读数。
2. `clearance.cpp` 复用影片的整校 Embree 实例与材料表。在脚上 0.35、0.68、1.02、1.37、1.63 m 各取 12 个水平朝向，另从眼点向上、下各取一次，覆盖网页有意略去的小灌木、车轮和人形等装饰。筛查限值为侧向 180 mm、眼上 84 mm、向下 1.39–1.91 m。超出即回到原坐标核对，另择走线。阳性和阴性都受离散方向、步距和简化几何制约，检测不能保证两条射线间没有细小突出物。
3. `journeys.js` 每次从头走完一个起终点组合。每到一处编号检查误差，途中所有步的浮点数位置逐一对照送往上步渲染器的序列。按出发站位分别落盘。中断后可用 `network.py journeys` 逐个给出未完成的起点编号，已有文件拒绝覆盖。
4. `proof.py` 以 Floyd–Warshall 独立求全站最短距离，核对各行程的路径长度、步数和站序。它还对两方向的每份步点、首末标高、实际射线起点、净距、每步抬落差不超过 229 mm、站位误差小于 1 mm 逐项检查。`final-guide.json` 含全部行程、逐段剖线和检测摘要。上述误差仅衡量模型内落点一致性。

## 修改走线

`requests.json` 记录首批 84 条候选，`trails.py` 从山路的实际中线、亭前平台与坡面连接段展开命名控制线。`crossings.json` 是优先绕开花池和平台的替代方案，`additions.json` 补充更短的跨区路线和北侧林道。下列命令展示如何创建并核对首批候选。也可只给一组待修的路段。`--base` 可以在保留已有连线的情况下添加新路段。

```bash
n="$r/guide"
"$p" -I "$z/guide/trails.py" "$r/site" "$n/queries.json" --expand "$z/guide/requests.json"
"$p" -I "$z/guide/network.py" solve "$n/contacts.bin" "$n/queries.json" "$n/solved"
"$p" -I "$z/guide/connect.py" "$r/site" "$n/test" "$n/solved"
```

整数端点为站号。搜索请求里的数组 `[x,y,z]` 表示地面，解算后的折线和单独指定的修补折线为视点高度。搜索器用局部缓存与带偏好的 A* 搜路，在原几何上缩短折线，可能找不到已有的通路。每次修补使用新的目录，保留原失败样本。可用 `refine.py` 读取 `verify.csv`、`verify.json`、`pathways.json`，生成需要绕行的 `edits.json`。再运行 `network.py repair` 搜局部绕行。改变网格或地面后，应以新场景重做候选和所有验收。

```bash
prev="$n/test"
export NJU_SUZHOU_SAMPLES="$prev/verify.txt"
"$p" -I "$z/guide/network.py" verify "$n/contacts.bin" "$prev/pathways.json" "$prev/verify.json"
"$n/height" "$r/site/mesh.bin" "$n/layout.txt" <"$prev/verify.txt" >"$prev/verify.csv"
"$p" -I "$z/guide/refine.py" "$r/site" "$prev" "$n/detour"
"$p" -I "$z/guide/network.py" repair "$n/contacts.bin" "$n/detour/edits.json" "$n/detour"
bash "$z/guide/run.sh" "$r/site" "$r/check-detour" "$inc" "$n/detour/pathways.json"
```

## 本轮定稿经过

2026-12-30 UTC。首组 84 条的搜索请求重新从山路和全部手编控制点展开、求解、装配，得到相同的 SHA-256 `15b34fdab7457647685ddaa96f8dbc9727cbf3ada28385fb1fa3a6c7df472879`。早期仅靠网页的普通碰撞通过，细查时仍擦过街具与草木。第 6 版在 03 教学楼去 38 十八食堂的途中靠近绿篱，首个超限坐标约为 `(-540.914, -178.318, 1.646)`，侧距 174.69 mm。该版保留作失败样本，现有检查确实能拦下。

- 首轮修补以 `--replace` 接入 `crossings.json` 的 14 处方案，再逐轮回放、量净距、补局部绕行，得到第 7 版。
- 以 `--base` 承接这 84 条，接入 `additions.json` 的 18 条，得到第 8 版。08 至 04 原经 56、34、03，全长 1235.4 m。现在从 56 直接接到 04，全长 926.5 m。34 至 09 改沿北侧林道，从 1088.0 m 减至 711.0 m。
- 最后一轮以 `--history` 保留第 7 版的绕行约束，以 `--changes` 传入 `{"3_38":{"maxStep":0.13},"9_26":{"maxStep":0.2}}`，防止绿篱边缘低矮收口被当成人行道。第 9 版 [pathways.json](pathways.json) SHA-256 为 `4cc0f32bd5893f8d7fa686d9c82e2cf108144a0213a51300d3c931ee2f85af22`。
- 定稿单向合计 21,976.26 m。先逐条双向复核，204 条方向均走通，合计 425,798 步、26,399,476 次射线检查。侧距最小 0.18243 m，向上最小 0.10187 m，向下 1.451 至 1.806 m，最大单步高差 0.22546 m。此处统计的是各段。完整行程须按上面的第 3、4 步另验。

## 人物与两步之间的空隙

2026-12-30 UTC，另验 559 个站姿与坐姿人物。身侧的 12 个方向乘五个高度可能漏掉夹在两个方向之间的脚尖。[连续线段检查](figures_check.py)读取每个姿态的完整三维顶点，按实例旋转、缩放、平移，求各自在 XY 上的凸包。步段从眼高向下 1.63 米、向上 84 mm 的范围与人物高度相交时，检查整段中心线到这个包络的最短距离。凸包会填充手臂等部位之间的空隙，结果偏保守。路网每个方向均补回从起点到第一步的线段。

```bash
"$p" -I "$z/guide/figures_check.py" "$r/site" "$r/guide" "$r/final-figures.json"
```

204 个方向、425,798 段，45 个姿态离路线不足一米。最小水平距离 0.200847 m，出现在 15 → 04 第 52 步，满足普通步行的 0.18 m 半径。见[逐人结果与模型摘要](../evidence/street-figures.json)。这里只判断路线与人物的相对位置，不能推出所有人和其他模型都没有穿插。沙盘中自由漫步仍将人物视作陈设，绕开人物的约束用在设计好的带路行程。
