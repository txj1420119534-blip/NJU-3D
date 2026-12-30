# 北大楼南草坪 · 复拍与夏末试景

| 第六稿秋景 | 同机位夏末试景 |
| --- | --- |
| ![北园梧桐下的秋景](../../../docs/evidence/campus-06/north-lawn.jpg) | ![松枝与草坪，768 像素试拍](../../../docs/evidence/campus-06/summer.png) |

相机都在北大楼南侧，朝塔顶仰拍。左边保持正片的树位和地面。右边参照 [Johnson0323 在 2017 年 9 月拍摄的 W47](https://commons.wikimedia.org/wiki/File:The_zhongshan_building_in_nanjing_university.jpg) 另建一组几何，试着还原沿路行走时的尺度。相片的英文文件名含 zhongshan，画面中的红星、塔窗、檐角及双翼与北大楼相符。这里的两张图均从几何重新成像，未放入照片、抠像人物或照片背景。左图重编码为 JPEG，右图为新铺装和新树冠的四次采样小样。窗格、树梢和路面仍有噪点。

## 寻找拍摄位置

第一次试拍时，塔楼在画面里过大。摄影视角、离楼距离和镜头高度可以互相补偿。按 W47 的 960 × 720 原幅，点取西、东两端屋脊、塔顶和两个檐角，模型控制点沿用[塔顶复核](survey-06.md)。坐标、投影式和解算过程见 [resection6.py](../campus6/resection6.py)。保留红星中心与上尖作为检验，两个观测都不参与这一次拟合。

| 镜头距模型地面 | 五点像素均方根 | 红星中心残差，像素 | 按前两位行人的脚点估算身高 |
| --- | --- | --- | --- |
| 0.644 m | 3.824 | +0.641，−0.618 | 0.48、0.48 m |
| 1.514 m | 3.581 | +0.626，−0.605 | 1.74、1.77 m |
| 2.054 m | 3.422 | +0.614，−0.593 | 2.26、2.29 m |

三种高度都实拍了模型。高机位虽然让屋檐更接近照片中的像素位置，按现有地面反推的人物却偏高。选中间一行，镜头在校区坐标约 (11.007, −74.046, −1.788) m，向西偏离正北 9.932°，仰角 16.798°，横幅 36 mm，焦距 29.237 mm。星心残差合长约 0.87 像素，上尖约 2.76 像素。前者只对应单张图里的一个留出点，无法据此评价整栋建筑的绝对精度。

## 局部路面与行人

沿照片透视投射五对路边点，原有地面上得到的宽度约 4.09、4.11、4.47、4.91 和 5.28 米。同一画面中第四个人推回原始地面会高达 2.38 米。原图分辨率、行人姿态和地面起伏都会影响这个结果。试景以较远的两对边线为主，采用宽 4.05 米的铺地，给近景加局部纵坡和路拱。树位、地面、草叶和行人都在独立层中，保留原校区总装、路网及其通行检验。

主路两侧有倒角路缘，树下有磨秃的草皮、松针和断枝。另摆八位虚构行人，只按照片中的尺度关系推估。第一次侧面 Cycles 试拍显示一只鞋进入路缘。重新计算十六只鞋的各自支承，每只检验鞋底环、边中点及中心共 33 个位置，膝下随支点校正，最高一只约上抬 91 mm。复拍核对了脚与路缘的交界。行人没有逐帧骨骼运动。

路面初次叠合还在东侧出现局部穿插。用旧场地三角面和纵坡折点逐段相交，在投影多边形顶点检验最小高差。高密版在本地纵坐标 −72 至 −41 米的 4.05 米主路内，检查了 560 个候选三角面、2429 个裁切顶点。主路比原地表最少高 12.85 mm。该值只用于避免两张表面相交。新铺地的背面、两侧尽头及远离镜头的边界没有作为公共漫游路线验收。

## 光线和资料

夏景用独立射线程序计算有限大小的太阳、天空、一次间接反射、玻璃反射、入瞳和薄雾。先比较四个太阳方位，再检查地面和针叶。过暗的阴影会淹没行人的衣服，最亮的草叶在逆光下也会偏黄。第二套光照修改了天空颜色、叶间透光与路面粗糙感。当前图中左后方高楼、右侧城市天际线和楼前的树冠深度与 W47 仍有差异。树种和枝条方向属于估计，天气和时刻为拍摄选择。

[六张照片目录](../campus6/photographs6.csv)记录作者、链接、许可、日期、尺寸和文件摘要。另五处为钟亭和小礼拜堂、图书馆西面、蒙民伟楼、百年鼎、大礼堂东面，已用[单独的机位表](../campus6/siteangles6.csv)重拍并逐张对照。它们依靠目测建立近似方向，未做五点解算。图书馆照片保留 2011 年版权声明，拍摄记录列 2012 年。百年鼎有雪景，日期存疑。原始参考图片不放入 Git。底图与衍生资料来自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。

## 从当前场景重拍

在仓库根目录，沿用[影片的拍摄环境](camera-06.md)和[静帧程序](stills-06.md)。WORK、take、headers 指向同一版几何、已核对的轨迹和 Embree 头文件。光照试验与常规秋景的输出目录分开。

~~~bash
s=campuses/gulou/campus6
py=.venv/bin/python
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3
gulou_photograph_site() {
  "$py" -I "$s/siteview6.py" "$WORK" "$WORK/maps.bin" "$WORK/light.field" "$take" "$WORK/film6" "$@"
}
"$py" -I "$s/resection6.py" "$WORK" "$WORK/res"
"$py" -I "$s/lawnfit6.py" "$WORK" "$WORK/res/fit.json" "$WORK/grade.json"
gulou_photograph_site "$WORK/site"
gulou_photograph_site "$WORK/heights" --lawn "$WORK/res" --width 768 --passes 4 --proof
gulou_photograph_site "$WORK/eye" --lawn "$WORK/res" --only W47_eye
"$py" -I "$s/summer6.py" "$WORK" "$WORK/res/fit.json" "$WORK/grade.json" "$WORK/garden" --full
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -I"$headers" \
  "$s/meadow6.cpp" -l:libembree4.so.4 -o "$WORK/meadow"
"$py" -I "$s/summershoot6.py" "$WORK" "$WORK/garden" "$WORK/meadow" "$WORK/cloud" \
  --only cloud --width 768 --passes 4 --proof
.venv-bpy/bin/python -I "$s/summeredit6.py" "$WORK/garden" "$WORK/lawn.blend" \
  --capture "$WORK/cloud/cloud.json"
~~~

高密版草坪层由 39 个网格、6,130 个摆位组成，独立三角面约 44.1 万，展开约 1,449 万。射线试拍时与原场景合计用了约 2 GiB 常驻内存。脚本另存独立编辑层，向 summeredit6.py 传入 --assembly 和原始 campus.blend 可在新文件中合装，需另留磁盘和内存。Blender 的世界光与成像程序不同。

## 夏末定稿

[北大楼草坪上的行人](../../../docs/evidence/campus-06/figures.jpg)的两次拍摄都以 W47 的 4∶3 画幅构图。机高按拟合解 1.514 m，焦距 29.24 mm，焦点 71.76 m，光圈 f/5.6。两版原图为 3840 × 2880，每像素 18 次取样。对照取自同一片区域，左上角为 (1776, 2048)，宽 888 高 500 像素。上幅为最初人物，下幅为换装后重拍。

先补足西侧的树荫，再在人物局部坐标上调整袖口、手掌、鞋、背带、刘海和领口。第一次转头后，侧面长焦试拍发现耳边和下颌有尖刺。面环和封口共用控制点，原地旋转时部分点转动了两次。改从原始坐标分别求值，反解检查头部的刚性顶点。长发保留垂坠。给三位拿手机者分别解算持握方向和颈部俯角，视线到手机中心的距离约 23–25 厘米，较头部水平朝向再下移约 11°。长焦下五官仍有雕塑感。三人的动作是摄影布景，视线与手机距离没有现场测量依据。

新人物增加布料、头发的方向性光泽，指尖和耳侧带有暖色透射。每次击中鞋边的地表，再投 8 条不长于 0.426 米的遮蔽射线。八人共 512,032 个三角面。对比前后两次建模，16 处鞋底支承记录、8 棵树的位移及路面检查点一致。草坪层独立重开检查 40 种几何、6,205 个摆位，矩阵最大偏差为零。独立三角面总计 923,300 个，展开共 16,544,352 个。角色专用的四类材质在 Blender 中以 Principled BSDF 近似。

沿用上面的变量与重编后的 meadow 程序，输出另选新目录。早期地表层不需要覆盖。只省略末尾两个造型参数，即可复建同一棵前景树下的旧人物。

~~~bash
"$py" -I "$s/summer6.py" "$WORK" "$WORK/res/fit.json" "$WORK/grade.json" \
  "$WORK/summer" --full --shade-tree --tailor --gesture
"$py" -I "$s/summershoot6.py" "$WORK" "$WORK/summer" "$WORK/meadow" "$WORK/dapple" \
  --only dapple --width 3840 --passes 18
.venv-bpy/bin/python -I "$s/summeredit6.py" "$WORK/summer" "$WORK/cast.blend" \
  --capture "$WORK/dapple/dapple.json"
~~~

新版整幅 PNG 的 SHA-256 为 `88cd01305063b1a7ba8b5d347b958f948f2b424c1265d80520635eb6838b1873`。单线程实拍约 38.5 个 CPU 分钟，渲染时常驻约 2.46 GiB。已查看全幅缩图、原尺寸局部、旧版局部与侧面长焦试拍。逆光人物背面仍较暗，远处高楼的体量和左侧天际线待用多视点重新定位。未进游戏引擎复测。
