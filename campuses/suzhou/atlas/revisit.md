# 东门与高厅的同机位对照

2026-12-31 UTC ｜ [相机的摄影依据](entrance.md) ｜ [天枢楼、文正楼与两侧通廊](../notes/high-hall.md) ｜ [电梯与楼层行走](../notes/entry-floors.md)

## 两次装配，沿用同一台相机

从草坪接近天枢楼，在 F78.6 的高厅下缘找桁架，再沿柱廊向近处看。切去「树池上方」看开口与折板。在「连桥尽端」将白线推到画面左侧，检查新版通往阅览室的视线。通过「查看现版」可直接转入取点或层间行走。19 个机位中，6 个取自摄影研究，另 13 个用于在模型里看外立面、屋顶、走道、楼梯、桥头和高厅。

|整校|网格 SHA-256|场景 SHA-256|
|---|---|---|
|原版 H|`37c0e9ee3c25122fabf761545efb10bc9766256ace99202a8217973ad245c96b`|`2f40a9fe866da3baced332353870b8e82b4be4502dd668d297802b8205892c5f`|
|增订 N8|`21abbf0f33be906699c2361fd79950b6733a307fb2f3c88fc44bf36b3f6b0e53`|`b9fd9f7a58e9f74a1d08035daf5f1b8f41930e329c080605f7cbb7a0c75e03c9`|

[复拍程序](revisit.py)分别读取两份完整模型，两次都取 N8 的位置、视向、传感器宽度、焦距、主点偏移和滚转。逐行核对实际交给渲染器的参数，固定尺寸、每像素样本数、日光、环境照明和曝光。只用项目自己的 CPU 追迹器与模型，不嵌入摄影原图、二次透视变形或遮挡修补。画面变化也包括树木、道路和远景。两版相差的像素个数只用于寻找变化区域，不能推算建筑尺寸或摄影拟合精度。

前测将旧版每个像素中心投回原版整校。19 幅画面中有两幅在相机前方 0.6 m 以内遇到构件。G14 有 47,560 个这样的像素，连桥尽端有 575,780 / 921,600 个，后者画面中央交点仅约 0.296 m。保留这两幅用于检查遮挡。后者尤其不宜当作旧版可步行的证据。近距按相机前向轴计算。

## 复建与复核

从仓库根目录使用同一轮的 H、N8、摄影机和二进制工具。下例假设有可重建的两份 `site/`、`film/source.json`，N8 的 Blender 读回记录、`sections/back/` 和[取点工具](picking.md)。先按资产规范检查空间。使用空输出目录。示例的 `R` 指本次复建的新运行目录。

```bash
p=.venv/bin/python
a=campuses/suzhou/atlas
h="$R/foot7"
n="$h/north8"
q="$n/qa/earlier"
"$p" -I "$a/revisit.py" "$h" "$n" "$q" --probe "$h/qa/pick1"
"$p" -I "$a/revisit_test.py" "$h" "$n" "$q"
"$p" -I "$a/revisit.py" "$h" "$n" "$q" --shoot "$R/ray" --captures "$n/earlier" -j 2
"$p" -I "$a/daylight.py" "$n" "$n/day" --shoot "$R/ray" -j 2
"$p" -I "$a/daylight.py" "$n" "$n/day" --assemble "$n/gallery"
"$p" -I "$a/revisit.py" "$h" "$n" "$q" --assemble "$n/day" --captures "$n/earlier" --out "$n/revisit"
"$p" -I "$a/revisit_test.py" "$h" "$n" "$q" --complete
```

`--only` 可指定一组或多组画幅名。大组 `gate-1280x720x16` 也可单用[分批工具](../porch/batches.py)渲染。这时只给 `daylight.py --shoot` 传其余画幅。按 `batches` 返回的分组运行。分批工具另支持 59 个站位、分栋图版和细节图对。切勿把旧版整校或别轮的图用作增订本补帧。

```bash
b=campuses/suzhou/porch/batches.py
"$p" -I "$b" "$n" "$R/ray" "$n/qa/bank-day" "$n/day/gate-1280x720x16" day --count 3 -j 2
"$p" -I "$b" "$n" "$R/ray" "$n/qa/bank-studio" "$n/plates" studio --count 3 -j 1
"$p" -I "$b" "$n" "$R/ray" "$n/qa/bank-stops" "$n/stills" stops --count 3 -j 1
"$p" -I "$b" "$n" "$R/ray" "$n/qa/bank-details" "$n/details" details --count 1 -j 1
```

每组完成、核对清单后才写入确认记录。若服务中断，使用相同命令和目录再次运行。未通过的尝试留在原处。变更输入或采样需另起目录。总装时逐张核对同名旧输出，出现差异即停止。用 [build.py](build.py) 组册，原版影像放在 `views/earlier/`，`proof/revisit.json` 和 `proof/sightlines.json` 记录两套相机、图像摘要和遮挡，像素查询只读取现版。

[网页检查](compare.test.js)可用 `CHROME=/usr/bin/chromium node "$a/compare.test.js" "$n/图册目录" "$n/qa/对照测试目录"` 在回环地址打开本地组册。校验 19 对实渲的文件散列、尺寸、逐幅切换、分界线两侧像素、键盘、触屏、原大、关闭与回到现版。单独的 `--complete` 元数据测试要求已经完成整组渲染。

本阶段的先行检查使用两类数据。19 组实际相机和旧版交点前测配合测试用散列，拒绝了 358 个错误参数、错配或越界记录。另用 6 对早期局部试装实渲检查桌面与手机交互，共 8 种窗口尺寸。首对截图去除分界控件后比对 609,856 个像素，没有发现左右图取错。9 份分栋图版及其 54 张逐面图、3 张日光图的重算输出与中断前文件逐一同哈希。这些检查不能代替 19 组整校同机位的合片验收。
