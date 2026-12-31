# 天枢楼西坡脚与文正楼二层梯口

2026-12-31 UTC。基于[沿山路与树冠稿](ridge-trees.md)的完整网格，沿用南雍楼北门为原点的米制坐标。下述 X、Y 沿教学综合体局部轴，绕 Z 转 31.847° 后为整校坐标。Z 就是相对高程。这里只校正模型内部的支撑，现场铺装、构造缝和无障碍条件未测。

![坡脚与两个上层梯口的同机位实渲](../evidence/joints.jpg)

## 发现和修正

从沿山路往天枢楼西侧树池走，南边一条线路在第 41 步受阻。模型中环路是曲线，路缘石地面和内侧绿地不同高。外侧矩形坡脚按路缘名义坐标绘制，局部留下狭缝。检查原路网实体的两道石边和车行面，以 1 cm 间距加上三角面沿线转折处扫过全宽 8.64 m，875 个断面的最大离缝为 42.36 mm。

将坡脚的四个点向西伸出约 49 mm，保留内沿、宽度和高差。坡面由升 37 mm、走 491 mm 变成升 37 mm、走 540 mm。外沿在路缘内的搭接从 6.65 到 58.13 mm，与沥青边还相距至少 120.12 mm。未把道路、绿地或树池抬平。修前左图中间细缝可见绿地，修后坡面与路缘石连续，近处石缘仍在。

文正楼上行时，行走器能跨过板边，但用整校网格从眼位向下投射，东梯二层有一点找不到支撑。复查两梯同一构造，板边 Y 为 124.96 m，最后一级踏步止于 125 m。只移动四块楼板共 16 个共边顶点，让板边与踏步对齐。两处构造均保留 290 mm 板厚、4.62 m 板顶与原洞口的其余三边。图中靠上一道为踏步的前缘条，保留。靠下窄缝为漏空，已合拢。

| 核查 | 修前 | 修后 |
|---|---:|---:|
| 西坡脚无台阶模式受阻次数 / 128 | 48 | 0 |
| 西梯口无支撑竖线 / 1,410 | 600 | 0 |
| 东梯口无支撑竖线 / 1,410 | 600 | 0 |

坡脚选南北各四条横线，分别用 13、35、71、104、135、161、195、203 mm 最大步幅，两个方向各走一次。修后共走 8,848 步，单步最大高差 15.43 mm。梯口在两梯各取横向 15 列，纵向每毫米一线，取 Y 从 124.918 至 125.011 m。竖线仅判定板顶上下 0.1 mm 范围内是否有支撑，单列原缺口从 −40 至 −1 mm。与实测精度无关。

## 复验

`prior` 指 [wood.py](../porch/wood.py) 生成的完整目录，内部有 `site`。在仓库根目录执行，使用已经编译的 [Embree 渲染器](../film/compile.sh) 作为 `ray`。参考图、临时视角和测试网格一律在新建的本校区构建目录下。准备实渲时用同一文件系统内的硬链接只读复用两份原网格，临时相机写入新的目录副本。

```bash
set -eu
z=campuses/suzhou
p=.venv/bin/python
base=$(mktemp -d build/suzhou/seams-XXXXXX)
n=$base/north
"$p" -I "$z/porch/threshold.py" "$prior/site" "$n" --landing
"$p" -I "$z/campus/check.py" "$n/site" --report "$n/check.json"
toe_walk() {
  mkdir -p "$1/qa"
  "$p" -I "$z/guide/network.py" prepare "$1/site" "$1/qa/sole.bin" "$1/qa/sole.txt"
  axis=$("$p" -I -c 'import json,math,sys;print(math.radians(json.load(open(sys.argv[1]))["frame"]["frame_degrees"]))' "$1/site/campus.json")
  node -e "$(cat "$z"/web/{reflection,draw,walk,test_stream,toe.test}.js)" \
    "$axis" "$1/qa/toe1.json" "$2" < "$1/qa/sole.bin"
}
toe_walk "$prior" previous
toe_walk "$n" updated
o=$base/pairs
"$p" -I "$z/porch/joints.py" prepare "$prior/site" "$n/site" "$o"
for k in before after; do
  "$p" -I "$z/film/frame.py" "$ray" "$o/$k" "$o/$k-views" Kerb HeadW HeadE \
    -w 712 --height 376 -s 16 -j 1
done
"$p" -I "$z/porch/joints.py" report "$prior/site" "$n/site" "$o"
```

省略 `--landing` 可重放仅修坡脚的中间网格。随后实测选用两处都修的整校，网格 SHA-256 为 `ff008f9c41c9d6a468370ba422eae46a50a1c97d0296c884ab6e2dae7fdd6070`，目录为 `1eab6875c87c934e03aff712cd9ec593031a446f49a69ca0ff5a4ea832567f0f`。未改原整校镜头或影片源。两栋构造和路径为基于公开资料的推定，见[资料及许可](../survey/README.md)。[数值与图像核对记录](../evidence/joints.json)含前后两次全模哈希、相同正交相机、成图参数和修改范围。
