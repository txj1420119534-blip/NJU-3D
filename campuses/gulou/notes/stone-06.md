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
