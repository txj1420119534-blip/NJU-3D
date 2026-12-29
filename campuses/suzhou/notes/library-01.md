# 04 图书馆 · 四个摄影机位与分层行走 · 2026-12-29

![左列是西区旧版，右列是修订后的草坪、东南斜视与俯视。Cycles 同视角](../evidence/library.jpg)

照片取自校方图库的[南侧夜景 G03](https://njusz.nju.edu.cn/_t2379/ff/18/c68185a851736/page.htm)和[南面 G04](https://njusz.nju.edu.cn/_t2379/ff/19/c68185a851737/page.htm)。[校方影片](https://njusz.nju.edu.cn/e6/bc/c67331a845500/page.htm)在第 125 秒提供俯视 V125，第 135 秒提供近地斜视 V135。图像仅作本次目视比照和人工点读。未取得再分发原图、影像、校徽或手书授权。模型上的门楣和可拆卸草地字牌是 Noto Serif CJK SC Bold 的排字成品，[字体和许可说明](entrance-01.md)同前。中央书页图案是独立绘制的代用标记。

## 照片辨识与不确定性

- 用[礼堂校准](hall-01.md)的第二台航拍相机锁住片区尺度。其余三机的水平视角、俯仰与主点一并拟合，没有假定相机都保持水平。上部边线可以被大致对齐，但只看上部会误判地面高度，因此再加入八个入口柱脚观测。试算前后都记录在[控制点表](../survey/libraryfit.json)。
- 在 M1 的 1500 宽归一化图上，中心由 (424,838) 移至约 (421.89,840.12)。X 东 Y 北 Z 上。下部石廊宽 81.95 m，进深 74.47 m，顶标高 12.60 m。主体外遮阳宽 69.26 m，顶檐最高约 44.07 m，中间下沉约 0.56 m。屋顶凹口约 28.49 × 30.53 m。全部是比例反求值，原始校图存在十余米的场地定位误差。
- 南立面有折进的中窗和斜底、横向遮阳板、角部细片、屋顶暗层、上翘角檐。按实拍改为深色砖柱，放开前廊首跨，按图集比例布置中央入口。V125 南侧约 185 m 处能看到一根旗杆。旧模型的三根靠近建筑，造成通路冲突。新位置按穿过地面的反投影推定，高度约 14 m。草地字牌见于 G04，V135 不见，按临时陈设保留。夜景照片中没有同样的前景旗杆。既可能拍摄阶段不同，也可能因焦距与距离互相关联而误估机位。LibraryNight 是按照片朝向配准的机位，常规场景仍用日光。
- 下表按图书馆独立试装、同一组相机统计。修订前用同一套观测对应旧构件最近顶点，误差包含构件缺失及构造差异。修订后在实际三角面上取对应点，柱位另取水平端面中心。遮挡逐条追踪，包含折边自遮、玻璃和字牌。四组控制 RMS 不能作为实测尺寸精度。

|观测门幅|控制数|修订前 RMS|修订后 RMS|可见控制 RMS|另留点 RMS|被挡数含另留点|
|---|---:|---:|---:|---:|---:|---:|
|V125 · 1920 × 1080|22|11.950|2.857|2.857|2.936 / 10 点|0|
|G04 · 922 × 612|25|24.451|1.228|1.223|2.446 / 8 点|6|
|G03 · 912 × 608|25|10.077|0.862|0.910|0.767 / 2 点|7|
|V135 · 1536 × 864|24|33.961|4.525|4.497|4.764 / 6 点|3|

## 内部和通行

![同机位复渲。左侧为旧版实心体量，右侧为门厅、顶光和借阅层。暗处按原输出保留](../evidence/library-interior.jpg)

屋面围合在 V125 可见。贯通中庭、采光顶、层数、轿厢位置、家具、照明和具体连通关系缺少室内实测，按可编辑方案建造。环形楼板分别扣出两个井道和天井。东西折返梯各有七对梯段，平台与挑空栏杆逐层相接。拟定标高依次为 0.061、4.937、9.791、14.664、19.508、24.353、29.198、34.042 m。书架和四人阅览桌共用网格，服务台、吊灯、侧窗和层门保持独立。草地、道路与临时标牌留在总装。

- 早期三层侧窗和夹层压条伸进通行面，四个方向实测受阻。把玻璃收至板底，侧边压条降到面层以下，复跑 58 项全部符合预期。其中 14 项是负向检测，包含侧窗、无台阶模式拒走梯段、井道、顶层落差栏杆和中庭七层栏杆。19 个机位能在附近落脚。地面方柱灯、树及走廊随行检查。38 株树的躯干轴线检查没有穿入建筑。
- 南厅与北厅两台电梯交替接驳，路线从前庭出发，到第八层南窗后原路返回。一次初始落地，连续移动 511.436 m、3,812 步，车内累计上升与下降各 33.981 m，14 次乘梯，11 次门锁拦截与呼梯。脱离电梯时单步最大高差 16 mm。仅验证模型通行性，不据此宣称真实无障碍验收。
- 两组插图为独立试装，Blender 4.5.16 LTS、Cycles CPU、768 × 432、8 样本。对照脚本校验相机、图像尺寸和样本。旧版相机按新机位重放，早期不通的内部保持原有遮挡。独立图书馆止于四个侧开口，科研平台在片区和整校接续。

## 复核

以下从仓库根目录执行。输出放到新的本校区目录。摄影定标可不带渲染器直接核对，带 `--tool` 和 `--spp` 时按原宽高比输出参考视图。

```bash
bash tools/storage.sh --list
dst=$(mktemp -d build/suzhou/run-library-XXXXXX)
.venv/bin/python -I campuses/suzhou/campus/build.py "$dst/site" --part library
.venv/bin/python -I campuses/suzhou/campus/check.py "$dst/site" --report "$dst/mesh.json"
.venv/bin/python -I campuses/suzhou/survey/libraryfit.py "$dst/site" "$dst/calibration"
.venv/bin/python -I campuses/suzhou/web/inspect.py "$dst/site" --report "$dst/walk.json"
.venv/bin/python -I campuses/suzhou/web/accessible.py "$dst/site" "$dst/lifts.json" --library
.venv-bpy/bin/python -I campuses/suzhou/campus/blender.py "$dst/site" "$dst/Library.blend"
.venv-bpy/bin/python -I campuses/suzhou/campus/render.py "$dst/Library.blend" "$dst/cycles" LibraryShade LibraryPass LibraryAir LibraryEntry LibraryLight LibraryLanding -w 768 -s 8 -j 3
bash tools/storage.sh --list
```
