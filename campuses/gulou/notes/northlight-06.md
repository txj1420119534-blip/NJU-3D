# 北园初灯

一台 4∶3 相机从南草坪向上移动。前景有树梢、树篱和浅水，中景是北大楼塔身，背后是较高的现代建筑。草坪起点沿用[2017 年 9 月的 W47 机位](lawn-06.md)，第一帧的镜头为 29.2372 毫米，f/5.6。十秒内从斜阳过渡到蓝调时刻，结尾焦距为 67.2872 毫米。影像与声音是三维创作。没有该机位同一晚的照度、天气或钟声记录。

![首行是开场和向前移动后，后三行依次比较远楼亮度、庭灯和塔尖间隙](../../../docs/evidence/campus-06/bluehour.jpg)

## 试拍和复核

图中为独立追踪的 640 × 480 试帧，4 个采样，发布时并列缩小。第一排为 E 第 0 帧和 G 第 40 帧。第二排对照 D 和 G 第 80 帧，第三、四排对照 E 和 G 第 120、239 帧。序号从零开始。

1. B 从草坪直接拉近到 39.677 毫米。收尾时画面最右缘留有狭窄一条远楼，左侧高楼顶端几乎碰到上边。D 再拉长焦距，使末帧主角变成红星、瓦当和爬山虎。窗灯按开间和楼层分时点亮，两个三头灯的衰减和散射跟随实际亮度。
2. E 让北侧城市处于云影中。远楼左面的高亮减弱，虚构的两块暖反光板给塔身和草坪补光。添加的光受场景遮挡，落日结束前渐隐。西侧现代楼仍然压住北大楼檐角。
3. F 让相机向西再走 4.51 米，利用前后景的视差分开建筑轮廓。G 把这段偏移加到 7.31 米。庭灯亮起时俯仰稍缓，留出一段地面倒影，向上收尾时檐角与远楼间已有天空。两栋建筑均留在原坐标。选 G 进入连续曝光。
4. 夕阳高度从约 16.3° 到 −13.8°，云层有风向偏移。这是为十秒片长设定的时间压缩。庭灯、散射、草坪和窗后的灯光都在场景中求值，没有从静帧采样或做画面变形。镜头保留 39 组随风网格。固定姿势的八位行人从主射线、反射和阴影中一并隐去。
5. 240 帧逐帧检查 31 × 19 条视锥射线、96 个全向探测点、红星和正下方。共 164,880 条射线。视锥采样最近 3.784 米，周围净距最近 0.861 米。红星的目标点 (1.51, −9.50, 27.99) 在每帧都打中同一件红色珐琅，实例 3273、材质序号 790。采样检查不能代替完整的碰撞检测。
6. G 共 15.384 米，峰值速度 2.948 米/秒，峰值转向 2.586°/秒，红星中心始终在画面宽度的 52.0%–53.1% 之间。位姿表 SHA-256 为 `d885d3835b02c7ed37e146140f969f2aa58451bef9fab664ebfc38a77975e85c`。相机坐标是模型局部米制，地形和背面有推定。
7. 合成 48 kHz 双声道，钢琴、弦乐、滴水、树声和一次乐曲钟音共 29 项事件。以庭灯达到一半亮度的第一帧 103 为重音。导出 24 位 FLAC 后解码 480,000 个双声道采样点，最大往返误差 1.19 × 10⁻⁷，整合响度 −18.5 LUFS，真峰值 −5.4 dBTP。钟音无现场依据。

## 独立复建

从[七处机位](vesper-06.md)的命令接续，保留夏季造景和同一机位 3840 × 2880 的 36 采样暮色记录 even。输入清单会核对校园、材质、种植分层、灯具、玻璃索引与机位的摘要。程序使用相机和光照记录，不读取旧图的像素。

~~~bash
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -Wall -Wextra -I"$headers" \
  -DNJU_DUSK_BATCH -DNJU_DUSK_LIGHTS -DNJU_WET_SILVER -DNJU_NORTH_BOUNCE \
  "$s/northlight6.cpp" -l:libembree4.so.4 -o "$out/northlight"
flight=("$WORK" "$maps" "$field" "$light" "$lawn" "$out/even" "$out/northlight" "$out/track")
"$py" -I "$s/northlight6.py" survey "${flight[@]}" --finish drift
"$py" -I "$s/northlight6.py" proof "${flight[@]}" "$out/proof" --width 640 --passes 4
"$py" -I "$s/firstlight6.py" "$out/track" "$out/Gulou-North-Stereo.flac"
~~~

比较 E 与 G 时分别用 spire 和 drift，F 用 arc，曲线在 northlight6.py 中。D 是去掉 NJU_NORTH_BOUNCE 的 spire。改变程序、场景或镜头时，用新目录重新做 survey 和 proof。每轮影像的摄影状态由 edit.json、camera.txt、rays.csv 确认。

背景数据源为 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，遵循 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。W47 取景依据为 Johnson0323 的[南京大学北大楼照片](https://commons.wikimedia.org/wiki/File:The_zhongshan_building_in_nanjing_university.jpg)（[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)）。没有复制原图像素。校区外部楼房有简化，具体房间、灯光、植被和湿度不作现状测量使用。未在 Unity 或 UE5 中实测。
