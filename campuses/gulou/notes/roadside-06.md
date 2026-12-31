# 檐下的金 · 鼓楼汉口路校门

[下载离线试片与模型工具](https://github.com/txj1420119534-blip/NJU-3D/raw/aadd11e6d2c8ae2bab7c42a82d8f3437ed032b8a/docs/evidence/campus-06/Hankou-Lab.html)　[材质试验记录](enamel-06.md)　[整校对照](materials-review-06.md)

![固定 52 毫米镜头、光线和曝光，左为原校门，右为更新后的材质。](../../../docs/evidence/campus-06/Sunlight.jpg)

先看「南」的左竖和「京」的横画。原来的高光连成一块，新版亮处保留了更多颜色，暗处有细拉丝。墙上的阴影由立体字和檐口投下。右边的砂粒、潮痕和字面失光属于建模推定，尚未测量现场材质。这组照片只替换表面，两个模型的几何相同。[同机位拍摄记录](../../../docs/evidence/campus-06/Sunlight-shots.json)

## 校名宽幅试片

[![汉口路校门下，四个金字从画面左边向远处排开。](../../../docs/evidence/campus-06/Hankou-Aurum.jpg)](../../../docs/evidence/campus-06/Hankou-Aurum.jpg)

[查看原尺寸](../../../docs/evidence/campus-06/Hankou-Aurum.jpg)　[机位、采样数与材质命中统计](../../../docs/evidence/campus-06/aurum.json)

宽幅静帧使用 Mineral 的校门，保留原来的字形和墙体。52 毫米镜头，水平画幅宽 36 毫米，对焦距离 4.1 米，光圈 f/4.5。太阳仰角 5.2°，视场内有意让“学”字落在远景。六段沿用全幅深度信息，按行合回 3,840 × 1,620，共计 49,766,400 次像素采样。重新解码 JPEG 后与压缩前逐通道比较，平均绝对误差 0.613 个 8 位色阶，PSNR 为 48.03 dB。该值只反映压缩损失。

核对全图和“南”“京”“学”三个原尺寸局部。“京”的横折能看到方向性细纹与失光，远端字的斜边有少量采样台阶。这里的低角度暖光用于检查金属反射，灯具、周围植被和天空反射仍有简化。照片是单镜头色材试片，暂未纳入校园总装影片。JPEG 4:4:4，987,327 字节，SHA-256 为 `f77995a5c77d4a5e9771d2315aaa0948d48a11686b6ea3db433e0eb2d01cfcff`。

## 在电脑上看图和取模型

保存上方 HTML 文件，用桌面浏览器打开。若 GitHub 显示代码，可点 **Download raw file**。网页约 3.8 MB，包含校门原始交换件、十组对照与所需代码。无需启动本地服务器。模型构建和拍摄在本机进行。小内存设备宜先看对照图。

1. 拖动分界线，或在右上角单独看「之前」「之后」。左右键切换机位。分界线获得焦点时可用方向键微调。
2. 在「调光试拍」里选择模型、太阳方向、曝光、旋转角度和焦距，再点「拍摄」。先用 512 像素试光。新照片和参数可以单独保存。试拍与参考图共用三维场景，改变机位会使分界线两边的轮廓错开。
3. 在「模型与贴图」里选择版本，等文件核验通过后点「保存文件」。需要原来几何的项目先取 **Mineral**。拍伸缩门和路桩时选 **Roadside**。两者位置一致，避免同场叠放。

| 版本 | 用途 | 文件字节数 |
| --- | --- | ---: |
| Source | 原始校门，12 张图 | 4,243,040 |
| Enamel | 金字、清漆、粉末涂装和路面标线 | 42,095,884 |
| Mineral | 再加抹灰颗粒，分开警示环和轮胎。保留原有 44,200 个三角面 | 56,311,068 |
| Roadside | 近景零件，125,800 个三角面 | 61,648,776 |
| PBR | 7 组表面，8 种配色，共 40 张贴图及说明 | 109,111,788 |

**已存入仓库的内容**包括生成代码、离线页、试片与校验记录。GLB 和 ZIP 从离线页或命令行按需生成。原始页面及校区总装的保存情况见[整校索引](materials-review-06.md)。[离线页及文件校验值](../../../docs/evidence/campus-06/Hankou-Lab.json)

## 贴近地面后发现的问题

![上排为门底轮组，下排为路桩。左列保留旧几何，右列修订近景零件，两列使用相同的材质库。](../../../docs/evidence/campus-06/Roadside.jpg)

原来的滚轮在近景里连成一片。前一版已分开橡胶和路桩涂层，几何穿插仍挡住轮毂。近景版在原机箱和立柱之间设置两道横梁、24 只轮胎、轮毂、轴端与金属支架，按铺地三角面插值定位。路桩保留 10 个中心位置，用 64 段圆弧、窄倒角、螺栓及 20 道独立套环替换原有的十边形截面。

除去 1,944 个旧面，增加 83,544 个新面。其余 42,256 个面的属性及索引仍指向原有数据。校门位置、26 个材质与 30 张内嵌图保持一致。轮间净距约 8.9 mm，最内侧轮胎与机箱间隙 8 mm。在导出网格上取每轮 6 处实际接地点，共 144 处。与模型铺地的高度偏差均小于 0.001 mm，只表示数值对齐。轮径和机构为静态近景推定，未测量现场机械结构，也未做开合运动或碰撞体。[几何记录](../../../docs/evidence/campus-06/Roadside.json)　[双机位参数](../../../docs/evidence/campus-06/Roadside-shots.json)

## 把材质移入引擎

ZIP 中的贴图已经乘入 GLB 的底色、法线强度、粗糙度、金属度和遮蔽系数。按以下方式使用，勿重复乘入。UV0 平铺，重复长度见包内 `manifest.json`。金色字面还需要各向异性，红漆等需要清漆层，单独参数也列在清单里。顶点色仍随模型保存。

| 文件名后缀 | 读取方式 |
| --- | --- |
| BaseColor_sRGB | 打开 sRGB，底色乘数设为白色。有 COLOR_0 的面另乘线性顶点色 |
| NormalGL、NormalDX | 按导入器需求选用 +Y 或 −Y 切线法线，只翻转一次绿通道 |
| UE_ORM | 关闭 sRGB。R 遮蔽，G 粗糙度，B 金属度 |
| HDRP_Mask | 关闭 sRGB，保留 Alpha。R 金属度，G 遮蔽，B 细节遮罩，A 光滑度 |

已重开 ZIP 核对 42 个文件的目录、大小与 CRC。逐像素检查 6,815,744 处表面采样。法线绿通道互补，遮罩的光滑度与粗糙度互补。与原 GLB 比较，最大线性颜色误差 0.003925，法线分量误差低于 0.00393，数据通道误差最多半个字节刻度。[分材质核验记录](../../../docs/evidence/campus-06/GateKit.json)

## 从源代码复建

从仓库根目录运行，使用 Node.js 18 或更新版本，LF 换行，无 npm 包。每条命令需要空缺的新目录，可以单独运行。

~~~bash
mkdir -p build/gulou
s=campuses/gulou/campus6
node "$s/gatelab6.cjs" build/gulou/desk
node "$s/mineral6.cjs" build/gulou/finish
node "$s/roadside6.cjs" build/gulou/road
node "$s/gatekit6.cjs" build/gulou/engine
node "$s/detailphoto6.cjs" build/gulou/light sun
node "$s/detailphoto6.cjs" build/gulou/hardware detail
node "$s/aurum6.cjs" build/gulou/widescreen
~~~

试拍读取校门三维几何、纹理、切线与顶点色。相机按透视投影，主光沿几何求交，反射用方向采样近似，遮蔽根据画面深度估计。日光为控制光，未还原某时某日的气象。照片用 CPU 参考渲染器生成。与早期 [Blender Cycles 片段](plaster-06.md)的成像流程有区别。

**验证范围**　独立 JavaScript 环境执行了网页实际内嵌的生成与拍摄代码。4 个 GLB 和 ZIP 都在内存中完整生成，与前期单独构建的校验值一致。四个版本各试拍一次。界面事件由桌面、手机两组模拟测试覆盖，实际浏览器的排版、下载、Worker 启动和性能还需实机复核。此次未直接运行 Node 命令行、Blender 导入器、UE5 或 Unity。场景只含校门及门前一段地面。花盆仍有重复，暗部反射、少量失焦边缘和套环的逆反射尚有局限。

通用样本来源见 [Poly Haven CC0 使用记录](../campus6/patina6.json)。校园底图 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL 1.0。
