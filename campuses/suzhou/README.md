# 南京大学苏州校区 · 第一轮

目标为 2026 年底建成状态。苏州线使用 `dev/suzhou/campus-01`，共同基线 `6a90283e15735c5a9013f92e3f04af9fcc860e15`。只维护此校区。第一批包括两区 59 个编号的[定位、误差、图源和地理数据许可](survey/README.md)，以及东区教学行政综合体的剖面试装。设计依据以[中衡设计平剖面和竣工摄影](https://www.artsgroup.cn/zhonghengdongtai/rewenlianjie/2023-12-29/558.html)为主，另核读校方图册、260825 版校图与两组校方视频。2022 年的虚拟景观地图早于建成，未据此补足实景细节。

![南雍楼北门为投影原点](survey/control.png)

## 空间控制

2026-12-29 取证。WGS84 投影到 EPSG:32651，轴为格网东、格网北、上，米制。局部 `X=E−250848.295`，`Y=N−3471915.293`，即投影分量到场景 θ=0°。南雍楼北门门槛中心为原点。子午线收敛角约 −1.364°，真北约在 +Y 向东 1.364°。竖向 H₀ 为门槛顶本地 0 m，绝对海拔未实测。九处独立路网检核平面 RMS 18.83 m，另两处楼角检核 RMS 9.43 m。楼内局部 +Y 指向文正楼，转入总装时沿 +Z 逆时针转 31.847°。坐标、标高和背立面均有待实测，不用于测量与导航。

## 东区独立复建

在仓库根目录使用已有两个环境。GIS Python 生成确定性网格，Blender 4.5.16 LTS 保存带程序材质、米制 UV0、实例、灯光和分组的可编辑工程。输出需指向新目录。输入均在本校区，离线建模无需下载照片。

```bash
bash tools/storage.sh --list
mkdir -p build/suzhou
r=$(mktemp -d build/suzhou/run-XXXXXX)
s=campuses/suzhou/campus
.venv/bin/python -I "$s/build.py" "$r/east" --part east
.venv/bin/python -I "$s/check.py" "$r/east" --report "$r/probes.json"
.venv-bpy/bin/python -I "$s/blender.py" "$r/east" "$r/east.blend"
.venv-bpy/bin/python -I "$s/render.py" "$r/east.blend" "$r/proof" \
  Court Elevation EastAir EastOrtho Arcade Steps Roof Foyer Light Sunken -w 768 -s 8 -j 2
bash tools/storage.sh --list
```

[网格生成器](campus/geometry.py)按轴线构造，源数据为 [地理控制](survey/fit.json)、[组团与楼层](campus/nanyong.py)、[山脊高程断面](campus/ridge.py)与[庭院配置](campus/courts.py)。东区独立文件的 `00_study` 为双开口试装底板。删除该集合或使用总装可替换成连续地形。正式建模保留本地原点、朝向和对外入口，其他建筑无需沿该朝向旋转。

- 东门至运动场的近景检查范围 1–80 m。镜池、天枢楼双面折板幕墙、青砖柱廊、红窗、南雍楼架空交通、四道跨脊连桥、东阶梯桥、玻璃采光廊和屋脊绿坡均为有尺度的三维构件。庭院暂按西侧三院、东侧两院、北光庭、东阶庭分组，路径和边界待复核。屋顶种植、栏杆、部分家具、立面细部为照片估算与推定。
- 中衡文章明确五层、七院和 500 席。图纸按一层拟合和二层比例尺取 18 m 开间。楼板为 0、5.25、9.52、13.79、18.06、22.33 m，屋脊最隆起处约 14.4 m。均为本轮建模估值。下沉庭院 −4.91 m，报告厅底板 −5.60 m，席位排布为模型方案。剖面与坡顶可以调参重建。
- 源网格校验包括材质编号、变换与三角面积。对屋顶中心和左右 0.29 m 用 0.23 m 步距发垂线，实际踏面与设计剖面容差 ±0.26 m，头顶需留 2.10 m。仅核建筑，不代替含活动物件的全碰撞测试。视效另查反光、开口、遮挡与两侧退台。
- 可选[离线影片渲染器](film/preview.cpp)读取同一网格。需 GCC C++17、OpenMP、Embree 4 头文件与 `libembree4.so.4`，字体、照片或其他校区缓存均不参与渲染。独立预览命令如下。

```bash
m=campuses/suzhou/film
bash "$m/compile.sh" "$r/ray" /usr/include
.venv/bin/python -I "$m/frame.py" "$r/ray" "$r/east" "$r/film_proof" \
  Court WestRoad Steps Roof Garden Moon Sunken -w 640 -s 4 -j 1
```

## 初装记录

开工先在苏州独立检出运行 `bash tools/accept.sh`。本次共享同一 Cloud 主机的已有依赖，无额外安装。北大楼四机位和标准交换件通过，仅用于确认工具链。不能据此判定苏州复原精度。

首轮低采样试渲发现前景遮住镜池、坡顶第三道连桥过低、东侧阶梯止于竖玻璃、试装地坪遮住地下座席。第二版移近水边，第三桥提至 13.79 m，开放二次折梯并增加楼翼之间的横向连桥，地坪切孔。实际查看 448 × 252、4 采样 Cycles 的 Court、Arcade、Roof、Steps、Light、Foyer 和 Sunken，记录峰值 627 MiB。第三版再补运动场门架、屋面树池、行人及院落，检查独立 CPU 光追的 Court、Arcade、Bridge、Roof、Steps、CourtEast 与 Light。

第四次东区试装含 53 种网格、278 次放置、346036 个展开三角形。共 2088 处屋脊探测，最小模型净空 2.868 m，出现在里程 146.64 m 的体育场侧门架。还需总装核对运动场相对位置、各庭院出入口、景观接缝与西区天际线。未实机测试 Unity 或 UE。公用分发物保留 [NOTICE](survey/NOTICE.txt)，排除原始实景、标识描摹、个人图像和本机路径。
