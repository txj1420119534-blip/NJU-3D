# 浦口校区 · 第一轮重建

工作范围覆盖学府路南一门、中央大道、南京大学星、科学会堂、教学区、生活区、体育区和艺术区。[空间控制与证据](survey/README.md)列明各数据源、年代与误差。[授权和署名](survey/NOTICE.txt)随数据和构建结果保留。坐标单位均为米。

## 复建

在仓库根目录使用本项目的两个现成 Python 环境。主任务共享的机器上，整校总装与渲染要与其他校区轮流使用计算资源。下列示例采用共享锁，单独机器可把锁放在自己的临时目录。

```bash
set -eu
p=campuses/pukou
mkdir -p build/pukou
run=$(mktemp -d build/pukou/pk01-XXXXXX)
lock=/workspace/scratch/nju-heavy.lock
.venv/bin/python -I "$p/survey/control.py" "$run/control"
.venv/bin/python -I "$p/campus.py" "$run/model" --layout campus --step 4
.venv/bin/python -I "$p/check.py" "$run/model" "$run/geometry.json"
flock "$lock" .venv-bpy/bin/python -I "$p/studio.py" build "$run/model" "$run/Pukou.blend"
flock "$lock" .venv-bpy/bin/python -I "$p/studio.py" render "$run/Pukou.blend" "$run/proof" Gate Axis Hall Inside Dorm Gym -w 640 -s 4
```

- 每次选择新目录，旧工程、图像和报告均受存在性检查保护。生成器使用 Noto Sans 和 Noto Serif CJK Bold 字体生成通用字形，没有复制学校书法或徽章。
- `--layout axis` 仅保留主轴建筑与完整地形。 `blocks` 加入宿舍、食堂、医院、服务区、体育设施和艺苑。默认的 `campus` 加入校界、园林、绿化、次入口、校外背景和生活物件。地表可选 4 米或 8 米网格，后者只用于快速试验。纵坡、整平与衔接同样是估算，见 [ground.py](models/ground.py)。
- [studio.py](studio.py) 使用 Blender 4.5.16 LTS 的 bpy、Cycles CPU、AgX、天空与方向光。场景按校区、楼群、构件组织，不同网格可以分开编辑。父物体在 UTM 局部格网，局部几何在中央大道工作轴。材质支持程序纹理，UV0 为米制分面投影，尚未展开独立光照 UV。
- [check.py](check.py) 检查三角面、编号、工作坐标往返误差、校内建筑中心和已登记的阻挡轮廓。道路检查在半宽减去 15 厘米后统计超过 3 平方米的相交面。不同建筑组的阻挡面重叠阈值为 2 平方米。校门与雕塑位于道路场地内部，按设计豁免。检查不覆盖每根栏杆、内部分隔和所有屋檐，不能代替画面复核或实地测量。

## 取舍

[科学会堂](https://www.nju.edu.cn/info/4051/421611.htm)和[南京大学星](https://www.nju.edu.cn/info/4051/421451.htm)设在同一视觉轴上。星座保留四道弧肋、3901 中柱与金属尖顶，采用近期照片中草坪和铺地。科学会堂外墙按石材分缝、偏西玻璃幕和两段台阶估建。其内部是供漫游和尺度检查使用的厅室方案，尚无施工图或室内测绘支撑。

教学楼大平台可穿行，玉辉楼有架空层和天井。宿舍和食堂参考校方全景的层数、转角、格栅与阳台，未逐个窗口现场核验。26 至 29 幢按 2024 年 9 月地图编号，北排西起为 29 幢和 28 幢，南排为 27 幢和 26 幢，必须复核现状与尺度。东侧科研新楼等在建项目暂未作为已建资产。2026 年改造情况和旧名称核对见[资料记录](survey/README.md)。

底图 © OpenStreetMap contributors，采用 ODbL 1.0。地形数据为改编的 Copernicus GLO-30，完整署名、适用许可与免责声明在 [NOTICE.txt](survey/NOTICE.txt)。

### 第一批实渲复核

2026-12-29 的三个试算版本分别查看 9、12、8 个视角。修正图书馆镜头落入坡面、门厅光线不足、玻璃与立面平板错误继承平滑法线，按校方俯瞰调整了露天看台和部分人行道。P03 的四米地表版本有 55 组资产、803,458 三角面和 72 条路线。图书馆两翼与场地高差、门前交通、校园种植、会堂内装和远景仍需继续校核。此处展示的是低采样中间结果。

![P02 与 P03 同机位 Cycles 试算](evidence/P02-P03.jpg)

### 生活、庭院与连续漫游

P04 新增中央大道两侧树列、竹山、荷塘、次入口、音乐台与两座亭子。15 个真实视角中可见广场路面边缘悬空、音乐台前看台遮挡和树冠过整。P05 增加路缘下折、变坡接头、枝梢叶片和层次照明，校正会堂与音乐台机位。再次查看 11 个机位。此次记录 69 个资产组、267 个网格原型和分件、4,340 个模型物件，展开约 422 万个三角面。2026 年 12 月 29 日数据，校外高层仅东北部分有 OSM 轮廓及层数支持，其他背景、行人、车辆和种植位置主要服务于视线、遮挡与尺度检查，可以分组关闭。

![中轴、宿舍与厅内迭代](evidence/First-P05.jpg)

[route.py](route.py) 在三维空间用分段三次样条配置摄影机，含双阶平滑升降、荷塘地面三角插值和厅内推定段。逐帧与已登记阻挡体做初检。镜头需要抽帧查看，不能单凭检测结果判定。运行 `.venv/bin/python -I "$p/route.py" "$run/model" "$run/shots.json"` 可取得每帧工作坐标、目标和等效焦距。
