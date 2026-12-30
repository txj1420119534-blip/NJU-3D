# 鼓楼 06 · 从小院走到拉贝旧居门前

![左侧为原建筑加第一次布置的庭院，右侧为按档案校正的版本](../../../docs/evidence/campus-06/rabe-51a.jpg)

第 20 镜从檐下露出的半层窗和一段红毯开始。原来的独栋由大片草地环绕，门廊靠近立面中央，向左转头能直接看见街坊。学校全景里，转身先看见围墙、拱门、方砖和树，正门也更靠西。这次把取景范围扩到院子四周，重建南面窗列和阳台。留住同一段 90 帧的位移、俯仰和焦点，便于与旧镜头逐帧对照。

## 依据和误差

[基建处保护规划图录 JJC4](https://jjc.nju.edu.cn/_upload/article/files/1b/52/43a753be4ce592b922aa7587a988/cd549a8f-f674-4645-b33e-9689f3392944.pdf) 的 51a 图有平面、南立面、东立面和剖面，50b 图有实景照片。用 [南京大学全景 VR08](https://vr.nju.edu.cn/static/krpano/gulou.xml) 的 scene_gl-1-08 正面、左右、背向及向下五面检查入口、地面、树与院墙。两项资料对应的时间可能不同。没有把校方图片或展板正文复制进模型。

[房屋几何](../campus6/rabehouse6.py)保留原底图 156229064 的 13.08 米立面宽度，以图纸上相对尺寸定位门廊。由西向东量起，入口轴线从立面宽度的 35.6% 改到 19.8%。门斗上方有七个镂空圆饰，入口补了五级红毯台阶、两盏圆灯、门上气窗和门内回转楼梯。侧翼和背坡有独立屋脊。院内布置八株乔木、花盆、支路、附房与原创线刻展板。围墙边界、材料颜色、树龄、雕塑造型、背面和室内含推定。未取得实测标高，展厅陈设尚未复原。

[投影复核](../campus6/gardenview6.py)使用 768 × 768 的正方形参照面，视场角 90°。各版本分别以地面以上高度、水平位置、方位角、俯仰角拟合一个相机。两侧各取红毯端点、门槛、栏板、屋檐四个控制点。另观察两个灯心、阳台下沿两端和台阶两角。数值为每点二维距离的均方根。

| 版本 | 八个控制点 | 六个观察点 |
| --- | ---: | ---: |
| 原住宅补建庭院 | 34.39 px | 22.03 px |
| 依图纸重建住宅与入口 | 12.98 px | 12.23 px |
| 复核灯柱、楼板和台阶后 | 11.65 px | 8.85 px |

灯柱和楼板经过看图修订，后六个观察点不能再作独立盲测。上图两列为每个模型各自反求的正视机位。左列试拍 680 像素、每像素 3 次采样，右列 768 像素、每像素 5 次采样。两列投影误差统一按 768 像素参照面计算。图像误差不能换算成实地放样精度。正式电影机位与方形复核机位分开保存。

## 局部替换和行走

[庭院生成器](../campus6/courtyard6.py)把鼓楼东、北坐标左乘下列矩阵，第三轴仍向上，米制。正门轴线在此坐标为 X = 113.746。使用转置矩阵回到鼓楼坐标，程序使用完整精度。

```text
 0.98743108   0.15805017
-0.15805017   0.98743108
```

铺地按纵、横坡折点裁切已有地面。五个相关对象与铺地区域相交的多边形共有 538 个检验顶点，铺地与原地表的最小高度差为 23.50 毫米。新地毯横跨纵坡折线时逐格贴合。检查了正片 F1920 至 F2009 的相机包围盒，各方向外扩 0.52 米后与新图层无三角面包围盒重叠。眼高 1.32 至 1.70 米，第 1960 帧约 1.496 米。此检查只覆盖指定轨迹。

补充层有 39 种几何原型，2,348 个实例，原型共 219,461 个三角面，展开约 405 万面。渲染时先核实基础场景和相机表摘要，再隐藏几何索引 24 和 25 对应的原房屋外壳、细部。原始总装、沙盘和静态换件保留原房屋，使用补充件时请避免新旧两栋重叠。

GLB 单体的局部原点在鼓楼场景的东、北、高坐标 (229.612166, −714.837491, −11.567000) 米处，换到 glTF 为 (229.612166, −11.567000, 714.837491)。放回时只加一次偏移。相机以每秒 24 帧记录，90 个位置后用一个保持键补足 3.75 秒。Blender 4.5.16 在空场景回读 2,348 个网格实例和全部 90 个相机姿态，位置差最大 0.000000487 米，基向量分量差最大 0.000000439。这是交换精度。尚未做 Unity 和 UE5 实机测试。

![回读后在 Blender 中检查相机、庭院和四个独立房屋视角](../../../docs/evidence/campus-06/rabe-reopened.jpg)

用全院模型看南立面，会先看见院墙和树木。为核实正门上方的圆饰、窗列和背坡，另在一次全新导入后暂时只渲染 House · 51a 组里的八个对象。核对了两个角度的屋脊线，东立面的窗和后门另有一张正交图。导入件使用平涂 PBR 材质，不含电影光场。首组各 896 × 378、5 次采样，单体组各 832 × 624、6 次采样。两组分别占用约 210 和 110 CPU 秒。

## 复建

接续[日间摄影](camera-06.md)。WORK 指向完成建模、光场与室内光核对的场景，take 指向含 sweep.json 的 5,742 帧日间轨迹，maps、field、lights 是匹配的三个输入文件。使用本版 stock6.sh 编译的 film6。把输入和输出放在不同目录。

~~~bash
s=campuses/gulou/campus6
py=.venv/bin/python
bp=.venv-bpy/bin/python
out="$WORK/court"
yard="$out/yard"
mkdir "$out"
"$py" -I "$s/courtyard6.py" "$WORK" "$take" "$out/base"
"$py" -I "$s/courtyard6.py" "$WORK" "$take" "$yard" --house
common=("$WORK" "$maps" "$field" "$take" "$WORK/film6")
"$py" -I "$s/gardenview6.py" "${common[@]}" "$out/base" "$out/before" --side 680 --passes 3 --proof
"$py" -I "$s/gardenview6.py" "${common[@]}" "$yard" "$out/after" --side 768 --passes 5 --proof
"$py" -I "$s/gardenboard6.py" "$out/before" "$out/after" "$out/comparison.jpg"
"$py" -I "$s/gardenexchange6.py" "$yard" "$take" "$out/Rabe.glb"
"$bp" -I "$s/gardenread6.py" "$out/Rabe.glb" "$take" "$out/check" \
    --views film south rear roof east --width 896 --samples 5
"$bp" -I "$s/gardenread6.py" "$out/Rabe.glb" "$take" "$out/house" \
    --isolate --views south east rear roof --width 832 --samples 6
"$py" -I "$s/gardenboard6.py" "$out/check" "$out/house" "$out/reopened.jpg" --imports
"$py" -I "$s/develop6.py" "$WORK" "$take" "$out/film" --only rabe --passes 2 \
    --preset veryfast --crf 11 --courtyard "$yard" --maps "$maps" --field "$field" --lights "$lights"
"$py" -I "$s/stills6.py" "${common[@]}" "$out/plates" --only rabe --courtyard "$yard"
~~~

把重拍的第 20 镜和第 15 幅照片单独交给剪辑及图册程序。其他镜头组里略过 rabe，避免重复命名。已经有原底片时保留原目录，用符号链接另选一份只含其他镜头的清单。镜头和照片均把庭院摘要写入来源记录。底图与衍生数据源自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，依据 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。

## 重新打开独立庭院工程

在[整校 Blender 卷](camera-06.md)解压位置旁生成可改的 90 帧摄影场景。变量 library 指向含 campus.blend 的文件夹。第 1、41、90 帧分别对应 F1920、1960、2009。F1960 也是全景图的站位。原住宅集合仍在原库中，单独关闭它在这一场里的可见性和渲染。

~~~bash
.venv-bpy/bin/python -I "$s/gardenedit6.py" "$WORK" "$take" "$yard" "$library/Gulou-Court.blend"
~~~

首轮保存后复查焦距时，Blender 4.5 的同一动画动作中，物体与镜头数据分属两个槽。以旧接口读全局曲线会漏掉数据槽。改用各自的槽，读取 90 组位置、姿态、焦距、焦平面、光圈曲线，在首、中段与末尾再实际求值检查。对于已经写出且还没有 .audit.json 的文件，给上面的指令加 --check 即可对原文件重读。无需覆盖已有场景。

Blender 4.5.16 打开 Gulou-Court.blend，核对 2,348 件对象，逐项对照网格、材质编号和房屋显隐。各曲线与摄影表相应数值的最大绝对差约 0.00003044，跨量纲取最大。文件 4,156,411 字节，SHA-256 为 `02ade6440c17d72623436b28680a7a31b07c516eceb00cb75ed9d125404699c5`。退出时 bpy 报残留约 0.009 MB，进程退出码为 0。已看庭院主镜头、4K 画幅及实时版，独立 Blender 光照与电影光照仍需分开比较。此时 Cloud 工作盘余量约 1.1 GiB。
