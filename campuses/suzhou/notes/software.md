# 电梯口与远处微小三角面的相互遮挡

2026-12-30 UTC · 苏州 01。适用于 Chromium 的 SwiftShader 或浏览器报告的其他软件绘制器。当前实测环境为 Chromium 156.0.8078.79、四核配额、16 GiB 内存。使用仅本机可访问的回环地址。触控视口由浏览器模拟。

## 复现路径

从「操作与来源」选择「无台阶」，前往报告厅呼梯。轿厢初始停在 B2。按 L 呼至一层，向前进厢。选 B1 后选 B2，观察楼层、箭头、门扇和到站高度，倒退出门。从十七食堂北厅重复，改乘二楼。沙盘既可键盘控制，也可用摇杆和楼层按钮。

初次全套操作回归中，报告厅桌面端在六十秒内未进入轿厢。触控端和食堂桌面端各有一次在等待行驶方向时超时。负载很高时，浏览器两次刷新之间的间隔可能已经超过全程时间。两个问题都保留失败记录，后续复验仍用相同的限时。

- [手动升降](../web/lifts.js)现以上一幅实际呈现的位置为起点。单幅最多推进 540 毫秒，短行程还受运行时长的 30% 限制。遇到长停顿，有意延长实际耗时，使关门、升降和开门都有可见的中间状态。引导行走使用自身的时钟。退出地点才显式完成此前的行程。
- [动态遮挡](../web/cover.js)从仍在此精度档的实体三角面取出近处墙、板和门，按投影覆盖整格的条件生成 52 × 52 深度上界。跨近裁剪面的四边形拆回原三角面后单独裁切。每个格子需由同一个凸投影完整盖住并留出边缘，深度取遮挡面的最远值加余量。仅当对象的整个投影包围盒都被更近的实体挡住时才减去该对象。平面反射另作同样检查。看不到接收反射的网格才跳过对应反射遍。原几何和脚下碰撞数据不变。
- [绘制清单](../web/drawlist.test.js)对 59 个编号和 11 个补充机位，在两种视口下各比较移动、静止。280 组累计三角面提交量从 332,013,736 减至 289,920,840。逐项核对保留的距离档、索引区间、实例变换和顺序。计数包括反射遍，不对应固定的帧率提升。

## 两个黑点

对照使用同一个浏览器上下文、相同尺寸和光照。首次比较发现报告厅门外移动图 (0,149) 及食堂厢内静止图 (2,197) 各差一个像素。通过逐批读取像素、重复一次未剔除绘制、隔离错误批次并读出着色器数值定位。

| 位置 | 最近实体 | 后续写黑的批次 | 该片元到相机的距离约值 | 恢复的 RGB |
| --- | --- | --- | ---: | --- |
| 报告厅门外 | report_doors | leaf_2_l1 | 42.7 m | 93,72,50 |
| 食堂厢内 | lift_seventeen_car | dorm_27_d_roof | 389.8 m | 102,112,122 |

两个片元的深度均为 NaN，位置导数的叉积长度均为零，归一化后的法线同样为 NaN。这会使排在后面的远景几何在这个像素越过近处墙面。两种[片元着色器](../web/draw.js)均丢弃非有限深度，法线异常且深度有效时使用有限的向上法线。

使用新的着色器分别开启、关闭遮挡剔除，按掩膜前后比较整个 RGB 缓冲区，再用 [PNG 解码](../web/covercheck.py)另验四通道。下表和[逐机位结果](../evidence/occlusion.json)取自同一个可独立打开的 HTML。SHA-256 为 `04ad487c4d4efbc0e9afc391af85834e398730457ec6a8940cfd98503f4623a1`。

| 视口 | 画面对数 | 全幅像素 | 不同像素 | 剔除前三角面 | 剔除后三角面 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1152 × 720 | 10 | 3,830,630 | 0 | 18,448,697 | 9,763,918 |
| 390 × 813 | 10 | 2,099,280 | 0 | 13,676,017 | 7,954,808 |

上表只检验新着色器下两份清单的等价性。另与历史版比较，除了上述两个黑点，桌面端连桥 A19 两种尺寸有 26 处像素随着色器一起变化，其中原先纯黑的 25 处都已消失。水院静止图最左侧三列共 12 处变化，最大单通道差 43。这 38 处在两份清单中的改变量相同。

## 手动与引导切换

8 部电梯共 182 种有向楼层组合。按五种刷新间隔各跑呼梯及乘梯一次，含 135 秒后台停顿，合计 910 次呼梯、910 次乘梯、222,512 次更新。按实际面材标高进厢，途中不重新吸附。与轿厢接触面最大数值差约 0.00153 毫米。另验四处入口三种步幅及 24 种从引导行程接管的情形。以上数值用于核对程序内部运动，不代表楼层实测精度。

## 复测

在仓库根目录设 `z=campuses/suzhou`，`p=.venv/bin/python`，`h` 指向本轮校区构建根。选择新的输出目录 `q`。测试依赖原有 Node、Playwright 和本机 Chromium。较慢的电脑建议串行运行。校区碰撞数据由 [guide/run.sh](../guide/run.sh) 得到。

```bash
export CHROME=/usr/bin/chromium
v="$h/walkable/Suzhou.html"
mkdir "$q"
"$p" -I "$z/web/pack.py" "$h/site" "$v" --guide "$z/guide/pathways.json"
node "$z/web/live.test.js" "$v" "$q/live.json"
node "$z/web/sectors.test.js" "$v" "$q/sectors.json"
node "$z/web/drawlist.test.js" "$v" "$q/draws.json"
node -e "$(cat "$z"/web/{reflection,sectors,cover,draw,walk,lifts,levelwalk,test_stream,transfer.test}.js)" \
  "$v" "$q/transfer.json" < "$h/qa/guide/contacts.bin"
frames=(ReportStation/open ReportStation/car MealCab/car WaterShift LinkA19)
node "$z/web/cover.test.js" "$v" "$q/mask" both "${frames[@]}"
node "$z/web/cover.test.js" "$v" "$q/mask-touch" both-touch "${frames[@]}"
"$p" -I "$z/web/covercheck.py" "$v" "$q/mask" "$q/mask-touch" "$q/occlusion.json"
for which in report report-touch meal17 meal17-touch lift lift-touch library library-touch
do
  node "$z/web/headless.js" "$v" "$q/$which" "$which" loopback
done
```

前后均使用 1.63 米视高。界面测试逐帧记录每段实际出现的关门、方向、开门和视点高度，重复试验不要求帧间隔与本机相同。控制器测试单独使用固定时间序列。
