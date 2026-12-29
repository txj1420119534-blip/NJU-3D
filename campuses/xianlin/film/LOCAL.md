# 在本机续拍仙林

拍摄 55 秒的宽银幕短片时，打开与主工程同级的 `Scope.blend`，按[短片的帧号和复拍说明](scope/README.md#本机出图)操作。下文使用 448 秒长片的 `Journey` 时间线。两者帧号不同。

已有带时间线的[便携工程](../BUILD.md#带时间线的便携工程)时，解压后让 `Xianlin.blend`、`libraries.json` 和 `Libraries/` 位于同一目录。准备 Blender 4.5 LTS。下面的 [local.py](local.py) 可单独保存到本机，使用 Blender 自带 Python、bpy 和标准库。渲染无需重建地形、安装 GIS 环境、调用外部资产或重新下载贴图。

手动试拍时，打开工程，切换到场景 `NJU · Xianlin / Journey`。在时间线输入第 812 帧，先把分辨率比例调到 25%，在渲染属性中把采样降到 8，按 F12 查看题名石。需要长期编辑请先将主文件与链接库整体另存。下面的批量命令专用于未经改动的便携版，会逐个校验源文件哈希。

## 列出分镜与试拍

在本机的空白工作目录放好脚本。以下示例使用相对路径，带空格的路径用引号括起。Blender 可执行文件使用完整路径，命令仅占用新开的后台进程。脚本放在工程包之外。

**Windows PowerShell**

```powershell
$Blender = "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"
& $Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P .\local.py -- .\Xianlin-01 --list
& $Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P .\local.py -- .\Xianlin-01 .\trial --frames 812 4718 10326 --width 448 --samples 3 --threads 2
```

**Linux 和 macOS**

```bash
# Linux 使用实际的 Blender 4.5 LTS 可执行文件
blender45=/opt/blender-4.5/blender
# macOS 可改用下面一行
# blender45=/Applications/Blender.app/Contents/MacOS/Blender
render=("$blender45" -b --factory-startup --disable-autoexec --python-exit-code 1 -P ./local.py -- ./Xianlin-01)
"${render[@]}" --list
"${render[@]}" ./trial --frames 812 4718 10326 --width 448 --samples 3 --threads 2
```

已有仓库中 Blender 4.5 的 Python 环境时，可用等价入口。仓库环境中的 `blender` 可执行文件与 `.venv-bpy` 的版本可能不同，请分别核实。

```bash
.venv-bpy/bin/python -I campuses/xianlin/film/local.py -- "$dest" --list
.venv-bpy/bin/python -I campuses/xianlin/film/local.py -- "$dest" "$work/trial" \
  --frames 812 4718 10326 --width 448 --samples 3 --threads 2
```

| 试拍位置 | 分镜 | 示例帧 |
| --- | --- | ---: |
| 南门题名石与校名 | Inscription | 812 |
| “學”字及石面侧光 | Gold2 | 974 |
| 中轴进入二源广场 | AxisToLibrary | 2125 |
| 图书馆二层风斗和题壁 | du_scroll | 4718 |
| 教学楼和报告厅 | StairsToLecture | 6600 |
| 方肇周体育馆 | Gym2025 | 7440 |
| 香雪海园水岸 | XXH_Quay | 9200 |
| 藜照湖夜景 | FountainShore | 10326 |

## 后台批量渲染

以下示例接续上面的 Bash 数组。Windows 中将 `--` 后的工程目录、输出目录和参数换为对应内容即可。一次只选一种帧范围，编号从 1 开始，区间包含两端。默认使用 CPU。以下 GPU 名称供本机选择，Cloud 没有相应硬件实测。

```bash
# 单帧，先确认本机能装入场景。根据实际硬件选择或省略 --device
"${render[@]}" ./proof --frames 974 --width 1920 --samples 16 --device OPTIX
# 连续 48 帧，以 CPU、固定采样输出带显示变换的 16 位 PNG
"${render[@]}" ./clip --span 913 960 --width 1920 --samples 32
# 同样的参数检查已完成帧，向后续拍
"${render[@]}" ./clip --span 913 1032 --width 1920 --samples 32 --resume
# 整个分镜，16 位浮点线性 EXR，供外部调色
"${render[@]}" ./linear --shot Gold2 --width 3840 --samples 64 --exr
```

- GPU 选项为 `OPTIX`、`CUDA`、`METAL`、`HIP`、`ONEAPI`。使用本机支持的那个后端，脚本启用其报告的全部匹配设备。如果找不到设备将报错，请核查驱动与支持列表。不会写入用户偏好。显存、驱动、实际加速比和后端支持须在本机复核。分辨率调低只能减少一部分显存，场景和加速结构仍需载入。
- 默认是 1280 × 720、16 采样、6 次反弹和 Open Image Denoise。宽度取 128 至 8192 间的 16 的倍数。默认使用自动线程，可用 `--threads` 限制。用 `--raw` 关闭降噪。`--exr` 会输出场景线性 RGB，后期需按 Blender 色彩管理显影。随附影片来自相同时间线的专用 CPU 渲染器，光照、景深、反射和粒子细节与 Cycles 有区别。
- 输出目录必须在工程包之外。每帧独占六位编号子目录，包含一张图与记录相机、耗时和摘要的 `camera.json`。开始新任务前先估算单帧耗时、磁盘总量和写入速度。多机分配不同的帧段和输出根目录。不要让多个进程同时写同一帧。
- 续算时保持场景、软件、设备、脚本与拍摄参数一致，明确加 `--resume`。脚本会核验同名已完成帧。遇到不匹配内容会停止，保留已有输出。中断时点号开头的独立临时目录留作排查，不参与合成。另起目录更换参数，保留已验收版本。

## 合成无声片段

在 `clip` 目录外用 FFmpeg 合成上例中的 120 帧。确认时间基为 24 fps。附带的整片字幕按原始时间线定位，截取小段时需相应偏移。

```bash
ffmpeg -n -framerate 24 -start_number 913 -i "clip/%06d/beauty.png" \
  -frames:v 120 -an -c:v libx264 -pix_fmt yuv420p -crf 17 "Gold2.mp4"
```
