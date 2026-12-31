# 从勒石到塔顶

[塔顶五组同位对照](../../../docs/evidence/campus-06/Kiln.html) · [重开校园的核对记录](../../../docs/evidence/campus-06/Gulou-Reunion.corner.json) · [勒石](stone-06.md) · [南檐](portico-06.md) · [整校材质](atelier-06.md)

![五个机位，左为原表面，右为新表面。两列都已调过红星位置。](../../../docs/evidence/campus-06/Kiln-5.jpg)

观察第四排的筒瓦。旧稿从檐口到坡顶呈现一条连续的高光。近拍时很难看出哪一片压着哪一片。沿旧稿的每条瓦垄读取截面，在已有搭接处记录每片瓦的相对位置和编号。改变烧制底色和釉面的粗糙度，在下缘补磨损，在沟底和叠压的阴处积灰。对照第三排，灰陶、背光的木格和黄铜斜框各自保留了不同的反光宽度。

- 旧稿按连续截面放样。[laps6.py](../campus6/laps6.py) 校验截面位置、半径与行数，用面角属性 VI_fired_course 在共用顶点处区分上片和下片。四向共分出 1,372 片筒瓦、1,372 片沟瓦和 448 片上坡瓦。保留原网格和轮廓，编号只用于着色。
- [kiln6.py](../campus6/kiln6.py) 将风化、析白、表面微孔、积尘和水流方向分开。瓦口用 Cycles 着色倒角取侧光。红星的折面按实际三角形高度计算距折边的距离，以米表示。每个面角的 VI_seam_m 控制靠边的漆色和粗糙度。支持件使用独立的深色金属。
- 22 个原网格共 335,246 个三角面，使用 15 种新表面和 773 个着色节点。数字不含另加的支撑件。折面、瓦垄及相机数据均在 Blender 4.5.16 LTS 新进程重开后逐项核对。[重开报告](../../../docs/evidence/campus-06/Gulou-Crown.crown.json)
- 参考南京大学档案馆[《筑言·鼓楼》](https://dawww.nju.edu.cn/info/1201/10711.htm)里的塔顶、红星、彩屏和文字描述，以及原模型的瓦口、龙纹和白眼。照片中的红星只占几十个像素。杆件、釉料、漆层、烧制色差和细部纹饰都含推定。几何贴合数据只能说明模型自身的关系。校方照片未随工程分发。

## 红星与彩屏

![同材质、相同机位。左为初始装配，右为调整后的装配。](../../../docs/evidence/campus-06/Star-Seat.jpg)

左上角近看可见红星边缘和木格交叉。只把红漆提亮并不能补回缺失的轮廓。将折面、回边与扣件作为一个整体，在原楼坐标内试装。先测 384 组高度与外移量，再测 342 组倾角与外移量。保持高度基准不变，绕过 (0, −9.522, 27.848) m 的局部 X 轴转 2.25°。在这个倾角下，172 至 216 mm 每隔 4 mm 试一次，十二组都没有交叉。选两端的中点 194 mm 沿局部负 Y 外移，另行复验。为五个星角的内侧各补一根短撑。用射线量取彩屏和星背之间的净距，得到 185.777 至 230.702 mm。实际施工方式待核。

| 模型检查 | [原位](../../../docs/evidence/campus-06/Clearance-Previous.json) | [调整后](../../../docs/evidence/campus-06/Clearance-Now.json) |
| --- | ---: | ---: |
| 正面与固定构件相交的三角形对 | 93 | 0 |
| 背面与固定构件相交的三角形对 | 291 | 0 |
| 南向正投影每隔 2 mm 同时命中二者的点数 | 496,451 | 496,054 |
| 木格挡在红星之前的点数 | 432 | 0 |
| 黄铜挡在红星之前的点数 | 7,776 | 0 |

调整后下方仍有部分被前景瓦片遮住。从射线同向打到两层物体不能判定它们相交。另用三角网格的层次包围盒逐对检查外壳、压边、扣件、格栅和横脊。允许短撑端部嵌入两侧构件。对照表取记录中测试偏移量为 0 的原样结果，其余偏移量供复查。

## 西南角与校园

![勒石全幅与五个局部，使用独立近景场景。](../../../docs/evidence/campus-06/Close-1919.jpg)

[五张局部的相机记录](../../../docs/evidence/campus-06/Gulou-1919-detail.json)。每张 1344 × 896，自适应上限 16 次。检查过字缘、小叶、藤干、凿痕和收笔暗窝。[西南角装配记录](../../../docs/evidence/campus-06/Gulou-Corner.corner.json)

将独立近景放回北大楼时，保留题年所在的坐标。只在副本中选取完整的连通部件，分别替换旧石块、线脚和原底板 814、32、8 个顶点对应的部分。接入 61 个对象，网格共 1,528,230 个三角面，未计曲线求值。沿原藤干增加四段延伸，两根藤梢低于原建筑地坪约 58 和 78 mm。近景自带的背景树、天空、试灯和独立地面都没有搬进校园。

使用第六稿基础包 Gulou-06-Blender.zip，解压后保留原文件名。再把以下五个文件与 campus.blend 并排放置。Blender 中直接打开最后一项。使用小键盘 0 查看相机，每帧对应一个独立的构图。

| 文件 | 用途 |
| --- | --- |
| Gulou-Finishes.blend | 带材质组、样板和打包纹理的公共库 |
| Gulou-Atelier.blend | 整校 14 机位原件，含标线修订 |
| Gulou-1919.blend | 独立近景与可复用的石刻、藤叶 |
| Gulou-Crown.blend | 北大楼、南檐、七棵树、修订后的西南角和塔顶，17 机位 |
| Gulou-Reunion.blend | 整校 23 机位，前 14 个位置保留。15 至 18 帧为西南角。19 至 23 帧为彩屏、红星折面、瓦当、搭接、脊饰 |

重开后有 15 个相对路径库，场景直辖对象从 2,892 增到 2,901。只换北大楼实例并增加 9 台相机。先比较局部变换，再比较依赖图更新后的世界矩阵。检查了校门标线、相机配准、石刻姿态、接枝、塔顶网格摘要和 60 个星面角。整体装配没有加入南檐试拍的灯具或单独的反射地面。如果有其他可选场景，选择「鼓楼 · 近景材质总装」。骑行动画、旧片和基础 GLB 使用各自的场景版本，不随此文件变动。

## 复建与复验

本项接续 dev/gulou/campus-06 的 cf96a83。准备上述基础包、材质库、Atelier、1919 与 [Gulou-South-Finish](portico-06.md)，后面三个源文件需同时保留复建后同名的 atelier.json、stone.json 和 portico.json 记录。用新的目录并将路径赋给 d。以下命令从仓库根目录执行。

~~~bash
set -eu
s=campuses/gulou/campus6
b=.venv-bpy/bin/python
p=.venv/bin/python
c="$d/Gulou-Corner.blend"
g="$d/Gulou-Crown.blend"
a="$d/Gulou-Reunion.blend"
"$b" -I "$s/corner6.py" "$c" --make
"$b" -I "$s/corner6.py" "$c"
"$b" -I "$s/screenfit6.py" "$c" "$d/fixed.json" --trials
"$b" -I "$s/screenfit6.py" "$c" "$d/tilts.json" --trials --pitch
"$b" -I "$s/screenfit6.py" "$c" "$d/old.json" --mm 2
"$b" -I "$s/crownpaint6.py" "$g" --make --mount
"$b" -I "$s/crownpaint6.py" "$g"
"$b" -I "$s/screenfit6.py" "$g" "$d/seat.json" --mm 2
"$b" -I "$s/corner6.py" "$a" --make --campus "$g"
"$b" -I "$s/corner6.py" "$a"
"$b" -I "$s/crownpaint6.py" "$c" --out "$d/before" --before --mount --roof --width 896 --samples 10
"$b" -I "$s/crownpaint6.py" "$g" --out "$d/after" --roof --width 896 --samples 10
"$p" -I "$s/kilnbook6.py" "$d/Gulou-Crown.html" "$d/Gulou-Crown.crown.json" "$d/before" "$d/after"
"$p" -I "$s/kilnbook6.py" "$d/Kiln.html" "$d/Gulou-Crown.crown.json" "$d/before" "$d/after" --width 768
node "$s/twilightcheck6.cjs" "$d/Kiln.html" "$d/inspection"
~~~

对照页单独拍摄塔顶。统一几何摘要、五台相机、焦距、光圈、对焦距离、灯光、曝光、采样种子和 Cycles 设置。每张 896 × 378，10 次采样，AgX。检查了五组整体图、折面、瓦垄和式样细部。构建区原幅 [JPEG 记录](../../../docs/evidence/campus-06/Gulou-Crown.json)，仓库为 [768 × 324 WebP 浏览版](../../../docs/evidence/campus-06/Kiln.json)。两个页面都在隔离的 Chromium 中按交付字节测试了 1440 × 900、390 × 844、320 × 694 和 667 × 375。桌面端各保存十张图片核验摘要。细部接近边界时，拖动检查先测量可移动方向，再往返实测同样的位移。

独立塔顶渲染峰值约 1.35 GiB，校园装配约 3.18 GiB，重开约 3.15 GiB。整楼与园景同时渲染的第一次试拍在构建加速结构后触发并行任务的内存保护，未产出画面。这与重开通过、塔顶局部通过分开记录。Unity、UE5 和现场校色均未验证。下一步检查临墙反光、地面接缝和周围叶片的遮挡。

西南角之外的石砌、地面和草丛另见[北大楼墙脚的石缝和草根](footing-06.md)。
