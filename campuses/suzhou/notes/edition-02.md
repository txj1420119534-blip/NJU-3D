# 从整校 N8 复建测绘增订

先用 [N8 六步复建](../REBUILD.md)的首段命令，在新目录得到 `$n/site`。这里保留它的米制坐标、定位、相机、通行线路与署名要求。从南雍楼内外到勇园，后续 22 步按[版本表](../edition/recipe.json)执行。旧整校和旧影片可继续打开。

```bash
bash tools/storage.sh --list
"$p" -I -B "$z/edition/build.py" build "$n/site" "$n/updates"
"$p" -I -B "$z/edition/build.py" verify "$n/site" "$n/updates/yong"
"$b" -I -B "$z/edition/installed.py" "$n/site" "$n/updates/yong"
"$p" -I -B "$z/edition/build_test.py" "$n/site" "$n/updates/yong" "$n/updates"
bash tools/storage.sh --list
```

第二行只写新目录。默认保留日志、每步清单、总表 `build.json` 及最终的 `yong`。`yong` 含从楼梯开始的全部累计修改，需要同一 N8 作底。用 `--keep` 可保留每一步，便于编辑和前后比较。用 `--scratch 路径` 指定临时存储时不能同时指定 `--keep`。已有最终增订时，用新输出目录和 `--compare 已有增订目录` 重新执行并核对已有结果，默认只留日志和清单。程序不替换已有输出。

[编排](../edition/build.py)让各步独立导入模块。原生楼梯先做实体验算。南雍楼饰面、园路和近景树分别保留到坡屋面合并时使用。复核脚本、网格、清单及各步随附的装配和几何测试记录。后段涉及草坡、挑檐、山脊、林下路、下沉院落、立面、转角、种植、水池、玻璃、东门、仁园和勇园。若阶段脚本或结果与版本表不符，程序会停止。编辑时可沿用单步命令另存输出并记录摘要。

[回归测试](../edition/build_test.py)核对每步日志和保留状态，另行复制最终的四个文件，只在临时副本上制造损坏。实测拒绝七种错误，包括复用输出目录、冲突参数、分别截断四个文件和改动网格首字节。最后再次核对原件。

## 装配和复核

[读取器](../edition/installed.py)只需 NumPy。它读两个只读网格流，以原型名定位替换项，确认分组、标签、细节级别及资产编号未串换，再接入新增原型和材质。重算字节偏移、索引范围、三角面统计，按完整整校的顺序散列两个文件。若工具必须读取展开目录，用下列命令再写一套。请预留额外空间。

```bash
bash tools/storage.sh --list
"$p" -I -B "$z/survey/revision.py" "$n/site" "$n/updates/yong" "$n/new-site"
bash tools/storage.sh --list
```

|核验项|本次装配|
|---|---|
|累计增订|66 个原型，网格 22,631,488 字节|
|增订 `mesh.bin`|`eeac2b54bbeab2e1a2d0131c63ef5ebb85a82e5d43afd821f67f1907b396589c`|
|增订 `campus.json`|`4a21c2d2f707cb98639eb34a52f03b91aa849fbb330c10421db09f3a03b721ee`|
|整校 `mesh.bin`|206,350,524 字节，`ec1673f14c248d6cfcf581e0ac7c61438d65361906e1ba7091182b5a8389ee29`|
|整校 `campus.json`|`1bb2db84e9785b03415c9716e48908828a52fc4d2e7409f81f5f2dbc9d37273e`|
|几何|1,138 原型，48,688 次放置，展开 57,223,821 多边形。原型 9,406,990 三角面，展开 104,050,405 三角面|
|摄影|沿用 1,436 台命名相机、59 章共 6,330 帧的摄影路径。原影片画面对应原版几何|

Cloud 在未写入过的工作目录以 `--compare` 跑通 22 步，逐项重算 81 个文件并另核楼梯实体验算记录。相同的完整装配摘要也在 Blender 4.5.16 的隔离 Python 中复算。带耗时的本次清单 `qa/ed-build1/build.json` 摘要为 `001a468ee8cf1f9bbe9026d54a176fe63bb7b32588d86bd4d17d042e1968a4e6`。只有几何、场景与确定性记录用于跨机器比对。增订范围、影像匹配和仍属暂定的尺寸可从[勇园](yong-02.md)、[仁园](ren-03.md)与[山脊](hill-27.md)往回查。
