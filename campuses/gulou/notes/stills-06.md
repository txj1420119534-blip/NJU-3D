# 鼓楼六稿 · 梧桐深处的三十个机位

![北大楼南面，原幅 3840 × 2160 的缩略版](../../../docs/evidence/campus-06/north.jpg)

在塔身对面稍微抬高眼点，让红星与斗拱、檐下的几层叶片和校外的城市同时入画。首轮样片的楼顶过于贴边，重选了镜头。图中可以数出窗扇前的叶片、屋檐上的圆瓦当和垂脊末端。这个视点离塔身很近，9.23 毫米的直线投影在画边拉得很开。请用实景对照里的草坪机位核对远近关系。紫峰大厦及附近街坊为估建。底图和衍生数据来自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。

## 取景

[相机表](../campus6/stills6.csv)共三十行，17 个机位逐列核对电影轨迹，13 个机位为单独取景。宽银幕 19 幅，3840 × 1620。横幅 11 幅，3840 × 2160。每个像素分别积分 12、16 或 20 次，记录焦距、焦点、光圈、时刻和渲染器摘要。片中第一帧为 F0000，与 Blender 上的第 1 帧对应。摄影机的局部格网与投影说明见[摄影记录](camera-06.md)。

第七幅与第六幅相向。骑行路线固定在同一条中大路，人物是虚构角色。反拍时机取 F0752，位置按当时车身坐标向前 16.3 米、向右 4.27 米、向上 0.82 米。镜头 43.5 毫米，焦点 16.676 米。切换到[近景演员](portrait-06.md)后，在关节局部空间给衣料加细纹，平滑相接曲面并保住锐边。人物、落叶和路树都参与遮蔽。沿相机到每个可见表面的视线，在前 86 米内对太阳可见度积分，经过树冠的光有了方向。密度随高度衰减，单次散射相函数的各向异性参数取 0.595。空气浓度和季节是拍摄设定。

## 重新出片

先完成[正片轨迹、灯光与投影](camera-06.md)、[近景自行车](portrait-06.md)。以下沿用同一套 WORK 和 take。取景表的检验需要 sweep.json，常规曝光读取 front.light 和与当前模型配套的 light.field。后者随第一次拍摄建立。若头文件来自已安装的系统目录，可设置 EMBREE_INCLUDE。已有摄影程序不需要重编。

~~~bash
s=campuses/gulou/campus6
py=.venv/bin/python
headers=${EMBREE_INCLUDE:-"$WORK/includes/usr/include"}
if [[ ! -f "$headers/embree4/rtcore.h" ]]; then headers=/usr/include; fi
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -Wall -Wextra \
    -DNJU_PORTRAIT -I"$headers" "$s/mist6.cpp" -l:libembree4.so.4 -o "$WORK/mist6"
"$py" -I "$s/reverse6.py" "$take" "$WORK/bike" "$WORK/candidates.txt"
sed -n '7p' "$WORK/candidates.txt" | cmp - <(sed -n '8p' "$s/stills6.csv" | cut -d, -f6)
export OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1
camera=("$py" -I "$s/stills6.py" "$WORK" "$WORK/maps.bin" "$WORK/light.field" "$take" "$WORK/film6")
motion=(--leaves "$WORK/autumn/drop.txt" --rider "$WORK/bike/rider.bin"
        --portrait "$WORK/detail/rider.bin" --mist "$WORK/mist6")
"${camera[@]}" "$WORK/contact" "${motion[@]}" --proof --width 960 --passes 5
"$py" -I "$s/folio6.py" "$take" "$WORK/check.zip" "$WORK/contact" --proof
"${camera[@]}" "$WORK/prints" "${motion[@]}"
"$py" -I "$s/folio6.py" "$take" "$WORK/Gulou-06-Stills.zip" "$WORK/prints"
~~~

分批出片可对每一批指定不同的空目录名，并在摄影命令后加 `--only north ivy reading` 等机位名。最后将所有批次目录一同传给 folio6.py。成册时遇到缺幅、重复、抽样不足、混入小样、原始像素或场景摘要不一致都会报错。ZIP 内为带 sRGB 配置的全尺寸 4∶4∶4 JPEG、每幅的曝光记录、说明和校验表。JPEG 是有损交付版，读回后以八位 RGB 原稿核对峰值信噪比。原始 PNG 与它的像素摘要另存于构建目录。

## 检查记录

首轮看过全表低清样片。北大楼、钟亭、郑钢楼和逆光骑行重选或调整了构图，另看过四张 960 × 540 二次小样。打包程序用选定的三十幅小样走完全程。北大楼第一张大图以 3840 × 2160 和每像素 20 次积分出片，逐像素回读无差异，检查了全幅与塔顶局部。原始 PNG 12,451,788 字节。内存与四核时间共享，含载入和写文件的墙钟耗时约 51 分 32 秒。后续以实际交付包的机位表和检查记录为准。

相机模型、近景纹理与雾量可改，焦距和光学效果不能用于恢复原照片的相机内参。外部引擎的雾、灯光、法线和透明度仍需分别调校。
