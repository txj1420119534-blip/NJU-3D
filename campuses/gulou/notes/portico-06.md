# 南檐的反光与底色

[整校材质](atelier-06.md) · [工程回读记录](../../../docs/evidence/campus-06/Gulou-South.portico.json) · [材质与来源](patina-06.md)

用第六稿的北大楼和南草坪七棵树搭了一个可拆开的外景。镜头 1–6 沿用《砖石与叶脉》的爬山虎、红星、奠基石、南门、走廊和阅览室。第 7 帧靠近门内的匾额，第 8 帧对焦于铜拉手。楼宇比例和树的位置沿用校园坐标，场外仅保留不可见的反射地面与天空。室内布置、季节、旧漆与金属磨损为推定。现场没有测光、采样或校色。

## 先把灯具从材质问题中分出来

![南门四次曝光](../../../docs/evidence/campus-06/SouthSpill.jpg)

上排依次为整校材质在测试环境中的初次曝光和只关闭门内补光的结果。下排依次为只关闭后窗补光和重新限制两块发光面的结果。以上均不加七棵前景树。检查窗口下两条发白的石带和大厅地面。追迹穿过白带的射线，首先命中石鼓墙的石材，地面则命中米色磨石。只改粗糙度会让其他位置的高光一起减弱。

| 704 × 297 像素，8 次采样 | 西侧石带 | 东侧石带 | 磨石地面 | 匾额 |
| --- | ---: | ---: | ---: | ---: |
| 初次曝光 | 214.4 | 214.4 | 200.5 | 75.0 |
| 停前灯 | 95.3 | 107.7 | 195.0 | 41.6 |
| 停后灯 | 214.4 | 214.5 | 134.2 | 75.5 |
| 收灯、调地面和玻璃 | 95.1 | 107.8 | 146.5 | 82.7 |

表中为 JPEG 显示域的平均灰度，范围 0–255，按 0.2126 R + 0.7152 G + 0.0722 B 计算。左上角为原点，四个区域的 (x, y, 宽, 高) 依次为 (176,237,41,11)、(486,237,43,11)、(332,218,44,23)、(319,142,51,13)。不能据此反推现场照度。将 4.87 m 方形前灯收至 2.158 × 1.624 m，向门内移 0.266 m，236 W 调至 93 W。后窗 5.36 m 方灯缩至 4.29 × 2.041 m，638 W 调至 163 W。后续让镜面射线不再直接看到补光面。

![表面减蜡](../../../docs/evidence/campus-06/NewWax.jpg)

对叶片降低清漆权重，保留透射与叶脉。183 个窗格槽和一个扇窗单独处理。透过率与两面反射用 Schlick 近似，折射率参数取 1.515，带有方向性的细小起伏。直通光路的做法省略了厚玻璃中的折射偏移与色散。

## 树影、铜件和木格

用 H 版总装索引取出北大楼和七棵树，共 315 个实例。对 220 组太阳方向做 256 × 108 的初筛，记录画面各取样区可见太阳中心的比例。只筛选投影位置，最后用 Cycles 看完整的间接光、玻璃和景深。

| 方位 / 高度 | 西侧柱列 | 东侧柱列 | 台阶 |
| --- | ---: | ---: | ---: |
| −51° / 21° | 2.5% | 16.8% | 3.9% |
| −45° / 27° | 10.2% | 51.7% | 35.9% |
| −48° / 36° | 31.2% | 53.1% | 56.1% |

方位角 0° 沿校园 −Y，向 +X 为正。最终用第三行。控制光源的方向只为了复核材质，没有指定年月日。下图同时包含灯光和材质的变化，不能单凭这一组判断粗糙度。

![拉手可读性与石柱遮挡](../../../docs/evidence/campus-06/CopperE.jpg)

原模型的 126 × 295 mm 背板与拉手保持不动。根据离门扇中心面的深度给握持面单独磨亮。两门、双面、每面 4 颗，共 16 颗直径 9.84 mm 的一字槽螺钉共享一个封闭网格。螺钉和表面磨损为近景推定。用固定反光板、较短的细划痕和 1.8 mm 的着色倒圆改善铜件的轮廓。反光板及这些细节同时出现在最终对照的两边。

![底色修正前后](../../../docs/evidence/campus-06/Rosewood.jpg)

第一版替换从视口色块取色，遮住了红木原有的颜色渐变。将有颜色变化的旧节点接回新材质的底色输入，按材质调节比例。例如红木保留原颜色图 78.9%，石材保留 68%，叠加新的微表面，柱脚增加随高度变化的积垢。共恢复 307 处材质槽。另有 10 个青砖槽只使用一套砖缝，保留[第三稿](north-study-03.md)按 440 × 120 mm 模数建立的 2048² 青砖，叠加以米为单位的雨痕与细小颗粒。这里的模数沿用工程假设。

## 打开与复建

解压基础包 Gulou-06-Blender.zip，把 Gulou-Finishes.blend、Gulou-Atelier.blend 和 **Gulou-South.blend** 放在 campus.blend 同一目录。打开 South，按帧号选机位。F12 默认以 2048 × 864、40 次自适应采样、AgX 输出 16 位 PNG。仅打开不需执行任何脚本。南檐工程为本轮 Cloud 内存卷上的 259,622 字节相对链接文件，SHA-256 为 `885438d922fa0c7327eed557bbd23c5c54826f74656ecedcc533dad37015147d`。两个新进程分别核验过 4 份链接、8 台相机、390 个北大楼对象和 4,803,994 个三角面。该统计不含单独的七棵树。Gulou-Portico.blend 保留底色修正之前的状态。

复建时 D 为[整校材质](atelier-06.md)最后一步的文件夹，根目录保留静态工程对应的 .atelier.json，R 为新建的空文件夹。重开与拍摄需要脚本同时生成的 .settings.json 和 .portico.json。所有结果写入新路径，先前的 .blend 和贴图不变。

~~~bash
s=campuses/gulou/campus6
bp=.venv-bpy/bin/python
py=.venv/bin/python
file="$D/Gulou-South.blend"
for step in make check reopen
do
  "$bp" -I "$s/porchdesk6.py" "$step" "$file"
done
views=(threshold latch sprig date reading motto corridor star)
common=(--width 768 --samples 8 --threads 2 --names "${views[@]}")
"$bp" -I "$s/portico6.py" "$D" "$R/old" --original --grove --retake control --card \
    --azimuth -48 --elevation 36 --angle 1.12 --sky .154 --ev .12 "${common[@]}"
"$bp" -I "$s/porchdesk6.py" render "$file" --output "$R/south" "${common[@]}"
"$py" -I "$s/porchbook6.py" "$R/South.html" "$D/Gulou-South.portico.json" --original "$R/old" --treated "$R/south"
node "$s/twilightcheck6.cjs" "$R/South.html" "$R/browser"
~~~

复核初次曝光时关闭 `--grove`、`--card` 和 `--original`，用 704 宽、8 次采样和默认光照。依次不加调光参数、只加 `--without "Fanlight bounce"`、只加 `--without "Seminar daylight"`、只加 `--retake intermediate`。太阳方向试验用 Embree 4 编译 porticosun6.cpp，运行 porticosun6.py，依次传入 H 版摄影几何目录、十四机位对照的相机目录、编译产物和新的输出目录。

## 楼板和匾额

![阅读室与匾额材质返修](../../../docs/evidence/campus-06/PlasterGilt.jpg)

从阅读室相机向画面顶部发射射线，命中了 `gulou_bld_north_lobby_corridor_stone`。来自 `north_wings.py` 的同一张网格既包含楼板、楼梯和收边，也有楼板底面。刷层用几何法线与高度筛选。仅当法线 Z 分量小于 −0.88 且距 4.353 m 不足 16 mm 时加入新刷层。三个金饰槽另做漆面与稀疏褪色，磨损分布没有实测依据。该方案已在走廊、阅览室和匾额的同机位渲染中检查。

推荐打开 **Gulou-South-Finish.blend**。它与上面的 South 使用同一批链接库，另有[独立的回读记录](../../../docs/evidence/campus-06/Gulou-South-Finish.portico.json)，270,485 字节，SHA-256 为 `8091b9d7b523687fec4b876d7a0b559ee2e279053d03343b5503b2d0fe4c7f22`。复建时用 `Gulou-South-Finish` 作文件名，给 porchdesk6.py 的 make 步骤加上 `--paint`。所有相机都用同一套较小的补光面。对照中一侧使用初版的表面，另一侧重开新工程实拍，逐图核对摄像机矩阵、焦距、模型清单、树、光源和采样设置。画面不含学校现场照片。

首遍浏览页为 Gulou-PorchProve.html，2,475,142 字节，内置刷层调整前 8 对 Cycles JPEG 原图，768 × 324。Chromium 桌面、手机、窄屏和横屏分别检查切换、拖动、缩放和全屏。桌面全部 16 个下载的字节数和 SHA-256 与原始文件一致。本页仅在 Cloud。Gulou-South 和 Gulou-South-Finish 都是可选的近景工程，未覆盖校园库或以往影片。

底图来自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。材质样本来自 [Poly Haven](https://polyhaven.com/license)，按 CC0 授权，详见[清单](../campus6/patina6.json)。

## 八组修订对照

[下载离线浏览页](../../../docs/evidence/campus-06/South08.html) · [成像清单](../../../docs/evidence/campus-06/South08.json)

把 HTML 保存到本地，用浏览器单独打开即可。左侧初版，右侧含刷层和金漆修订。按 3 看题字，按 6 看星饰，按 8 看阅览室。D 或 N 单看片，S 回到对照。1:1 和 2× 按 CSS 像素计，点“看细部”会给较小的图预留平移范围。

本版用前述 768 × 324、每像素 8 次采样的两组 Cycles 成像。用 `porchbook6.py` 绑定时加 `--width 704`，嵌入 704 × 297 WebP，页长 711,168 字节，SHA-256 为 `24c20b6c3540d1c6815f701463813ceed201e5ba746da136a46bb0b8178bae2b`。重新执行浏览器验收，四种视口通过，桌面保存 16 个 WebP 并逐项核对摘要。小图适合观察大面积变化，精查金属边缘请重开 Blender 工程渲染原尺寸。
