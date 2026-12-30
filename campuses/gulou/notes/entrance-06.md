# 鼓楼六稿 · 校史博物馆的门

从 24.77 毫米的守门石狮推近，切到 34.081 毫米的门额。图库中对应第 11 幅。正片使用从零开始的帧号，F1164–1247 和 F1248–1325 共 162 帧。Blender 总时间线从一开始，两个区间各加一。镜头内的焦点和位置按原轨迹变化。

![门前与门额的首、中、尾帧](../../../docs/evidence/campus-06/portal-views.jpg)

## 看门时的几个发现

1. 从人眼位置看，石狮的头部和前爪与门套接近同一颜色。校园全景和档案照片上，石狮更偏灰白，狮鬃、獠牙和莲瓣的凹处很暗。此次保留原左右两套石狮和其不同附件。对雕刻表面向周围投 16 条短射线，检查真实几何对散射光的遮蔽。石英斑、潮线和盐渍以建筑自身坐标计算。磨损分布和色温是试拍判断。
2. 旧牌中有三条占位横线，左上牌还把“档案馆”写成“博物馆”。按[第二次核对与文字可信度](survey-06.md#校史馆门牌的第二次核对)单独制了五块牌，镜头能照到折边、螺钉、字和建筑之间的空隙。场景中的楼与树进入铜面的反射。其他小字无法可靠转录。大门上方“南京大学校史博物馆”与门侧小牌分别处理。
3. 第一次补拍时，开门的端面有一列蓝色亮点。原玻璃和深色框在局部 Y = 11.771 米处共面，门槛在 Z = 0.540 米处、墙裙压顶在 Y = 11.3945 米处也有重合。用[校园全景 VR34](https://vr.nju.edu.cn/)第 5、6 行第 5 列的菱格、如意形门芯和金属把手作参考，对半开的入口另建门梃、端止、菱格、门芯、把手、门槛和压顶。全景门扇闭合，拍摄时的开门状态沿用[档案照片](https://dawww.nju.edu.cn/info/1201/10631.htm)的半开关系。背面、曲线和五金为近似。
4. 第二次补拍又在门额上看到一块方形的木色反光。原门框和浅色过梁共用同一对象。第三次按颜色、深度和标高收窄木材范围。上图为复查后的六个时点，1536 × 648，每像素 7 次采样。左列跟随石狮，右列跟随门额，各列自上而下为沿轨迹拍摄的首帧、中间帧和末帧。

[接缝测试](../campus6/doorcheck6.py)在两片门梃、门槛及两侧墙裙上布 46 个点。先在原几何上逐一确认两种材质确实共面，再从 162 个机位向这些点逐一发射几何射线。包括不在画幅内的点，一共 7,452 条。新压条与旧重合处沿这些视线至少隔开 10.50 毫米。这是沿斜射线的距离。挂在这层中的全部 22 个组件和总路线之间，最小包围盒距离为 2.505 米。重点接缝之外的其他部位仍需人工检查。

## 重建

以[正片工作目录](camera-06.md)和已校验的摄影机轨迹为输入。WORK 为对应的六稿世界，take 为含 camera.txt、edit.json 和 sweep.json 的正片轨迹。root 是已解压的 Blender 卷，含基础底片、11 个链接库和数据目录。out 需选空目录。这里的 platefont6.py 通过 Blender 字体引擎把字形冻结为三角网，不需要在工程打开时重新装载字体。

~~~bash
s=campuses/gulou/campus6
py=.venv/bin/python
bp=.venv-bpy/bin/python
out=$(mktemp -d "$WORK/entrance-XXXXXXXX")
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3
"$bp" -I "$s/platefont6.py" "$out/letters.npz"
"$py" -I "$s/brass6.py" "$WORK" "$take" "$out/letters.npz" "$out/door"
"$py" -I "$s/doorcheck6.py" "$WORK" "$out/door" "$take" "$out/clearance.json"
headers=${EMBREE_INCLUDE:-"$WORK/includes/usr/include"}
if [[ ! -f "$headers/embree4/rtcore.h" ]]; then headers=/usr/include; fi
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -Wall -Wextra \
    -DNJU_BRASS6 -I"$headers" "$s/film6.cpp" -l:libembree4.so.4 -o "$out/entrance"
replay=("$py" -I "$s/replay6.py" "$root" "$WORK")
"${replay[@]}" "$out/preview" --exe "$out/entrance" --brass "$out/door" \
    --frames 1164 1206 1247 1248 1287 1325 --width 1536 --samples 7
"${replay[@]}" "$out/rush" --exe "$out/entrance" --brass "$out/door" \
    --only lion lintel --width 2048 --samples 4 --crf 13
"$py" -I "$s/stills6.py" "$WORK" "$WORK/maps.bin" "$WORK/light.field" \
    "$take" "$out/entrance" "$out/plate" --only lion --brass "$out/door"
~~~

拍摄程序需要工作目录内配对的地图、细节和 front.light。光场是底层建筑的世界空间采样。局部新件参与相交、短程遮蔽、光泽和反射，远场光照未重烘。保留建筑旧库，关闭增强版总装的 07 集合即可查看早先的门框。成片剪辑以两个完整镜头为单位替换，禁止一镜换牌，下一镜换回原牌。

## 单栋引擎交换

~~~bash
file="$out/Gulou-Museum.glb"
"$py" -I "$s/doorasset6.py" "$WORK" "$out/door" "$take" "$file"
node "$s/validate6.cjs" "$file" "$out/validator.json"
"$bp" -I "$s/doorread6.py" "$file" "$take" "$out/reopened" \
    --views 1206 1287 1325 --width 1024 --samples 8
~~~

校验程序通过 NODE_PATH 加载已有的 glTF Validator。Gulou-Museum.glb 含既有校史博物馆整栋、22 个新构件和两台摄影机，局部零点与 131 栋归档中的 museum 相同。在副本中替换原 museum 单栋，避免在同一位置重复显示。使用伴随 JSON 的 buildings → gulou_bld_museum_02 → local_to_campus_glb 矩阵还原到校园，以米为单位。两个机位按 24 帧每秒分别在本片第 0–83、84–161 帧使用。摄影机变换为标准动画，景深与曝光记录在节点 extras 中。引擎需要自行切换相机。

GLB 中保留 84 个可绘制对象、2,621,066 个三角形和 185 种材质。导出时略去 348 个零面积面，新增的 54,760 个三角形全部保留。保留渲染网格和材质基础参数。石材染色、镜头效果、周围建筑的反光和成片的间接光需在引擎另设。没有为这份单栋专门制作碰撞体、烘焙 UV 或游戏级减面。

## 导入另一套场景后看门内

| 仅传网格、材质和机位 | 再传入展厅灯 |
| --- | --- |
| ![门洞内主要照到室外漫射光](../../../docs/evidence/campus-06/portal.jpg) | ![门内墙板、展柜轮廓和顶灯](../../../docs/evidence/campus-06/portal-lit.jpg) |

把单栋单独导入 Blender 4.5.16 LTS 的空场景，用相同日光、天空和曝光分别跑 Cycles。每组试拍三个时点，1024 × 432，各 8 次采样。第一版的门内仅剩很深的红棕色，第二版可以看见内室的顶灯、折墙和展柜轮廓。两版都是验证交换后的照明与空间关系用的低采样实渲，和正片的校园环境、光照模型有差别。需重做左侧对照时，给 doorasset6.py 命令加 `--unlit`，另取输出名。

默认导出用 KHR_lights_punctual 写入 33 个点光源，来源是六稿的展厅灯位。为避免被灯具外壳遮住，把 8 盏门厅灯的发光点下移 128 毫米，楼上的发光点下移 162 毫米。原灯具坐标保留在 extras.luminaire 中。采用的功率和色温用于视觉试拍，未经现场光度测量。引擎需要支持该扩展并检查本地曝光。

这份带灯 GLB 的 Khronos Validator 结果为 0 错误、0 警告。Blender 重新读回 84 个网格和 33 盏灯。逐帧对比 162 次机位，最大位置差 0.00169 毫米。与导出发光点相比，灯位最大差约 0.00097 毫米，读回功率最大差约 0.000008 瓦。上述误差只评价文件交换。校史博物馆为原图书馆，与[东大楼（科学馆）](https://dawww.nju.edu.cn/info/1201/10671.htm)分别建档。
