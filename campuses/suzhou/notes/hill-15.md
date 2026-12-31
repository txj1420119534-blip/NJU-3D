# 西廊固定窗与开扇

以[狭院整校](hill-13.md)为同一底模，先控制窗的透射，再拆楼板。F35 和 F74 近处白板看起来又亮又宽，一部分来自整层通透的固定窗。对照[西廊实拍读线](hill-14.md)可知，上层能看到树和玻璃后面的室内，站在坡面则不应把整条走廊看得一清二楚。

## 两次检查

* [射线](../survey/slot_rays.cpp)从 F00 至 F75 的 76 个已解位姿取样。四类玻璃首碰分别为 183,189、23,017、79,512、1,862，合计 287,580。反射和透射来自实际场景。仅对最后两类，即西廊固定窗和上悬窗，从外向内看时更改近似响应。每个入射点分离两条次级光线和掠射项，按原显示曲线换算。正视反射、掠射增强与透射采用[简化参数](../survey/slot_filter.py)。按帧号除以 6 余 0 的 13 帧作有界软 L1 拟合，分通道结果只供参考。最终取圆整值，掠射强度不分色。另 63 帧仍与它们同源且连续。
* 用一致的 4 spp、960 × 540、同一组相机和光照，各实渲 9 张 F 对位和 6 张补充视图。读取两个版本的 JPEG，核对渲染输入、相机表和逐张哈希。在每个采样中心对两版和观察图各取 7 × 7 的 RGB 中位数，统计所有通道的平均绝对差，范围 0 至 255。F00 也在拟合组。渲染复查重用了部分点，不能与另 63 帧的统计相加。

|检查|固定窗点数|先前|调整后|上悬窗点数|先前|调整后|
|---|---:|---:|---:|---:|---:|---:|
|另 63 帧的射线预测|66,230|95.76|17.22|1,539|61.05|32.54|
|九机位实渲|9,395|88.20|15.73|229|54.87|34.70|

固定窗九个机位的差都下降。上悬窗中 F74 无样点，F00 仅两点，差从 17 升至 41，F29 的 38 点从 40.28 升至 44.77。上悬窗全部 652 个天空反射样点的预测差从 50.51 升至 51.55。已看 30 张实渲，右坡的斜玻璃仍缺部分树影。另从室内靠窗和柱旁向外拍，WestPane、WestNook 的两版 JPEG 各自逐字节一致。这里的方向性是对特定曝光下室内外明暗关系的近似，不代表实际玻璃具有单向透光特性。没有更改标准影片渲染器、Blender 或 GLB 的材料。

## 复查

沿用[光线工具](hill-07.md)的 `inc`、`silver-tool` 和[狭院](hill-13.md)的参数及旧渲染 `slot-views`。使用空目录。最后两项需要另有使用权的本地观察帧 `F00.jpg` 至 `F75.jpg`，位于 `frames`，未随仓库分发。重建、实渲和漫游不需要这些帧。

```bash
bash tools/storage.sh --list
"$p" -I -B "$u/slot_render.py" build "$q/silver-tool" "$inc" "$q/slot-tool"
"$p" -I -B "$u/slot_render.py" views "$n/site" "$q/slot" "$q/slot-tool" "$q/slot-glass" --spp 4
"$p" -I -B "$u/court_views.py" inside "$n/site" "$q/slot" "$q/silver-tool/panes" "$q/pane-old" --original
"$p" -I -B "$u/court_views.py" court "$n/site" "$q/slot" "$q/slot-tool/panes" "$q/pane"
for k in WestPane WestNook
do
  cmp "$q/pane-old/inside/$k.jpg" "$q/pane/court/$k.jpg"
done
"$p" -I -B "$u/court_views.py" exterior "$n/site" "$q/slot" "$q/slot-tool/panes" "$q/west-before"
"$p" -I -B "$u/slot_optics.py" "$n/site" "$q/slot" "$q/silver-tool" "$inc" "$q/optics"
bash tools/storage.sh --list
"$p" -I -B "$u/slot_statistics.py" fit "$q/slot" "$q/optics" "$frames" "$q/slot-fit.json"
"$p" -I -B "$u/slot_statistics.py" pixels "$q/slot" "$q/optics" "$frames" "$q/slot-views" "$q/slot-glass" "$q/slot-pixels.json"
```

|本机回执|SHA-256|
|---|---|
|射线| `29f7b349741567c0ec87d62f2d5f5c13fd09c69b49f54b095469e974ebc82ef8`|
|拟合| `160f57d6ff6b0bb6f28d520da21ff7d43379cf7de4fee66bece7e0a93ed92a0b`|
|预览程序编译记录| `e08de945e56d1f6a5837e93c0377615206eba44bb080ae361f619bb74d7ec01d`|
|JPEG 比对| `45db8eedd0628ec790719a81de65f595a079204c8e2378f0a0e0e2a0345aebcb`|

西廊的移轴机位按 A20 读数转写到[复拍脚本](../survey/court_views.py)。该机位和十个内外近景用于下一步区分二层平台、挑空和首层通道。
