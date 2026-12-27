# 仙林宿舍街景与餐厅前场

这一层接在 `landmarks` 建筑库之外。移除 `ready` 输入即可还原原有立面。门牌、柱套、端墙与食堂东檐为可拆构件，保留下方的样楼。旧门厅和商铺仍是假定进深，不能据此核算消防净宽或室内通行。

## 复建与接入

从仓库根目录运行，前四个参数与 `campus/ground.py` 共用。以下为本轮私有工作目录的示例，输出请选择新目录。需要工程 GIS Python 和系统 `fonts-noto-cjk`。

```bash
e=private/xianlin/01
m=$e/metric
out=$e/residence-replay
.venv/bin/python -I campuses/xianlin/residence/build.py \
  "$m/initial/vectors.json" "$e/library/ready4/library.json" \
  "$m/groups05.json" "$m/grid18" "$e/work/surface17" "$out"
```

本轮 grid18 沿用 grid17 的地面。重新生成时应使用同一套场地控制和地表。`campus/groves.py` 调用 `clearance.exclude()`，旧树库须重建，尤其要让出学五学六的露天楼梯。总装把 `$out/ready` 加入模型输入，加载苗圃和 Transit 原型库，追加 `--views "$out/cameras.json"`。地面、路灯和原楼群各自只加载一次。构件已处于世界 XYZ，不再二次平移。

## 对应关系

以杜厦图书馆旧南门点 n1985941955 为原点，投影 EPSG:32650 减 (684449.827971, 3554970.995897) 米。建筑沿用所在组的地坪标高，铺装只投到可种植的三角面。表内为局部米制坐标，机器可读结果见 `residence.json`。

| 地点 | XY | 校方全景 / 相机前缀 Life_ |
|---|---|---|
| 宏育路诚园 02、03 幢 B 区 | −512.057, 19.800 与 −544.859, 4.977 | xl-4-02、xl-4-01 / B02、B03、Cheng、Corner03 |
| 学生第四至第六餐厅 | −437.349, −295.737 | xl-4-04、xl-4 / Fourth、Canteen、Atrium |
| 笃行路科创之星与 24 幢西院 | −739.429, 995.606 与 −686.799, 999.819 | xl-6-02 / Hub、Maker、North24 |
| 体育馆西南侧“闯” | −408.899, −218.605 | xl-4-03 / Chuang |

建筑和雕塑锚点来自 [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)（ODbL 1.0）。雕塑节点 n8129137087 为 2021-08-21 版位置，门框朝向、人物与基座是自建示意。全景机位经过画面特征对齐，24 幢视点为避开自动路灯向路缘移动。部分门洞、台阶和相邻楼高仍有可见偏差。

## 资料与年代

- [南大校园全景](https://vr.nju.edu.cn/) 的 [场景索引](https://vr.nju.edu.cn/static/krpano/demo.xml) 返回 2022-02-28 修改时间。所查相关瓦片返回 2021-11-21，仅用于识别资料版本，实际拍摄日未证实。
- [2025 年 10 月校图](https://zcc.nju.edu.cn/DFS//file/2025/10/31/20251031135649554qnxxha.jpg) 用于核对诚园、勇园、教育超市与餐厅分布。[校方报道](https://www.nju.edu.cn/info/3181/77661.htm) 佐证学生第四餐厅，[社区报道](https://www.nju.edu.cn/info/3341/486731.htm) 佐证诚园名称。沿街商铺和临时横幅按历史影像近似处理。
- 铭牌以 Noto 字体重新排字，保留“02 幢 B 区”“03 幢 B 区”“03 诚园”、餐厅楼层名和“南京大学科创之星 / 大学生众创空间 / NANJING UNIVERSITY MAKER SPACE”。不依赖实拍贴图，未收录照片、原书法字形或广告内容。

本轮 6 个近景方向手选 39 个门柱、阶缘、牌匾和雕塑特征点。按原全景立方体面宽归一，画面内拟合的平均偏差约 2.46%，最大约 7.81%（众创空间梯脚）。这是用来配准的同一批特征点，不能换算成测绘精度。场地与既有建筑轮廓匹配也不证明建筑自身比例准确。
