# 鼓楼 05 · 本机放映与终渲

在工作盘解压整个文件夹，保持六个建筑库与 `campus.blend` 的相对位置。使用 Blender 4.5 LTS。把 05 留作基准，再复制整个文件夹精修。总装有相机、地形、草、乔灌木、灯光和校门。进入单体的 .blend 可以直接编辑建筑，再回总装重载相应链接库。

- 在 `Gulou.html` 中跳转 13 个地点，或在播放器打开 `Gulou.mp4`。需要在同一目录保留两者。`Passages.mp4` 是按原步速选出的十段短片。
- 在 `compare.html` 中选择 19 组固定镜头，先比较第四稿和第五稿，再切换五稿全览。拖动滑块可检查同一位置。`Gulou.pdf` 补充其他建筑的细节和内部视角。
- 在 Blender 总装中按小键盘 0 进入活动相机 Gulou_05_Walk，时间范围 1–8905，24 fps。室外零点为北大楼门前。时间轴上有中文章节，可用标记定位。用实体模式看运动，用 F12 测静帧。
- 本机渲染为 Cycles 路径追踪。成片使用单独的 CPU 预演渲染器，反射、曝光、树叶风动与相机快门会与 Cycles 有差别。风声、脚步和鸟声是合成音轨。工程不含现场录音。
- 先核对日期、影长和实测尺寸，再开始长渲染。北楼屋脊和台阶尺寸、树种与分布、宿舍改造范围、室内开间和高程仍有估计。其余校园建筑含体块示意。Unity 和 Unreal Engine 5 尚未实机验证。

## 按帧试渲

在解压目录打开终端。把命令中的 blender 换成本机程序路径。Windows PowerShell 可用调用运算符和带引号的完整路径。Python 脚本只读取同目录工程，在指定的输出目录生成 16 位 PNG，保留已存在的帧，不回存原工程。先在磁盘空间足够的新目录试渲。

```bash
blender -b --disable-autoexec --python-exit-code 1 -P local_cycles.py -- --frames 1 6361 7401 8072 8571 8905 --samples 16 --width 960 --output tests
```

默认 CPU。确认显卡和驱动后显式加 `--device OPTIX`、`--device CUDA`、`--device HIP`、`--device METAL` 或 `--device ONEAPI`，后端不可用会报错。先记录一帧的峰值显存和文件大小，估算总耗时和空间。没有显卡也能低采样检查构图。

## 分段终渲和合成

以下命令只渲染 7401–7424 共 24 帧。停止帧不包括在内。1080p / 128 spp 是起测参数，可根据噪点、时间和显存调整。每套参数用单独输出目录，续渲前检查已有帧是否完好。异常退出时的点号开头文件应单独检查。

```bash
blender -b --disable-autoexec --python-exit-code 1 -P local_cycles.py -- --start 7401 --stop 7425 --samples 128 --width 1920 --output batch
ffmpeg -n -framerate 24 -start_number 7401 -i batch/walk_%05d.png -frames:v 24 -c:v libx264 -crf 16 -pix_fmt yuv420p test.mp4
```

全片可分为多次任务，从 1 到 8905 全部齐备后，检查帧间亮度和植物闪烁。保持 24 fps 便可带回原片音轨与章节。以 full 为完整帧目录。

```bash
ffmpeg -n -framerate 24 -start_number 1 -i full/walk_%05d.png -i Gulou.mp4 -map 0:v:0 -map 1:a:0 -map_chapters 1 -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a copy -movflags +faststart Local.mp4
```

## 数据与署名

© OpenStreetMap contributors · https://www.openstreetmap.org/copyright · ODbL 1.0。SRTM 数据来自美国地质调查局。地理数据来源、可再利用范围与导出说明见 DATA.md。天空和石材来自 Poly Haven，CC0，链接与校验见 maps.json。图纸与照片只用于观察与估读。向外发布前还需核对建筑、标识、字体与数据授权，禁止把私下研究用的原图和带照片的研究册推入公开仓库。
