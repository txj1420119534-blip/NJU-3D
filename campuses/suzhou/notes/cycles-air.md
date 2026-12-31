# 朴园与西区科研楼的同高度重叠面

![朴园入口铺地和屋顶](../evidence/cycles-PuAir.jpg)

![西区科研楼门前与太湖一侧远景](../evidence/cycles-SouthAir.jpg)

2026-12-31，苏州 `dev/suzhou/campus-01`，代码起点 570e3c1。2026 年底建成状态的整校几何取 388764e，种子 202612。两张图来自同一套整校相机和同一台 Cloud 的 Blender 4.5.16 LTS。原始整校仍用于编辑、碰撞、影片、测距、切图及交换。另做保留原网格的 **Cycles 渲染副本**。本轮以 PuAir 和 SouthAir 取景处为主，未合入北门试装。

## 如何定位

在朴园铺地与门厅看到连片纯黑，位置与太阳方向不符。在原始 PNG 定位像素，利用整校的双层拾取表回到场景。对相同位置的三角面检查朝向、高程、材质和面积，发现同向等高面重复。例如朴园两条路在转角互相覆盖。第一次只裁同材质重叠面，朴园明显改善。西区 17、19 号平台入口仍黑，SouthAir 近黑像素从 163 降至 122。复查入口石材和室内水磨石，发现二者都在 +0.061 米。太湖一侧的黑色斑带来自两组交叠的背景田块，均在 −0.098 米。两类着色差异均可在同一原型内复现。

[裁切计算](../atlas/overlaps.py)限定于单次放置、静止、不透明、平面着色、水平且向上的面。高度容差 0.0000001 米，候选面积大于 0.001 平方米。保留后铺的覆盖区，在先铺的一层上作平面差集，约束三角化后仍置于原高程。跳过电梯、玻璃、水面、平滑曲面、常规地形与校外街区。显式 `--finishes` 只增加以下异材质组合。

- `public_17` 至 `public_20` 内的第 1 和 19 面（零起算），交集处保留水磨石。每栋一对。
- `fields` 内四种既有草地、田块饰面，628 对。背景田块分界是示意，不代表地籍。

总计 468,791 个候选、31,410 个重叠面配对、22,727 个裁切源面、87,290 个替换三角形。重复覆盖累计 356,791.361 平方米，其中 351,400.698 平方米为远景田块。该数按源面累计，不能当作校区面积。各差集和重建三角面的对称差面积合计 0.465 平方米，局部最大边界偏移 0.1241 毫米。没有对地面整体加高。材质决定及重叠裁切可撤回。

[Blender 脚本](../atlas/cap_study.py)按资产 ID 检查原始面号、材质、法向和高度，写入米制 `UV0_m`、`source_face` 和原网格名。保存前为原网格开启 fake user。重开后逐一复算几何、平滑标记、材质索引、面来源及 UV 摘要，304 个对象均一致。另复查焦距、位姿、偏移、感光面和裁切范围。

## 同机位结果

两图均为 1344 × 756、10 样本、原工程光照、曝光约 0.075、Cycles CPU 双线程并降噪。对原尺寸 RGB 计算，三通道最大值小于 3 计为近黑。按像素八邻接计算最大暗区时阈值放宽到 5。数值只用于定位，阴影与室内也可能近黑。上方六处局部均已目看，量化结果见[渲染记录和校验值](../evidence/cycles-capture.json)。

| 机位 | 近黑像素，原 → 新 | 最大暗区，原 → 新 | 从近黑恢复至至少 16 | 从至少 16 变近黑 |
|---|---:|---:|---:|---:|
| PuAir | 6,462 → 58 | 4,037 → 46 | 6,405 | 0 |
| SouthAir | 163 → 8 | 67 → 16 | 157 | 0 |

余下的局部暗点主要在临水界面、朴园北楼和科研楼窗内。该脚本没有检查整校每条接缝。相同材质的重叠表面可能对应不同对象，拾取仍标识原始三角面。图册显式指定副本才会收录修订图，并保留两版摘要。用两张修订图和三张未改动的图测试了图册，只有指定两张带 `source_study`，原始 PNG 也核验一致。未测 Unity 或 UE。

## 复建

在仓库根目录设置 `h` 为含原始 `site`、`blend/Suzhou.blend`、`cycles/air` 和完整渲染日志的整校根目录，按[整校说明](release.md)准备。使用新文件名和新目录。先运行 `bash tools/storage.sh --list` 检查容量。下面命令只读原始工程。

```bash
set -eu
z=campuses/suzhou
p=.venv/bin/python
b=.venv-bpy/bin/python
mkdir -p "$h/qa"
u=$(mktemp -d "$h/cycles-study-XXXXXX")
patch="$h/qa/$(basename "$u").json"
"$p" -I "$z/atlas/overlaps.py" "$h/site" "$h/blend/Suzhou.blend" "$patch" --finishes
"$b" -I "$z/atlas/cap_study.py" "$h/blend/Suzhou.blend" "$patch" "$u/Suzhou-Cycles.blend" "$u/study.json"
"$b" -I "$z/campus/render.py" "$u/Suzhou-Cycles.blend" "$u/air" PuAir SouthAir -w 1344 -s 10 -j 2
"$p" -I "$z/atlas/trimcheck.py" "$h" "$patch" "$u"
"$p" -I "$z/atlas/gallery.py" "$h" --assemble "$u/check" --study "$u" --subset PuAir SouthAir
bash tools/storage.sh --list
```

本次修订工程 259,782,109 字节，补片表 11,328,713 字节。4 核、16 GiB，重开及编辑约 92 秒，两幅实渲约 586、507 秒。构建前一次容量检查可用 11,669 MiB，复查 build 19,368 MiB，可用 11,003 MiB，超过累计提示值，检查退出 1。没有清理旧制品。GitHub 仅存本校区代码、小图和记录。工程和逐像素原图在当前 Cloud，未作可靠外部归档。下一处检查西二院竹庭廊板底和两端柱头。

## 竹院廊板与两组鸟瞰的联合复验

![西二院两端的廊板下表面，同一机位的原片与修订副本](../evidence/cycles-BambooShade.jpg)

从廊下仰拍时，两端柱脚下各有一条边界过直的黑影。网格回查到竹院主体的 3350、6814 号面和窗框的 15 个朝下底面。它们都与 6922 号通廊底面同在 Z = 5.074 m。[追加裁切](../atlas/underside.py)仅处理这 17 个面，保留廊板，在实体外侧保留外露的铝框截面，按朝下法向重新三角化。共去除 0.90420 m² 重复覆盖，增加 12 个三角面。与上节合计，修订副本重开后复验 305 个对象、22,744 个裁切源面和 87,302 个替换三角面。修边最大变动 0.125 mm 以内，原网格保存在工程中。

同日重新渲染 H 的 `BambooShade`，1280 × 720，10 样本、Cycles CPU、相机与照明不变。目视核对左端、右端和中段。近黑像素 2,547 → 1,940，588 个由近黑恢复至至少 16，反向零个。叶丛、门内和透视深处仍有暗部。两幅鸟瞰的局部比较图与本页前两张逐字节相同。[三组数据](../evidence/cycles-soffit.json)含源片、复拍和抽查窗口。三幅均以研究副本进入装配测试。这里的亮度差用于诊断渲染，不能据此确定实景材料反射率。

新建研究副本时，保留上节 `--finishes` 的结果作输入。从该行之后改用以下命令，`u` 应是新的目录。

```bash
combined="$h/qa/$(basename "$u")-soffit.json"
"$p" -I "$z/atlas/underside.py" "$h/site" "$patch" "$combined"
"$b" -I "$z/atlas/cap_study.py" "$h/blend/Suzhou.blend" "$combined" "$u/Suzhou-Cycles.blend" "$u/study.json"
"$b" -I "$z/campus/render.py" "$u/Suzhou-Cycles.blend" "$u/courts" BambooShade -w 1280 --height 720 -s 10 -j 2
"$b" -I "$z/campus/render.py" "$u/Suzhou-Cycles.blend" "$u/air" PuAir SouthAir -w 1344 -s 10 -j 2
"$p" -I "$z/atlas/trimcheck.py" "$h" "$combined" "$u"
"$p" -I "$z/atlas/gallery.py" "$h" --assemble "$u/check" --study "$u" --subset PuAir SouthAir BambooShade
```

这次保存后 Cloud 进程中断，原文件仍在。验收用 `cap_study.py` 追加 `--recheck` 和已保存副本的 SHA-256。它在内存中从原工程重算修改，再只读打开已保存副本，比较面号、材质、UV、几何、相机和原工程标识，并重复核对文件哈希。副本为 259,791,760 字节。三图验收后可用约 3,750 MiB，保留中断记录及原件。

另有一批整校实渲在完成部分镜头后停止。[续拍](../atlas/continuation.py)先核对有序前缀，另起目录仅渲染剩余镜头。装配前检查原件、续拍和逐张来源。已用完整六图组拆分回组，六张逐一一致，18 组错误排列、内容或来源均被拒绝。只有已写完整渲染记录且顺序吻合的中断批次可用此方法。原图若在保存后、写记录前中断，保留待核查。

## N8 整校研究副本复建包

N8 在 H 版之后增修北侧出入口、庭院和城市背景。请按整校原件选包，两个版本的面号不通用。已用 N8 原始工程和 [补充包](../atlas/render_kit.md) 在独立临时目录生成副本。Blender 4.5.16 LTS 保存后重开，核对 304 个对象的裁切、材质、几何、UV，另核对上节三处相机。合计 32,462 个重叠面配对，23,776 个源面，89,904 个替换三角形。此处验证了生成和回读。上节三组图是 H 版的同机位实渲，两版均未做实地测量或 Unity、UE 验收。

[回读记录](../evidence/cycles-kit-n8.json)中的 `source` 是必须保留的 N8 主文件哈希。`reconstructed` 标识此次临时复验文件，二进制保存可能因环境不同而变化。保留原件、补充包、日志和检查结果，副本由二者重新生成。原工程全程只读。补充包 1,297,453 字节，重建出的副本 269,947,141 字节。此次回读子进程峰值 3,808,060 KiB，检查结束时卷余约 3,697 MiB。同输入重打包逐字节一致，20 个内容、缺件、重复、成员类型或目录异常样本均被拒绝。

从仓库根目录执行。设 `n` 为按 [复建说明](../REBUILD.md) 生成的 N8 装配目录，含 `site` 和 `blend/Suzhou.blend`。`u` 设为全新的构建目录。`p` 使用 GIS 环境，`b` 使用带 bpy 的解释器。若已取得和回读记录完全一致的压缩包及原件，可按[包内步骤](../atlas/render_kit.md)直接复建副本。下方用于自行提取重叠面并验证交付包。

```bash
z=campuses/suzhou
mkdir "$u"
"$p" -I "$z/atlas/overlaps.py" "$n/site" "$n/blend/Suzhou.blend" "$u/top.json" --finishes
"$p" -I "$z/atlas/underside.py" "$n/site" "$u/top.json" "$u/trim.json"
"$p" -I "$z/atlas/render_kit.py" "$n" "$u/trim.json" "$u/Suzhou-Cycles.zip"
"$p" -I "$z/atlas/render_kit_test.py" "$n" "$u/trim.json" "$u/Suzhou-Cycles.zip"
"$p" -I "$z/atlas/render_kit.py" "$n" "$u/trim.json" "$u/Suzhou-Cycles.zip" --exercise "$u/read" --bpy "$b"
```

与上节相同，优先复拍竹院廊下、朴园和科研区。已看 N8 白天版的这三处及门岗、东门、图书馆内庭。白天版从原整校读取，未使用本节的研究副本。
