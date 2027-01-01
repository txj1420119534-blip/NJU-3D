# 可编辑整校、分栋和静态交换

2027-01-01 UTC。[阶段清单](../evidence/stage-01.json)收录本次文件字节数、SHA-256 和回读结果。解压应使用新目录。外部来源和地形许可保留在 `NOTICE.txt`。以下转换误差只评价写出再读回的一致性。

## 打开项目

1. 分别解压 `Suzhou-Blender.zip` 和 `Suzhou-Updates.zip`。从前者复制 `Suzhou.blend` 到后者的 `Suzhou-Edition.blend` 旁，保持两个文件同级，保留原始底版。
2. 用 Blender 4.5.16 LTS 打开 `Suzhou-Edition.blend`。场景「苏州校区 · 整校增订」通过 `//Suzhou.blend` 共享底版的未变建筑、灯光、相机等。不要把两个场景叠加。区分当前场景与链接的底版场景。
3. 增订的 67 个原型在 `01_nanyong`、`05_housing`、`06_sport` 和 `07_landscape_assets` 中，有 `survey_key` 属性。共有 5,337 个放置。编辑共享网格会改变所有实例。若只改一个，先复制它的网格数据。修改链接对象时宜先另存副本，再将所需对象和数据本地化。
4. 使用独立分栋时，先查增订包 `updated`。它包括前次的[十个工程](edition-03.md)及本次体育馆。其余 65 个取底包。部分工程是组合或其局部替代件，不能按分栋数量直接叠入整校。

[链接工程](../edition/library.py)在新进程打开。核对场景、链接库、求值后实例位置、材质、面数、相机、运动和缺失数据。通过的 1,138 个网格原型构成 48,688 个实例、104,050,405 个展开三角面。282 种材质、852 盏室内灯、1,436 台固定相机，时间轴 59 章共 6,330 帧。无丢失项。世界坐标误差上界约 0.0170 mm。增订及沿用的 76 个分栋分别重新打开，放回整校的误差上界为 0.042490 和 0.105253 mm。复核包内相应文件与回读件的摘要相同。

## 从源码生成

在新的构建路径按 [N8](../REBUILD.md)、[前 22 步](edition-02.md)、[第 23 步](screen-02.md)依次完成。这里的 `n/blend` 指原版解压目录。`library.py` 使用相对路径，编译时要求指定摘要的底模和可硬链接的同一文件系统。原始底包不在手边时改用整校编译 `author.py build campus` 与 `reopen campus`，分栋使用 `parts`。独立重建的 Blender 二进制摘要可能不同。本次实测最新整校为链接形式。

```bash
bash tools/storage.sh --list
e="$z/edition"
d="$n/updates/screen"
"$b" -I -B "$e/author.py" build changes "$n/site" "$d" "$n/updated"
"$b" -I -B "$e/author.py" reopen changes "$n/site" "$d" "$n/check-new" "$n/updated"
"$b" -I -B "$e/author.py" reopen inherited "$n/site" "$d" "$n/check-base" "$n/blend"
"$b" -I -B "$e/library.py" setup "$n/site" "$d" "$n/linked" "$n/blend/Suzhou.blend"
"$b" -I -B "$e/library.py" reopen "$n/site" "$d" "$n/linked" "$n/link-audit.json"
bash tools/storage.sh --list
```

## GLB 版本边界

- N8 底包整校与 76 分栋的 [Blender 和 Khronos 验收记录](../evidence/exchange-n8.json)独立保留。
- 第 22 步增订 `Suzhou-Edition.pyz` 需配 `Suzhou-GLB.zip`。核对摘要后，执行 `python3 Suzhou-Edition.pyz --base Suzhou-GLB.zip --out Suzhou-Edition`，目标目录必须尚不存在。全部 80 项还原共 1,493,816,505 字节。整校 GLB 只完成还原摘要比对。76 个分栋均经 Blender 重新导入，Khronos 验证器报告 0 错误、0 警告、6,950 条未贴图 UV 信息。已另核对纹理和贴图坐标，放回整校的误差上界约 0.106831 mm。
- 第 23 步增订含西区筛墙。补充包的字节复原、命令行调用及五项异常输入测试已做，正式导出中断，未交付该版 GLB。Unity 和 UE 均未测试。

## 后续导出与复验入口

`scratch` 指容量足够的现有临时目录，`NODE_PATH` 指已配置 glTF 验证器的模块目录。先用 [export.py](../edition/export.py) 还原第 22 步的导出目录。若已保有本次的 `edition1`，从第二个 Python 命令开始。`--scope all` 同时验整校和分栋。以下是续办命令，运行前先检查空间，禁止覆盖旧输出。

```bash
bash tools/storage.sh --list
base="$n/Suzhou-GLB.zip"
export NODE_PATH
"$p" -I -B "$e/export.py" "$n/site" "$n/updates/yong" "$base" "$n/edition1" --scratch "$scratch"
"$p" -I -B "$e/reopen.py" audit "$n/site" "$n/updates/yong" "$base" "$n/edition1" "$n/audit22" --scope all --scratch "$scratch" --bpy "$b" --node "$(command -v node)"
"$p" -I -B "$e/supplement_test.py" --scratch "$scratch"
"$p" -I -B "$e/supplement.py" build "$n/site" "$d" "$base" "$n/edition1" "$n/extension2" --scratch "$scratch"
"$p" -I -B "$e/supplement.py" audit "$n/site" "$d" "$base" "$n/edition1" "$n/audit23" "$n/extension2" --scope all --scratch "$scratch" --bpy "$b" --node "$(command -v node)"
bash tools/storage.sh --list
```
