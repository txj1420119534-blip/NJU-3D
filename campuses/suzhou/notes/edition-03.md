# 76 份可单独编辑的工程

[22 步增订](edition-02.md)重建后，重新生成受影响的分栋。按实际引用判断，一处更新可涉及整组和单栋两个工程。`catalog.json` 记录从各自局部坐标移回校区的变换，米制，Z 轴向上。只把需要的层级放入场景，整组和所属分栋同时放置会产生重叠。用原摄影机与镜头观察同一建筑时，优先在整校工程里取景。

## 回读

Blender 4.5.16 LTS 在独立进程中逐件打开。检查文件指纹、放置和三角面、缺失数据、材质节点、资产相机及放回校区的误差上界。沿用资产还逐件核对 [N8 清单](../evidence/exchange-n8.json)。每行合计包括可替代工程，只能用于清点分栋，不能据此统计整校面数。

|来源|工程|网格|实例|三角面|局部误差上界 mm|归位误差上界 mm|
|---|---:|---:|---:|---:|---:|---:|
|新编译|10|320|5,363|3,415,235|0.007811|0.042490|
|沿用 N8|66|752|11,134|11,623,092|0.037364|0.105253|

新工程为南雍楼、东门、仁园整组及甲丙戊三栋、勇园整组及甲乙丙三栋。共 44,903,887 字节，另附装配目录、记录和署名。没有缺失的依赖项。表中精度只反映格式转换和浮点运算。筛墙影像与连接件的后续专项试验不在这 22 步内。Unity 和 UE 均未实测。

[七种玻璃预设](../edition/finishes.py)用于南雍楼折檐、山脊及教室斜窗。外面、里面和阴影光线分开着色，背面直通暂取 0.912。GLB 中透明混合为双面近似，两个表面各分担一部分衰减。不同查看器的透明排序仍会影响效果。材质亮度和反射并非光度实测。已目视核对[南向折檐与跨层窗口](hill-27.md)、[仁园](ren-03.md)和[勇园](yong-02.md)的模型实渲。这些光追图使用独立日光程序。这里的 Blender 试验包括小场景保存和重开、分栋着色节点检查，没有逐个分栋拍一套新图。

## 操作

接前节变量。从 [N8](../REBUILD.md) 的原交付解压 76 个分栋到 `$n/blend`。如无旧版可跳过下面的沿用项，用 `parts` 从头生成并回读 76 个。`changes`、`parts` 和 `campus` 是分别编译受影响分栋、全部分栋和一体整校的选项。每组给一个空闲的新路径，分开运行以避开内存峰值。`$scratch` 为已经存在的临时目录。最后两个命令各自另起一个 Blender 进程。

```bash
bash tools/storage.sh --list
d="$n/updates/yong"
e="$z/edition"
"$p" -I -B "$e/finish_test.py" "$n/site" "$d"
"$b" -I -B "$e/finish_test.py" "$n/site" "$d" --blender "$scratch"
"$b" -I -B "$e/author.py" build changes "$n/site" "$d" "$n/changes"
"$b" -I -B "$e/author.py" reopen changes "$n/site" "$d" "$n/read-changes" "$n/changes"
"$b" -I -B "$e/author.py" reopen inherited "$n/site" "$d" "$n/read-old" "$n/blend"
bash tools/storage.sh --list
```

[编译器](../edition/author.py)既校对几何又校对预设，输出 `projects.json`。`inherited` 模式核对的是本次 N8 原包内文件。自行重建 N8 得到的等价 Blender 工程可能具有不同的二进制摘要，宜改用全量 `parts` 方式。每次导出都保留独立的日志和许可说明。本次两次回读的峰值 RSS 分别为 722 和 522 MiB 以内，分栋文件与日志只在本 Cloud。下一步检验整校链接场景及静态交换格式。

|核对项|本次 SHA-256|
|---|---|
|新装配目录|`310d06ee94325d0c56131ec7fbcdc90df1d112faf3bd7f9aaa028818d1501e39`|
|新工程 `checks.json`|`00a2147de48092510fcb7be454dc0e023b497c06549871f96e108fbb287a9d41`|
|新工程回读 `projects.json`|`2eb611c6c454e105ff5cd4a41fae039ac4effa537efd794f77e985a48065cddc`|
|沿用工程 `checks.json`|`42304061c9eadd72c50a31f12b5ec23fe4c5e449cdb1196b0c22f44ca6ef929f`|
|沿用工程回读 `projects.json`|`bd183ec8b708df5aa8acb58eca5384c2d4644746b126553199aa058db71fd81a`|
