# 星云楼、校美术馆与南大国际会议中心

这是一套可选的东部外景。西边是星云楼，中间为露台与连廊，东边为客房楼。西阶上二层，阶旁另有首层平进的校美术馆入口，会议入口在南侧。地图的两个相邻面一起构成一个组，组内没有另起第三栋馆。楼梯可供构图和通行核查。室内仅搭门厅、陈列架、采光顶、可见客房样段及窗后空间，展品、房间表和疏散路径未复原。

## 时间与文字依据

- [学校 2015 年 10 月 12 日揭牌消息](https://www.nju.edu.cn/info/3181/42201.htm)及[次日楼层导览](https://www.nju.edu.cn/info/3181/42231.htm)支持星云楼已经使用。一层和四层布展，二层有由西阶到达的门厅和讲堂，三层办公。[校美术馆](https://museum.nju.edu.cn/)及其[展览目录](https://museum.nju.edu.cn/data/exhibitions.json)把一楼定为南京大学美术馆，四楼为李奇茂美术馆，开幕展览记录可追溯到 2015 年 10 月 12 日。
- [2017 年 5 月 11 日校方消息](https://www.nju.edu.cn/info/3181/54211.htm)称会议中心即将启用。[设计院工程 436](http://www.adinju.com/projectpost.php?id=436)的 2017 年是整项工程时间。没有将该年套到已举办过展览的星云楼，也没有据此杜撰会议中心启用日。
- [2025 年校方报道](https://www.nju.edu.cn/info/4031/421671.htm)给出东门附近的两栋相邻建筑，照片一对应西入口，照片二对应南向连廊及交错窗。对照[校方西阶](https://vr.nju.edu.cn/static/krpano/image/notes/4.jpg)、[道路视角](https://vr.nju.edu.cn/static/krpano/image/notes/13.jpg)和[全景](https://vr.nju.edu.cn/)的 `xl-2-02` 左面。东檐与南檐标作“南大国际会议中心”，南面首层“会议中心”和“会议中心入口”，西门厅“南京大学美术馆”，门框南侧竖排“星云楼”。仅用系统字体重排，未复制标志、书法、海报或不清楚的小字。学院名称与展厅名称分开，[艺术学院](https://art.nju.edu.cn/)网页的鼓楼地址不用于定位仙林展厅。

## 复算与回读

以下在仓库根目录运行。输入为全校测图阶段生成的矢量文件，`d` 选择未使用的目录。测图与 Blender 分别沿用现有虚拟环境。旧版和新版使用同一组摄影机。

```bash
set -eu
x=campuses/xianlin
s=$x/east/museum
l=$x/landmarks
d=build/eastern-study
vectors=build/survey/vectors.json
mkdir -p build
mkdir "$d"
.venv/bin/python -I "$l/prepare.py" "$vectors" "$d/plates.json" "$d/landmarks.json"
.venv/bin/python -I "$s/measure.py" "$d/calibration"
.venv-bpy/bin/python -I "$l/build.py" "$d/plates.json" "$d/old.blend" --film conference
.venv-bpy/bin/python -I "$l/build.py" "$d/plates.json" "$d/new.blend" --film --conference conference
.venv/bin/python -I "$l/windows.py" "$d/new.blend" "$d/glasstest.json"
for edition in old new; do
  .venv-bpy/bin/python -I "$s/verify.py" "$d/$edition.blend" "$d/calibration" "$d/$edition" \
    --width 700 --samples 4 --render WestStep HotelSouth HotelEast Xingyun2025 EastAir02
done
```

要建总库，用 `--film --gym-survey --classroom --conference` 替换最后的 `--film --conference conference`，不要附加单组筛选名。照常完成 [landmarks](../../landmarks/) 的整库校验，若获准使用私有铭牌，再按[铭牌流程](../../inscription/)处理。新模块不依赖铭牌或照片原件。执行 `verify.py 新总库.blend 标定目录 新检查目录 --compare 旧总库.blend` 可调用 [teaching/guard.py](../../teaching/guard.py) 的网格、UV、材质及变换摘要检查。旧总库需由相同代码与相同铭牌源生成，仅去掉 `--conference`。预期只改变 `xl_hero_conference`。如果基线上还缺少两组教学楼，可运行 `.venv-bpy/bin/python -I campuses/xianlin/teaching/guard.py 旧总库.blend 新总库.blend 比较.json --conference`，预期只改变 `xl_hero_teach1`、`xl_hero_teach2`、`xl_hero_conference`。旧版保留在 [conference.py](../../landmarks/conference.py)。

植被侧可调用 [avoidance.py](../avoidance.py) 的 `conference_ring()` 获取已闭合的校区世界 XY 外环，含西阶、雨棚和返回翼，按树冠再外扩约 3 米。没有修改 GIS 原图。Blender 库使用绝对 XY、立面脚点 Z=0。独立输出的 `cameras.json` 已加场地标高 −0.057 米，若总装另定该组地坪，要给视点和目标高度同时加上新旧地坪之差。相机参数与 [campus/studio.py](../../campus/studio.py) 通用。

## 量测口径

[2021 校园航拍](../../registration/README.md)全区联合解保持固定，使用原幅 4000 × 3000 的 [01](https://commons.wikimedia.org/wiki/File:南大仙林校区航拍20211219_01.jpg) 与 [08](https://commons.wikimedia.org/wiki/File:南大仙林校区航拍20211219_08.jpg) 做自由交会。交会不使用 [02](https://commons.wikimedia.org/wiki/File:南大仙林校区航拍20211219_02.jpg) 的这批观测，但 02 参与了原全区相机求解。原始窗口偏移、15 处角点和 4 组初次误认在 [measure.py](measure.py)。内院端部在 02 放大判读后重取，首层小门雨棚与后方屋顶曾混淆，南侧门框脚点因阴影与幕墙易混而弃用。报告同时保留初始残差。02 是点位复投检查，读点时已看过各幅图，不视作另一次测绘盲验。

在 [mass.py](mass.py) 所示固定底盘局部坐标中，西门框从 x=−66.66 调到 −76.50，原南端约 y=−8.62，现为 −7。二至四层窗墙随之退至主框南沿，留下首层顶大露台。内庭开口从约 22 收到 18 米。客房外轮廓约 55 × 66.6 米。以下为名义构件角点与航拍交会的残差，受控制点、相机和校区底图共同偏差影响。

| 指标 | 旧外景 | 本版 |
|---|---:|---:|
| 15 点平面 RMS | 7.64 m | 0.84 m |
| 高程 RMS，相同地坪 | 1.54 m | 1.65 m |
| 02 原幅投影 RMS，未改高程 | 24.36 px | 7.56 px |

交会坐标本身复投 02 的 RMS 为 3.95 px。新版的平面是据观测选出的构造值，0.84 米表示对这一组点的拟合。旧版部分边角没有严格同名点，用相应墙段端点作比较。高程没有同步改善。航拍客房楼屋顶相对本场地的中位数约 37.76 米，比模型低 1.49 米，东南角上部外墙交会高差却为 30.34 米，与方案的 30.00 米接近。独立在校方全景左面按既定平面与 90° 方形视场试算，屋面约 39.33 米、石材下缘约 9.27 米。假定铺地高差 ±0.60 米时屋面相应在 38.73–39.93 米变化，故保持 39.25 米，未将全部楼体下调。此项不含足迹、边角与拼接视差的误差。仅作诊断时，统一扣除 1.49 米后的旧版与本版高程 RMS 为 0.64 和 0.51 米，检查帧 02 的投影 RMS 为 24.27 和 4.98 px。这项参照同一组观测估计的高程差没有写进场景或相机。

西阶第一步曾取 x=−95.5。去掉该步脚点后，用西阶照片和 2025 学校报道照片各自回代侧栏平面 y=−16.5，x 约 −98.48 和 −99.08，反算脚点比地坪高 0.25 和 0.67 米。若该侧栏平面前后移动 1 米，西阶照片反算的纵向距离变化近 2 米。暂取 x=−99，踏步及平台分段为构造假设。2025 照片的入口有展墙和旗帜遮挡，按同一几何拟合门框后再投影，低雨棚端有约 76 px 偏差，尚不能用于精确放样。

| 摄影机与工作画幅 | 控制 RMS | 其余点 RMS | 用途 |
|---|---:|---:|---|
| WestStep，716 × 512 | 1.93 px | 6.70 px | 西阶和展厅入口 |
| Xingyun2025，1280 × 854 | 4.07 px | 45.98 px | 门框和题字，慎用前景 |
| HotelEast，1152 × 576 | 0.80 px | 2.51 px | 东墙红色折线、底座和竖向分段 |
| HotelSouth，1280 × 941 | 2.03 px | 10.57 px | 南向连廊、客房与挑篷 |

立面照片用前列控制点拟合焦距、姿态与主点，采用软约束。全景左面用 8448 方形画布，裁去左 3072、上 4096，取 4096 × 2048 后缩放至 1152 × 576，工作焦距 1188 px。其余点不进对应相机求解，个别点也参与构件尺寸判断。近景宜先看 WestStep、HotelEast。室内布置、格栅模数、幕墙反射色和后勤一侧属外观推演。相机移交的像素级数值误差不代表实物复原精度。

2021 航片和稀疏读点署名西安兵马俑，按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 使用，处理包括缩放、取点、三角交会和坐标换算。底图及衍生地理数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) ，[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)，见 [survey](../../survey/)。院校及设计院图片仅供观察，源码和公开测量输出均不含图片、EXIF、展品、扫描图纸或题字描摹。

## 进馆近景修订

[西侧石铺地、两层入口和冬展](court/README.md)继续使用前述控制框架。注意区别照片的刊发日期与场内横幅的展览日期。独立场景可切换 2022 至 2023 年的布展与平时的空场，整校装配仅放置常设部分。
