# 30 体育馆西立面及转角

2026-12-30 UTC。接 [deeffbe](https://github.com/txj1420119534-blip/NJU-3D/commit/deeffbe)。继续使用[现有控制网与许可](../survey/README.md)，保留体育馆在校图 (253,452) 的轴线、32 号看台、G09 校准的东侧 1788 片筛墙。局部米制坐标随校图旋转，x 向图东，y 向图北，z 向上。

## 哪些量能读出来

[校方图集](https://njusz.nju.edu.cn/tj_68185/list.htm) G05 是西立面 798 × 352，G06 是西南视角，3950 × 2000 缩到 1240 × 628。看银板竖缝、红肋端点和斜撑在玻璃上的对应关系。G06 可辨出一个水平伸出的浅色雨篷，连接弧形玻璃厅。[宣传片 V125](https://njusz.nju.edu.cn/e6/bc/c67331a845500/page.htm) 能分开主馆的浅色条带屋面、较窄的东翼和 29 号游泳馆。用 [M1](https://njusz.nju.edu.cn/68117/list.htm)、[M2](https://zcc.nju.edu.cn/dzdt/szxqdt/index.html) 和运动场相对位置约束尺度。原图、影片均未收录。

[投影解算](../survey/gymfit.py)同时调整相机、影面中心、滚转、主馆上部四个尺寸和三段相切圆弧。沿立面近似等弧长排布。G06 近端被遮挡，尝试了 0 到 8 个肋间的编号偏移，六个间距的加权代价 53.03，五个或七个分别是 55.56 和 54.69。另有一段树后跳四个间距。对应关系有不确定性。每组重复线列的第 0、4、8 …… 项不参加末次连续拟合，两个外角和两项地面高度一直作约束。预留点仍来自同一批画面，不构成独立测量。

| 照片 | 投影等效焦距 mm | 相机 z m | 参与的网格点 | 其 RMS px | 预留点 | 其 RMS px |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| G05 | 13.38 | 1.08 | 40 | 1.40 | 14 | 1.17 |
| G06 | 17.90 | 1.79 | 86 | 1.64 | 31 | 1.49 |

以 36 mm 为画幅宽。把 G06 的 TS-E 24 mm 标称焦距直接用于满幅无裁切估计，重算其他未知量，两个画面的预留点合并 RMS 7.98 px。放开影面尺度后是 1.39 px。这个比值仅用于比较求解假设，横向拼接、裁切和移轴不可分辨。G05 的低视高受地面位置及主点强烈影响。还原相机从 [gym_frame.py](../campus/gym_frame.py) 读入，真实门厅及道路高度有待测量。

## 网格和通行

- [几何](../campus/gym_shell.py)上部平面约 61.57 × 118.30 m，z 约 24.30 m。西面 40、南面 20 跨，使用偏心弧面和水平缝。红肋顶沿西侧弧面从约 11.50 升到 11.95 m，图上正中高起的轮廓主要来自平面前伸和透视。旧版高差 4.31 m。北端复用南端规律。178 道红肋含两端延伸，是推排数。折板深度、13 段屋面、灯光、门内装修和北面均为估算。
- 西门设三道通行口，西南门厅含两段弧面之间的直门和进深。首次走查发现西门两块玻璃反接穿过门洞，修正后[碰撞脚本](../web/gymwalk.py)实测 8 条路径正逆向均能通过，3 个阻挡点均被拦住，原有看台 4 项通过。西门最高一步约 25 mm，玻璃厅 13 mm。未据此认定无障碍合规。
- 西区试装 `run-gym3` 回读实际顶点，171 条视线的遮挡阈值为 0.17 m，均可见。整校 `run-gymall1` 的早期状态中，西面 14 点、斜面 20 点被树和路灯遮挡。西面树位已经调整。环路路缘、灯位及行道树另做整校校准，主馆内区仍待补建。

左为旧版 `run-gym0`，右为 `run-gym3`。两组均是西区分区 790 × 444 光追，4 样本，按画幅中心扩展了 G05、G06 的上下范围。依次为西面、西南、玻璃门厅、角部、屋面。绿地底板不含整校环路。

![体育馆五组同机位](../evidence/gym-shell.jpg)

`run-gym3d` 从整校目录中提取 gym，Blender 4.5.16 LTS，Cycles 1104 × 621，6 样本，夏至视太阳时 16.8。第一行西、南，第二行东、北，第三行斜俯视和顶视。与透视图不同，正视可直接比较红肋和银板的高度。植物、行人和街灯不属于分栋资产。

![体育馆分栋的六个方向](../evidence/gym-six.jpg)

```bash
z=campuses/suzhou
.venv/bin/python -I "$z/survey/gymfit.py" "$MODEL" "$QA/gym" --tool "$TOOL"
.venv/bin/python -I "$z/survey/field.py" --model "$MODEL" --report "$QA/field.json"
.venv/bin/python -I "$z/web/inspect.py" "$MODEL" --report "$QA/walk.json"
.venv-bpy/bin/python -I "$z/campus/blender.py" "$MODEL" "$QA/assets" --assets gym
.venv-bpy/bin/python -I "$z/campus/render.py" "$QA/assets/suzhou_bld_gym_01.blend" "$QA/views" Asset_Front Asset_Right Asset_Back Asset_Left Asset_View Asset_Plan -w 1104 --height 621 -s 6 -j 4 --summer-hour 16.8
```
