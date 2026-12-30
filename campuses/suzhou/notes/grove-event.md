# 2023 年院士林揭牌 · 可选历史件

![初次仪式布置，两组配准、正面、双灯、两侧、背面和字厚](../evidence/grove-event.jpg)

[南京大学新闻（2023 年 11 月）](https://www.nju.edu.cn/info/1055/344951.htm) · [现场合影](https://www.nju.edu.cn/__local/F/3C/F4/C4680D2338FAF9488633DF79CE1_631037F9_330549.jpeg) · [校区影片 V](https://njusz.nju.edu.cn/e6/bc/c67331a845500/page.htm) 131.4 秒。两幅影像都是揭牌时的布置。远景 G07 和 V265 能识别的弧凳、塘边小木牌与它各自独立。尚未确定大牌的现址和保留状态。常态整校与行走场景均不加载这个对象。

- 合影 5454 × 2350，SHA-256 `15cd45d9a59a6dccc3cb95c11e3b37db2faf958131a10176e48cf96fcac37fc1`。影片帧 3840 × 2160。只提交角点、模型与自行渲染图。汉字、英文采用 [Noto Serif CJK SC Bold 的独立排版](../survey/NOTICE.txt)，空色板供日后替换，不含校徽、印章或手写原件。草坪和林带用于试装，不计入道具。红绸为手工曲面，折痕位置为示意。
- 以画面边缘成年人假定身高 1.71 m 粗估比例，V 的 2864 像素宽裁幅缩至 1112 像素时约为 5.41 mm/px。固定浅石板宽 3.506 m，高 1.294 m。身高若相差 10 cm，单此一项会产生约 6% 尺度差，尚未计站位、透视及人物姿态。以两幅图内外参、前板相对变换和灯柱顶点做稳健拟合，前板宽约 2.69 m，高约 1.05 m，前突约 0.15 m，中心向右偏约 0.80 m。两灯顶暂取 2.72 m，灯距约 9.83 m。背面、基础、发光方式及材质待核。
- 明显遮挡点保留低权。以模型复投清晰角点，影片七点 RMS 1.41 px，合影四点 RMS 2.76 px。两组均参加拟合，不能充当独立验证。含遮挡点最大偏差 4.13 和 14.39 px，后者在合影右上深色板角。实际网格复核双板八个顶点、灯顶和三角面积。八张图均为光追 1008 × 568、8 spp，合影机位按宽匹配，纵向有所扩展。
- 导出为四个可编辑网格，共 23,572 个三角面。米制，原点在浅色板下方草地平面，正面 −Y，+Z 向上。目录注明 `local_only`，零位姿仅在历史件自身坐标系中有效。

从仓库根目录指向新构建目录，避免重复写入。

```bash
z=campuses/suzhou
p=.venv/bin/python
b=.venv-bpy/bin/python
e="$r/history"
"$p" -I "$z/campus/build.py" "$e/site" --part grove_event
"$p" -I "$z/survey/eventfit.py" "$e/site" "$e/check"
"$b" -I "$z/campus/blender.py" "$e/site" "$e/blend" --assets
"$p" -I "$z/exchange/glb.py" "$e/site" "$e/unveiling.zip" --only-individual
"$b" -I "$z/exchange/verify.py" "$e/site" "$e/blend" "$e/checked_blend" --blend
"$b" -I "$z/exchange/verify.py" "$e/site" "$e/unveiling.zip" "$e/checked_glb"
```
