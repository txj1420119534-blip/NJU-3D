# 雨歇 · 鼓楼夜路

![夜路九次运动试拍的中间帧](../../../docs/evidence/campus-06/after-rain.jpg)

从汉口路门灯下走进中大路，镜头贴近雨后路面，再抬起看图书馆。穿过梧桐、台阶与礼堂前的暮色，最后沿北大楼飞檐后退。屋顶的近景是空中摄影，贴地段按摄影车高度布置。章名中的钟声、灯光和天气均为创作设定。周边塔楼为估建，不能用来判断实际窗户的使用状态。

## 镜头及证据

在日间总装的米制场景中单独放样了九个镜头。平移、俯仰和升降由三维摄影机完成，路面积水反射、树冠遮挡、窗灯和立面的相对运动均在场景内重新求交。[路径定义](../campus6/bluepath6.py)记录起止点、曲线控制点、对焦点和速度。试拍后扩大了第八镜的取景范围，退到能同时看见完整山墙和两侧屋脊的位置。

| 镜头 | 帧数 | 主要检查 |
| --- | ---: | --- |
| 门灯、灯下 | 108 + 72 | 门楣字、门柱、伸缩门边缘和门内黑位 |
| 一洼天光、最后一排灯 | 96 + 96 | 反光、台阶、玻璃分格和室内层次 |
| 梧桐夜路、穿堂风 | 84 + 84 | 路肩、树干、地灯和郑钢楼入口 |
| 檐口的余晖 | 96 | 礼堂剪影与两侧灯光的明暗关系 |
| 飞檐、北园晚钟 | 84 + 144 | 红星、瓦垄、屋脊、树冠及远景层次 |

每秒 24 帧，共 864 帧、36 秒。九段运动在各自镜头内共约 53.6 米，镜间切换的位移不计。另有 126 帧片尾，右侧绘出灯具及镜头路径的平面位置。相机表 SHA-256 为 `8a944b99071597b02394a376cf937dab633a28917bea955c92ffe50fe111d989`。这一版完成了 427,680 次画幅内采样和 60,480 次周向净空采样，轨迹报告没有触发异常条件。镜头检查只针对指定摄影路径。

[布光表](../campus6/eventide6.py)根据几何和材料识别 20,833 个候选窗单元与 377 处场地灯位，另设 20 处造型补光，读取总装已有的 335 处室内灯。远近光源按表演需要调色，同一窗格不会随摄影机位置明灭。没有据此推算实际照度、真实室内分区或校内开放时间。雨后石面在掠射角下保留较强镜面反射，朝下看时增加漫反射。天空用程序生成。

## 试拍与声音

逐镜看过首、中、尾的 27 幅构图小样，另在各镜头中间取连续三帧，检查摄影机运动、湿地反射及窗框在运动中的遮挡。上图取自第二组测试。对照普通内核与八条光线成组求交的内核，使用相同的 768 × 324 镜头和每像素两次采样。两组共有 6,718,464 个像素，3,131 个像素的至少一个通道发生变化。最差单帧 PSNR 为 67.50 dB，最差单帧通道平均绝对误差为 0.00235，个别通道最大差值为 62，单位按 0 至 255 计。三帧测试含镜头启动时的历史积累，不能替代整段连放。

[声音工程](../campus6/rainmusic6.py)程序合成门内外声场、水滴、脚步、键音和钟声。第二次混音把前段键音降至 0.83，钟声调到 1.135。已试听 41.25 秒的立体声母带。48 kHz 立体声 FLAC 回读测得综合响度 −18.5 LUFS，响度范围 5.0 LU，真峰值 −5.5 dBTP。音频与画面共享剪辑表，每帧对应 2,000 个采样点。

## 复拍

接续[日间摄影](camera-06.md)，沿用同一套总装、材质库、烘焙光场和 Embree 4 头文件。下面的 WORK 指向生成了 survey.geo 和 film.bin 的那一版场景，maps 和 field 分别指向其 maps.bin 和已校验的光场，take 为日间摄影机目录。以新的输出目录运行，已校验的分镜可以在断点处继续。

~~~bash
s=campuses/gulou/campus6
py=.venv/bin/python
out="$WORK/night"
mkdir "$out"
export OMP_WAIT_POLICY=passive GOMP_SPINCOUNT=0 OMP_NUM_THREADS=3
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -I"$headers" \
    -DNJU_DUSK_BATCH -DNJU_DUSK_LIGHTS "$s/eventide6.cpp" \
    -l:libembree4.so.4 -o "$out/eventide"
"$py" -I "$s/eventide6.py" "$WORK" "$out/light"
"$py" -I "$s/bluepath6.py" "$WORK" "$out/path" --widen
"$WORK/negative_check" "$WORK/survey.geo" "$out/path/camera.txt" "$out/path/rays.csv"
"$py" -I "$s/negative_report.py" "$WORK" "$out/path" "$out/path/rays.csv" "$out/path/sweep.json"
night=("$WORK" "$out/path" "$out/eventide" "$maps" "$field" "$out/light")
"$py" -I "$s/bluecut6.py" "${night[@]}" "$out/proof" --proof --width 768 --samples 3
"$py" -I "$s/bluephoto6.py" "$WORK" "$maps" "$field" "$take" "$out/light" \
    "$out/eventide" "$out/prints" gate film_librarydoor steps hall museum north --width 2560 --passes 12
"$py" -I "$s/bluecut6.py" "${night[@]}" "$out/clips" --width 2048 --samples 2
"$py" -I "$s/dailies6.py" "$out/path" "$out/contact" "$out/clips" --count 9
"$py" -I "$s/rainmusic6.py" "$out/path" "$out/rain.flac" --keys .83 --bell 1.135
"$py" -I "$s/rainprint6.py" "$WORK" "$out/path" "$out/light" "$out/end.png" \
    --score "$out/rain.flac" --folders "$out/clips" --out "$out/rain.mp4" --preset medium
~~~

要独立检查两种求交方式，可以再编译一份去掉两个 NJU_DUSK 宏的程序，命名为 scalar。

~~~bash
for name in scalar eventide
do
    "$py" -I "$s/blueverify6.py" expose "$WORK" "$out/path" "$maps" "$field" \
       "$out/light" "$out/$name" "$out/verify-$name"
done
"$py" -I "$s/blueverify6.py" compare "$out/path" "$out/verify-scalar" "$out/verify-eventide" "$out/check.jpg"
~~~

镜头输出为 BT.709、24 fps、全色度 H.264 中间文件。归档用 MP4 由剪辑器重新核对镜头顺序、尺寸、帧数、剪辑表、几何及声音摘要，再编成 4:2:0。Unity 和 UE5 的体积雾、阴影和湿地材质仍需在各自渲染管线中校准。

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。

## 2026-12-30 九镜连放

[播放《雨歇》](../../../docs/evidence/campus-06/Dusk.mp4) · [逐镜检查表](../../../docs/evidence/campus-06/Gulou-Rain-shots.json) · [原片编码检验](../../../docs/evidence/campus-06/Gulou-Rain-transfer.json) · [观看版检验](../../../docs/evidence/campus-06/Dusk-transfer.json)

[![从汉口路到北大楼的九个中间帧和片尾](../../../docs/evidence/campus-06/rain-frames.jpg)](../../../docs/evidence/campus-06/Dusk.mp4)

沿着南门的倒影走进校园。图书馆门前先拍地面的光，再仰拍窗上的字。中大路的薄雾和墙灯靠在同一排树旁。礼堂的傍晚、塔顶的红星和远处的亮窗是根据现有模型布光的情景。灯光开启情况、路面含水程度和建筑背面仍有推定。

正片中的九次摄影共 864 帧，加上 126 帧片尾，合计 41.25 秒。逐段检查 54 格取样及各段中帧，跟踪 846 组连续三帧、209809 个特征点，未检出重复画面。编码后再检查 9 个中间帧、片尾和两套差异图版，听取校门至图书馆及北大楼至片尾。图书馆门窗的亮暗交界和路灯附近的树叶容易在缩小后丢失细线。放映版保留原片的立体声码流，约 −18.5 LUFS，真峰值 −5.5 dBTP。

| 文件 | 大小（字节） | 仅摄影画面 SSIM | SHA-256 |
| --- | ---: | ---: | --- |
| Gulou-Rain.mp4 | 50453584 | 0.98960 | f12fcb211d4bce00efd6e995be37458bc49b1d0c321a59ca73e7cbdbfa035df1 |
| Dusk.mp4 | 9063728 | 0.98575 | 7df83e65dba6e51cca086dc1464184ab4dc44c4bb057001c0bf7ba54aef1fbe2 |

第一行与中间底片比较，第二行与同法缩小到 1024 × 432 的原片比较。原片在 Cloud，第二行随源码提供。九镜摄影在同机并行时历时约 209 分钟，占约 433 个 CPU 分钟。原片与看片版另用约 6.4 个 CPU 分钟编码。FFmpeg 和 VSE 两种方式都已测试定位，见[剪辑工程](splice-06.md)。
