# 东入口校正 · 天枢楼、文正楼与羲和广场

[西入口坡脚和两处楼梯接缝](../notes/joints.md)在[山林与沿山路修订](../notes/ridge-trees.md)之后进行。前后版都从保存的整校网格重开，检查坡脚和板边，再作步行及同机位实渲。参数 `--landing` 同时修正两处梯口。

[第十八次试装和整校回装](../notes/west-garden.md)增补西路、双树池、雨篷、题名、上下层空间与阅览连桥。使用 `--garden` 包含下述两版，详见 [18 组实渲](../evidence/west-garden.jpg) 与[整校通行和几何记录](../evidence/west-garden.json)。

[第十次试装](../notes/high-hall.md)在此基础上联测折板与草坪，含新旧西立面相机、两座回旋梯净空及 11 组同机位实渲。复建该版需加 `--screen`。

2026-12-31 UTC。这里记录第八次局部试装。输入为苏州整校 SJ01 `388764e470967230906e0ea62c40d206a41edda5`，原整校渲染和 59 章影片保持同一几何版本。使用新目录生成独立增订本。以下为同机位从原总装抽取相同范围的对照，人物、远景、道路附属物和原整校的共享树木等会被裁去。图中没有校方影像和照片纹理。

![6组实渲](../evidence/porch-study.jpg)

[相机和像素摘要、遮挡、实例与行走结果](../evidence/porch-study.json) · [控制点、图源、许可及坐标定义](../survey/README.md) · [总装](../README.md)

## 证据范围

* [中衡设计 A](https://www.artsgroup.cn/zhonghengdongtai/rewenlianjie/2023-12-29/558.html) 的 A29、A30 一二层平面及 A18 竣工摄影。图示比例为一层图约 0.385 米/像素。以 A18 的石脚红缝、柱内外角和檐下边线约束机位。相机高约 1.77 米，竖向主点约为 1112/1399。横缝在近柱有约 14.71 像素周期，按 76 皮重排。砖的长度、灰度、倒角、灰缝深浅和红条宽度是估计值。檐下采光口以明暗界线反投影，估计净长 1.77 米，横档深 0.44 米。前七根柱的轴线仍以正面估读为准。
* [校方穿越机 F](https://njusz.nju.edu.cn/c5/39/c67331a640313/page.htm) 于 2023-07-22 发布。画面 81.0、81.4、81.8 秒取自同一段运动，1920 × 1080 缩至 1440 × 810 读数。三帧共同估计北侧三组墙的角点、进深关系和约 0.90 米宽的短边。第三组向后延至局部 y 约 74.14，头两组的后端以遮挡和玻璃面推定。每组按三片错进拼砌。南侧按北侧镜向布置，单片深度、错进量、绿化和身后红墙仍需核对。穿越机有防抖及边缘畸变，未当成测量相机。
* [校方 G14](https://njusz.nju.edu.cn/_t2379/ff/15/c68185a851733/page.htm)、[V 约 129 秒](https://njusz.nju.edu.cn/e6/bc/c67331a845500/page.htm) 和[资产处 M2](https://zcc.nju.edu.cn/dzdt/szxqdt/index.html) 的池边线用于镜池。G14 近岸应在画框外，反射翻折点的高度没有参加拟合。水面按局部 z 0.108 米，东西边 x 约 17.86、26.07，南北 y 37.62、76.38，水深和防水坡度未知。沿用原校训文字点列，校徽保留几何占位。校方资料只用于观测，缺少再分发许可，未收录原图或视频帧。
* 文正楼依 A29、A30、G08 远景、F 近景和 A18 端头关系从三层假设改为两层通窗加屋顶设备围护。首层铺地、二层板面与屋面暂定 0.038、4.62、9.425 米。楼板端头、第二层通窗、屋面凸起位置按影像推断。教室划分、楼梯踏步、开放门扇、雨篷收口、地坪找坡、设备、玻璃参数和植被均可修正。局部坐标经 `geometry.wing` 放回南雍楼北门原点的米制网格，坐标 x 东、y 北、z 上。

## 第八次试装的读数和缺口

[计算](fit.py)对选取的 21 个单轴约束的理想几何拟合 RMS 为 0.783 像素，另留 13 个为 1.320 像素。[实际顶点回读](verify.py)使用 SJ01 中的相机、顶点、放置矩阵和材质。每条视线检查到标记前 90 毫米，忽略 clear 玻璃及远景地块。各机位按自己的原始标记尺寸计。A18 统计单个坐标分量，其他行统计二维像素距离。留出读数来自同一照片或相邻帧，不能换算为独立测绘精度。

| 画面 | 总数 | 留出 | 实际顶点留出 RMS（像素） | 全部遮挡数 |
|---|---:|---:|---:|---:|
| A18 | 34 | 13 | 1.42 | 0 |
| F 81.0 | 21 | 3 | 2.82 | 0 |
| F 81.4 | 17 | 4 | 3.08 | 0 |
| F 81.8 | 19 | 4 | 7.33 | 0 |
| F 79.2 远斜视 | 32 | 15 | 19.62 | 12 |

- G14 新相机的倒影顶部行号 614.75，影像约 615，分辨率 1160 × 652。另用旧 [portal](../survey/portal.py) 固定机位和旧顶点邻域复核，A17 为 6.494 像素，G14 从 2.512 增至 3.027 像素。原 G14 的中梁位置提示已偏离新檐线。两组旧基准都没有前景遮挡，保留这项退步。
- 第六版近景有 8 个角点在后面，逐条查到低顶与重复横窗。第七版退回较低顶板，清掉原玻璃颈部前叠加的玻璃。余下 4 个被梁遮住的点在第八版改浅板缝后露出。靠近文正楼的两根柱脚按完成面重新落地。F 79.2 的上部折板最大偏差 44.07 像素，草坪角点和镜池也有系统误差。多个柱顶在雨篷后，不据此拉伸建筑。需要和 78 秒画面联合复核。
- 目视查看 A18、F 81.0、81.8、北廊转角、文正楼门前和屋顶六组各自匹配的前后图。逐对核对相机文件、曝光、采样、分辨率及各自 RGB 摘要。另看三组墙、近岸反射及沿廊向北等小图。仅本轮局部测试含 70 项，其中按预期通过 46 项，按预期拦截 24 项，包含无台阶规则 17 项。没有开放实地路线或消防合规含义。整校版要再过距离图、漫游、导出和回读。
- 第八版局部试装共 47 个原型、924 个放置、526,423 个源三角面，展开 2,027,493 个三角面。原范围保留 31 项原始二进制记录，替换 7 项，新增 5 个砌体原型和 4 个花池原型。全量安装另调整 4 个共享绿篱原型中合计 24 株的位置。四核、16 GiB，Embree 单线程 742 像素宽、6 样本，前 6 张重渲两批墙钟约 17、54 秒，局部目录约 33 MiB。未测 Unity 或 UE，未做外部归档。

## 复建这个阶段

在仓库根目录执行，先按苏州整校说明准备不可变的 SJ01 目录 `site` 和 Embree 渲染器 `ray`。本阶段没有访问图源的依赖。局部检验采用新子目录，完整装配省去 `--local`。脚本拒绝用已改过的试装再当输入。原 59 个编号、场地轴向、材质顺序和原有相机不变。

```bash
set -eu
z=campuses/suzhou
p=.venv/bin/python
parent=$(mktemp -d build/suzhou/porch-XXXXXX)
q=$parent/study
"$p" -I "$z/porch/assemble.py" "$site" "$q" --local
"$p" -I "$z/porch/verify.py" "$q/site" "$q/surveya.json"
"$p" -I "$z/web/inspect.py" "$q/site" --porch --report "$q/walka.json"
for d in before site; do
  "$p" -I "$z/survey/portal.py" "$q/$d" "$q/ref-$d"
  prefix=f
  if test "$d" = before; then prefix=b; fi
  "$p" -I "$z/film/frame.py" "$ray" "$q/$d" "$q/$d/${prefix}0" EastA18 -w 742 --height 961 -s 6 -j 1
  "$p" -I "$z/film/frame.py" "$ray" "$q/$d" "$q/$d/${prefix}1" PorchF81 PorchF818 PorchCorner PorchDoor PorchAbove -w 742 --height 417 -s 6 -j 1
done
"$p" -I "$z/porch/record.py" "$q" "$q/report"
```

生成对照图需要 Noto Sans CJK Regular 的 SC 字体。原阶段复用了第六次目录中同一份基准，`record.py --baseline` 会核对基准模型和相机。后续修改需要换目录、重建、重审，不能用本表替代。

## 整校回装至阅览与过道版

从同一次未修改的整校 `site` 开始。目录变量沿用前节，`p=.venv/bin/python`。输入网格 SHA-256 以 `37c0e9ee3c25` 开头。各步输出的 `site` 包含 `mesh.bin`、`campus.json` 与替换清单 `splice.json`。中途的变体不串入正式装配。不要把某个局部试装用作后一步的输入。

```bash
units=$(mktemp -d build/suzhou/full-XXXXXX)
n1=$units/n1
n2=$units/n2
n4=$units/n4
n6=$units/n6
"$p" -I "$z/porch/assemble.py" "$site" "$n1" --garden
"$p" -I "$z/porch/wood.py" "$n1/site" "$n2"
"$p" -I "$z/porch/threshold.py" "$n2/site" "$n4" --landing
"$p" -I "$z/porch/stage.py" "$n4/site" "$n6"
for i in "$n1" "$n2" "$n4" "$n6"; do
  sha256sum "$i/site"/{mesh.bin,campus.json}
  "$p" -I "$z/campus/check.py" "$i/site" --report "$i/result.json"
done
```

| 完整场景 | 改动 | 网格摘要前 12 位 | 目录摘要前 12 位 |
| --- | --- | --- | --- |
| n1 | [天枢楼高厅](../notes/high-hall.md)、[连桥和西侧树池](../notes/west-garden.md)、文正楼 | 2b3f1579e051 | 327a8002143c |
| n2 | 树冠与西侧道路指引 | ce94f88fd93f | 7a177f950825 |
| n4 | 坡脚与两处梯口 | ff008f9c41c9 | 1eab6875c87c |
| n6 | [座阶、家具、行人、镜池小牌](../notes/figure-audit.md) | ba0f37e8b30b | 8d97842df595 |

n6 有 1,129 个网格原型，48,700 个放置，8,978,467 个源三角面。展开为 103,183,068 个三角面。用 [web/README.md](../web/README.md#复查入口行程)为新整校重新生成引导图和 HTML。旧的碰撞流、边表、相机验证记录与交换包不可作为新版的验收。

## 远景与完整装配

接上节的 n6。最终选择 n8，[三期近岸、五期东南住区、A09、G08](../notes/horizon.md)。坐标框架和镜头均保持不变。n7 只作对照，如需复核用相同 n6 输入，去掉 `--town` 并指定另一空目录。两个版本互不依赖。

```bash
n8=$units/n8
"$p" -I "$z/porch/horizon.py" "$n6/site" "$n8" --town
ns=$n8/site
sha256sum "$ns"/{mesh.bin,campus.json}
"$p" -I "$z/campus/check.py" "$ns" --report "$n8/result.json"
```

| 文件 | SHA-256 |
| --- | --- |
| mesh.bin | `21abbf0f33be906699c2361fd79950b6733a307fb2f3c88fc44bf36b3f6b0e53` |
| campus.json | `b9fd9f7a58e9f74a1d08035daf5f1b8f41930e329c080605f7cbb7a0c75e03c9` |

共有 1,132 个网格原型，48,703 次放置，9,085,086 个源三角形，展开 103,289,687 个。保留两区 59 个编号、1,436 台命名相机和 6,330 帧的摄影机位姿。重新生成浏览、交换、实渲时都要用 `$ns`。保留原始场景以供成对复查。

### 远景配对复建

与[影片程序](../film/compile.sh)和[像素取点](../atlas/picking.md)共用 Embree 4。以下的 `ray`、`pick` 分别是编译好的 `preview.cpp` 和 `pick.cpp` 可执行文件路径。核查用的摄影机文本与双边模型 SHA 一同写入新目录。需要同一文件系统以便硬链接只读网格。

```bash
nq=$n8/qa
mkdir "$nq"
"$p" -I "$z/porch/ridgeline.py" "$n6/site" "$ns" "$pick" "$nq/profile"
for variant in now pre; do
  base="$ns"
  if test "$variant" = pre; then base="$n6/site"; fi
  "$p" -I "$z/porch/skyviews.py" "$base" "$nq/$variant-crest" "$ray" LinkG08 LeftG08 RightG08 -w 1452 --height 968 -s 9 -j 1
  "$p" -I "$z/porch/skyviews.py" "$base" "$nq/$variant-hill" "$ray" AboveA09 SightA09 -w 1350 --height 610 -s 9 -j 1
  "$p" -I "$z/porch/skyviews.py" "$base" "$nq/$variant-outer" "$ray" EastBank CanalRows RidgeToday SouthBend -w 1122 --height 748 -s 6 -j 1
done
"$p" -I "$z/porch/skyproof.py" "$n6/site" "$ns" "$nq" "$nq/profile/report.json" "$nq/proof"
```

三幅对照图板分别为 [入口](../evidence/skyline.jpg)、[历史视线](../evidence/sky-gates.jpg)和[两岸](../evidence/sky-houses.jpg)。旧机位的墙面在两次试渲中没有显著变化，属于预期遮挡。报告另含原像素变化数及阈值 16 的变化数。

## 分栋照明与近景

[室内光的六组实渲、读数和限制](../notes/reading-lights.md)。接上节的 `ns`、`nq`、`z`、`p` 和 `ray`。命令在仓库根目录运行。两次灯光实验分别写入空目录。Blender 的 Python 环境用 4.5.16 LTS。仅导出 GLB 和使用射线渲染器时可用常规 Python 环境。灯光表和分栋相机经当前进程临时载入，既有 SJ01 不会变动。

```bash
b=.venv-bpy/bin/python
a="$nq/stage1"
c="$nq/lighting-before1"
mkdir "$a" "$c"
"$p" -I "$z/porch/test_fixtures.py"
"$p" -I "$z/porch/fixtures.py" "$ns" "$a/lamps.json"
"$p" -I "$z/porch/fixturecheck.py" "$ns" "$nq/lampcheck.json"
"$b" -I "$z/porch/light_control.py" "$ns" "$c/blend"
"$b" -I "$z/porch/exchange8.py" "$ns" read-blend "$c/blendtest" --source "$c/blend" --keys tianshu wenzheng
"$b" -I "$z/porch/exchange8.py" "$ns" parts "$a/blend" --keys tianshu wenzheng
"$b" -I "$z/porch/exchange8.py" "$ns" read-blend "$a/blendtest2" --source "$a/blend" --keys tianshu wenzheng
"$b" -I "$z/porch/read_lamps.py" "$ns" "$a/blend" "$a/blend-lights2.json" --keys tianshu wenzheng
"$p" -I "$z/porch/exchange8.py" "$ns" glb "$a/parts.zip" --keys tianshu wenzheng
"$b" -I "$z/porch/exchange8.py" "$ns" read-glb "$a/relit2" --source "$a/parts.zip" --keys tianshu wenzheng --relight
"$b" -I "$z/porch/read_lamps.py" "$ns" "$a/relit2" "$a/relit2-lights.json" --keys tianshu wenzheng

for dir in "$c" "$a"; do
  "$b" -I "$z/campus/render.py" "$dir/blend/suzhou_bld_wenzheng_01.blend" "$dir/office" Detail_WenzhengHall Detail_PorchOffice -w 704 --height 396 -s 6 -j 1
  "$b" -I "$z/campus/render.py" "$dir/blend/suzhou_bld_tianshu_01.blend" "$dir/reading" Detail_TianshuRead Detail_TianshuHall Detail_GardenBridge Detail_TianshuStair -w 704 --height 396 -s 6 -j 1
done
"$p" -I "$z/porch/lightsheet.py" "$ns" "$c" "$a" "$nq/lampsheet1"
"$p" -I "$z/porch/views8.py" repeat "$ray" "$ns" "$nq/repeats.json" -j 1
```

`lightsheet.py` 检查两个版本的 Blender 回读记录、机位、光源数量、回装偏差、渲染设置与图像，再输出 `proof.json` 和 `reading-lights.jpg`。每次独立构建会记录本次文件摘要。由 Blender 保存的项目不要求逐字节重复。未加 `--relight` 的 GLB 回读用于检查实际交换文件，加上此选项才按源码在 Blender 中重建灯和相机。
