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

## 连续小样与镜头交换

首次连续试拍为 448 × 336，每个曝光 2 次采样。第 0 帧前在同一位置另算两次曝光以建立时间历史。拍完 240 帧用了 16 分 22 秒，单线程与 4K 骑行片并行。看过首尾、草坪、庭灯亮起前后、屋顶分离过程和影像传输误差最大的画面，也听过带声的完整小样。第一个封装虽有 240 张画面，视频轨却只有 239 个帧周期。改为显式声明每秒 24 帧及编码时间基准，重新从连续的 4∶4∶4 帧生成发布文件。每帧都核对时间戳与长度，再检查新增帧和删帧计数。

- 修正的运动小样共 240 帧，视频、立体声均为 10.000 秒，合成响度 −18.5 LUFS、真峰值 −5.4 dBTP。平均 SSIM 为 0.986815，相对于含署名的待编码画面。连续 238 组三帧跟踪得到 45,148 个有效点，无重复帧或特征不足的三帧组。还测试了从相同摄影文件生成 352 × 264 副本。两者包含相同的 AAC 音频包。
- 在 1920 × 1440 下另拍第 0、103、209 帧，各 7 采样。逐张放大查看红星、爬山虎、树叶遮住的灯罩、檐口、台阶、远楼和窗光。三帧曝光各约 289、182、64 秒，3 个工作线程限制在同一个逻辑 CPU，载入与编码另计。这批照片是运动相机的独立试帧。
- 灯光表使用连续小样日志的 4 项输出与相机时钟，逐帧核对日照、亮灯、室内和天色。镜头摘要、场景、种植、灯组、正面补光和天空版本均与摄影清单比对。输出独立的 JSON，包含 240 行光学记录、两类灯组和太阳位置。它不含画面，能够与更高采样的同轨拍摄交叉核验。

~~~bash
"$py" -I "$s/northlight6.py" roll "${flight[@]}" "$out/short" --width 448 --passes 2
score="$out/Gulou-North-Stereo.flac"
"$py" -I "$s/sundown6.py" "$out/track" "$out/short" "$score" "$out/pilot.mp4" --threads 1 --preset medium
"$py" -I "$s/northlight6.py" proof "${flight[@]}" "$out/native" --width 1920 --passes 7 --keys 0 103 209
key="$out/lens/Gulou-North-Camera"
bp=.venv-bpy/bin/python
"$py" -I "$s/northcue6.py" "$out/track" "$out/short" "$light/lamps.txt" "$WORK/front.light" "$out/lens"
node "$s/validate6.cjs" "$key.glb" "$key.validator.json"
"$bp" -I "$s/northread6.py" "$key.json" "$key.audit.json"
"$bp" -I "$s/northdesk6.py" "$key.json" "$score" "$out/Gulou-North-Rig.blend"
"$bp" -I "$s/northdesk6.py" "$key.json" "$score" "$out/Gulou-North-Rig.blend" --reopen
~~~

### 在其他软件中使用镜头

若镜头要跟着飞檐改变视角，优先使用 USD。取景片门为 36 × 27 毫米，光圈 f/5.6，长度单位为米，Z 向上。USD 的孔径与焦距按场景单位的十分之一计，因此 36 毫米写为 0.36。第 1 帧对应电影 0 秒，第 104 帧对应钟音。Blender 4.5.16 LTS 导入时用 Transform Cache 读取运动，光学参数导入摄影机数据的动画曲线。使用缓存的工程需保留同一份 .usda 文件。独立的 Blender 机位版把位移、旋转、焦距、焦点和光圈直接写入动画，保留可编辑的天空、太阳、三块补光和 732 盏灯。立体声已打包，场景不含校园网格。光源转换、空气与材质按 Cycles 近似，不能保证与影片逐像素一致。

GLB 的根是米制 Y 向上，北为 −Z。第 0 帧开始，末端在 10 秒处再保持最后的姿态一个采样点。核心 glTF 的镜头视场角只表达第一帧。节点 extras.opticalSamples 另存每帧焦距、对焦距离、光圈与曝光。使用原生 glTF 播放器时若没有读取这份表，镜头只会移动和转向。Khronos Validator 2.0.0-dev.3.10 返回零错误、零警告。

| Blender 回读，每种 240 帧 | 最大位置偏差 mm | 最大焦距偏差 mm | 最大对焦距离偏差 mm | 红星最大投影偏差 px |
| --- | ---: | ---: | ---: | ---: |
| USD | 0.003814 | 0.0000063 | 0.003687 | 0.000137 |
| GLB 与光学记录 | 0.003814 | 按附表读出 | 按附表读出 | 0.001285 |
| 独立机位 .blend | 0.003814 | 0.0000038 | 0.003687 | 0.000265 |

每次导入清空测试场景，以求值后的世界矩阵核对位置和方向，并把模型内的红星投影到 1920 × 1440 画面。灯具共 175,680 组帧值，RGB 最大分量差 0.0000021，坐标最大分量差 0.016 毫米。独立机位在新进程重开并复查音轨和灯具。上面均为数值往返差。绝对位置及焦距仍有单张照片估算误差，参见[草坪](lawn-06.md)。

| 文件 | SHA-256 |
| --- | --- |
| Gulou-North-Camera.usda | `0dba5e5cb421209162838d5e925d78757c7da624e1e85d8d4823771ca198087f` |
| Gulou-North-Camera.glb | `a2f9a517965d709cc0c83f860bc691129c25f24ea7fd41eb52cf9e0436846a26` |
| Gulou-North-Camera.json | `2658454b4f06d22b4a82b8313d567bf5f48f54be8e5fb6aefe2b1cb6424d3a22` |
| Gulou-North-Rig.blend | `30af08aa53b8c25704f84bf646363f82d7f81a3d925883edc390167df280661c` |

前序提交 `a7ab2b5`。本次只核验了独立机位。带夏季校园的组合场景需另行检查。变焦动画的影视交接格式、Unity 与 UE 的实际播放表现有别，尚未进入引擎实测。

[USD 动画摄影机](../../../docs/evidence/campus-06/Gulou-North-Camera.usda) · [GLB 摄影机](../../../docs/evidence/campus-06/Gulou-North-Camera.glb) · [完整镜头与灯位表](../../../docs/evidence/campus-06/Gulou-North-Camera.json) · [回读结果](../../../docs/evidence/campus-06/Gulou-North-Camera.audit.json) · [格式检查](../../../docs/evidence/campus-06/Gulou-North-Camera.validator.json)

## 连续曝光和声画版本

[北园初灯 · 1024 × 768 · 10 秒](../../../docs/evidence/campus-06/North.mp4)　[解码与传输检查](../../../docs/evidence/campus-06/North.json)

这条镜头在[新材质](patina-06.md)启用前开拍。它保留了当时的材质，用来判断真实三维摄影机运动和灯光节奏。低机位看得见地面的一小段倒影。第 103 帧的重音落在庭灯亮起时。收尾能看见红星下方亮起的窗，估计的现代楼仍有较大的画面占比。左侧近树的阴影较深。不能用这段夜景来验收新版砖面、檐木或叶脉。

按上方命令的变量继续。用 G 版相机，原片 1920 × 1440，每个像素 9 次采样。渲染过程约 842 分钟，与另一条 4K 片共用 CPU。三维相机在每一个画面独立求值。摄影日志重新生成的相机表、USD 和 GLB 与用小样记录生成的三份文件逐字节相同。

~~~bash
"$py" -I "$s/northlight6.py" roll "${flight[@]}" "$out/long" --width 1920 --passes 9
"$py" -I "$s/sundown6.py" "$out/track" "$out/long" "$score" "$out/Gulou-North.mp4" --threads 2
"$py" -I "$s/sundown6.py" "$out/track" "$out/long" "$score" "$out/North.mp4" \
  --threads 2 --width 1024 --crf 19 --master "$out/Gulou-North.mp4"
~~~

| 版本 | 字节 | 平均 SSIM | 最低帧与 SSIM | SHA-256 |
| --- | ---: | ---: | --- | --- |
| Gulou-North.mp4 | 21,492,712 | 0.993206 | 47 · 0.988668 | `4a4ffa65d5a1c983c502b6a07e6276394274ff24462559383841d9bfbd968e5e` |
| North.mp4 | 3,439,798 | 0.987852 | 47 · 0.980878 | `ea2f4af10cee6efbd378e78c57d4ab2bbfb00917556f5e315a199c6aea3f4d35` |

两次在同一份 4∶4∶4 摄影文件上独立印片。均核过 240 张图的时间和时长、480,000 个音频采样周期、AAC 包散列和响度，测得 −18.5 LUFS、−5.4 dBTP。以各自尺寸、含署名的未压缩画面为准核对。原始相机片在 238 组三连帧内跟踪了 59,972 个点，没有重复帧或稀疏组。实际查看分镜接触表，包括 47 帧、庭灯点亮和高楼退出的过程，并听过完整声音。Git 只存 1024 版及检查记录，1920 版和摄影文件在本轮 Cloud 临时存储。

### 带夏季校园和原创声轨的三维工程

将 Gulou-06-Blender.zip 解压到空目录，保留其中的 campus.blend 和另外十个库。把 Gulou-North.blend 放在同一个目录后打开。无需手动定位声音或额外下载图像。夏季造景已放入这个工程，八位固定姿态的人物都隐藏。另存为新文件即可独立修改焦距、太阳和灯的开灯时刻。

若从拍摄记录重建，另从 Gulou-Weather.zip 取得同版 Gulou-Summer.blend，`D` 为解压后含 11 个库和夏季工程的目录。独立进程依次写入、回读、再次回读，分别与相机表及首次检查记录核对。首次带校园测试发现校验函数的参数数量不匹配，按库检查原有接口修正。独立机位不依赖该接口。

~~~bash
for step in --defer --certify --reopen
do
    "$bp" -I "$s/northdesk6.py" "$key.json" "$score" "$D/Gulou-North.blend" \
        --summer "$D/Gulou-Summer.blend" "$step"
done
~~~

[整校工程回读记录](../../../docs/evidence/campus-06/Gulou-North.desk.json)包含每个库的文件长度、嵌入音源和相机表的 SHA-256。两次重开均检查了全部 240 帧的相机通道、732 盏灯的 175,680 组值、四个时间标记对应的世界矩阵和红星位置。位移分量误差小于 0.004 mm，RGB 最大分量差 0.0000021。写入进程峰值常驻约 3,190 MiB，Blender 写完退出时提示尚有 0.008698 MB 的内存块未释放，回读进程均成功退出。未对这份 Blender 组合文件逐帧重渲。声画版本仍以独立摄影程序的曝光为准。

Gulou-North.blend 共 59,775,917 字节，SHA-256 为 `fc30083886ab505f5d186e8ac10c5190f5902a3f4969e2f96d099fc83577ccf7`。与原尺寸影片一样，该工程仅在本机临时共享内存中，Git 仅存源码、检查记录与小片。前序提交 `c511f50`。
