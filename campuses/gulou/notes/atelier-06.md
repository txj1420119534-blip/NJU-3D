# 鼓楼 · 材质在真实场景中的表现

[同机位看十四处表面](../../../docs/evidence/campus-06/Surface.html)　[汉口路校门](plaster-06.md)　[砖石与叶脉](patina-06.md)

## 在 Blender 里打开

下载第六稿基础包 Gulou-06-Blender.zip，解压到空目录。保留 campus.blend 及十个子库。将 Gulou-Finishes.blend 和 Gulou-Atelier.blend 并排放到这个目录，打开 **Gulou-Atelier.blend**。这一步不需要运行插件、脚本或从网络取图。单独打开 Gulou-Finishes.blend 则能看到可编辑的十二种材质样板。

在时间轴输入帧号，按小键盘 0 进入相机。前 3 帧依次是北大楼的叶片、塔尖和南侧。4 至 6 是汉口路校门、校史博物馆和木梯。7 至 10 是东大楼、西大楼、大礼堂外部和入口。11 至 14 是奠基石、北大楼南门、楼内廊道和阅览室。每帧是独立的观察点。日期、光向、季节和老化程度均为美术推定。参考视距和实景估计沿用[第六稿总记录](campus-06.md)。

在材质属性中选择 **VI |** 开头的材质。修改组输入，观察太阳斜照处的高光变化。

| 输入 | 调整的内容 |
| --- | --- |
| Pigment | 原建筑的底色 |
| Grain | 底色与相对纹理的混合比例 |
| Relief | 法线起伏强度 |
| Roughness | 原有粗糙度图上的基准值 |
| Varnish | 表面的清漆或蜡质反射 |
| Map scale | 每米平铺频率的倍率，叶片除外 |

所有替换均发生在对象的材质槽上。一个材质可能在多处复用。只改一处时，先将它复制成单用户材质。将某个槽从 Object 切回 Data 可找回原材质。大部分几何仍然链接到基础包中的库。若需修改网格，可先复制网格并另存，保留旧库和旧机位。

## 校门与校园

这次从 `dev/gulou/campus-06` 的 `a04c8f4` 接续。北大楼地坪为局部原点，米制 Z 向上。把[入口单体的地面修正](plaster-06.md)迁回静态与骑行总装，各保留原稿。黄线的 144 个独占顶点下移 13 mm，白线所在实例内的标线对象下移 30 mm。取每个渲染三角形中心，沿重力方向投到同一组 1,536 片铺装三角形上，比较 Blender 4.5.16 LTS 重新打开前后的位置。不是现场漆厚测量，也没有将曲面间距当作整个校区的无穿插证明。

| 漆线 | 检查点 | 原净距 mm | 修订净距 mm |
| --- | ---: | ---: | ---: |
| 斑马线 | 84 | 30.992–33.426 | 0.992–3.426 |
| 黄线 | 72 | 14.871–15.129 | 1.871–2.129 |

独立的 [Grounded 记录](../../../docs/evidence/campus-06/Gulou-Grounded.ground.json)与 [Arrival 记录](../../../docs/evidence/campus-06/Gulou-Arrival.ground.json)包含原值、末值、库名和文件摘要。两个工程保留原来的着色方式，分别用作静态组装和骑行组装的起点。骑行文件重开后查验了 7 个镜头切换点、576 帧时间轴及 136 度快门。

[整校材质回读](../../../docs/evidence/campus-06/Gulou-Atelier.atelier.json)记录了 457 个本地材质，共替换 7,920 个对象的 11,064 个槽。统计包含景观、小零件和局部对象。同一建筑有多个对象，同一个对象也可以有多个槽。没有把这一数字当作建筑数量。室内的石木等材料另行降低纹理和起伏倍率。透明、投影、部分植被、灯具等仍用各自的原有着色。

爬山虎中 8 份原有叶面网格继续使用 Blade 坐标。在一个由 206,857 顶点构成的枝蔓网格上，使用 241,752 个三角形的分解顺序恢复 4,605 个扇形叶片的轮廓坐标，再将它们写回原来的多边形角点。没有把其余四边形改成三角形。三维摄影程序与 Cycles 的采样、玻璃、空气光、色彩映射与叶脉变体选择不同。用同一台相机跨渲染器比较时只要求空间与取景一致。

在原文件之外另建目录试验，重开后检查 12 个库、27 张打包纹理的摘要、可见层级及各材质组连接。14 个机位的最大方向向量差为 2.25 × 10⁻⁷，焦距差小于 0.000002 mm，对焦距离差小于 0.000002 m。均为回读误差。制作过程峰值常驻内存约 2.9 GiB。为与 4K 摄影并行，将写入、首次回读和再次校验分到不同的进程。

## 复建

使用本轮交付的原始二进制文件。分支依赖的 Blender 库按照这次交付的摘要检查。另行从源码生成的 .blend 可能存在不同的内部编号和摘要，需对照清单重新核验库、名字、机位和坐标。新的输出不覆盖旧文件。D 为并排放有基础库、材质板及其 .bindery.json 的目录，H 为[第六轮](campus-06.md)的摄影几何目录。骑行组装另需解压 Gulou-Rolling.zip，取其中的 Gulou-Rolling.blend。

~~~bash
s=campuses/gulou/campus6
bp=.venv-bpy/bin/python
study=docs/evidence/campus-06/Surface.json
parts="$H/survey.parts.json"
static="$D/Gulou-Grounded.blend"
road="$D/Gulou-Arrival.blend"
art="$D/Gulou-Atelier.blend"
for step in --defer --certify --reopen
do
  "$bp" -I "$s/groundedit6.py" "$static" "$step"
  "$bp" -I "$s/groundedit6.py" "$road" --rolling "$step"
done
"$bp" -I "$s/atelier6.py" "$art" "$study" --new "$parts" --defer
"$bp" -I "$s/atelier6.py" "$art" "$study" --certify
"$bp" -I "$s/atelier6.py" "$art" "$study"
~~~

| 工程 | 字节 | SHA-256 |
| --- | ---: | --- |
| Gulou-Grounded.blend | 835,640 | `4e306f4638cb8e17b7d11619d581701484caa9a009612b734cb7a04fe3cad93b` |
| Gulou-Arrival.blend | 11,490,004 | `1d80e65f1852a9887cb5bce00d6b9d3e113f8757a5602aa07737e5ab868a6d43` |
| Gulou-Atelier.blend | 10,783,630 | `1c7f1b4fa2521f2827483b58c035694c3da8493b774d8d6d1534306928ca1cf7` |

基础包和独立材质库在本轮 Cloud 工作盘。三个新工程仅在 Cloud 的共享内存卷，交付目录以链接引用。Git 只收复建程序、核验记录和轻量证据。尚未将整校的 14 个观察点在 Cycles 逐一全尺寸定稿，也没有在 Unity 或 UE5 实测。后续应按同一视点复核门窗的玻璃、刻字表面、背光叶缘和高光遮挡。
