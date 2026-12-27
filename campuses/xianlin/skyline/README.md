# 仙林校外天际线

校外建筑使用与总装相同的南门局部米制原点与地表。它只供远景和中远景，既不替换地形，也不生成道路、轨道、水、植被或室内。仅将输出子目录 `batches` 交给总装。旁边的 `batches.audit.json` 用于审查。

```bash
# 前四项与 campus/land.py 一致。surface 是 land.py 的输出目录。
a=campuses/xianlin/skyline
d=$(mktemp -d build/xl-city-XXXXXX)
.venv/bin/python -I "$a/build.py" "$vectors" "$library" "$groups" "$grid" "$d/batches"
.venv-bpy/bin/python -I "$a/inspect_city.py" "$d/batches" "$d/check" retail south oval east --site "$surface"
```

输出必须用新目录。检查器仅给第一参数可离线读取全部网格及 UV，核对有效数值、正面积、数量及预算。渲染是单独的简化审看片，不含校内建筑或交通。

- 近区沿用 `survey/context/vectors.json`，201 个建筑中略去地铁站 w187486133，由 approaches 单独建模。原始轮廓不改，建模时按道路边缘扣减。groups05 与 grid5 实测 15 处共 164.216 m²。
- 远区四个 OSM 窗口补得 1,543 个建筑，排除在建项目和校界向外 3 m 缓冲，距校界不超过 2,880 m，面积取 255 至 38,000 m²。优先闭合院落关系，剔除同号、面重叠及与已有近区水面或建筑冲突的候选。道路和水面以底图覆盖范围为限。校外街道尚未完整取得。
- 近处依 `Site.height`，更远用 horizon 的 80 m 格网与地表相同的 −0.23 m 衔接，取周边高程序列第 60 百分位数定基座，墙脚向下延伸。高程为估计地形，未校准山坡挡墙。
- 两区共 1,743 栋。采用 10 个明确高度和 189 个层数，其他 1,544 栋依类别、面积、邻近组团估层。层间距假设住宅 3.08 m、零售 4.19 m、其他 3.79 m，屋面加 0.69 m。东面 5 栋有 39 层标注，高度折算。南侧住宅与商铺看过[校方 VR](https://vr.nju.edu.cn/)及 [2021 年车站航拍](https://commons.wikimedia.org/wiki/File:南大仙林校区站站房20211219_02.jpg)，只作形态参考。门窗分格、玻璃背板、屋顶构架、椭圆体 r9274014 的斜撑与灯光图案都是示意。
- grid5 复跑 46 批次，共 781,468 三角形，近区 336,281，远区 445,187，33 个材质角色，低于 90 万预算。

## 来源

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。矢量及其改编按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供，集成地形时保留 [Copernicus WorldDEM-30 署名及免责说明](../survey/NOTICE.txt)。未采用外部照片贴图。

`far.json` 包含 2026-12-27 取用的来源 URL、原始 XML 的 SHA-256、局部投影、单要素编辑日及有限建筑字段。常规构建离线读取该文件。若有对应原件，按来源顺序命名为 `se.osm`、`nw.osm`、`ne.osm`、`sw.osm`，可用 `.venv/bin/python -I "$a/extract.py" "$private_dir" "$d/far.json"` 重提取。在线数据会变，重采请复核差异并更新日期。带编辑者信息的 XML 仅私下保留。
