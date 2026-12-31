# 苏州校区 · 空目录复建

2026-12-31 UTC。在苏州校区的 Cloud 检出中，取 [9ee2e2e 的源码](https://github.com/txj1420119534-blip/NJU-3D/tree/9ee2e2ef96635a788e40276d6cfb11dbd3b3a626/campuses/suzhou)制成 `Suzhou-Rebuild.zip`。用仓库 GIS 环境的 Python 3.12.14 在空目录从头生成两区整校。输入文件来自该提交，未使用既有的网格、Blender 工程、影像或前一阶段的缓存。

压缩包有 529 项，1,830,834 字节，SHA-256 为 `c22e7dfaa14849ea383460c2b4e75b31f36b0d9cf7c06b0f9402324e52aa0223`。压缩包本身留在 Cloud，GitHub 保存源码、[生成脚本](../kit.py)和[逐阶段结果](../evidence/rebuilt-n8.json)。压缩库版本可能影响归档的二进制布局。核对文件内容时以 Git 版本和包内清单为准。包中仅选入建模与交换所需的源码和数据范围，未附环境、图册网页和行走测试。完整开发请使用本分支。

## 核对结果

H、N1、N2、N4、N6、N8 六次装配分别检查 `campus.json` 和 `mesh.bin`。全部 12 个文件的 SHA-256 与原装配一致。增订步骤另记录 `splice.json`。本次没有保留校验过程中的中间副本。

- 两区共 1,132 个原型，48,703 处放置。原型三角面合计 9,085,086，展开实例后合计 103,289,687。另有 59 个编号、1,436 台固定相机、59 章共 6,330 帧的运镜数据。
- 复建后在[实际网格上](../campus/check.py)重测[中脊上方净高与踏石](../evidence/rebuilt-geometry-n8.json)。沿模型路中线及左右各 0.29 m，每隔 0.23 m 取三点，共 2,088 点。有上覆面处的最小净高为 2.220 m，位于本地 X −3.266、Y −42.680 m 附近。189 块踏石各取三点，共 567 点查真实支承。
- 七院定位数值来自模型的校准记录，平面差最大 2.632 m。它和净高都不能代替现场测量。可编辑工程和交换文件另有[导出、读回与误差核对](../exchange/README.md#n8-整校与分栋交付核对)。

## 再做一次

通常直接运行[模型复建](../REBUILD.md)即可。要从同一 Git 版本另制源码包，并在新目录核验包内文件，先准备仓库运行环境，保持在苏州分支。将下面的 `out` 指向新目录。

```bash
p=.venv/bin/python
z=campuses/suzhou
out=build/suzhou/run-reproduction
sha=9ee2e2ef96635a788e40276d6cfb11dbd3b3a626
mkdir "$out"
"$p" -I -B "$z/kit.py" "$out/Suzhou-Rebuild.zip" --revision "$sha"
"$p" -I -B "$z/kit.py" "$out/Suzhou-Rebuild.zip" --revision "$sha" --check
"$p" -I -B "$z/kit.py" "$out/Suzhou-Rebuild.zip" --revision "$sha" --exercise "$out/readback"
```

`--check` 只比对包与 Git 提交。最后一行才重新生成整校，保留日志和两份结果 JSON。需要留下新工程时，请改用 [REBUILD.md](../REBUILD.md) 的生成命令。
