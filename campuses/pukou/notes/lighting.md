# 浦口 P60｜从圆厅走到取餐窗

基于 [P59](framing.md) 的 4 m 整校。2026-12-31 UTC 复核[金陵大道的位置调整](bamboo.md)。第十五食堂在原局部网格东移 5.197 m、南移 2.814 m，六个圆厅的门轴位置也变了。Blender 的面光源已按 `dining.meal_world` 和 `residence.centre` 放置，短片渲染和网页仍在旧位置判定室内。旧画面有一条明暗分界横穿 19 幢过厅，取餐窗前排队处落着本应在档口内的暖光。

[![八对同机位补光复查](../evidence/P60-light.jpg)](../evidence/P60-light.jpg)

## 取值和复现

- [门厅](../survey/residence.py)以 16、17、19、20、22、23 为组号，向街道为局部正前方。入口取玻璃弧半径与开门线，两翼侧墙到轴线的距离分开计算，保留 20 和 23 组的不对称。第十五食堂按门斗、厅、端墙和吊顶区分室内外。功能与层数的出处见[学生公寓](residences.md)和[食堂](dining.md)。窗内陈设、吸顶灯、材质和光照仍为示意，没有照度实测。
- [room_light.py](../survey/room_light.py) 从场景清单导出 7 组，每组 12 个浮点值。分区没有该栋时该组清零。PKL1 附在 PKE2 末尾，共 344 字节，发布时须同步重编译影片工具。新读入器兼容无该段的旧文件，保留旧光照用于回放。网页保留相同的 7 组，`viewer/palette_check.py` 解码逐项核对。网页环境光、影片光追和 Blender Cycles 仍各用自己的照明计算。
- 先按校区说明生成整校 m、机位 shots.json、步行 walks.json 和影片几何 scene.pk4。在仓库根目录执行下例，p 是校区目录，r 为新目录，py 是仓库 NumPy 环境。浏览器用带 Playwright 的本机 Python，在断网的 Chromium 156 软件 WebGL2 窗口中读入自建 HTML。

```bash
bash "$p/film/compiler.sh" "$r/cpu"
engine="$r/cpu/pukou-film"
"$py" -I "$p/film/instance_test.py" "$engine" "$r/instances.json"
"$py" -I "$p/film/room_test.py" "$engine" "$r/rooms.json" --model "$m"
"$py" -I "$p/viewer/pack.py" "$m" "$m/shots.json" "$r/Guide.html" --walks "$m/walks.json"
"$py" -I "$p/viewer/palette_check.py" "$m" "$r/Guide.html" "$r/palette.json"
python -I "$p/viewer/smoke.py" "$r/Guide.html" "$r/courts" --courts
python -I "$p/viewer/smoke.py" "$r/Guide.html" "$r/hall" --precinct
```

## 复查

B 复用 P59 J 的网格、相机和轨迹。原公寓字段逐项相同，新增第 16 项记录两侧窗墙边界。B 几何与 J 的前 305,579,898 字节完全相同。首次实例自测漏掉结果路径，D 带上路径后完成，48 组探测最大差约 0.000001 m，6 帧 RGB 比较及 3 个非法变换拒绝测试完成。E 另核对公寓走面。补光检查用 134 个点，其中 67 个室内，从门两侧、侧窗末端、吊顶上方分别验证全部建筑、空场景、两栋分区、旋转平移后和整校实文件。移动后在原址额外测试同组点。最大局部坐标差 0.062 mm 以内，六类损坏数据都被拒绝。这是数值回读误差。

C 从同一机位文件渲染 18 对 592 × 333、4 样本、4 线程、24 fps 分层采样图。两版渲染各约 21 秒，另计读入时间。[对照图工具](../film/framing_board.py)用 `--rooms`，两目录各放同一 rig.json 和按序编号的 v00.png 等。K 图为 1,622 × 1,208，SHA-256 `3ea10a300b7fd3896c4ed4197e60efb7c72befa26396747fb5a50fede2c5b6a8`。

| 逐对查看的机位 | 目视复查 |
|---|---|
| RoundWest、RoundEast、RoundSteps、RoundPorch | 弧廊外柱和柱脚回到檐下阴影，告示板仍亮 |
| RoundReturn、RoundLobby、RoundStudy、RoundLaundry | 明暗切线从自习室顶板、门内地砖和洗衣机前方消失 |
| DinnerSteps、DinnerVisor、DinnerWash、DinnerRear、DinnerGate | 西门廊柱、转角和外墙移出补光区。东面背视 PNG 逐字节不变 |
| DinnerAisle、DinnerSeat、DinnerCounter、DinnerHall、DinnerShop | 八号取餐窗与菜盘有暖光，主过道和教育超市外不再有错位的黄色光带 |

D 单页 61,569,956 字节，SHA-256 `834898d1a7b814cdccdddb399e1fc41ddf8e2da00c4b3b4f4e2331e1d66b56f6`，回读 594 种材质和 7 个亮区。F 目视 14 张浏览器截图，含公寓 19、23、25、两侧门厅、自习室、洗衣房。按键由东圆厅廊下向前约 1 m，另从 19 幢线路暂停后接管步行。

H 再看 12 张，从玉辉楼廊桥、实验楼踏步和第十五食堂门楣到主通道、取餐窗、售餐区回望、超市及门口内外，另核对路线暂停和手动接管。门内按前进键，东向局部坐标从 −609.7 至 −610.6 m，画面从门框内移到门外。两次测试均无脚本异常或控制台报错。移动距离会随图形硬件和加载时间变化。

Cloud 的 `build/pukou/run-P60-*` 合计约 2.4 MiB，盘余约 2,194 MiB。原帧、几何和 HTML 在临时盘，仓库保留参数、代码与合成对照，未测手机实机、Unity 或 UE。下一步复核包含室外构件和台阶的立面取景、横竖屏以及近距离平移。
