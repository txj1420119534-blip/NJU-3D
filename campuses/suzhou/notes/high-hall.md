# 天枢楼高厅与折板 · 2026-12-31

![同机位实渲 11 组](../evidence/high-hall.jpg)

本阶段接 `dev/suzhou/campus-01` 的 [bc6ddcf](https://github.com/txj1420119534-blip/NJU-3D/commit/bc6ddcf5a1b3a6a29c4fd27f1e0d9d64e7ecbc9b)。建模范围为苏州校区 09 天枢楼、10 文正楼、44 东门前场，主要资产为 `suzhou_bld_tianshu_01`、`suzhou_bld_wenzheng_01` 和 `suzhou_bld_east_gate_01` 的附属广场。左图是提交 388764e 的整校模型截取同一区域，右图是包含[第八次试装](../porch/README.md)的第十次试装。从 388764e 直接装配，种子 202612，保留 59 个编号和测量轴系。楼体坐标需用 `geometry.wing` 旋回整校格网，单位米，整校 X 东、Y 北、Z 上。沿用南雍楼北门门槛为零高。图面和[数字记录](../evidence/high-hall.json)只使用模型实渲及手工读数。

## 联合核对

[校方航拍 F](https://njusz.nju.edu.cn/c5/39/c67331a640313/page.htm)（2023-07-22 发布）在 78 秒切入从南向北的飞行。用 FFmpeg 7.1.5 从源视频取帧，78.00 至 85.16 秒连续 180 帧另作解码核对。以 78.0、79.2、44.0 秒三帧，结合[设计院 A17](https://www.artsgroup.cn/zhonghengdongtai/rewenlianjie/2023-12-29/558.html)西立面、[校方 G14](https://njusz.nju.edu.cn/_t2379/ff/15/c68185a851733/page.htm)东立面做[联合估计](../porch/bundle.py)。78.6 秒只从下部檐廊和文正楼定相机，折板、草坪和水岸留作检查。G14 镜池倒影未进入折板拟合。相邻视频帧、同一副立面两边或同一组图纸存在相关性。摄影主点、焦距（G14 有 EXIF 先验）、防抖裁切和边缘畸变仍有不确定性。原图、原帧未获再分发授权。来源和许可见[调查](../survey/README.md)。

| 观测 | 像素画幅 | 读数 | 模型回读 RMS，像素 | 遮挡数 |
|---|---:|---:|---:|---:|
| F 78.0 | 1920 × 1080 | 44 | 5.46 | 9 |
| F 79.2 | 1920 × 1080 | 32 | 4.33 | 11 |
| F 44.0 | 1060 × 596 | 22 | 2.62 | 1 |
| F 78.6 折板留出，原模型 | 1300 × 731 | 34 | 70.34 | 6 |
| F 78.6 相同读数，新模型 | 1300 × 731 | 34 | 8.36 | 10 |
| G14 原机位，重认最外折尖 | 1160 × 652 | 14 | 3.32 | 0 |
| A17 原机位，重认最外折尖 | 1080 × 598 | 12 | 26.17 | 2 |
| A17 重估机位 | 1080 × 598 | 12 | 4.70 | 2 |

两维像素距离按 [SJ01 实际网格](../porch/verify.py)回读。F44 用真实柱脚前角连线的中点。第九次发现文正楼东檐误选到天枢楼的端角，相隔 45.81 米。修订搜索对象并为接近镜头增加距离上限后，该点误差 4.21 像素。78.6 秒折板有十点在金属包边后约 0.09 至 0.10 米，仅其余 24 点 RMS 为 9.01 像素，最大 18.54 像素。表内按全部点统计。北侧柱头在雨篷后，F44 一处池岸在入口构件后。旧 NorthF79 相机的 15 项原留出读数回归值为 6.54 像素，这些读数现已用于形体拟合。A18 和三张 81 秒近景仍计 91 项，未发现遮挡。镜池倒影顶端第 613.62 行，照片约第 615 行。

旧 [portal.py](../survey/portal.py) 将原坐标邻域映到最近顶点，容差 0.29 米。其固定算法下 G14 从 2.512 至 12.878 像素，A17 从 6.494 至 13.135 像素。上表改按两端的第一道真实折尖定位并收紧遮挡容差至 0.09 米。A17 的重估焦距 391.82 像素、机位 x 约 −72.77 米与旧值 542 像素、−80 米有差异。保留两种取景，不把重估后的残差当成独立改进。G08 用旧机位查看文正楼屋顶和远处南雍楼的遮挡，未把背景差异折算为楼高真值。

## 形体和通行

- 暂取东、西折尖 x 为 −23.765 和 −46.870，28 格，节距 2.269 米，折尖上下缘 z 为 24.720 和 13.354 米。玻璃颈部、单跨桁架、吊灯杆、屋面和设备平台随之调整。东侧九组桌椅整体内移约 0.79 米。端面十格浅折、北端镜向处理、机电、室内布置、材料与灯光均可修改。草坪西缘 x 约 −11.85，南北两边 y 约 18.23、95.77 米。柱廊门前旧铺地伸入草坪，已按新边线裁短。
- [回旋梯](../porch/stepcheck.py)每级踏面沿进深三处、沿宽度三处，从三维模型取实际高度及最近上方表面。含两面共 132 级和出口共 1,260 点，最小净空 3.923 米。检查限定于报告所列天枢楼构件，另在漫游碰撞中测试正反向上下、横穿高厅等共 70 项，46 项按预期通过，24 项按预期停下。不能据此判断现场开放、结构或无障碍合规。
- 本次查看配对图全部 11 组及若干全尺寸局部。每组共用相机文件，核对相机、曝光、采样和图像像素摘要。局部共 52 个原型、929 次放置，694,193 个源三角面，展开 2,195,263 个三角面。Cloud 4 核、16 GiB，Embree 4.3.3 单线程、7 样本，局部约 50 MiB，检查时可用约 11 GiB。完整文件只在当前 Cloud，未测 Unity 或 UE。
- 待复核 A17 西入口道路边线、树池和灯具，文正楼屋面及天枢楼草坪两侧树列。上图没有整校共享配景。保留既有整校成片版本，整校新装配需重跑步行、导出和重开、画面及交互验证。

两批共 22 张图连同试装，墙钟约 294 秒，工作目录 45 MiB。构建后 `bash tools/storage.sh --list` 报 build 18,703 MiB、可用 11,669 MiB，累计容量超过提示值，退出 1。未清理已有输出。

## 再现

在仓库根目录准备[第八次试装所用输入](../porch/README.md) `site`、`ray`，原网格 SHA-256 为 `37c0e9ee3c25122fabf761545efb10bc9766256ace99202a8217973ad245c96b`。本轮局部网格为 `4b17f7349e10ab9150935d154893f175d29e518ad0866c298689fc27357be634`。每批相机及 RGB 摘要见[记录](../evidence/high-hall.json)。

```bash
set -eu
p=.venv/bin/python
z=campuses/suzhou
base=$(mktemp -d build/suzhou/hall-XXXXXX)
q=$base/study
"$p" -I "$z/porch/assemble.py" "$site" "$q" --local --screen
"$p" -I "$z/porch/verify.py" "$q/site" "$q/surveya.json"
"$p" -I "$z/porch/stepcheck.py" "$q/site" "$q/stepa.json"
"$p" -I "$z/web/inspect.py" "$q/site" --porch --report "$q/walka.json"
for d in before site; do
  "$p" -I "$z/survey/portal.py" "$q/$d" "$q/ref-$d"
  hall_pair() {
    dest=$1
    width=$2
    height=$3
    shift 3
    "$p" -I "$z/film/frame.py" "$ray" "$q/$d" "$q/$d/$dest" "$@" -w "$width" --height "$height" -s 7 -j 1
  }
  hall_pair p0 832 468 Passage786 Approach78 Approach792 Approach44
  hall_pair p1 832 468 PondG14
  hall_pair p2 832 461 HallA17 WestShift
  hall_pair p3 856 570 LinkG08
  hall_pair p4 768 432 TianshuHall TianshuStair TianshuRead
done
"$p" -I "$z/porch/foldproof.py" "$q" "$q/report"
```
