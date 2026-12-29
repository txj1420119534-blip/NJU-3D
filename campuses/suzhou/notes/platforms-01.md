# 17 至 20 公共科研平台与中轴穿行 · 2026-12-29

![相同相机。左为旧平台，右为有连廊的方案。三组依次为屋顶、东南连廊和西北转角](../evidence/platforms.jpg)

[图书馆标定](library-01.md)固定三台相机。[比对脚本](../survey/platformfit.py)另量屋顶百叶围护的四个上角和内侧下沿，区分退入的设备层和下部白色挑檐。每幢分别反求有向宽度、进深、顶高、围护高与内侧南角。见[逐点记录](../survey/platformfit.json)。照片只作观察，未随项目分发。

|图像|用途|点数|原平台 RMS|本次 RMS|被挡数|
|---|---|---:|---:|---:|---:|
|V125|屋顶投影|20|21.907 px|3.856 px|0|
|G04|南面斜角和百叶下边|12|29.388 px|4.890 px|4|
|G03|独立复核|7|15.194 px|4.093 px|2|

西 B 比东 B 明显偏北，与 M2 一致。西 B 顶角的残差仍较大。下缘有自遮挡，另一个夜景端角不清楚，未设点。旧平台以 38e05fb 的 research.py 与本轮相机装配，在旧实体最近顶点上量取。图像使用 Cycles CPU，768 × 432，8 样本。旧西北机位处在旧平台实体内部，保留全黑结果。

## 建模取舍

- 平台外墙、水平遮阳、顶层格栅与设备以图形估算。V125 可看到南侧两条东西连廊和两侧院中的横向细线。西南侧廊下边约在 5 m 高，顶部在 10 m 左右。建模沿用图书馆夹层 4.937 m 与平台 9.791 m，首层可从廊下走过。西北廊准确走向、两端出入口、第二条通行面是否向人开放、竖向关系均为推定。
- 每幢只开放相邻的公共廊道。科研房间内部按封闭体量表达。两个侧向连廊及四座平台的建模边界在 [platforms.py](../campus/platforms.py)。[中轴抬升过街](../campus/crossing.py)以实算路面高度接续。公共科研平台西路沿校图拟合的控制横坐标由 324 改至 319，避开西侧楼体。原 OSM 点保留，归属见[许可](../survey/NOTICE.txt)。
- 先试验两圈空中连廊，再进出首层。地面曾在图书馆铺地两侧出现窄缺口，校准后用四条正行和四条逆行测试。图书馆与平台试装共 88 项，含 30 项预期受阻。夹层及桥顶的单圈各 365.24 m，往返均无台阶。调用同一个行走引擎，加上图书馆两台电梯交叉换乘、两个大环和八层南窗，去回 2,302.289 m，17,108 步。门锁拦截与呼梯各 11 次，14 次乘梯。只在最开始吸附一次。
- 加入教学楼、礼堂、行政楼、南门及南侧科研楼后，片区 188 项通过，含 60 项预期受阻。南侧广场出发，经图书馆、两处北庭过街、教学楼大堂、东廊和旋回坡道，走到行政楼门厅，单向 815.70 m，4,103 个采样点，最大单步垂直变化 22 mm。反方向也单独通过。这是几何模拟，实际通行政策及无障碍设施待校方复核。

```bash
bash tools/storage.sh --list
dst=$(mktemp -d build/suzhou/run-avenue-XXXXXX)
.venv/bin/python -I campuses/suzhou/campus/build.py "$dst/site" --part avenue
.venv/bin/python -I campuses/suzhou/survey/platformfit.py "$dst/site" "$dst/study"
.venv/bin/python -I campuses/suzhou/web/inspect.py "$dst/site" --report "$dst/walk.json"
.venv/bin/python -I campuses/suzhou/web/accessible.py "$dst/site" "$dst/ride.json" --platforms
bash tools/storage.sh --list
```

只复建本页屋顶控制和连廊对照时可用 `--part axis`。
