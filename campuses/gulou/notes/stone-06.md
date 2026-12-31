# 西南角勒石 · 北大楼

[岁月和落刀](../../../docs/evidence/campus-06/StoneField.jpg)　[模型回读](../../../docs/evidence/campus-06/Gulou-1919.stone.json)　[几何复核](../../../docs/evidence/campus-06/Gulou-1919.audit.json)　[南檐对照](portico-06.md)

![局部试拍。左上为选定的构图。右上为调整树影之前的题年，底排为叶片和老藤的近景。](../../../docs/evidence/campus-06/StoneField.jpg)

照片中石上的“9”从细到粗，收笔处有明显暗窝。把旧模型的贯穿字孔改成沿手绘轮廓逐渐加深的 V 形切口，连字肚一起保留在整块石面上。向右侧看，竖向凿纹上还有沿斜线分布的细小敲痕。用三维高差做这些起伏，再用节点补充砂粒、析白、潮痕和凹处的积垢。转动日光时，投影沿斜面移动。

## 依据与界限

本项在 `dev/gulou/campus-06` 的 `14216c5` 之后制作。沿用 [walls.py](../study/walls.py) 中的局部米制宽度和数字轮廓，参考南京大学档案馆[《筑言·鼓楼》](https://dawww.nju.edu.cn/info/1201/10711.htm)中西南角的照片。对照照片观察藤干的走向、题字的相对位置、上缘圆线脚和下方石缝。原图没有纳入仓库，也没有投射到模型上。

| 项目 | 方法与精度 |
| --- | --- |
| 原点 | 原北大楼的南立面西端，以石块西缘、题年中心高度、石材外表面为局部原点。局部 X 沿墙，Y 进墙，Z 朝上。 |
| 尺度 | 沿用工程宽 1.206 m。按照片约 872 像素的投影宽度估算内部比例，未做相机标定。总高、厚度和上缘倒角按局部轮廓推定。 |
| 题字 | 正面 1,031 × 293 个采样点，模型里的最大刻深为 17.74 mm。右侧按约 18 道竖纹处理，旧稿为 17 道。受叶片遮挡，准确数量待核。 |
| 老藤 | 用截面沿弯曲轴线放样，按弧长展开纹理。十片叶子分别建模，叶脉随折面延展。叶形、季节、藤龄和全景外的环境均有艺术推定。 |
| 配准 | 原灰色底板中心是同一工程里的定位点。两版模型相差约 0.98 微米，只说明数值坐标吻合。地理位置与施工尺寸未由现场测绘验证。 |

## 试拍与复核

![左图是侧光试拍，右图让主藤的影子离开了第一笔](../../../docs/evidence/campus-06/CarvingDE.jpg)

试拍时看了全幅、题年、垂直凿纹、老藤、叶缘、末笔六个机位。第一版枝端悬空，修订后把叶柄和细枝的起点对齐。上图左边的树影跨过第一个数字，下层石块又比实景偏亮。改变直射光、树冠和下部风化层后复拍，随后继续调整树叶的透光和散焦。左图宽 984、9 次采样，右图宽 909、8 次采样。两图用于比较美术调整，材质和灯光都变动了。

独立工程 Gulou-1919.blend 有 6 台相机，使用 Blender 4.5.16 LTS 和 Cycles。共 91 个对象、71 个网格、1,718,274 个网格三角面、23 个材质和 521 个着色节点。三角面统计不含曲线求值。未链接外部库或图像。模型文件 28,020,812 字节，SHA-256 为 `1dd0d486e059eb36be04b7eac72b48fda7f8a1d72a7b9f8824baf59dbc148084`。在不同进程里重开两次，校对相机焦点和网格摘要。对石刻、线脚、砌块和木质主藤共 25 个实体逐边核验，未见开口、退化三角形或反向体积。薄叶片不作封闭体检查。独立近景的根梢在画外截断。背景树只为这六个机位布置。

## 复建

从仓库根目录执行。独立版只需要仓库源码和 LTS 的 bpy 环境。首次建立请用新目录。分块渲染时应给 Blender 临时目录保留足够的空间。

~~~bash
set -eu
s=campuses/gulou/campus6
bp=.venv-bpy/bin/python
out=$(mktemp -d build/gulou/date-XXXXXX)
asset="$out/Gulou-1919.blend"
"$bp" -I "$s/stoneplate6.py" --save "$asset" --width 3072 --samples 48 \
  --key -.504 -1.065 1.021 --sky .193 --sun 5.908 --ev .023 --angle .513
"$bp" -I "$s/stoneplate6.py" --blend "$asset"
"$bp" -I "$s/stoneplate6.py" --blend "$asset" --out "$out/full" \
  --names frame --width 3072 --samples 28 --threads 4 --adaptive
"$bp" -I "$s/stoneplate6.py" --blend "$asset" --out "$out/detail" \
  --names letter groove vine edge serif --width 1344 --samples 16 --threads 4 --adaptive
~~~

在有整校园摄影底图的工作区，再以 `"$bp" -I "$s/stoneaudit6.py" "$asset" "$survey" "$out/audit.json"` 复核。这里的 `survey` 是 H 版含 survey.geo 与 survey.parts.json 的目录。图形引擎的世界坐标还需独立检查。

第一轮 1,056 × 704 试片峰值约 1.26 GiB，独立保存、重开和拓扑检查各不超过 400 MiB。大型 Blender 文件只在 Cloud 构建区，仓库保留源码和验收证据。

## 正片与交互模型

[下载离线三维页](../../../docs/evidence/campus-06/Gulou-1919-S.html) · [三维页尺寸与摘要](../../../docs/evidence/campus-06/Gulou-1919-S.json) · [相机及曝光](../../../docs/evidence/campus-06/Gulou-1919.capture.json)

![约 75 毫米镜头下的勒石、叶脉与藤皮。全幅在 Cloud 构建区。](../../../docs/evidence/campus-06/Stone-1919.jpg)

上图从 3072 × 2048 的 Cycles 正片等比缩至 1650 × 1100。全幅的 SHA-256 为 `d85dd5b6b3fbceaed82e3ad525210e6967bd935dbce1f5da16b6dac6187a0257`。构图、阴影与散焦都在三维空间完成。检查了第一笔、末笔、纵刻、叶脉、藤皮和石缝处的原幅细节。石面有砂粒反光，靠近藤干的边角可见小范围散焦。叶色、檐下的湿润程度、凿痕锐度及藤干起伏仍需现场多角度图片。

全幅拍摄时，两块大图已全部完成采样。并行电影任务占用内存，监测程序在 Blender 降噪时停止了这一次静帧进程。保留了原生 Cycles 瓦片缓存。读回 384 块互不重叠的 128 × 128 像素数据，共 6,291,456 点，1,743,212 点采样 16 次，4,548,244 点采样 28 次。除以各自的样本数，整理线性颜色、法线和反照率，用 Blender 同版本随附的 Open Image Denoise 在 CPU 上预滤辅助通道、降噪，再经原有 AgX 变换以 +0.023 EV 输出。没有放大试片或补绘缺失的像素。这条单独的处理路径峰值约 1.01 GiB。

正常复建请用上文的完整拍摄命令。若在同一次拍摄中保留了原始缓存和对应工程，可在新目录复核这次显影。缓存里的 Combined 不是成片，不能直接当普通 RGB 图使用。`tileproof6.py` 专门核查此处的瓦片、通道、采样计数与降噪设置，不能用于任意 EXR。此处的数字摘要只对应本次拍摄，不要求新建的 Blender 文件或跨机器降噪结果逐字节相同。

~~~bash
"$bp" -I "$s/tileproof6.py" "$out/Gulou-1919.raw.exr" "$asset" "$out/recovered" \
  --threads 2 --budget 490
~~~

### 动光观察

在浏览器中打开下载的 HTML，点「题年」和「右光」，再看「凿痕」。从「材质」切换到「素模」会移除贴图的颗粒与色斑，保留刻字和凿痕。按住 Shift 拖动画面或用两个手指平移。「看实渲」与「回到三维」切换完整影像和单件模型。改变光源方向时，光源和投影用同一组石面三角形重新计算。侧背是闭合用的简化面。不能将背面的灰色平面当作实物取证。

底色采用 sRGB。粗糙度和切线法线按线性数据传递，绿色法线轴向上。由八个方向、九种半径的局部地平角估计遮蔽，只影响环境光部分。遮蔽、粗糙度与恒为零的金属度依次存入 ORM 贴图的红绿蓝通道。全版贴图为 1536 × 456。下载版的每轴分辨率减半，先把颜色解码到线性空间，再按 2 × 2 求均值，对法线重新归一化。下载版完整保留网格、照明控制和 GLB 导出。两种网页均可从内嵌材料离线生成各自的 GLB。导出模型不含藤蔓和周围墙体。

![上排为整组题字，下排为右侧收笔。左列为原节点，右列为全版 GLB 重新导入后在同机位拍摄的模型。](../../../docs/evidence/campus-06/DieTrade.jpg)

在新进程里复拍全版 GLB。两列都移除外围砌块、叶片、藤影和其他背景，使用同一光照，864 × 576，10 次采样。两机位逐颜色通道的平均绝对差分别约为 1.69、2.93，绝对差第 95 百分位分别为 6、8，满量程 255。JPEG 和降噪也有影响。极近处的细砂稍软，特写推荐原节点工程。

- [全版](../../../docs/evidence/campus-06/Gulou-1919.json)为 6,271,443 字节 HTML，可导出 25,725,424 字节 GLB，SHA-256 为 `74b343ef7baa3a61b092e4badd06946d9b437a1efead87d276857de1bae74af6`。两件均为工作区临时文件。Git 中下载页为 2,316,933 字节，导出 GLB 为 22,991,964 字节。
- [回读几何](../../../docs/evidence/campus-06/Gulou-1919.import.json)包含 315,304 个顶点，焊接为 304,728 个位置。共 609,452 个三角形，其中 601,520 个在正面。换算到原石块空间，三轴最大位置偏差约 0.61、2.84、0.35 微米，UV 最大绝对偏差约 4.41 × 10⁻⁸。数字只表示交换时的改变量。
- glTF 米制坐标回到本地石块坐标的公式为 `(x+0.603, -z, y+0.015)`，再左乘 extras 中记录的四阶矩阵，可回到鼓楼模型的世界坐标。这一步已用于 [Blender 对照](../../../docs/evidence/campus-06/Gulou-1919.exchange.json)。[Khronos 全版校验](../../../docs/evidence/campus-06/Gulou-1919.validator.json)得到 0 错误、0 警告，另有三条贴图边长不是 2 的幂的提示。未在 Unity、UE5 或手机原生浏览器上实机验证。

### 复建与复测

下面沿用前文变量。正常拍摄使用 full，读取保存的瓦片后改用 recovered。全版和轻版都需要 Node，验证器与浏览器回归另需 gltf-validator、Playwright 和 Chromium。

~~~bash
py=.venv/bin/python
negative="$out/full"
"$bp" -I "$s/bakedate6.py" "$out/baked.npz" --blend "$asset" --width 1536 --samples 4 --threads 2
"$py" -I "$s/relicbook6.py" "$out/baked.npz" "$negative/frame.jpg" \
  "$out/Gulou-1919.html" --proof-width 1620 --glb "$out/Gulou-1919.glb"
"$py" -I "$s/relicbook6.py" "$out/baked.npz" "$negative/frame.jpg" \
  "$out/Gulou-1919-S.html" --proof-width 1200 --pocket
node "$s/dieprint6.cjs" "$out/Gulou-1919.html" "$out/second.glb"
cmp "$out/Gulou-1919.glb" "$out/second.glb"
node "$s/validate6.cjs" "$out/Gulou-1919.glb" "$out/Gulou-1919.validator.json"
"$bp" -I "$s/dieproof6.py" "$asset" "$out/Gulou-1919.glb" "$out/compare" \
  --width 864 --samples 10 --frames 2 6 --threads 2
for mode in desktop phone small landscape fallback
do
  node "$s/reliccheck6.cjs" "$out/Gulou-1919.html" "$out/check-$mode" "$mode"
done
node "$s/reliccheck6.cjs" "$out/Gulou-1919-S.html" "$out/check-S" desktop
~~~

在 Chromium 中拦截唯一的离线页面请求，直接送入交付文件原字节。全版桌面 1440 × 900 留下 11 幅检查画面。触控模拟的 390 × 844 和 320 × 670 各 5 幅，844 × 390 横屏 4 幅。另在禁用 WebGL 时检查 1080 × 774 静态替代和 GLB 导出。首次触控测试在绘制结束前读到了上一帧的缩放倍率，复测等到新画面后核对 1.3 倍。全版的桌面和无 WebGL 两条导出路径均与命令行结果逐字节相同。下载版桌面同样复测 11 幅，并验证了导出摘要。浏览器可执行文件、触控模拟与软件光栅化不能覆盖所有显卡或实际手机的行为。

把近景接回楼体和校园的过程、塔顶瓦垄与金属表面对照收录在[从勒石到塔顶](gable-06.md)。
