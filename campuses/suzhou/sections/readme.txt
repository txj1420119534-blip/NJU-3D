南京大学苏州校区  ·  七院与山脊
NJU-3D    /    苏州 01    /    建筑模型平剖面

先打开 Suzhou-Sections.pdf。点第 2 页的建筑编号进入剖切位置。
点虚线端部的图号查看成对剖面。点平面右栏的楼层切换高度。
A3 横向原大打印。先用直尺核对图示比例尺。图号和字母均可搜索。

08 南雍楼  /  从 N05 看七处院落，从 A1 和 A2 看连续坡顶、悬梯与报告厅。
B1、B2 是北桥和南桥剖面编号。电梯停站也有 B1 和 B2 的楼层记号。
下沉庭院与报告厅后区各自的 B1 相差约 0.81 米，需按参考面高度对照。
04 图书馆  /  由 L01、E1 查看两处梯厅，E2 为南厅横剖。
37 十七食堂  /  F1 剖切轴相对楼栋轴逆时针旋转约 30.96°，贯穿两厅。

入口增订本共 44 页，24 幅平面和 24 幅剖面，另含下列两栋。
09 天枢楼  /  从 T02 查看南北两翼的连桥，T03 和 G1 至 G4 对读高厅及回旋梯。
10 文正楼  /  从 W01 走入首层内廊，W02 与 H1 至 H4 对读两座楼梯和外廊。
原编 33 页覆盖前三栋，19 幅平面和 16 幅剖面。核对 cuts/index.json 的版本。
SZ01-cuts/2 是入口增订本，SZ01-cuts/1 是原编。每个压缩包仅含一个版本。

cad/uv     48 个 R2010 DXF（原编 35 个），局部二维，模型空间 1 单位 = 1 m。
cad/xyz    5 个 R2010 DXF（原编 3 个），截线按建筑坐标复装到整校三维空间。
           X 东 Y 北 Z 上，原点在南雍楼北入口，门槛为模型零高。
           每张图单独分层。可在 CAD 中隔离图号，切为轴测图查看。
cuts       index.json 建筑位置、标高、切面定义、原型与材质索引。
           同名 NPZ 内 segments 为线段两端点，addresses 为源地址。
           每条 DXF LINE 的 NJU_SZ01 扩展数据依次为图号、行号、原型、
           实例、面号、三角形序号和材质。数字索引从 0 开始。
proof      两套 CAD 和 PDF 读取结果。SHA256SUMS 可在包内根目录校验。
           使用 sha256sum --check SHA256SUMS，内容完整时每个文件报 OK。

所有截线从本轮三维模型计算。真实场地位置、层高、门洞和室内分隔含估测。
用途为模型查阅和校核。请勿用于放样、疏散、无障碍认证或现场寻路。
底图与地形许可见 NOTICE.txt。原始摄影、设计图和卫星影像均未收录。
https://github.com/txj1420119534-blip/NJU-3D/tree/dev/suzhou/campus-01/campuses/suzhou/sections

The A3 drawings embed subsets of Noto Sans CJK SC Regular and Bold,
version 2.004, © 2014–2021 Adobe. The font software is licensed under
the SIL Open Font License, Version 1.1.
https://openfontlicense.org/open-font-license-official-text/
