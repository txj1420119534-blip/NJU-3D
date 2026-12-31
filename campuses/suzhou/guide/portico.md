# 树下和西区连廊，按眼位复拍

2026-12-31 UTC。接[普通步行](ordinary.md)。东区 08 至 44 的近景里能看见少数悬空的大四边形。西区 03 至 25 已通过净距检查，向北走过教学楼东侧时，端墙仍会占去近一半视野。前者改树，后者改人的走法。两项都保留初版对照。

![上两行分别用改线前后的同一眼位看低枝，最下行三个位置看东端墙](../evidence/Portico.jpg)

[图版记录](../evidence/portico.json)包括原始画面校验值、相机、树下扫查、墙面投影和西区行程。三张复拍在只替换低枝的 N8 整校里完成，864 × 486，每像素 9 个样本，和原图共用渲染器、采样、时间和曝光。图版缩小排印。所有照片式画面均为模型渲染。树种、枝叶和走位属于表现和试走推定，不能用作实测资料。

## 东区低枝

原点、粗枝、树冠上部和 13 个实例位姿不动。在 `leaf_3_lspec` 的局部坐标里，只选最低点低于 3.10 m 的 369 片旧叶。每处换成一根小枝和五片带叶脉折线的曲面叶。两次复拍保留相同焦距、方向和相机位置，单独看树形变化。测试场景的整校网格 SHA-256 为 `8ca8fd45e45fb7b6526e18a7313ecab9f8b6c61b2c77d23c62747186300d40cf`。

每个方向按原落脚记录检查相邻两眼位之间的连续空间。以各树包围框和 0.50 m 搜索范围筛选，原路线 426,180 步中有 664 个候选，改线后 426,306 步中有 670 个候选。下列最小值仅指该树形的实例，单位 m。比较门槛沿用普通步行试验的 0.18 m。

|路线|树形|低于门槛的步数|零距离步数|最小距离|
|---|---|---:|---:|---:|
|原路|原树|12|2|0|
|原路|新树|14|0|0.02332|
|改线|原树|0|0|0.33745|
|改线|新树|0|0|0.28146|

新叶伸出后，旧线虽然少了两个直接穿插，却多出贴脸步段。保留改线，从树旁绕过。各步只记最近命中，达到搜索上限时报告 0.50 m，不据此推算远处树的精确间隔。

## 西区柱间

在 03 至 25 间试了四种走法，其中一次在下一根柱处受阻。选用第 4 种，平面转点由西南向北依次为 (−454.95, −278.10)、(−451.74, −274.66)、(−451.81, −254.46)、(−450.07, −238.37) m。按两方向重新落脚，各 2,169 步。对全线作连续检查，最小 0.30766 m，位置在教学楼门厅。石墙所在的 −284 至 −217 m 北向范围，各方向 661 步均达到 0.50 m 搜索上限。

以向北的相机坐标系比较原路与绕行。在相近的前进距离上，镜头右移 1.973 m，纵向差约 3 mm，高度不变。将 `west_school` 第 14303 面在画框内的投影裁切后取面积，原路 47.94%，初调 47.35%，绕行 20.70%。这个比例只衡量该墙面的几何占幅，未减去前景遮挡。三幅图可直接看其他柱子、地面和天空的变化。

改线后全网 3,422 个有向起终点组合的最短站序均未改变。有 24 条行程的长度各增加约 1.156 m，全部在实际步行代码中重新连续回放。共 137,752 步，14,277.86 m。与各段单独回放拼接的世界坐标逐步比对，数值一致。该次验证用 N8 接触面，只覆盖本次受影响行程。其余路线与合并网格另作检查。

## 复建和检查

接[普通步行复建与成对渲染](ordinary.md#复建定线)，沿用其中的 `s`、`q`、`p`、`g`、`d`、`m`、`z`、`ray`，使用新输出目录。先运行 `walking_pairs.py` 产生 `comparison`。仅重做本页可不带南雍楼增量。

```bash
u="$z/survey"
leaf="$q/leaf"
w="$q/west"
c="$q/west-trips"
"$p" -I "$u/leaf_site.py" stage "$s" "$leaf"
"$p" -I "$u/leaf_site.py" check "$s" "$leaf"
"$p" -I "$g/leaf_paths.py" "$s" "$leaf" "$d/direct1" "$m" "$q/walking" "$q/trees"
mkdir "$w" "$c"
read -ra trips <<< "$("$p" -I "$g/arcade.py" prepare "$m" "$w/pathways.json")"
test "${#trips[@]}" = 24
NJU_SUZHOU_SAMPLES="$w/verify.txt" "$p" -I "$g/network.py" verify "$d/contacts.bin" "$w/pathways.json" "$w/verify.json" 3_25 25_3
NJU_SUZHOU_SAMPLES="$c/verify.txt" "$p" -I "$g/network.py" verify "$d/contacts.bin" "$w/pathways.json" "$c/verify.json" "${trips[@]}"
"$p" -I "$g/arcade.py" check "$m" "$w" "$c" "$c/pairs.json"
"$p" -I "$u/leaf_replay.py" "$s" "$leaf" "$q/comparison" "$w" "$ray" "$q/again"
"$p" -I "$g/arcade_plate.py" "$s" "$ray" "$q/comparison" "$w" "$q/again" "$q/trees/clearance.json" "$c/pairs.json" "$q/plate"
```

复核西区两条直行段的连续净距时，用实际起点补齐每段第 0 步，再逐步送入同一个检查器。最后一列面编号从 0 算起。

```bash
"$p" -I - "$w" <<'PY' | "$q/walking" "$s/mesh.bin" "$d/layout.txt" > "$w/steps.txt"
from pathlib import Path
import json,sys
root=Path(sys.argv[1])
stops=json.loads((root/'pathways.json').read_bytes())['stops']
k=0
for line in (root/'verify.txt').open():
    a,b,i,xyz=line.split(' ',3)
    if i=='1':
        k+=1
        print(k,0,*stops[a])
    print(k,i,xyz,end='')
assert k==2
PY
"$p" -I - "$w" <<'PY'
from pathlib import Path
import numpy as np,sys
root=Path(sys.argv[1])
r=np.loadtxt(root/'steps.txt')
p=np.loadtxt(root/'verify.txt')
assert len(r)==len(p)==4338
for i in (1,2):
    sel=r[:,0]==i
    strip=sel&(p[:,4]>=-284)&(p[:,4]<=-217)
    assert sel.sum()==2169 and strip.sum()==661
    assert abs(r[sel,2].min()-.307663)<.00001 and r[strip,2].min()>=.5
    print(i,r[sel,2].min(),r[strip,2].min())
PY
```
