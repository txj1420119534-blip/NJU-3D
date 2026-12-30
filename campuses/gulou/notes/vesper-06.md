# 暮色到北园 · 七次同机位复拍

[下载日夜对照页](../../../docs/evidence/campus-06/Light.html)，在浏览器中打开。按「同机位」拖动分界，按「看细部」检查局部，选「存日景」或「存暮色」取出单张 WebP。Git 版宽 1536 像素。4K 版的参数和复建方法见本页末尾。

## 南草坪的傍晚

从[2017 年 9 月的实景 W47](lawn-06.md)取草坪视点。相机离地约 1.51 米，用 36 毫米宽的片门和 29.237 毫米镜头。沿用同一幅地形、铺地、爬山虎、35 处树木调整和 8 个虚构行人。行人的位置在两次曝光间固定，便于看路面接触和遮挡。天色、亮灯房间、镜外补光和湿度按叙事情景设定。W47 是白天的构图参考，未测量傍晚照度或拍摄当夜实景。

![左栏试拍，右栏调整，依次为整幅、远楼与门前](../../../docs/evidence/campus-06/vesper.jpg)

第一排左侧为初拍 A，768 × 576，4 次采样。行人和树篱靠得很近，路灯倒影颗粒明显。右侧选 F 缩小。下两排均为 C 与 F 的 1536 × 1152 原幅局部，使用同一套相机参数，各 6 次采样。上排适合看构图和整体调子，局部以两排原幅为准。

* C 按北园两座灯柱共六个灯头的位置计算湿路反光。镜面方向按实际路面法向、积水和波纹变化，路面至灯具再发射可见性测试射线。人物脚下由鞋底射线决定接触暗部。
* D 检查窗棂时发现远楼灯带跨过楼板。将北侧街区三角面还原为 54 条正面带窗、22 块侧面和顶层幕墙、112 块住宅窗面。按各自水平轴和幕墙分格分配室内照明，厚度方向的窄边和水平封口不发光。两面玻璃可能来自同一件窗构件，统计不代表房间数。
* E 把每盏灯周围的散射限制在五米以内，按相机实际击中深度截断积分，再检查散射点到光源的遮挡。调整行人身后的暖色反光板和东侧天光。反光板仅作摄影补光，未增加校内设施。
* F 将远楼机房压暗，减少亮窗，保持楼檐和红星的明暗关系。远楼高度、室内布置和城市天际线仍需后续测绘。

对 C 至 F 的原始 RGB 分别核验像素摘要，四次的 16 项机位记录全同。以下为 Pillow 转 L 后的均值，量程 0–255。坐标用左上起点、右下开区间。用于定位差异，不能当作现场亮度。

| 区域与像素范围 | C | D | E | F |
| --- | ---: | ---: | ---: | ---: |
| 远楼 (514,344)–(630,535) | 100.01 | 96.03 | 96.03 | 91.15 |
| 塔身上部 (687,435)–(841,603) | 61.39 | 60.50 | 60.50 | 59.88 |
| 路右行人 (864,860)–(1004,985) | 57.07 | 57.07 | 59.89 | 59.89 |
| 灯下枝叶 (618,783)–(904,889) | 61.14 | 61.14 | 64.96 | 64.96 |

F 试拍像素 SHA-256 为 `3f758d2e6c8a2e9f0fce1902c5d83145a4bb1a992b204f7a13fe06f70f47a3a1`。单线程 CPU 实测约 175 秒，另有动画并行。通过新开关隔离北园渲染，按原参数重编译[《雨歇》](rain-06.md)的普通版本并与该片所用程序比对，二进制 SHA-256 均为 `d4682aa619c47f2c11acea00fce12b3dd4630bd1af89454ebe912c87cb07c499`。

## 复拍方法

在仓库根目录运行，先按[夏景](lawn-06.md)备好 W47 造景目录 lawn，按[雨歇](rain-06.md)备好 light、配对的 WORK、maps、field 和 Embree 4 的 headers。out 是有足够空间的新父目录，所有输出均需新路径。这里给出 F 的参数。普通夜景和电影没有启用本页的植被与灯光变体。

~~~bash
s=campuses/gulou/campus6
py=.venv/bin/python
export OMP_NUM_THREADS=1 OMP_WAIT_POLICY=passive GOMP_SPINCOUNT=0
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -I"$headers" \
   -DNJU_DUSK_BATCH -DNJU_DUSK_LIGHTS "$s/vesper6.cpp" -l:libembree4.so.4 -o "$out/vesper"
shot=("$py" -I "$s/vesper6.py" "$WORK" "$maps" "$field" "$light" "$lawn" "$out/vesper")
film=(--ev 1.08 --hour .20 --balance -.19 --chroma 1.11 --wet .91)
"${shot[@]}" "$out/test" --width 1536 --samples 6 "${film[@]}"
~~~

原始图、衍生局部和测量值均来自鼓楼第六稿。保持 `dev/gulou/campus-06`，基线 `6a90283`，前序检查点 `462fa67`。北大楼局部格网及资料误差见[测绘记录](survey-06.md)。本页的夕景暂供离线渲染，不含 Unity 或 UE5 运行时的雾与反射实现。

## 原幅检查

![红星和南草坪行人，左为夏日，右为暮色](../../../docs/evidence/campus-06/fold.jpg)

两张原片均为 3840 × 2880，焦距 29.2372 毫米，光圈 f/5.6，场景时钟 10.25 秒。相机相对草坪高 1.514 米。沿用[夏景](lawn-06.md)的三维植物、草坪和八位虚构行人。第一排从 (1548,865) 开始，各裁 840 × 452 像素。第二排从 (1851,1980) 开始，各裁 840 × 434 像素。发布图只做并排与 JPEG 编码。可以比较瓦当棱线、星体折面、窗框、发梢、背包和三头灯之间的遮挡。人物为静态造型，近看手部、脸和衣褶仍有简化。

| 场景 | 每像素采样 | 解码后 RGB 像素的 SHA-256 |
| --- | ---: | --- |
| 夏日 | 22 | `9b76eb89a7f61b9ca99af8165199a47ba5a412e52b8b9690c703a617aea86829` |
| 暮色 | 36 | `c503e7562b1def76b40b653a48c54c3ba20535890951750cc8c7222143f56982` |

暮色原片在单个 CPU 线程上运行约 72 分钟，期间有其他渲染。程序重新发射主光线，在新天空和灯光条件下计算材质、阴影、湿路高光和反射。太阳高度、雨量、窗后灯光和道路厚度为场景推定。画面参考 Johnson0323 于 2017 年 9 月拍摄的[北大楼](https://commons.wikimedia.org/wiki/File:The_zhongshan_building_in_nanjing_university.jpg)（[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)）。背景地图与衍生数据来自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，适用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。

## 七处取景试验

沿用上面的变量。sun 目录含完整夏景 ceramic.png 和对应清单，day 指向[三十张剧照](stills-06.md)的 PNG 与 JSON 目录。take 为正片机位目录，dusk 是[《雨歇》](rain-06.md)的普通 eventide6 程序。六个秋景机位需按原幅比例分两批曝光。夏日与傍晚选择等宽原图，另外六个夜景先拍 768 像素样张。所有输出放入新目录。

~~~bash
"${shot[@]}" "$out/even" --width 3840 --samples 36 "${film[@]}" --sun "$sun/ceramic.json"
pair=("$py" -I "$s/bluephoto6.py" "$WORK" "$maps" "$field" "$take" "$light" "$dusk")
"${pair[@]}" "$out/flat" gate library steps north --width 768 --passes 4 --against "$day"
"${pair[@]}" "$out/wide" museum hall --wide --width 768 --passes 4 --against "$day"
"$py" -I "$s/twilight6.py" "$day" "$sun" "$out/flat" "$out/wide" "$out/even" "$out/LightTrial.html" --width 768
node "$s/twilightcheck6.cjs" "$out/LightTrial.html" "$out/screens"
~~~

对照页按逐张清单校验场景与镜头。拖动分界时只改变可见宽度，原始左右图不做几何变换来对齐。七组均逐一查看，使用本机 Playwright 和 Chromium 做离线测试。浏览器直接拦截测试网址，返回交付文件的原始字节，不连接网络。分别检查了 1440 × 900、390 × 844、320 × 694 和 667 × 375 四种窗口，包括换景、滑块、放大、全屏与下载。桌面下载的 14 个 WebP 逐一比对了摘要。横屏版初次试拍选景后会停留在缩略图处，已改为将选中的照片移回视口。没有在不同厂商手机或操作系统上实测。

## 额外灯光与反射

![左图为入口已有灯光，右图为屋面加光试拍，先校史博物馆后大礼堂](../../../docs/evidence/campus-06/raking.jpg)

校史博物馆用原图书馆的位置，区别于东大楼科学馆。它的深色屋面在原灯光下与身后教学楼接近。礼堂的山墙和入口也失去了层次。上图两列均为 768 × 324 试拍，假定相同的天色、镜头、曝光和天气。右侧在原有 397 盏光源外增加 7 个摄影灯，启用下面的灯光反射计算。A 有一处很硬的光斑落在左侧瓦面，B 把补光范围放宽后照到了后楼。C 限制两盏灯的范围，保留檐口下的阴影和瓦面冷色。礼堂红门和台阶采用首次试拍的补光，A、B、C 的礼堂试片像素相同。布光服务于电影取景，不能据此在现场安放灯具。

湿地面反射到很小的灯头时，20 次采样的 4K 图片上仍可见成串的亮点。保留旧版，单独计算湿地面射线击中发光灯具时返回的高光贡献。在计算空气衰减以后、曝光和调色以前，沿像素行、列各交换至多 6 像素的这部分光。交换时检查同一实例、材质类别、表面法向和切面距离。每一对样本权重对称，遇到台阶、路缘或遮挡就停止。没有在成图上涂抹、减去整段反射或给字牌锐化。台阶立面、建筑物倒影和直接照明不参与交换。极小的 RGB 码值差别可能来自编译器和镜头散射。

复核过的两轴、无边界与四种边界合成试验共 10 组。单线程和三线程结果相同。三处 768 像素试片中，汉口路门额、图书馆馆名和教学楼台阶见证区的最大 RGB 码值差分别是 1、0、0。按原参数重编译《雨歇》和 W47 暮色版的程序，两者分别与之前的二进制逐字节一致。另见[《北园初灯》运动试拍](northlight-06.md)。

~~~bash
base=(-std=c++17 -O3 -march=native -ffast-math -fopenmp -Wall -Wextra -I"$headers")
g++ "${base[@]}" "$s/poolcheck6.cpp" -l:libembree4.so.4 -o "$out/poolcheck"
OMP_NUM_THREADS=1 "$out/poolcheck" > "$out/one.log"
OMP_NUM_THREADS=3 "$out/poolcheck" > "$out/three.log"
cmp "$out/one.log" "$out/three.log"
g++ "${base[@]}" -DNJU_DUSK_BATCH -DNJU_DUSK_LIGHTS -DNJU_WET_SILVER \
  "$s/eventide6.cpp" -l:libembree4.so.4 -o "$out/wet"
"$py" -I "$s/footlights6.py" "$WORK" "$light" "$out/bounce" --feather --flag
wide=("$py" -I "$s/bluephoto6.py" "$WORK" "$maps" "$field" "$take" "$out/bounce" "$out/wet")
flat=("$py" -I "$s/bluephoto6.py" "$WORK" "$maps" "$field" "$take" "$light" "$out/wet")
tone=(--hour .075 --ev .96 --balance -.092 --chroma 1.021)
"${wide[@]}" "$out/fill" museum hall --wide --width 768 --passes 4 --against "$day" "${tone[@]}"
"${flat[@]}" "$out/wet-test" gate library steps --width 768 --passes 4 --against "$day"
"$py" -I "$s/poolmeter6.py" "$out/flat" "$out/wet-test" "$out/water"
~~~

以上所有程序均为第六稿的离线计算。试验期间与宽银幕骑行片共享 4 核 CPU 额度，分开运行单个灯光试验。磁盘不足，原始试片和不同的光照分支在临时工作区，Git 保留程序和对比图。

## 4K 路面

![三处湿地面，左列是原始结果，右列只改变路面反射的小灯高光](../../../docs/evidence/campus-06/pools.jpg)

三对影像采用相同的 3840 × 2160 画幅、几何、天气、相机和每像素 20 次采样。为隔离本次改动，校门的两张照片都保留[标线修正](hankou-06.md)以前的高度。每格按原像素截取 592 × 248，源图依次为汉口路校门、图书馆、教学楼大台阶。亮点统计为比 3 × 3 中值高至少 12 个灰度级的像素，按 8 位亮度计。统计区域与图示裁切范围不同，像素坐标见 [poolmeter6.py](../campus6/poolmeter6.py)。这个量能测出小灯倒影对局部反差的影响，也可能包含真实的高频纹理。

| 路面 | 区域像素 | 原亮点 → 新亮点 | 对中值的均方根差 | 平均亮度 |
| --- | ---: | ---: | ---: | ---: |
| 门前 | 63,375 | 6,411 → 0 | 10.034 → 1.603 | 60.73 → 61.20 |
| 图书馆 | 86,940 | 4,777 → 26 | 5.224 → 2.384 | 91.30 → 91.45 |
| 教学楼 | 78,873 | 14,452 → 0 | 9.345 → 1.227 | 47.28 → 47.78 |

门额、馆名与台阶立面三个对照区内的 RGB 码值均未改变。共 116,323 个灯具反射命中，60 轮逐轮汇总的高光能量相对差都小于 3.73 × 10⁻⁹。能量检查发生在映射到 8 位输出之前。三张新版单线程共 69 分 39 秒，期间另有运动摄影。原始图片均已查看，放大检查了地面接缝、深浅水区、窗影和台阶边缘。图示 JPEG 的 SHA-256 为 `a153413c6deb01b74fe26e5a5ded09d48538008565761a2911814ed5ee7c44c7`。

~~~bash
"${pair[@]}" "$out/before" gate library steps north --width 3840 --passes 20 --against "$day"
"${flat[@]}" "$out/after" gate library steps --width 3840 --passes 20 --against "$day"
"$py" -I "$s/poolmeter6.py" "$out/before" "$out/after" "$out/pools"
~~~

## 两部对照页

![校史博物馆与大礼堂，日景和暮色](../../../docs/evidence/campus-06/Colonnade.jpg)

日景与夜景分别由三维场景实渲。照片的原姿态、焦距、对焦、光圈、时钟、几何数据摘要和解码像素摘要经过逐对核验。校门一栏采用[白线和黄线贴地修正后的两次拍摄](hankou-06.md)，保留了未修订的原始底片。以下均按每像素采样数记录。焦距按 36 毫米片门宽度计算。

| 拍摄位置 | 原始片幅 | 毫米 | 日 | 暮 |
| --- | --- | ---: | ---: | ---: |
| 北大楼南草坪 | 3840 × 2880 | 29.237 | 22 | 36 |
| 汉口路校门 | 3840 × 2160 | 24.782 | 16 | 20 |
| 图书馆 | 3840 × 2160 | 22.097 | 16 | 20 |
| 校史博物馆 | 3840 × 1620 | 37.683 | 16 | 20 |
| 郑钢楼台阶 | 3840 × 2160 | 25.826 | 16 | 20 |
| 大礼堂 | 3840 × 1620 | 34.348 | 16 | 20 |
| 北大楼塔身 | 3840 × 2160 | 9.230 | 20 | 20 |

实际看过七组全幅图和缩放后的对照，裁取校史博物馆上层格窗、礼堂门环和青砖原像素。上层亮窗还显得均匀，玻璃后的明暗按窗格估计，远楼开灯规律来自程序。礼堂入口中间门敞开，能看见门内的墙裙，暮色中纵深较弱。校史博物馆、大礼堂两次暮色拍摄共用约 25 分钟，单线程同时另有影片拍摄。两张成图的 SHA-256 分别为 `968994275acfb35a62b52a67a6cf5e900ee0bb92e0a94c657986d9bc82df1d5e` 和 `057e3cea6faf36a7e71e2171541f3038cd5aefd6ba61295371252b73d780184a`。

两个版本各在离线的 Chromium 中验证 1440 × 900、390 × 844、320 × 690、667 × 375 四种视口。共切换 56 组，验证拖动、缩放、复位和全屏。每次仅请求 HTML 本身。桌面各从按钮另存 14 张 WebP，均与嵌入数据的 SHA-256 相符。4K 版复验 90 秒，缩小版 51 秒。手机视口是模拟测试。网页内的图经过 WebP 编码，保存时不会再编码一次。

* [Light.html](../../../docs/evidence/campus-06/Light.html) 共 3,323,803 字节，`c8ca2985754e8e96223ac66511b5c9f886c75c3b43826c9da6f02c6c96cdcf6b`，附[逐张记录](../../../docs/evidence/campus-06/Light.json)。
* Gulou-Light.html 共 22,559,341 字节，`6de7c0301ad407bed1ed55378057be8008f9977f201fb960b331ea5e2f378f0b`。完整页面仅存于 Cloud 工作区，[逐张记录](../../../docs/evidence/campus-06/Gulou-Light.json)随源码发布。

### 从原始底片复建

在同一文件系统下操作。先按[汉口路修正](hankou-06.md)准备 day-gate、wet-gate 两个目录。下文复用上述灯光、剧照和输出目录。补齐其余照片时用硬链接，均为新名字。

~~~bash
"${wide[@]}" "$out/wide-final" museum hall --wide --width 3840 --passes 20 --against "$day" "${tone[@]}"
for id in 01-north 10-museum 13-library 19-steps 24-hall; do
  ln "$day/$id".{png,json} "$out/day-gate/"
done
ln "$out/after/"{steps,library}.{png,json} "$out/wet-gate/"
ln "$out/before/north".{png,json} "$out/wet-gate/"
sheet=("$py" -I "$s/twilight6.py" "$out/day-gate" "$sun" "$out/wet-gate" "$out/wide-final" "$out/even")
"${sheet[@]}" "$out/Gulou-Light.html" --width 3840
"${sheet[@]}" "$out/Light.html" --width 1536
for id in Gulou-Light Light; do
  node "$s/twilightcheck6.cjs" "$out/$id.html" "$out/$id-check"
done
~~~
