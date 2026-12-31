# 南雍楼 · 可逆整校工程

2026-12-31 UTC。沿用[南向转角与两层复拍](stand-05.md)。本组把折檐、侧墙、宽梯排字和灯位带回完整场景。后续花池另作试装。单位米，X 东、Y 北、Z 上。

## 打开

将 `Suzhou-Return.zip` 解压到空目录。单独看南雍楼可直接打开 `Suzhou-Return.blend`。整校另从同版 `Suzhou-Blender.zip` 取出 `Suzhou.blend` 放在同一目录。相对链接只依赖这一个同名文件。进入场景选择器，选择 `Suzhou · 折檐与宽梯`，在 `01_nanyong` 集合找有 `south_revision` 自定义属性的 8 个本地网格。另一个 `Suzhou 01` 是链接的原版，方便从同机位切换。共用的其余部分需要修改时先另存副本并本地化。

|文件|用途|本次字节数|
|---|---|---:|
|Suzhou-Return.blend|南雍楼独立编辑，60 网格、11 相机|16,227,882|
|Suzhou-Fold.blend|整校，原构件换成带折檐的新构件|2,337,536|
|Suzhou-Lit.blend|整校，点亮四组灯带|2,328,163|
|Suzhou-Day.blend|整校，从点亮版恢复金属面|2,330,862|

[整校回读](../evidence/fold-library.json)核对了 48,704 处放置、1,133 个网格、273 种材质、852 盏室内灯、1,436 台固定相机和 6,330 帧动画。展开 103,306,211 个三角形。对比模型流的坐标偏差上界约 0.017 mm。此为格式与坐标运算精度。实际开口及楼层精度见原资料记录。整校相机保留旧路径，局部转向修订另附。

第一次试装时，在后台把复制的场景指定为当前窗口场景后，用户数仍为零。保存后只余原场景，回读在南端饰带的材质赋值处失败。独立小样复现后给本地场景设置 `use_fake_user`，再检查存档中两个场景、父子变换和依赖图展开数量。只打包第二次回读成功的场景。

[切换脚本](../survey/fold_lights.py)在另一目录加载同一对文件，识别 `field_light`、`south_trim`、`ridge_links`、`ridge_pair` 的 900、18、728、1,020 个面。在新文件上恢复发光，再从已保存的亮灯副本反向恢复。两次重新打开，网格、面索引和其余材质的归一化签名一致。宽梯的 62 盏点灯保持原状。没有切换太阳高度与天空，不作夜景照度依据。

## 复建和验证

沿用[日景复建](stand-05.md#复建与复测)的变量。使用发布的 N8 主库字节，SHA-256 为 `7305a8e3f45d495c6ffc9050f98a3aab5fee8fe430fe61e59858c20abf489472`。Blender 重新另存后文件哈希可能变化。脚本对这个配套版本作严格匹配。主库和工作目录位于同一文件系统，工具用硬链接避免重复占用。搬移时可复制为普通文件。

```bash
set -euo pipefail
b=.venv-bpy/bin/python
z=campuses/suzhou
u="$z/survey"
f="$q/fold-link"
"$b" -I "$u/fold_link.py" build "$n/site" "$q/day" "$f" "$n/blend/Suzhou.blend"
"$b" -I "$u/fold_link.py" check "$n/site" "$q/day" "$f" "$f/readback.json"
"$b" -I "$u/fold_lights.py" "$f/Suzhou-Fold.blend" "$f/Suzhou-Lit.blend" lit
"$b" -I "$u/fold_lights.py" "$f/Suzhou-Lit.blend" "$f/Suzhou-Day.blend" day
```

[场景移动复验](../guide/fold_checks.py)针对固定的七组输入摘要。将[旧普通路网](../guide/README.md)的行走回放、先前两组室内回放、[高处两条回放](../guide/high_walk.md)与[无台阶轨迹](../guide/level.md)投到本次拼合后的网格上。[复查结果](../evidence/fold-replay.json)合计 37,354,814 条射线，17 条室内路线 101,573 个记录位置。高处两线 12,436 步连续检查，最小约 0.426 m。86 个室外无台阶方向 115,760 步连续检查，最小约 0.3882 m。旧普通路网的点位射线会遗漏树叶穿越，另见[后续改线](../guide/ordinary.md)。不同网格或不同轨迹需要独立测试。

已目视对照 F69 至 72、檐下、台阶高位、A13、A15 和 V127，对读南廊、天桥等实渲。旧版折檐对比图不能当作后续种植试装证据。未经实地复测，未用 Unity 或 UE 回读。副包[打包器](../survey/fold_pack.py)在本次固定验证目录读取三个回执和四个文件，并校验主 ZIP 内库文件。副包共 9 项，23,258,079 字节，SHA-256 为 `bd8abe0101be711a72cf13b7216414b9374edc866149fa32e6db216731249efd`。二进制当前只存于 Cloud，不能依赖其他实例继承。
