# 文正楼背面、西园和座阶转身

对应[整校 N8](horizon.md)。相机文件只含相机、动作、使用说明和两个场景，不含楼体。在 [Blender 4.5.16 LTS](../porch/lenses.py) 中打开整校工程的副本，用「文件 → 追加」进入 `Suzhou-Cameras.blend/Collection`。保持原点及米制单位，渲染宽高比 16∶9。

|集合|追加到|用法|
|---|---|---|
|`SZ08_North`|整校 `Suzhou.blend`|选 WenzhengGap 或 WenzhengRear 为活动相机，观察文正楼北面与转角|
|`SZ08_Landing`|整校 `Suzhou.blend`|选同名活动相机，播放范围 1777–2328，24 fps。恢复原活动相机即可回到长片机位|
|`SZ08_Garden`|分栋 `suzhou_bld_west_garden_01.blend`|[五个正交视角和一个带偏移的透视视角](garden-focus.md)。这里使用独立资产的局部坐标|

文件中的 `SZ08 Campus`、`SZ08 Garden` 分别保存整校和分栋坐标。通过集合追加时，场景里的章节标记不会跟着集合导入。追加到已有项目后如有重名，按新集合选对象。

## 复核遮挡

[固定相机脚本](../porch/back_views.py)从同一份整校读取原有取景目标、焦距和其他朝向参数。在文正楼局部轴上移动相机，保持原取景目标，建筑和树木没有移开。所有下表的前向数值都来自同一组整校视线测试，单位米。树叶列为抽测射线中首个命中树叶的比例，不表示照片中树冠的面积。

|机位|局部 Y / Z|中央前向|前向抽样最小值|树叶|
|---|---:|---:|---:|---:|
|WenzhengNorth|154.51 / 5.68|38.607|6.084|0%|
|WenzhengGap|147.40 / 5.68|21.118|9.864|0%|
|WenzhengCorner|146.72 / 5.63|0.537|0.260|63.21%|
|WenzhengRear|142.00 / 6.33|16.284|8.381|0%|

原正面机位能看到元和楼前景。原转角机位进入树冠，最近方向只有 0.280 m。查看 20 个缩小取景后，重新在整校实渲两张北侧补图，并看过 `PorchAbove`、`PorchReturn`。前两张分别检查窗带和檐角，后两张能读到屋面天窗、草坪与檐廊的关系和南廊两侧的柱距。四图皆为 1280 × 720、16 样本，读回检查 RGB、相机、场景、光照和渲染器。原机位仍可在整校相机库中选择。

## 座阶至二层

[转身轨迹](../film/landing.py)保留 552 帧的眼位、焦距和目标距。原摄影机在木平台环视时有 77 个相邻帧的视线与下一步水平行进方向相差超过 90°，最大 178.931° 在第 2008 帧。以行走体验为目标另作一个连续视角。第 1834–2118 帧中只有第 1857 帧完全锁定，其余 284 帧仅改变视线。第 2119 帧起完全使用原轨迹。用平滑加减速通过平台，并抬头看向上层和梯梁。最大水平偏角 25.894°，最大转向速度 23.132°/s。此处的视线角度不表示人体的转身极限。

试拍时检查了平台起步、柱旁、扶手与上层的遮挡。独立 Blender 进程重开和向空项目追加分别验证了 552 个时刻、8 条曲线、4,416 个关键帧数值。眼位最大偏差 0.0042 mm，旋转基向量分量最大差 0.00000053，焦距最大差小于 0.000001 mm。另核验两张北侧机位、六张西园机位与对应渲染规格相符。这里记录相机验收。独立短片还要另外通过编码、解码与目视复核。

## 复建

先完成 N8 整校、分栋目录、[西园近看](garden-focus.md) 和影片输入记录。下方 `n` 指 N8 输出根，`ray` 指[整校渲染器](../film/compile.sh)的可执行文件。各输出目录须为新路径。建议分时执行绘图与 Blender 检查。

```bash
z=campuses/suzhou
p=.venv/bin/python
b=.venv-bpy/bin/python
bash tools/storage.sh --list
"$p" -I "$z/porch/back_views.py" "$n" "$n/sections/back" --shoot "$ray" -j 1
"$p" -I "$z/porch/back_views.py" "$n" "$n/sections/back"
"$p" -I "$z/porch/lenses.py" prepare "$n" "$n/lenses"
for mode in build reopen compare; do
  "$b" -I "$z/porch/lenses.py" "$mode" "$n" "$n/lenses"
done
"$p" -I "$z/film/landing.py" "$n" "$ray" "$n/landing" -j 2
"$p" -I "$z/film/landing.py" "$n" "$ray" "$n/landing" --check
"$p" -I "$z/porch/lenses.py" inspect "$n" "$n/lenses"
bash tools/storage.sh --list
```

本次相机文件的 SHA-256 为 `66bd8ea729a1323ff78b765003ab00f92e3430eecdf651bad665c58275c6336d`。Blender 二进制重存后的哈希可能不同，复建时按本次三维轨迹、机位与网格版本逐一核验。Cloud 中的二进制没有随 Git 提交。工作盘共 32 GiB，12 月 31 日 07:54 UTC 余约 4.3 GiB，容量脚本因构建总量超过 5 GiB 报警。未清理既有输出，首轮的临时画面与完整日志仍留在本实例。没有 Unity、UE 或现场测量验收。
