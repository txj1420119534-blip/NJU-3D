# 仙林一期 · 通勤与轨道交通

`build.py` 生成 14 个可复用原型，置入点位和实例朝向由总装决定。材料通过上级 `campus/surfaces.py` 解析，`paint_` 为有清漆的车漆，`glass` 系为有反射、透射和镀膜的玻璃。无品牌、牌照、肖像、标志贴图或外部字体。所有部件合并为单原型网格，轮胎和钢轮暂不独立转动。

```sh
s=campuses/xianlin/transit
mkdir -p private/xianlin
d=$(mktemp -d private/xianlin/transit-XXXXXX)
.venv/bin/python -I "$s/build.py" "$d/library" > "$d/dimensions.json"
.venv-bpy/bin/python -I "$s/review.py" "$d/library" "$d/review" 512 4 bike_3 ebike_1 car_1 shuttle_1 bus_1 metro_end metro_end_front metro_power
```

`build(dst)` 为每件原型写入不含 pickle 的 NPZ 与元数据 JSON，通过 `size_m` 返回含反光镜的长、宽、高。检查三角面积、共边数、边方向和轮底。试渲通过总装的 `studio.new_mesh` 重新读入并检查。地面和天空仅为查看轮廓及阴影的临时布置。

| 原型 | 用途 | 约占地，米 |
| --- | --- | --- |
| bike_1、bike_2、bike_3 | 城市车、带车篮低跨共享车黄与蓝 | 1.79 / 1.71 × 0.63 |
| ebike_1、ebike_2 | 带靠背或车篮的电动两轮车 | 1.60 / 1.41 × 0.76 |
| car_1、car_2、car_3 | 轿车、紧凑掀背、跨界车 | 4.82 / 4.19 / 4.92 × 2.15–2.30 |
| shuttle_1、bus_1 | 紫色小校巴、大型通勤客车 | 5.31 × 2.27 / 10.59 × 2.94 |
| metro_end、metro_power、metro_car | 头车、带受电弓中间车、无弓中间车 | 中心距 22.8，最大宽 3.07 |
| metro_cap | 对应六节编组的站台端部延伸 | 4.20 × 11.87 |

除站台外，+X 朝前，+Y 朝左，Z=0 为轮底。道路车辆原点在外廓平面中心。建议自行车间距 0.76 m、电单车 0.88 m、轿车 2.6 m 以上，注意人行空间。站台件在 `approaches` 站房坐标 u=±64.1 m、v=0 处各一件，负端转 180°，基点取轨顶，平台面高 1.11 m。沿正 u 的 6A 编组从后至前为头车反向、带弓、中间、中间、带弓反向、头车。各车 u=(序号−2.5)×22.8 m，序号从 0 开始，两线 v=±8 m。轮对中心间距 1.505 m，兼容内轨距 1.435 m 与 70 mm 轨头，滑板面在轨顶上方 5.12 m。按当前轨迹，站内最外轮对附近的横向偏差小于 0.047 m。转弯段需要按前后转向架中心单独放置车厢。

## 资料和精度

- [仙林校园巴士更新说明](https://zcc.nju.edu.cn/bmdt/20250910/i336869.html)附 2025 年 9 月的列队照片和东西线图。小校巴以封闭玻璃、紫色窗上沿与裙边、双圆灯和低矮车箱为依据，省去图案、文字与标识。大型通勤车和轿车为常见类型。
- [南京大学保卫处](https://bwc.nju.edu.cn/98/08/c64533a825352/page.htm)明确仙林校区电动自行车挂牌安排。[校方全景](https://vr.nju.edu.cn/)仙林 2-07 的自行车和[宿舍街实照](https://commons.wikimedia.org/wiki/File:南大仙林本科宿舍.jpg)用于判断停放类型。实景年份有差异，配色与数量不代表现状普查。
- 地铁参看[南京地铁 2 号线车辆资料](https://zh.wikipedia.org/wiki/南京地铁2号线)、[2021 红白车头](https://commons.wikimedia.org/wiki/File:20211130_南京地铁2号线_NJ02-02型列车.jpg)、[另一组车头](https://commons.wikimedia.org/wiki/File:Nanjing_Metro_Line2_Train%28No.019020%29-2.jpg)和[站台实景](https://commons.wikimedia.org/wiki/File:Full_Platform_of_NJU_Xianlin_Campus_Sta._of_Nanjing_Metro_Line_2_20250823.jpg)。车体为可复用外形研究，按总装的端部净空、接触线和屏蔽门约束调整，未获得制造图或停车标定值。站台延伸量与分门位置供合装试验。
