# 鼓楼六稿 · 离线三维沙盘《梧桐深处》

用支持 DecompressionStream 的现代浏览器打开单个 Gulou-06.html。模型、索引、字体回退规则、着色器、步行网格、动画和两次放映的画面都随页面提供。无需服务器。帮助面板中两个资料链接仅在主动访问时使用网络。

默认优先使用硬件 WebGL 2。没有 WebGL 2 或识别到纯软件驱动时，页面改用内置的 CPU 三角形绘制器。两种模式共用三维模型和导航，分别处理近面裁切、深度、选取、阴影和室内放映。CPU 模式缩小绘制分辨率，运算密集时建议先暂停跟拍再切镜。若设备错误报告图形能力，可在地址末尾加入 `#cpu` 后重新加载。支持 WebGL 2 的设备可用 `#webgl` 复核另一套光照。

## 浏览

- 沙盘初始对准北园。拖动环绕，右键或双指平移，滚轮或捏合缩放。点击左上方的校名回到总览。右下平面图可按建筑轮廓选择地点。
- 按 F 搜楼名，或打开“找地点”。选定建筑后可到楼前，落点优先保证能走回公共地面并能看见目标。对于门向待核或场地狭窄的楼，这个位置可能在斜侧。楼名沿用资料索引，未署名的楼以编号代替。
- 步行时按 W A S D 或方向键移动，按住 Shift 加快。触屏用左下摇杆，拖动画面转身。按 1、2、3 切换沙盘、步行、跟拍。按 H 可隐藏或恢复工具。
- 跟拍提供电影中 52 组摄影机轨迹，空格控制暂停，拖动时间条可停在任意帧。第 6 至 8 镜有骑车和落叶，第 43 至 46 镜为礼堂，第 48 镜走过两段室外石阶进北大楼。跟拍按时钟采样。设备慢时会跳过中间画面，检查逐帧运动请看影片。
- 晨光、晴昼和斜阳用于检查空间关系。实时版独立计算阴影、材质和景深以外的空气效果。它简化了树冠、远处轮廓与室内细部，也未嵌入影片的声音。建议使用有硬件图形加速的桌面设备。

## 从总装打包

先按[摄影记录](camera-06.md)生成 WORK 下的全量网格、摄影轨迹 take、风场 autumn、骑行 bike 和 take/lamp。各卷的摄影机表须来自同一次定剪。使用仓库的 GIS Python、NumPy、SciPy、Embree 4 和 C++17。头文件安装在别处时令 EMBREE_INCLUDE 指向包含 embree4 的目录。下例使用新的输出目录，保留已验证的旧文件。

```bash
set -euo pipefail
s=campuses/gulou/campus6
py=.venv/bin/python
v="$WORK/viewer"
mkdir "$v"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
headers=${EMBREE_INCLUDE:-/usr/include}
if [[ ! -f "$headers/embree4/rtcore.h" ]]; then headers="$WORK/includes/usr/include"; fi
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -Wall -Wextra \
    -I"$headers" "$s/walkmesh6.cpp" -l:libembree4.so.4 -o "$v/walkmesh"
"$py" -I "$s/miniature6.py" "$WORK" "$take" "$v/mesh.z"
"$py" -I "$s/walkmesh6.py" "$WORK" "$take" "$v/height.bin" "$v/floor.z" --ray "$v/walkmesh"
"$py" -I "$s/reach6.py" "$v/floor.z" "$v/mesh.z" "$v/landings.json" \
    --check "$WORK/negative_check" --stage "$WORK"
"$py" -I "$s/view6.py" "$WORK" "$take" "$v/mesh.z" "$v/floor.z" \
    "$WORK/autumn" "$WORK/bike" "$v/Gulou-06.html" --landings "$v/landings.json"
```

浏览测试可在有 Node.js、Playwright 和 Chromium 的环境下运行。环境变量 CHROME 可选择浏览器可执行文件。测试以断网模式读取打包页面的实际字节，记录屏幕尺寸、场景帧号、画面、绘制统计、网络请求和页面错误。desktop 检查选楼、键盘移动、光线切换、跟拍和章节跳转，mobile 使用触屏尺寸和横竖屏切换。两个报告目录必须不存在。测试不代替手机或 Unity、UE5 的实机复核。

```bash
node "$s/rehearse6.cjs" "$v/Gulou-06.html" "$v/desktop" desktop
node "$s/rehearse6.cjs" "$v/Gulou-06.html" "$v/mobile" mobile
BACKEND=webgl node "$s/rehearse6.cjs" "$v/Gulou-06.html" "$v/graphics" screen
```

## 尺度与局限

本地东、北、上三轴均以米计，详见[测绘记录](survey-06.md)。运行版每个原型按自身包围盒量化坐标，实例保留仿射变换。共享 906 组静态网格，10,401 个实例。全量影视总装与实时版的树木细节、对象数不同。大树近景保留原有枝杈和部分叶簇，远景采用按树冠形状拟合的简化网格。

首次瘦身时，北大楼门厅匾额的小笔画被当成琐碎物件剔除。修订后的导出器对文字和碑刻保留完整几何。关闭网络并复查第 35 镜东大楼题字、第 48 镜 F4980 和 F5160 的“飲水思源”。在 1216 × 720 的桌面测试中，用正中的 (608, 360) 真实读取画面深度缓冲配套的选取编号，命中北大楼。一步前移 0.249 m。桌面场景检查包括 18 幅截图，另查阅览列表、导览图和南北朝向。

地面网格为 4,441 × 4,866，格距 0.20 m，高度分辨率 0.005 m。以总装中的真实三角形为求交对象。排除池水、顶空不足与肩宽探针受阻的点。台阶鼻口恰好命中圆角时，进一步查找两侧的水平踏面。访客眼高 1.61 m，肩宽探针 0.424 m，竖直净空探针 1.81 m。相邻点可跨高差上限 0.25 m，移动再细分为不大于 0.074 m 的小步。摄影视线随镜头升降，与步行眼高有差异。

初版按外法线找落点，131 栋中 118 栋直接落在最大连通区。加入六种距离仍有两栋未接入。新版逐边检查格网四邻，排除斜穿墙角，最大连通区含 7,919,915 格。在此范围选 4,061 个候选取景点，用全量几何查验净空、身体、近裁切和画面中心归属。最终 131 个落点的中心射线均命中对应建筑。校门口至林荫道、北大楼石阶和走廊等六段共 1,230 个轨迹样本未命中阻塞格。测试按段进行，切镜之间没有假设一条连续的步行线。

地面只有一层。存在对着玻璃、绕树才能进门、窄门无法通过、门外有独立庭院、楼上只能跟拍等情况。导航用于审阅模型。可达性和净空数值只描述本次三维几何，现场门禁、无障碍设施和消防疏散均未核实。

地图及衍生数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。详见[资料与更新记录](survey-06.md)。

## 便携版复看

[五张断网截图](../../../docs/evidence/campus-06/walk.jpg)展示北大楼门前、进门、大礼堂楼座、室内与手机比例的林荫道。这次打包文件 27,828,821 字节，SHA-256 为 `4cf928f2af9ade8e9bcbca8c1ad3013ed274cd2c84ef1e10ab5f05fb6c18998e`。CPU 路径在桌面、390 × 844 和 844 × 390 下完成测试，收集 24 个状态。通过 Playwright 把整个 HTML 文件装入离线 Chromium，未请求网络资源，未出现页面异常。触屏尺寸试验中看到竖屏步行摇杆、平面索引、找楼列表和横竖屏跟拍。两次导览图按建筑中心取点均命中 131 栋。测试时按电影帧号核对跟拍时刻，未在实体手机上测量功耗或持续帧率。

本轮在四核 CPU 与电影实渲并行，桌面首次截图约 114 秒、移动约 131 秒，包含程序装入文件、解压、绘制和调度等待。使用有 GPU 的设备会走另一条绘制路径。工作区 16 GiB 内存，阶段盘点 build 共约 20.4 GiB，剩余约 2.1 GiB。运行版留在 Cloud，仓库只存生成器、操作说明和缩图。下一步用实机检查浏览器内存上限与操控延迟，再用同机位复核重要室内材质。

## 从影片走到实景机位

![拉贝旧居、校史馆东侧石狮、东大楼门贴、北大楼入口的三维跟拍](../../../docs/evidence/campus-06/retakes.jpg)

在《梧桐深处》联动版的地址末尾加 `#F3375` 可直达东大楼门前。帧号从 0 开始，不计片尾。沙盘能显示 5,742 个拍摄位置。按 2 落到附近合适的地面。俯瞰、楼上或狭窄空间中不能保证原地站立。切到跟拍，再按“正片”即可回到当前帧。单独打开 Gulou-FilmMap.html 也能跟拍，双向按钮只在放映合辑中出现。

Gulou-FilmMap 加入[拉贝旧居和庭院](courtyard-06.md)、[校史馆石狮和铭牌](entrance-06.md)、[东大楼内门](arts-06.md)和[带链条的自行车](lane-06.md)。按原片的 24 帧时间轴采样姿势。旧居替换沿用原建筑编号，跨墙的花木另归庭院。东大楼内门仅在 F3234 至 F3413 闭合。允许进入室内的自由步行一直使用开门版。实时版用内侧玻璃的后表面近似反射，保留玻璃后的印字。试装时两层玻璃遮住了门贴，处理后同时复查斜视和近景。影片中的反射仍用两面玻璃做光线追踪。

从[骑行](lane-06.md)的 person 文件所在目录和[旧居](courtyard-06.md)、[校史馆](entrance-06.md)、[东大楼](arts-06.md)各自的生成目录取得下列输入。保留主场景，另建中间目录。仅在三维和步行输入均未变动时可用 --reuse 给新页面复用网格。

~~~bash
: "${person:?rider.bin}" "${court:?courtyard.json 所在目录}"
: "${brass:?校史馆摄影层}" "${doors:?东大楼摄影层}"
"$py" -I "$s/reelmap6.py" "$WORK" "$take" "$WORK/autumn" "$(dirname "$person")" \
    "$court" "$brass" "$doors" "$v/film" "$v/Gulou-FilmMap.html" \
    "$v/walkmesh" "$WORK/negative_check"
node "$s/rehearse6.cjs" "$v/Gulou-FilmMap.html" "$v/looks" retakes
BACKEND=webgl node "$s/rehearse6.cjs" "$v/Gulou-FilmMap.html" "$v/webgl" retakes
~~~

首版复拍沙盘共 973 组网格、12,777 个静态实例。离线 HTML 为 32,854,459 字节，SHA-256 为 `bdea017b1291bc2c1c6e8d04ee9017cde124bffe378b4039276a3fde9f74e421`。已重算步行格网和 4,061 个候选落点，每处 495 次射线抽验。131 处选定的机位全部命中目标，六段 1,230 个测试点均可连续步行。在 Chromium 的 CPU 和 WebGL 两条路径上检查复拍，另用 CPU 检查桌面和触屏布局，共 42 个画面。两种路径从北大楼 F4901 切到步行时，平面位置保持，眼高降低约 5.17 毫米。此数只衡量两个虚拟视点的衔接。

放映测试看到了两处简化过重的细节。F0481 初次载入时校门前的斑马线跨到绿地上，且缺少花盆和护柱。两间房仍是原总装中的早期陈设。下一版复查这些位置。本机无独显，WebGL 使用软件图形驱动。磁盘余量约 1.1 GiB，文件留在工作区。

## 让实时的两间房跟上复拍

![同一摄影机表中的三个位置，左为 2048 × 864 实渲，右为可交互的跟拍机位](../../../docs/evidence/campus-06/bays.jpg)

依次是汉口路 F0481、甲乙楼 F2745 和戊己庚楼 F2829。放映合辑采用这一版。右侧浏览器视口高于电影画幅，上下多出一部分。校门前的花盆、道闸、黄线和铺地与门柱共用一组网格。初版在快速移动时，仅提交大体量物件。把这组网格完整保留，并复核地面上的斑马线、两侧护柱和花盆。梧桐大道边缘进一步保留贴地的花草。

两间房分别用 [Blender 的窗边布景](windows-06.md)生成。按楼体长向和楼层完成面反变换，检查 90 组和 78 组室内摄像机，重建每个集合自己的量化范围。电脑里的建筑线稿另作一组，保留钢笔线宽。实时版省去小窗格的透明玻璃，窗外仍有独立的树木。室内补光、间接光、窗帘细褶和金属反射以影片为准。两间房的陈设依据照片和用途作了推定。

第一遍合装，切到 F2700 后有 345 万个三角面参与绘制，窗外还能看到原房间的玻璃。逐帧找出新旧网格同时显示的问题后，将筛选放在逐次绘制时执行，切镜会使光照缓存重新计算。重看 F2699、2700、2745、2789、2790、2829、2867、2868。在两个室内镜头分别提交 575,675 和 343,983 个三角面，切到外景后不再绘制房间插景。自由步行、上帝视角和地表求交保留可漫游的基础场景，未将两套独立布景改作可穿行的完整楼层。

~~~bash
# rooms 中有 jia 和 wu 两组 blend 与同名 JSON
.venv-bpy/bin/python -I "$s/roomview6.py" "$rooms" "$take" "$v/bays.npz"
"$py" -I "$s/reelmap6.py" "$WORK" "$take" "$WORK/autumn" "$(dirname "$person")" \
    "$court" "$brass" "$doors" "$v/bays-cache" "$v/Gulou-Walk.html" \
    "$v/walkmesh" "$WORK/negative_check" --bays "$v/bays.npz"
node "$s/rehearse6.cjs" "$v/Gulou-Walk.html" "$v/bays-cpu" retakes
BACKEND=webgl node "$s/rehearse6.cjs" "$v/Gulou-Walk.html" "$v/bays-gl" retakes
~~~

含布景的页面 38,292,991 字节，装入放映包前 SHA-256 为 `7bd831ce31d5448466d5905a35a5851606ba6cd2d888180e3fec5623d0e67a7f`。共 989 组网格、12,793 个静态实例、131 个可选目标。断网各测 18 个状态，帧号、几何切换、选点和步行均通过。触屏需另核手机浏览器的内存上限。
