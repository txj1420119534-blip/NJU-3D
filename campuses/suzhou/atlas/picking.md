# 在 Cycles 实渲上量取模型

图册保留原图比例和摄影机参数，用[同一整校工程](../notes/exchange-final.md)的 SJ01 网格为每一张实渲计算几何交点。坐标和长度均用米。结果适合确认窗墙、走廊、屋盖和地形的相对位置。建筑尺寸、材质、远景、室内和地理定位包含估计，不能由放大倍率判断精度。

## 复建顺序

先按[复建入口](../notes/release.md)生成整校和分栋，完成 Blender 重开与资产交换。下文 `r` 为这一套构建的目录，`z=campuses/suzhou`。只写新目录。执行前后复查 `bash tools/storage.sh --list`。按机器容量分批使用 `--render`，不要并发打开两份整校。单批使用同一取景尺寸和照明设置。可从各批的 `renders.jsonl` 复查用时、采样、曝光和像素尺寸。

```bash
p=.venv/bin/python
a="$z/atlas"
q="$r/qa"
"$p" -I "$a/gallery.py" "$r" --render air courts ridge
"$p" -I "$a/gallery.py" "$r" --render link north road field runway lawn entry square pool bamboo
"$p" -I "$a/gallery.py" "$r" --render east west community park
"$p" -I "$a/gallery.py" "$r" --check air
"$p" -I "$a/gallery.py" "$r" --assemble "$r/gallery"
```

使用与[影片](../film/compile.sh)相同的 Embree 4 头文件和运行库。脚本预检的对象包括两套交换文件的来源、整校网格摘要、已重开工程的摘要及照片画幅。下例传入头文件所在的目录。射线按画幅逐张取回，不需要在磁盘保留未压缩的中间数组。

```bash
test ! -e "$q/pick" &&
g++ -std=c++17 -Wall -Wextra -O3 -fno-math-errno -fopenmp -march=native \
    -I"${INCLUDE:-/usr/include}" "$a/pick.cpp" -l:libembree4.so.4 -o "$q/pick"
"$p" -I "$a/pick.py" "$r" "$q/pick" "$q/picking" -j 1
```

校样可在装配图集时加 `--subset All RidgeAbove`、在取点时加 `--only All RidgeAbove`，用各自全新的输出路径，并只用于 [build.py](build.py) 的 `--preview --stills 图集路径 --picks 取点路径`。正式图册严格检查全套机位、工程、姿态和尺寸。

## 交点与误差来源

- [pick.cpp](pick.cpp) 沿用影片的网格、材质分组和原位变换，射线起于摄影机，穿过原图像素中心。相机可有滚转、主点偏移。A19 和 G08 分别选用重估后的 `LinkA19`、`LinkG08`。[历史前后对照](../notes/crossings-01.md)的 `LinkShift` 和 `LinkFifty` 保留早期机位，不能混用。G08 的北门复核另用同一张照片的局部拟合 `CourtG08`。
- 透明类为 CLEAR、COATED、SCREEN。第一层保留全部，第二层跳过这三类。层间不追踪折射。模型内相同构件可有多个表面。对每层分别记录相交放置序号及沿相机前轴的深度，均为 16 位无符号整数。天空为零，放置序号从 1 开始。屏面洞眼、真实遮挡与透明材质的近似会影响读数。
- [pick.py](pick.py) 按单幅深度范围作对数量化。非空码的重建深度为 `base_m × exp((code − 1) × step)`。图像坐标原点为左上像素中心，向右和向下增加。由 `basis` 的四个向量还原 `P = eye + depth × (corner + x × right + y × down)`。量距使用两个三维交点，高差为 B 减 A。界面精度按像素跨度舍入，导出保留计算值。刻度比真实层间距大时，同一构件的前后层可合并。分别统计原始差异像素和量化后仍有差异的像素。
- 核验先在每一层抽最多 53 个有效像素，后层优先查真实层差。将未量化的点逆变换到对应原型，独立计算到该原型各三角面的最短距离。直接搜索原始三角面，不使用相交算法的面号。再在浏览器实际解压并复查这些点的放置序号、原型、实例及三维坐标，逐像素统计覆盖和层差。[回归测试](measure.test.js)还会实际点击、缩放、打开建筑、切换玻璃模式和导出复算。
- 交付中的 `proof/measures/index.json` 记录各画幅来源与误差，按机位命名的 JSON 保留原始交点抽样。压缩表内嵌在 `index.html` 的 `depth-机位名` 节点，只在打开识别工具时解压当前画幅。四个通道依次为第一层放置与深度、两层放置异或、两层深度异或。各自逐行作差，低、高字节分平面排列，整幅 deflate 压缩。

## 初验记录

2026-12-30 UTC，实看整校鸟瞰和山脊斜俯视的 1344 × 756 Cycles 渲染、桌面及触屏取点截图。测试使用 Chromium 156 软件环境，只监听本机，载入两幅实渲和前十章的校样。浏览器管理策略限制直接打开本机文件，未据此验证双击启动。未测试实体手机、Unity 或 Unreal Engine。

| 画面 | 覆盖像素 | 原始层差 | 解压后层差 | 核验交点 | 未量化点至网格最大距离 | 浏览器抽样坐标最大差 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 1,016,064 | 3,930 | 3,894 | 106 | 0.228 mm | 20.32 mm |
| RidgeAbove | 1,016,064 | 242,985 | 242,964 | 106 | 0.062 mm | 15.76 mm |

两端点选固定建筑快捷键均返回图书馆的 (418,447) 和南雍楼的 (779,281)。原图每像素在两处约对应 1.42 和 1.76 米。直接点屏在 390 像素宽的仿真设备上得到相邻像素，显示结果相差约 2 米。山脊原图 (736,258) 从斜玻璃切到东侧的高廊，放置序号由 13357 变为 12275。以上误差是程序内部的交叉检查，地理精度另见[来源与坐标](../survey/README.md)。初验时构建所在文件系统为 32 GiB，余约 15 GiB。后续按同一检查覆盖全部交付图。
