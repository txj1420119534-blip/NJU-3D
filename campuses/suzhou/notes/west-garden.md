# 天枢楼西路和连桥 · 2026-12-31

![西路、树池和阅览空间，十八组同机位图](../evidence/west-garden.jpg)

[逐项数值、机位和 RGB 摘要](../evidence/west-garden.json) · [第十次试装](high-hall.md) · [第八次试装与引用](../porch/README.md) · [校图、竣工摄影和许可说明](../survey/README.md)

## 版本与位置

东区 09 天枢楼、10 文正楼、44 东门与羲和广场周边。第十八次试装以原整校 [388764e](https://github.com/txj1420119534-blip/NJU-3D/commit/388764e470967230906e0ea62c40d206a41edda5) 为输入，直接包含第八、第十次的改动。图中每一组的左侧是原整校局部，右侧为新局部。配对图只裁选几何，保留全幅相机画面。远山、远处建筑、树列与部分人物未装入本图。另已将本次修改接回两区统一的 SJ01 整校，七院、山脊及室内外碰撞均在整校复跑。59 章主片、既有 GLB 与这次整校回装分别记录版本。

整校使用米制格网，X 东、Y 北、Z 上。基准为南雍楼北门门槛。下文小写 x、y 为天枢楼局部坐标，使用 `geometry.wing` 旋回整校格网。y=57 为穿堂轴线。新增尺寸来自影像估算或供通行的临时假设，均无施工标注或实测保证。可分别修改 [西路和树池](../porch/garden.py)、[门窗](../porch/replacement.py)、[竖排题名](../porch/nameplate.py)。

## 如何认出同一条边

- [中衡设计 A](https://www.artsgroup.cn/zhonghengdongtai/rewenlianjie/2023-12-29/558.html) 的 A28 总图、A29 一层和[资产处 M2](https://zcc.nju.edu.cn/dzdt/szxqdt/index.html) 给出西路在折板长厅和庄里山之间的关系。A29 约 0.385 米/像素，图心附近按 (164,239.5) 对局部 (−17.65,57) 粗配。道路最终以 A17 近处铺地、草坪、花坛和车道的反投影为主。地图上的路缘只取约数。
- 先前把 A17 的砖墙内角和侧返末端合看。放大后可分出左侧 u 约 154、259、277、309 四道竖边，依次用面砖外缘、面砖内缘、侧返和红墙起点解释。短侧返后换成玻璃，红墙后退。A17 读数基于 1080 × 598。分开测试水平和竖向 24 个读数，9 项用于估计，15 项复核。后者的单坐标均方根误差为 5.51 像素。另有一个拟合点被树挡住。
- 保留旧的 12 个平面点对。用第十次试装重估的相机，二维误差从 4.70 增至 6.14 像素，其中 3 处有遮挡。沿用更早的相机误差为 26.55 像素。新旧读数的维度、对象和分组不同，不能拿单坐标误差替代二维对比。翼部檐口与折尖的对应位置仍需复测。
- [校方 G14](https://njusz.nju.edu.cn/_t2379/ff/15/c68185a851733/page.htm) 明显可透视桥下和玻璃后的亮部。暂把 A17 第 333 行与 G14 第 297.9 行解释为同一条轴线上的边。两条视线相交于 (x,z)≈(−43.56,8.58)。各上下扰动 2 像素，交点 x 为 −44.73 至 −42.37，z 为 8.35 至 8.82。模型取 (−43.597,8.584)。此范围只反映读数扰动，未涵盖机位与同名点选择错误。
- 从实际三角网在 y=57 处重取檐底、两道横栏、侧梁和桥底。G14 五项行号误差为 0.38 像素，[校方 V](https://njusz.nju.edu.cn/e6/bc/c67331a845500/page.htm) 约 129 秒独立复核为 2.52 像素。V 使用 947 × 533 画面，侧梁顶部较暗，单项相差约 5.10 像素。按透明玻璃可穿视的约定，两机位分别有 47/50 和 44/50 条射线能达到 x=−56。V 发布日期与拍摄日期分开记录，图 16 保留白天同光照，未模拟夜景。
- [F 航拍](https://njusz.nju.edu.cn/c5/39/c67331a640313/page.htm)、[校方 G08](https://njusz.nju.edu.cn/_t2379/ff/20/c68185a851744/page.htm)、G14 和 V 约 128 秒补核东廊、灯杆和树列。G14 能辨出竖排天枢楼三字。采用 Noto Serif CJK SC Bold 独立排版并挤出，校徽仍为可换的几何占位。按 [NOTICE](../survey/NOTICE.txt) 保留 OpenStreetMap、地形和字体署名。没有引入参考照片、视频帧、官方书法或字体文件。

## 三处穿插和通行修正

1. 旧铺装跨入西路。保留 OpenStreetMap way 1597405504 的拓扑及两端接续，在 −5.5 < y < 145 内用端部斜率为零的三次样条横移路面。y=57 处东缘从 x≈−73.37 移到 −66.82。10,586/12,452 个顶点保持原值。每 0.25 米切一横断，共 602 处，按局部切线修正后的最窄宽度约 6.10 米。四类近路硬地和绿带与沥青投影重叠均为零，所查 48 个静态锚点最近距路面 1.15 米。锚点不能代表整株树冠或车道净空。
2. 第十一次双洞被老花池和配植侵入，重排后又在第十三次发现玻璃跨入洞缘。现在两个洞心分别位于 (−50.15,48.47) 和 (−50.15,65.53)，结构半径约 2.99 米。换用分叉树干并逐株限制冠幅。两洞共 1,792 处轴向探测未遇遮板，树冠到玻璃最小估算余量 0.184 米。这次仍未辨认现场树种。
3. 第十七次的上层连桥端头有连续玻璃，地坪高差约 0.29 米。现在按 z=5.21 临时同高，南北端各开门，净宽约 2.88 米。沿桥和门洞的 2,145 个检查点最小净高 2.55 米。两座回旋梯四段共 132 级，另测 1,260 个踏面及出口点，最低约 3.92 米。上层 83.49 米路线双向无台阶模式可通。南梯上、北梯下的环行和逆行各 921 步。门位、桥面构造、室内用途及实际开放情况均待核实。通行结果无现场无障碍认证含义。

## 整校复验与边界

- [装配器](../porch/assemble.py) 固定原始输入与材质表。整校替换 13 个原型，新增 12 个，调整 22 组里的 80 个放置记录。其余 1,082 条原型记录逐字节不变。回装后为 1,129 个原型、48,700 次放置、8,915,707 个源三角面，实例展开 82,934,956 面，1,436 个固定机位。网格 SHA-256 为 `2b3f1579e05109baf59a5cdd9c7f9e109478fc253fdf69dc50de16dd54e95089`。场景目录摘要为 `327a8002143cd47c70f4a66de25c934b6928cdeb89b02bd777fc16ef5f966f14`。
- 局部 114 项，76 项通过、38 项预期阻挡。整校 2,565 项，1,913 项通过、652 项预期阻挡。无台阶模式 1,325 项，其中 1,219 项通过、106 项预期阻挡。所有预期均满足。原寻路折线在 8↔9、9↔10、9↔36、11↔44 受阻，须另行更新并重测全图，旧导航文件不可套用。
- 已逐组查看对照图、门洞和折板等原图局部。每对共用相机、曝光、尺寸和采样参数，复查原始 RGB 摘要。局部任务 91 原型、1,408 次放置、展开 3,437,713 面。Embree 4.3.3 单线程，6 样本，宽 842 像素。第十八次含局部建模、检测与 24 张新图约 357 秒，余下 12 张左图复用相同旧模型和相机。试装目录约 67 MiB。Cloud 4 核、16 GiB，构建后 `bash tools/storage.sh --list` 报 build 19,831 MiB、可用 10,538 MiB，累计超过提示值，退出 1。保留旧版原件。
- 本阶段 GitHub 保存脚本、同机位缩图和摘要，整校文件只在当前 Cloud。待补整校西望、跨楼通行、逐段导航、资产回读和整校交互验证，未实测 Unity 或 UE。

## 复建

在仓库根目录使用原 SJ01 整校的 `site`（网格 SHA-256 为 `37c0e9ee3c25122fabf761545efb10bc9766256ace99202a8217973ad245c96b`）和 [Embree 渲染器](../film/compile.sh) 的可执行文件 `ray`。脚本需把 shell 变量设为实际路径。独立字稿已附，若重新排版可把系统的 NotoSerifCJK-Bold.ttc 和一个新 JSON 路径传入 `nameplate.py`，核对其结果。

```bash
set -eu
p=.venv/bin/python
z=campuses/suzhou
work=$(mktemp -d build/suzhou/west-XXXXXX)
q=$work/local
n=$work/campus
"$p" -I "$z/porch/assemble.py" "$site" "$q" --local --garden
"$p" -I "$z/porch/gardencheck.py" "$site" "$q/site" "$q/gardena.json"
"$p" -I "$z/porch/verify.py" "$q/site" "$q/surveya.json"
"$p" -I "$z/porch/through.py" "$q/site" "$q/thrua.json"
"$p" -I "$z/porch/stepcheck.py" "$q/site" "$q/stepa.json"
"$p" -I "$z/web/inspect.py" "$q/site" --porch --report "$q/walka.json"
"$p" -I "$z/porch/assemble.py" "$site" "$n" --garden
mkdir "$n/qa"
"$p" -I "$z/campus/check.py" "$n/site" --report "$n/qa/site.json"
"$p" -I "$z/porch/gardencheck.py" "$site" "$n/site" "$n/qa/garden.json"
"$p" -I "$z/porch/verify.py" "$n/site" "$n/qa/survey.json"
"$p" -I "$z/porch/through.py" "$n/site" "$n/qa/through.json"
"$p" -I "$z/porch/stepcheck.py" "$n/site" "$n/qa/step.json"
"$p" -I "$z/web/inspect.py" "$n/site" --report "$n/qa/walk.json"
for d in before site; do
  if test "$d" = before; then prefix=b; last=bd0; bridge=bd1
  else prefix=f; last=f5; bridge=f6
  fi
  west_render() {
    dest=$1
    height=$2
    shift 2
    "$p" -I "$z/film/frame.py" "$ray" "$q/$d" "$q/$d/$dest" "$@" -w 842 --height "$height" -s 6 -j 1
  }
  west_render "$prefix"0 466 HallA17 WestShift
  west_render "$prefix"1 474 GardenHole GardenHigh GardenLine GardenTurn
  west_render "$prefix"2 474 GardenEdge GardenWay
  west_render "$prefix"3 474 Passage786 PorchCorner PondG14
  west_render "$prefix"4 561 LinkG08
  west_render "$last" 474 GardenLink GardenName GardenRail PondV129
  west_render "$bridge" 474 GardenDoor GardenBridge
done
"$p" -I "$z/porch/yardproof.py" "$q" "$n" "$q/report"
```

图板使用 Noto Sans CJK Regular，SC 字形。生成时可用 `--baseline` 指定含既有 b0 至 b4 的目录，[检查器](../porch/yardproof.py) 会分别比较基准网格、相机、光照参数和两侧图像摘要。
