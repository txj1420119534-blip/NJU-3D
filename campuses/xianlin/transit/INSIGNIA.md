# 南大仙林校区站与 2 号线近景

`moving.py --film` 使用可透视的车窗、车门、驾驶室、车顶空调与受电弓、客室座椅、吊环、扶手和独立转向架，在站台八副原有吊架上补双面牌。省略 `--film` 继续走 `transit.build` 的背景版。两种路径都保留原 6A 两列编组的 36 个运动节点，门、车轮自转和折棚没有单独的动画通道。

## 重建与检查

从仓库根目录运行。依赖项目 GIS 虚拟环境、`fonts-noto-cjk` 和 approaches 已生成的 `stage.json`。默认使用本地思源黑体系列 Noto Sans CJK 重新排字，无车徽、班号或固定终点。新目录接收输出。

```sh
x=campuses/xianlin/transit
p=.venv/bin/python
stage=private/xianlin/01/approaches/stage.json
d=$(mktemp -d private/xianlin/line2-XXXXXX)
"$p" -I "$x/moving.py" "$stage" "$d/base"
"$p" -I "$x/moving.py" "$stage" "$d/detail" --film
"$p" -I "$x/check_insignia.py" verify "$stage" "$d/detail" --baseline "$d/base" --report "$d/report.json"
```

总装使用同一组目录下的 `models` 和 `rail.npz`。模型内 `EMU_station_signs` 是静态实体，`EMU_end`、`EMU_power`、`EMU_car`、`EMU_bogie` 是运动用原型，平台端延伸继续用原 `metro_cap`。不要同时加载两套。独立调用 `transit.insignia.metro(m, kind, trucks=False, marks=None)` 时另加 `bogie(m, 0.)` 做转向架原型。`station(stage, marks=None)` 接受完整 stage 或其 rail 成员，返回世界坐标下的 Mesh。

若有合法的内部研究用途，可从下表 N509FZ 原图获取侧面标记，以授权范围为限。照片、矫正后的轮廓、含车徽的库与渲染留在私有目录。车徽还涉及标识使用权。公开分发组装件时省略 `--marks` 重建。脚本不下载文件，对输入原图做 SHA-256 校验。

```sh
src=private/xianlin/01/line2/refs/stock37.jpg
"$p" -I "$x/check_insignia.py" trace "$src" "$d/marks"
"$p" -I "$x/moving.py" "$stage" "$d/study" --film --marks "$d/marks"
"$p" -I "$x/check_insignia.py" verify "$stage" "$d/study" --private --baseline "$d/base"
```

## 实景与尺度

| 实拍依据 | 采用内容 |
|---|---|
| [2025-08-23 南大仙林校区站，4084470 0.smil，CC BY 4.0](https://commons.wikimedia.org/wiki/File:Full_Platform_of_NJU_Xianlin_Campus_Sta._of_Nanjing_Metro_Line_2_20250823.jpg) | 南侧往经天路，站名下排原文 NJU XIANLIN CAMPUS，浅色底、红压条、方向与下一站分栏。 |
| [2017-03-25 站名牌，Leiem，CC BY-SA 4.0](https://commons.wikimedia.org/wiki/File:NJU_Xianlin_Campus_Station_2.jpg) | 西向旧牌写油坊桥。结合[车站相邻站记录](https://zh.wikipedia.org/wiki/南大仙林校区站)，本版改排鱼嘴方向、下一站羊山公园。西向新牌英文字距待现场近照复核。 |
| [2010-05-28 到站车头](https://commons.wikimedia.org/wiki/File:Nanjing_Metro_Line_2_Train_Arriving.jpg)与[开门](https://commons.wikimedia.org/wiki/File:Nanjing_Metro_platform_gate_opening.jpg)，afj4ever @ Lilybbs，CC BY-SA 3.0 | 早期门窗、层次与站台屏蔽门关系。车门与站台门逐扇重合尚无停车实测依据。 |
| [2023-08-26 仙林中心站 071072，A Chinese ID，CC BY-SA 4.0](https://commons.wikimedia.org/wiki/File:Type_2_%22Red_Fish_II%22_Train_071072_of_Line_2_approaching_Xianlin_Center_Station,_Aug_26_2023.jpg) | 正面白中门、梯形红色灯座、双层前灯、雨刷、白裙和车钩。仙林中心是同线另一站。 |
| [2024-06-13 油坊桥 111-112，N509FZ，CC BY-SA 4.0](https://commons.wikimedia.org/wiki/File:NJ02_111-112_leaving_Youfangqiao_%2820240613080801%29.jpg) | 侧向红白漆带、连续黑窗、内嵌双扇门、司机门、小窗和转向架。附加研究模式从车体近照局部矫正、分色并三角化车徽。 |

采用轨面局部 Z=0、轨距 1.435 m、客室地坪 1.110 m、受电弓上缘 5.120 m、车距 22.80 m、枢轴 ±7.916 m、车轮相对架中心 ±1.176 m。近景模型每侧五对客门。驾驶端车身最宽约 3.057 m，包含门把手。玻璃、车漆与内装用可编辑材质组合。外形按不同时期实照约束，配色、灯组、设备布置和内装均为估计，尚无厂家断面与涂装色号。

## 实测边界

- 对两种精细模式均比较了 105 秒、24 fps、含尾点的 2,521 个键。与原版动画中的 names、templates、frames、pose 数组完全一致。插值位置最大偏差北线 0.043 mm、南线 0.034 mm，属于重建场景内的计算精度。
- 首版车头仪表台曾穿过红色灯座，已缩回。弯道复检发现早期刚性折棚在两车中心连线方向的投影最多重叠 151.46 mm。修形后逐帧以实际顶点凸包计算 25,210 对相邻车投影，最小正间隙 10.003 mm。此检核覆盖车间相邻部件，未检查所有站台、外部结构或帧间连续碰撞。
- 公开版三种车体分别为端车 24,386、中间车 25,758、受电车 26,570 个三角形。转向架每架 4,720 个，双面站牌合计 18,216 个。检查脚本还核对轮轨接点、悬牌净高与两面覆板、浮点退化和私有标记模式。
- 小样应复查迎面驾驶室、侧面反射、低位转向架、车窗视线与岛式站台双向字牌。站内照度会随天空、采样及曝光变化。低分辨率画面只适合核对分栏布局，英文小字应另拍近景复核。
