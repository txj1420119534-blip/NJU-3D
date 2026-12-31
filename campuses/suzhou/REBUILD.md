# 南京大学苏州校区 · 从源码生成两区整校

这套复建入口对应东门、屋顶和远景增订后的 N8。目标为 2026 年底可辨认的建成范围。实际依据含不同年份的校图、设计资料和竣工影像。比例和位置可供模型推敲，不能用作现场测绘、寻路或无障碍合规判断。

## 生成模型

在 NJU-3D 仓库根目录操作。先按仓库说明使用已验收的 GIS 与 Blender 两套 Python 环境。不要把 bpy 和 GIS 装进同一个解释器。已核对的 GIS 环境含 Python 3.12.14、NumPy 2.5.5、SciPy 1.18.1、Shapely 2.2.0、pyproj 3.8.0、Pillow 13.0.0 和 OpenCV 4.14.0。Blender 为 4.5.16 LTS。

```bash
z=campuses/suzhou
p=.venv/bin/python
b=.venv-bpy/bin/python
r=build/suzhou/run-my-n8
n="$r/north8"
bash tools/storage.sh --list
"$p" -I "$z/rebuild.py" "$r"
"$p" -I "$z/rebuild.py" "$n/site" --check
bash tools/storage.sh --list
```

若使用小型源码包，请将 `z` 设为解压后的 `Suzhou-Rebuild` 目录。包内的 `REVISION.txt` 对应 GitHub 源码版本，`SHA256SUMS` 可在解压目录内用 `sha256sum -c SHA256SUMS` 检查。仓库环境、工具、摄影原件、渲染成品和大缓存均不随小包提供。依赖与运行方式见 [NJU-3D](https://github.com/txj1420119534-blip/NJU-3D/tree/dev/suzhou/campus-01)。

新建时给出一个未使用的 `r`。程序从 H 开始，顺次生成 N1、N2、N4、N6 和 N8。N3、N5、N7 不参与。每一步比对网格、场景摘要、上游装配、59 个站位和逐帧摄影路径。最后还做几何和屋面净空检查。运行时只暂存本次生成的相邻两步，保留每步日志、`geometry.json`、`rebuild.json` 和 `north8/site`。加 `--keep` 可保留全部中间版本。已有 H 时，加 `--base 路径/site` 直接核对和读取 H，原目录不会写入。若中断，保留日志，下一次用新目录。

|交付依据|N8 应得到的结果|
|---|---|
|`north8/site/mesh.bin`|SHA-256 `21abbf0f33be906699c2361fd79950b6733a307fb2f3c88fc44bf36b3f6b0e53`|
|`north8/site/campus.json`|SHA-256 `b9fd9f7a58e9f74a1d08035daf5f1b8f41930e329c080605f7cbb7a0c75e03c9`|
|几何|1,132 个原型、48,703 次放置，9,085,086 个原型三角面，展开共 103,289,687 个|
|相机|1,436 台命名相机，59 章共 6,330 帧，24 帧每秒|

`--check` 读已有 N8 的三个文件，比较本次交付的几何与场景摘要并检查父级记录。它不会重新渲染或重新执行 Blender 导入。若要改参数，从对应阶段的脚本单独另建版本。复建器会拒绝把发生变化的模型认作原版。几何一致也不保证不同版本导出的 Blender 二进制哈希相同，重新导出后要再次打开检查。

## 导出和编辑

```bash
"$b" -I "$z/porch/exchange8.py" "$n/site" campus "$n/blend/Suzhou.blend"
"$b" -I "$z/porch/exchange8.py" "$n/site" read-blend "$n/checked-blend" --keys campus --source "$n/blend"
"$b" -I "$z/porch/read_lamps.py" "$n/site" "$n/blend" "$n/lights.json" --keys campus
"$p" -I "$z/porch/exchange8.py" "$n/site" glb "$n/glb"
"$b" -I "$z/porch/exchange8.py" "$n/site" read-glb "$n/checked-glb" --keys campus --source "$n/glb"
```

顺次运行以免内存峰值相叠。若只想单独编辑天枢楼和文正楼，可以用下列命令，输出到新的分栋目录。

```bash
"$b" -I "$z/porch/exchange8.py" "$n/site" parts "$n/east" --keys tianshu wenzheng
"$b" -I "$z/porch/exchange8.py" "$n/site" read-blend "$n/checked-east" --keys tianshu wenzheng --source "$n/east"
```

模型米制，X 向格网东、Y 向格网北、Z 向上。南雍楼北门门槛中心为本地原点。在 EPSG:32651 下投影原点约 E 250848.295、N 3471915.293 m。九处路网检核的平面 RMS 为 18.831 m。模型标高相对门槛，绝对高程未知。角度和尺度的摄影估计、临时几何、家具、灯光、植被和早晚期资料冲突详见同一版本的 `survey/README.md` 与 `notes/`。衍生作品须保留 [survey/NOTICE.txt](survey/NOTICE.txt) 中的 OSM、地形和其他署名与许可说明。不要把参考照片当作可分发贴图。

GLB 面向几何和材质交换。完整的灯光、相机路径及可编辑集合在 Blender 工程内。分栋文件使用局部原点，分项可能重叠，不宜直接全部堆回整校。浏览器路线另见仓库中的 `web/` 和 `guide/`。未在 Unity 或 Unreal Engine 中做实机验收。
