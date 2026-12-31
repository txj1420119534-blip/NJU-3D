# P48 · 金陵大道东侧的校医院

## A · 位置、层数与现状边界

2026-12-31 UTC。先在 `4630c29` 的几何上加机位。[学校全景目录](https://vr.nju.edu.cn/static/krpano/pukou.xml)的 3-08 标为「校医院」。门口、西侧街道、3-05 和 3-11 左面、3 左面、3-13 正面与左面、2-17 背面为目视依据。可见西侧两层低翼、三层高翼、两翼向东伸出围合院子、外梯、架空连桥和高屋架。南翼东段的短折线与竖向长窗可以交叉辨认。顶部框架在不同方向有开缝或覆板的外观，拍摄时间不清，无法由此断定改建时间。仅记录点位和重建几何，不转发影像或标志图形。

- [OpenStreetMap w89782144](https://www.openstreetmap.org/way/89782144) 给出南京大学医院浦口分院，© OpenStreetMap contributors，ODbL 1.0。约 42 × 49 m 的范围包住了部分空地，不能直接挤出。南侧高楼西墙和北翼西墙解得 x 约 −622.85 和 −623.49 m，相对原图西边偏西约 4 至 5 m。东向长翼伸出原范围。位置也对看[档案馆导览图](https://dawww.nju.edu.cn/lxbg/dldt.htm)第三幅，校医院是整图拟合所用点之一，不能再作独立真值。
- [浦口校区服务指南](https://pkgwh.nju.edu.cn/58387/list.htm)列校医院联系方式。校医院的[科室分布](https://hospital.nju.edu.cn/fwzn/ksfb/index.html)和[工作时间](https://hospital.nju.edu.cn/fwzn/gzsj/index.html)页面只见鼓楼、仙林两处。[2026 暑假服务指南](https://pkgwh.nju.edu.cn/cc/82/c58391a838786/page.htm)也未说明此处门诊情况。不能据此推断浦口分院仍开诊、已经关闭或搬迁。不移用其他校区的室内分配，不标注当前医疗服务。
- 计算 `.venv/bin/python -I campuses/pukou/survey/clinic_fit.py`。以原校区的五个空中站作位置基准，加入一个街上站，金陵大道中心与常见眼高仅作软约束。前者每站另外求三轴小角度偏移，惩罚尺度 0.11 至 0.12°，只用于[本处窗口](../survey/clinic.py)。68 个二维读数联立，分量均方根由不加局部修正时的 12.51 px 降到 1.98 px，拟合点最大平面残差 6.23 px。数字基于各窗口各自的缩放比例。另取 5 个未参与末轮求解的角点，在 3-05 楼梯塔西北上角、3 高翼西北角、2-17 塔角和屋架角、3-08 北翼左墙脚分别差 21.47、11.29、6.88、10.57、5.77 px。屋架角、塔角判读仍有歧义。选点过程看过这些画面，未做盲测。所有米数为模型推定，没有工程图实标。
- 整校 4 m，137 组，2,794 部件，10,446,321 源三角形，装配 92.49 秒。看了 `clinicFront`、`clinicFull`、`clinicNorthLane`、`clinicSouthLane`、`clinicCourt`、`clinicEast`、`clinicStair`、`clinicRoof`、`clinicSouth` 九个旧版实渲。原西立面变成了整齐三层，遮挡入口的树和草地代替了铺装，南翼低于北翼，缺少连桥。金陵大道还有一截推测黄线。Cloud 在 `build/pukou/run-P48-start-a/` 保留约 3.1 MiB 图、机位与记录，盘余约 2,458 MiB。未测 Unity 或 UE。下一步改体量、入口和院内交通，再按同一套窗口对看。
