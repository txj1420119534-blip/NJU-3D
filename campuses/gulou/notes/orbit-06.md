# 鼓楼六稿 · 在电影里转过身

在汉口路校门前向上看，转身望中大路。在大礼堂池座面向银幕，再回头看楼座。十二个全景都借用电影里的真实摄影机位置。镜头停在原地，转动视线时能看见电影画框之外的场景。要连续走动，请另用整校三维沙盘。

## 操作

单页版可在现代浏览器中断网打开。按住拖动或用方向键转头，滚轮、双指或加减键调整视角。按 M 在地图上换位置，方括号跳转上一个或下一个机位。R 回到该帧的拍摄方向，N 朝格网北。H 收起界面，F 全屏。文件地址后附 `#9` 会从大礼堂池座打开。每个地点显示正片时间码，最后两位是 24 格制的帧号。

| 站 | 取景 | 正片帧 | 可以核对的地方 |
| ---: | --- | ---: | --- |
| 01 | 汉口路校门 | 0481 | 门柱后面的空间、街面和中大路起点 |
| 02 | 中大路 | 0795 | 梧桐、单车、落叶与道路宽度 |
| 03 | 拉贝旧居 | 1960 | 入口双柱与阳台、院墙和园内树冠 |
| 04 | 校史博物馆 | 1540 | 展柜与中间过道 |
| 05 | 钟亭与小礼拜堂 | 0995 | 钟亭在坡道上的位置 |
| 06 | 天文楼上空 | 2370 | 三座观测设施、路网和运动场 |
| 07 | 郑钢楼 | 3015 | 门廊柱脚和台阶的高差 |
| 08 | 大礼堂 | 4036 | 屋顶曲线与台阶前的小径 |
| 09 | 大礼堂池座 | 4230 | 银幕、舞台、边廊与楼座 |
| 10 | 北大楼前 | 4596 | 草坪与塔身的远近 |
| 11 | 北大楼门厅 | 5155 | 门楣、室内走道和门外的来路 |
| 12 | 北大楼阅览室 | 5445 | 灯下的桌面、书柜和窗外 |

站序是观赏顺序。第六站在空中。第三站叠加[拉贝旧居庭院](courtyard-06.md)，按旧图和全景推定部分构件。第四站及最后两站的展陈、装饰和用途含推定。第九站放映内容为模型自摄。每一站只有一个光心，切到另一站时不会模拟相邻空间之间的行走。

## 取景方法

取每个选定帧的世界坐标、时间和光照。朝北、东、南、西、天顶、地面布置六个共心针孔机位，单独计算遮挡、材质、枝叶和照明。骑行者、落叶和银幕内容按原时间锁定。六个面的中心焦距相当于有效面宽的一半。将四周的额外射线一起保留，避免独立色彩和抗锯齿在面边缘产生明显断线。在实际重叠区域按方向取样、在线性光下接合，并给浏览器的双线性采样留下边缘。全景的初始方向与电影一致，纵向视角默认 64°。景深、视角和宽屏电影不同。

浏览器端首选 WebGL，失去三维上下文时用 Canvas 在 CPU 上投射。高分辨率图集逐站解码。地图和取景表共享 EPSG:32650 格网，X 向东、Y 向北。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，地图衍生数据按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。

## 重建与复查

沿用[正片](camera-06.md)、[庭院](courtyard-06.md)的环境、场景、摄影机、灯光与动作资产。需要与当前场景匹配的光照场和放映文件。下例中的 WORK 为总装输出目录，out 选一个新目录。EMBREE_INCLUDE 指向含 embree4 子目录的头文件目录。

~~~bash
mkdir -p "$out"
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -Wall -Wextra \
    -I"$EMBREE_INCLUDE" "$s/sphere6.cpp" -l:libembree4.so.4 -o "$out/sphere6"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=passive
"$py" -I "$s/planprint6.py" "$WORK" "$take" "$out/plan.json"
"$py" -I "$s/rotunda6.py" "$WORK" "$maps" "$field" "$take" "$out/sphere6" \
    "$WORK/bike/rider.bin" "$WORK/autumn/drop.txt" "$out/contact" --courtyard "$yard" \
    --side 224 --border 8 --samples 2 --proof
"$py" -I "$s/apron6.py" "$take" "$out/gallery" "$out/contact" --proof
"$py" -I "$s/orbit6.py" "$out/gallery" "$take" "$out/plan.json" "$out/Orbit.html" --proof
logs=()
for mode in desktop phone canvas pocket; do
    node "$s/pancheck6.cjs" "$out/Orbit.html" "$out/check-$mode" "$mode"
    logs+=("$out/check-$mode/$mode-check.json")
done
"$py" -I "$s/viewrays6.py" "$out/gallery" "$out/Orbit.html" "$out/rays.json" "${logs[@]}"
~~~

出正式版时把三处 `--proof` 去掉，改用新的输出位置。每个面至少 1024 像素宽，边界至少 16 像素，采样至少 4 次。可分别用 `--first` 和 `--last` 分批渲染。把各批目录同时传给 apron6.py 时，图集位置、相机、场景与质量必须一致。

在浏览器中回读画布像素，另用旋转矩阵逐点重建射线，与同一组已编码图集比较。低分辨率联调在桌面测到 12 站、21 个朝向、3,927 个点，手机 CPU 模拟测到 7 站、10 个朝向、1,870 个点。各视图的平均绝对通道差中，最大值分别为 0.0196 和 0.0303，按 0 至 255 计。查看了地图、博物馆展柜、北大楼门厅、中大路、窄屏阅览室和上下转头的测试图。第三站在后续独立试拍中加入了修订庭院，另核对了六个方向。该测试只验证浏览器和取景换算是否一致，无法证明场景符合实测或所有移动设备表现相同。

## 2026-12-30 十二站正式版

[大礼堂屏幕与池座](../../../docs/evidence/campus-06/immersive.jpg) · [放映厅入口](../../../docs/evidence/campus-06/lobby.jpg)

共渲染 72 个面。每面有效 1280 × 1280，边缘另留 24 像素，逐像素 5 个采样。逐站在桌面上用 WebGL 和 Canvas 各看 21 个方向，在两种手机模拟模式各看 10 个方向。合计对照 11,594 条射线。各视图平均绝对通道差的最大值为 0.0606，按 8 位码值计。检查了 48 张截图，含画面边缘、天顶、俯视、地图与窄屏菜单。此处检查的是投影与图集的一致性。树冠遮挡、未实测室内和地理定位仍沿用六稿的误差边界。

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| Gulou-360.html | 56239073 | 7f613867bc1328de05f712d81227adc0d6c89d758cc635979b6f21b53690bd86 |
| Gulou-06-Tour.zip | 142831640 | 64fc8012a36d45dac97629507f569fa9b5285c923a75d1a59bcf275d63279830 |

### 整套离线放映

在空目录解开 Tour，保持文件名不变，用浏览器打开 index.html。播放器可以跳到同帧的三维场景。若移动浏览器不能读取同目录文件，请单独打开全景 HTML 或直接播放 MP4。沙盘的室内简模、树叶和运动细节有取舍。投影光照、景深和材质以影片为准。

本包使用[放映拷贝](screen-06.md)、[雨歇](rain-06.md)、字幕、十二站全景、[摄影图册](stills-06.md)、[新旧对照](pairs-06.md)和[随片沙盘](walk-06.md)。沙盘需选用含庭院、窗边布景、闭门、骑行和行人地面修订的 moving 版。外部传入的两个封面分别为北大楼秋景和蓝调校门的模型实渲。脚本还会读取相关输入的同名验收文件。

~~~bash
"$py" -I "$s/tour6.py" --linked "$take" "$out/Screen.html" "$out/Gulou.mp4" \
    "$out/Gulou-360.html" "$out/gallery" "$out/Gulou-Prints.html" "$moving" \
    "$out/Gulou-06-Compare.html" "$cover" "$gate_blue" "$out/Gulou-06-Tour.zip" \
    --rain "$out/Dusk.mp4" --guide "$out/Gulou-06-Guide.zh.srt"
mkdir "$out/tour"
unzip -nq "$out/Gulou-06-Tour.zip" -d "$out/tour"
(cd "$out/tour" && sha256sum -c SHA256SUMS.txt)
node "$s/tourcheck6.cjs" "$out/tour" "$out/Gulou-06-Tour.json" "$out/check-tour"
~~~

压缩包有 9 个内容文件及 1 张校验表。分别在 1440 × 900、390 × 844、320 × 694 视口核对 72 个本地链接。桌面实际跳转 6 次，含汉口路校门、正片返回中大路、大礼堂全景、旧居照片和礼堂新旧对照。320 像素触屏另在 F4901 测试从正片进入沙盘再返回。看过本组 17 张页面截图。文件与交付机器分开校验，未做真机测试。

上述验收由浏览器读取压缩包解出的本地文件，拦截请求并按视频字节区间返回内容。另用受管 Chromium 直接访问 file URL 时，浏览器策略返回 ERR_BLOCKED_BY_ADMINISTRATOR。没有更改安全策略。此环境中的测试覆盖页面逻辑与断网播放，无法替其他浏览器保证本地文件访问权限。

### 从交付目录还原整包

整包和 6 份内容在交付目录重复。为节约磁盘，额外保留 9,885,109 字节的 `Gulou-Tour-Parts.zip`，SHA-256 为 `321a194cb894fe8746043a7a09d0ed9f74ba19e77e13b372ad8a700bc2222528`。其中有目录页、带联动的放映页、校验表和沙盘相对前版新增的窗边布景等数据。此小包不能单独观看。

在同一目录保留下列九个文件。它们都可以脱离渲染缓存使用。

* `Gulou-Tour-Parts.zip`、`Gulou-06-Tour.json`、`Gulou-FilmMap.html`
* `Gulou.mp4`、`Dusk.mp4`、`Gulou-06-Guide.zh.srt`
* `Gulou-360.html`、`Gulou-Prints.html`、`Gulou-06-Compare.html`

在仓库根目录运行以下命令，最后一个参数须是未占用的新路径。

~~~bash
.venv/bin/python -I campuses/gulou/campus6/tourcopy6.py restore \
    build/gulou/six/delivery Gulou-06-Tour-restored.zip
sha256sum Gulou-06-Tour-restored.zip
~~~

脚本只用 Python 标准库，先验收输入版本和还原出的网格，最后核对包内 10 项及整包的 SHA-256。实测 Python 3.12.14、zlib 1.3.2，恢复文件共 142,831,640 字节，SHA-256 为 `64fc8012a36d45dac97629507f569fa9b5285c923a75d1a59bcf275d63279830`。用 cmp 逐字节复核与原包一致。其他压缩库版本可能生成不同字节，请以上述版本复验。Git 只保留程序、说明和可公开的小型样片，恢复仍需交付目录内的本地文件。
