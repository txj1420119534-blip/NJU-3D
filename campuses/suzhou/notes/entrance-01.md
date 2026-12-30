# 东门与天枢楼 · 2026-12-29

[后续复验](entrance-02.md)用三帧重建校名石、分车岛、岗亭与桥头步道，保留本文天枢楼和镜池的控制点。

本轮只维护 `dev/suzhou/campus-01` 的苏州目录。在 `2374a69` 的南雍楼通行版上重建 09 天枢楼、44 东门及其间的广场。硬表面法线修复独立提交 `728a2a7`。资产为 `suzhou_bld_tianshu_01` 与 `suzhou_bld_east_gate_01`。沿用[米制格网及调查来源](../survey/README.md)。下文局部 XY 需绕 Z 正向旋转 31.847° 左右进入格网。准确值取 fit.json。所有标高均相对南雍楼门槛。

![东门组团同机位。由上至下为镜池正面、西侧和柱廊。左为接手几何，右为本轮](../evidence/gateway.jpg)

## 取证与取舍

- 图 A29 一层的东边柱列约 u=166，v=135…345，中间缺口约 v=206…272。沿用 (210,387)、0.385 m/px，计算轴线 Y≈57 m。A30 的南北两座回旋梯、A10 与 [G14](https://njusz.nju.edu.cn/_t2379/ff/15/c68185a851733/page.htm) 的对称正立面、A17 西侧、A18 侧廊和 F 片 43、78、82 秒分别约束折面数、檐下开口、入口石、天窗和绿化。V 片约 129 秒可见校训和夜间中轴。M1 的图例偏北，取图纸构图优先，不移动 59 处原始编号。
- 旧轴线取 Y=48 m，镜池长 77.4 m，和图纸、航拍中庭前的短池有明显差距。改为 Y=57 m，池面 X=13.83…25.99 m、Y=36.97…77.03 m，暂取水面标高 0.108 m。折板两侧极值 X=−20.3、−46.4 m，28 个节间，节距暂取 2.12 m。南北外列柱首跨距中线 12.95 m，其余约 4.44 m。西侧仅中央四个折面通透。入口对侧雨棚、红墙、植池和柱间的景深根据 A17 复原。上部大空间的用途和桁架，回旋梯实际级数，书架、坐席、机房和灯具均为推定。
- 从摄影视角、对称点和倒影估算机位，按画幅宽度归一主点偏移。G14 原图 5472 × 3078，仅 EXIF 的 16 mm 有实据。以 36 mm 画幅假设，在 1160 × 652 上取焦距 515.56 px、主点 (583,355)，机位 (26.4,57,0.66)。A17 在 1080 × 598 上取 542 px、主点 (536,429)，机位 (−80,57,1.46)。裁切、畸变、传感器宽度与是否实际采用移轴镜头都未知。网页、Blender 和离线渲染器共享主点。画面纵向取舍随显示比例变化。
- [点位与射线检查](../survey/portal.py)在真实网格上取折板、柱、檐口的相应顶点，先投影后测到目标的第一处非透明表面，近目标 0.29 m 容差覆盖窄金属包边。保留被挡点，全部纳入误差。外部城市背景不参与遮挡判定。固定相机下，旧版 G14/A17 的 RMS 为 134.078 / 203.131 px，含轴线位置偏差。重建第一版正面 2.769 px，西侧 20.337 px。西雨棚过宽、柱端埋进板底，又缩回两端并把柱面收至红色收口下缘。整校复验正面 14 点 2.512 px，背面 12 点 6.494 px，最大分别 3.831 / 10.935 px，均未被前景挡住。参见[逐点记录](../survey/portal.json)。这些点同时参与造型和取景，不能推导实测位置精度。
- [立体字](../campus/signs.py)用 Noto Serif CJK SC Bold 印刷体排版。字体来自 [Noto CJK](https://github.com/notofonts/noto-cjk)，SIL OFL 1.1。仅带两组排版成品的毫米制边界。可用 [typework.py](../survey/typework.py) 输入系统字体 TTC 重印，原版哈希存在 reliefs.json。校训中部为可替换素色色板，未描摹校徽和书法。原始照片、帧、字体均未随模型分发。

## 同网格法线复验

![左为全平滑时的异常弯曲，右为指定硬表面后的完整倒影](../evidence/pond.jpg)

两列同一 mesh.bin、WaterShift 机位，Blender 4.5.16 LTS CPU Cycles 768 × 432、8 样本。复验原工程中池顶角点法线从 (−0.577,−0.577,0.577) 恢复至约 (0,0,1)。首图则是两次几何和材质阶段的对照，采用 WaterAxis、WestPortal、ColumnWalk。除法线外，列柱及镜池材质也有改动。后续将回旋梯端口的玻璃分段，并在梯下补连续双支梁。

![整校离线页移轴视角，启用真实几何反射与阴影](../evidence/optics.jpg)

- 试装与整校分别通过 77、103 条常规通行检验，包含反例。旧柱廊线与复位后的砖柱相碰，保留阻挡检查，正向路线移至实际檐下。西侧入口的两处红墙也保留阻挡检查。正常从柱后进两侧阅览室，上两组回旋梯到大厅再折返。南雍楼无台阶连续往返 1,829.24 m 复测通过。
- 整校装配展开 9,470,508 三角形，14,096 次放置。Chromium 156 断网、WebGL 2 软件绘制，取镜池、天枢楼西面、大礼堂、十八食堂四个偏轴相机，再对照关闭倒影和开启细节、阴影、倒影的画面。6 次取图无 WebGL 错误、无外部请求。倒影按眼点选择一个水位，在镜面下用相同网格作截面裁剪与第二遍投影，低配可关。西侧近路灯仍能进入画面右缘。整校未作现场导航或引擎兼容承诺。
- 天枢楼、东门单体原生与 GLB 均用新进程重开，99,952 和 3,878 三角面。两格式位姿及顶点误差上界最大 0.000382 mm。GLB 材质图已内嵌，见[交换说明](../exchange/README.md)。

## 复建与存放

使用本次环境的 GIS Python 3.12、Blender Python 3.11、Node.js 24、FFmpeg 7.1 和 Embree 4.3，生成器固定主种子 202612，植被子种子见源码。编译器缺头文件时仅给 compile.sh 传匹配运行库的 include 路径。若要核对旧版，将旧版生成的模型目录传给同一 portal.py 并加 `--previous`。不在工作检出切分支。

```bash
bash tools/storage.sh --list
z=campuses/suzhou
r=$(mktemp -d build/suzhou/run-XXXXXX)
.venv/bin/python -I "$z/campus/build.py" "$r/site"
.venv/bin/python -I "$z/survey/portal.py" "$r/site" "$r/measure"
.venv-bpy/bin/python -I "$z/campus/blender.py" "$r/site" "$r/Suzhou.blend"
.venv-bpy/bin/python -I "$z/campus/render.py" "$r/Suzhou.blend" "$r/cycles" WaterShift WestShift WaterAxis WestPortal ColumnWalk -w 768 -s 8 -j 3
.venv/bin/python -I "$z/web/pack.py" "$r/site" "$r/Suzhou.html"
CHROME=/usr/bin/chromium node "$z/web/headless.js" "$r/Suzhou.html" "$r/optics" optics
bash tools/storage.sh --list
```

此阶段原件仅留 Cloud。相对 build/suzhou，run-portal0 为旧机位检核，run-portal1 至 run-portal3 为修订，run-planar 复用 run-portal3 的同一网格，run-mirrorB 为整校复验。Git 仅保留源码、数据与小样。后续先修正元和楼和文正楼相邻处，再复跑整校坐标、动线、影像和交换。

| 阶段文件 | SHA-256 |
|---|---|
| evidence/gateway.jpg | 42e3197f7f20f3de13fce6721939571780b0b54351390a5becb47563cb76251d |
| evidence/pond.jpg | fd9fd13f1a8f65f24346287ac83965d11f049909973d2ae247ccd2997857681a |
| evidence/optics.jpg | ff790fc93c2d7ff127610ec0ef7a3c548f1f988683fe7f1d0f015e710973f2dc |
| survey/portal.json | 7a55f51bb2897951da3943ac6d09099a4fc3896d0741cff106762c146d0a822d |
| run-mirrorB/site/mesh.bin | 553e66e5eaf85406c2c28921e260b67029115697ac936170acc65d1ee29f3637 |
| run-mirrorB/Suzhou.html | 9a36df492476646eddc8c2e1de65b68582b0844aee37530e1feb44a7713587f7 |

## 同机位第二次复验 · 天枢室内

![同一几何、材质及镜头，左为仅有室外光与吊灯，右为补充间接照明。上为顶厅，下为北翼回旋梯](../evidence/tianshu-hall.jpg)

在 086bd6a 上，按顶部天窗和阅读区、梯厅布置可关闭的 Blender 面光组 `92_tianshu`。读回后重新布光也按分栋编号选择。补光为低采样近似，未测现场照度。上图 `TianshuHall`、`TianshuStair` 使用同一份几何、768 × 432、8 样本 Cycles CPU 复渲。初次补光后地面偏白，顶厅暖光从 2,540 W 降至 1,390 W，冷光从 3,100 W 降至 1,560 W，保留浅色铺装接缝。顶厅、回旋梯、阅览区均已目检，楼梯后半段仍有低样本噪点。玻璃反射与透射在不同渲染器有差异。该次东区 Blender 进程峰值约 949 MiB，构建树 2,795 MiB。引擎内灯光未经 Unity、UE 测试。下一步为复核北侧元和楼的场地和通行。

## 分栋灯组读回

cbebe20 的分栋路径在建立集合时将组名改为资产 ID，后续仍用原场景组名判断，导致单体缺灯。现按资产编号分配，并使面光随根节点移动。在同一整校几何上抽查 08、09、44 的原生文件，重新打开得到 42、30、0 个室内光源，均核对灯组、能量和父级。GLB 仍为无场景灯的交换件，同三件复导的最大坐标误差界约 0.000382 mm。原生与 GLB 两次校验进程峰值分别为 304.47 和 414.61 MiB，构建树 2,893 MiB。后续新组同样在分栋和总装两种路径验证。
